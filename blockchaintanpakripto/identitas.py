"""Bab 10 - Transaksi bertanda tangan, verifikasi pengirim, dan identitas digital (DID) sederhana."""
import copy
import hashlib

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from .blockchain import Blockchain
from .crypto_utils import sign, verify


# ---------- 10.1 Kunci dan identitas penerbit ----------
def kunci_dari_benih(benih):
    """Kunci ECDSA yang SELALU SAMA untuk benih yang sama.
    Hanya untuk contoh di buku agar hasil bisa dicocokkan; jangan dipakai di sistem sungguhan."""
    angka = int.from_bytes(hashlib.sha256(benih.encode("utf-8")).digest(), "big")
    return ec.derive_private_key(angka, ec.SECP256K1())


def kunci_publik_pem(private_key):
    return private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def buat_did(public_pem):
    """DID sederhana: did:blockchaintanpakripto:<32 karakter awal SHA-256 kunci publik>."""
    return "did:blockchaintanpakripto:" + hashlib.sha256(public_pem.encode("utf-8")).hexdigest()[:32]


def simpan_kunci(private_key, path, sandi):
    """Simpan kunci privat ke berkas PEM yang dienkripsi dengan sandi."""
    data = private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.BestAvailableEncryption(sandi.encode("utf-8")))
    path.write_bytes(data)


def muat_kunci(path, sandi):
    return serialization.load_pem_private_key(path.read_bytes(), password=sandi.encode("utf-8"))


def buat_transaksi(private_key, did, payload):
    """Transaksi = isi + DID penerbit + tanda tangan atas keduanya."""
    payload = copy.deepcopy(payload)
    return {"payload": payload, "penerbit": did,
            "tanda_tangan": sign(private_key, {"payload": payload, "penerbit": did})}


# ---------- 10.2 Verifikasi pengirim ----------
class RegistriPenerbit:
    """Daftar penerbit sah: DID -> nama, kunci publik, dan status."""

    def __init__(self):
        self.penerbit = {}

    def daftarkan(self, nama, public_pem):
        did = buat_did(public_pem)
        self.penerbit[did] = {"nama": nama, "kunci_publik": public_pem, "status": "aktif"}
        return did

    def cabut(self, did):
        self.penerbit[did]["status"] = "dicabut"

    def dokumen_did(self, did):
        """Dokumen DID sederhana, meniru struktur W3C DID Core."""
        p = self.penerbit[did]
        return {"id": did, "nama": p["nama"], "status": p["status"],
                "verificationMethod": [{"id": did + "#kunci-1", "type": "EcdsaSecp256k1",
                                        "controller": did, "publicKeyPem": p["kunci_publik"]}]}

    def verifikasi(self, tx, harus_aktif=True):
        if not isinstance(tx, dict) or not {"payload", "penerbit", "tanda_tangan"} <= tx.keys():
            return False, "format transaksi tidak lengkap"
        p = self.penerbit.get(tx["penerbit"])
        if p is None:
            return False, "penerbit tidak terdaftar"
        if harus_aktif and p["status"] != "aktif":
            return False, f"penerbit {p['nama']} sudah dicabut"
        isi = {"payload": tx["payload"], "penerbit": tx["penerbit"]}
        if not verify(p["kunci_publik"], isi, tx["tanda_tangan"]):
            return False, "tanda tangan tidak sah"
        return True, f"sah, diterbitkan oleh {p['nama']}"


# ---------- 10.3 Transaction pool yang memverifikasi ----------
class BlockchainTerverifikasi(Blockchain):
    """Rantai yang hanya menerima transaksi bertanda tangan dari penerbit terdaftar."""

    def __init__(self, registri, difficulty=0):
        super().__init__(difficulty=difficulty)
        self.registri = registri

    def _sudah_ada(self, tx):
        semua = list(self.pending)
        for b in self.chain[1:]:
            semua.extend(b.data.get("transaksi", []))
        return any(t.get("tanda_tangan") == tx["tanda_tangan"] for t in semua)

    def add_transaction(self, tx):
        ok, pesan = self.registri.verifikasi(tx)
        if not ok:
            raise ValueError(f"Transaksi ditolak: {pesan}")
        if self._sudah_ada(tx):
            raise ValueError("Transaksi ditolak: transaksi ganda (sudah pernah dikirim)")
        super().add_transaction(tx)

    def validate(self):
        ok, pesan = super().validate()
        if not ok:
            return ok, pesan
        for b in self.chain[1:]:
            for k, tx in enumerate(b.data.get("transaksi", [])):
                ok, alasan = self.registri.verifikasi(tx, harus_aktif=False)
                if not ok:
                    return False, f"Blok #{b.index}: transaksi #{k} tidak sah ({alasan})"
        return True, "Rantai valid, semua transaksi bertanda tangan sah"

    # ---------- 10.4 Verifikasi oleh pihak ketiga ----------
    def periksa_sertifikat(self, nomor):
        """Yang dilakukan HRD: cari sertifikat, lalu periksa siapa penerbitnya."""
        ok, pesan = self.validate()
        if not ok:
            return {"nomor": nomor, "hasil": "TIDAK DAPAT DIPERCAYA", "alasan": pesan}
        for b in self.chain[1:]:
            for tx in b.data.get("transaksi", []):
                if tx["payload"].get("nomor") == nomor:
                    p = self.registri.penerbit[tx["penerbit"]]
                    return {"nomor": nomor, "hasil": "ASLI", "nama": tx["payload"].get("nama"),
                            "predikat": tx["payload"].get("predikat"), "penerbit": p["nama"],
                            "did": tx["penerbit"], "status_penerbit": p["status"], "blok": b.index}
        return {"nomor": nomor, "hasil": "TIDAK DITEMUKAN"}
