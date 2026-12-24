"""Bab 26 - Inti kredensial terverifikasi: bentuk kanonik, pengungkapan selektif, dan pengikat kunci.

Fungsi di sini tidak membutuhkan blockchain, sehingga bisa diuji dengan uji unit.
Pengungkapan selektif meniru cara SD-JWT (RFC 9901): setiap klaim menjadi array [garam, nama, nilai]
yang dikodekan base64url, dan yang ditandatangani penerbit hanya hash SHA-256 dari setiap pengungkapan."""
import base64
import hashlib
import json
import secrets

KONTEKS = "https://www.w3.org/ns/credentials/v2"


def kanonik(obj):
    """JSON dengan kunci terurut dan tanpa spasi, agar penerbit dan pemeriksa menghitung hash yang sama."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def b64u(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def dari_b64u(teks):
    return base64.urlsafe_b64decode(teks + "=" * (-len(teks) % 4))


def did_dari_alamat(chain_id, alamat):
    """Identitas terdesentralisasi yang diturunkan dari alamat akun (bentuk did:pkh)."""
    return f"did:pkh:eip155:{chain_id}:{alamat}"


def alamat_dari_did(did):
    return did.rsplit(":", 1)[-1]


def buat_pengungkapan(nama, nilai):
    return b64u(json.dumps([b64u(secrets.token_bytes(16)), nama, nilai], ensure_ascii=False).encode())


def hash_pengungkapan(pengungkapan):
    return b64u(hashlib.sha256(pengungkapan.encode("ascii")).digest())


def buka_pengungkapan(pengungkapan):
    _, nama, nilai = json.loads(dari_b64u(pengungkapan))
    return nama, nilai


def susun_kredensial(penerbit, pemegang, jenis, klaim, status, berlaku_sejak):
    """Mengembalikan (kredensial tanpa bukti, daftar pengungkapan). Klaim hanya muncul sebagai hash."""
    pengungkapan = [buat_pengungkapan(n, v) for n, v in klaim.items()]
    kredensial = {
        "@context": [KONTEKS],
        "type": ["VerifiableCredential", jenis],
        "issuer": penerbit,
        "validFrom": berlaku_sejak,
        "credentialSubject": {"id": pemegang, "_sd": sorted(hash_pengungkapan(p) for p in pengungkapan),
                              "_sd_alg": "sha-256"},
        "credentialStatus": status,
    }
    return kredensial, pengungkapan


def pesan_penerbit(kredensial):
    """32 bita yang ditandatangani penerbit: hash bentuk kanonik kredensial tanpa bagian `proof`."""
    tanpa_bukti = {k: v for k, v in kredensial.items() if k != "proof"}
    return "0x" + hashlib.sha256(kanonik(tanpa_bukti)).hexdigest()


def pesan_pemegang(kredensial, pengungkapan, untuk, nonce):
    """32 bita yang ditandatangani pemegang: mengikat presentasi ini ke satu pemeriksa dan satu nonce."""
    sd_hash = hashlib.sha256(kanonik({"kredensial": kredensial, "pengungkapan": pengungkapan})).hexdigest()
    return "0x" + hashlib.sha256(kanonik({"aud": untuk, "nonce": nonce, "sd_hash": sd_hash})).hexdigest()


def klaim_terbuka(kredensial, pengungkapan):
    """Mengembalikan klaim yang dibuka; galat bila ada pengungkapan yang tidak ditandatangani penerbit."""
    terdaftar = set(kredensial["credentialSubject"]["_sd"])
    hasil = {}
    for p in pengungkapan:
        if hash_pengungkapan(p) not in terdaftar:
            raise ValueError(f"pengungkapan tidak cocok dengan kredensial: {buka_pengungkapan(p)[0]}")
        nama, nilai = buka_pengungkapan(p)
        hasil[nama] = nilai
    return hasil
