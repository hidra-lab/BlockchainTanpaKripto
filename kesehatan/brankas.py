"""Bab 20.3 - Brankas rekam medis terenkripsi dan penjaga kuncinya (berjalan di luar rantai).

Setiap rekam dienkripsi dengan kuncinya sendiri. Penjaga kunci hanya menyerahkan isi rekam kepada faskes
yang bisa menunjukkan transaksi bukaRekam atau bukaDarurat yang sukses di blockchain, sehingga setiap
pembukaan rekam pasti tercatat lebih dulu. Satu transaksi hanya bisa dipakai sekali."""
import json
import sys
from pathlib import Path

from cryptography.fernet import Fernet

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kesehatan.umum import kontrak  # noqa: E402
from pendidikan.kredensial import kanonik, sidik_jari  # noqa: E402
from rantai_cast import AKAR, cast, panggil  # noqa: E402

BRANKAS = AKAR / "kesehatan" / "brankas"
TOPIK = {  # keccak256 tanda tangan event, dihitung dengan: cast keccak "Diakses(uint256,address,address)"
    "0xbc11eccdfd97069eb4c58a260704966ee383a3d9090d251aa449d9385ea78a70": "biasa",
    "0x5e0a431008c7c277e3a5e69bc110ca85584ab0605ee31f3f826e2be0ab470d22": "darurat",
}


def _baca(nama, bawaan):
    berkas = BRANKAS / nama
    return json.loads(berkas.read_text()) if berkas.exists() else bawaan


def _tulis(nama, isi):
    BRANKAS.mkdir(parents=True, exist_ok=True)
    (BRANKAS / nama).write_text(json.dumps(isi, indent=1))


def simpan_rekam(data):
    """Mengenkripsi rekam dengan kunci baru; mengembalikan sidik jari isi aslinya."""
    sj = sidik_jari(data)
    kunci = Fernet.generate_key()
    BRANKAS.mkdir(parents=True, exist_ok=True)
    (BRANKAS / f"{sj}.enc").write_bytes(Fernet(kunci).encrypt(kanonik(data)))
    _tulis("kunci.json", {**_baca("kunci.json", {}), sj: kunci.decode()})
    return sj


def info_rekam(id_rekam):
    pasien, pembuat, kategori, sj, waktu = panggil(
        kontrak("IzinRekamMedis"), "rekam(uint256)(address,address,uint8,bytes32,uint64)", id_rekam).splitlines()
    return {"pasien": pasien, "pembuat": pembuat, "kategori": int(kategori), "sidik": sj,
            "waktu": int(waktu.split()[0])}


def serahkan_isi(id_rekam, hash_tx, faskes):
    """Penjaga kunci: periksa bukti akses di blockchain, lalu buka isi rekam. Mengembalikan (data, jenis akses)."""
    struk = json.loads(cast("receipt", hash_tx, "--json"))
    if struk["status"] != "0x1" or struk["from"].lower() != faskes.lower():
        raise PermissionError("transaksi akses tidak sah atau bukan milik faskes ini")
    jenis = None
    for log in struk["logs"]:
        if (log["address"].lower() == kontrak("IzinRekamMedis").lower() and log["topics"][0] in TOPIK
                and int(log["topics"][1], 16) == id_rekam and log["topics"][3][-40:] == faskes.lower()[2:]):
            jenis = TOPIK[log["topics"][0]]
    if jenis is None:
        raise PermissionError(f"transaksi tidak mencatat akses rekam {id_rekam} oleh faskes ini")
    terpakai = _baca("tx_terpakai.json", [])
    if hash_tx in terpakai:
        raise PermissionError("transaksi akses ini sudah pernah dipakai")
    sj = info_rekam(id_rekam)["sidik"]
    kunci = _baca("kunci.json", {}).get(sj)
    if kunci is None:
        raise FileNotFoundError("kunci rekam sudah dimusnahkan atas permintaan pasien; isi rekam tidak bisa dibuka")
    data = json.loads(Fernet(kunci.encode()).decrypt((BRANKAS / f"{sj}.enc").read_bytes()))
    if sidik_jari(data) != sj:
        raise ValueError("isi rekam tidak cocok dengan sidik jari di blockchain")
    _tulis("tx_terpakai.json", terpakai + [hash_tx])
    return data, jenis


def musnahkan(sj):
    """Menghapus kunci dan berkas terenkripsi (crypto-shredding). Sidik jari di blockchain tetap ada."""
    semua = _baca("kunci.json", {})
    ada = semua.pop(sj, None) is not None
    _tulis("kunci.json", semua)
    (BRANKAS / f"{sj}.enc").unlink(missing_ok=True)
    return ada
