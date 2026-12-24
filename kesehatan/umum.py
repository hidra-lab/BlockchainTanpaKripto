"""Bab 20 - Fungsi bersama: akun para pihak, alamat kontrak, dan pengiriman transaksi."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import alamat, cast, kirim  # noqa: E402

AKUN = {  # nama: (nomor akun Anvil, alamat, keterangan)
    "puskesmas": (1, "0x70997970C51812dc3A010C7d01b50e0d17dc79C8", "Puskesmas Sehat Contoh"),
    "rs": (6, "0x976EA74026E726554dB657fA54763abd0C3a0aa9", "RSU Contoh"),
    "lab": (7, "0x14dC79964da2C08b23698B3D3cc7Ca32193d9955", "Laboratorium Klinik Contoh"),
    "ani": (2, "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC", "Pasien Ani"),
    "produsen": (8, "0x23618e81E3f5cdF7f54C3d65f7FBc0aBf5B21E8f", "PT Farma Contoh"),
    "apotek": (9, "0xa0Ee7A142d267C1f36714E4a8F75612F20a79720", "Apotek Contoh"),
}
KATEGORI = {"umum": 1, "lab": 2, "imunisasi": 4}
SKRIP = {"IzinRekamMedis": "DeployBab20", "ObatAsli": "DeployObatBab20"}  # kontrak => skrip yang memasangnya


def nama_dari_alamat(akun):
    for nomor, alamat_, ket in AKUN.values():
        if alamat_.lower() == akun.lower():
            return ket
    return akun[:10] + "..."


def kontrak(nama):
    return alamat(SKRIP[nama])[nama]


def kirim_sebagai(siapa, nama_kontrak, fungsi, *argumen):
    """Mengirim transaksi; galat kontrak diringkas menjadi nama custom error-nya."""
    try:
        return kirim(AKUN[siapa][0], kontrak(nama_kontrak), fungsi, *argumen)
    except RuntimeError as galat:
        alasan = re.sub(r" \[[^\]]*\]", "", str(galat).rsplit('": ', 1)[-1])  # buang "[1.7e9]" dari cast
        sys.exit(f"DITOLAK: {alasan}")


def waktu_blok():
    """Waktu blok terakhir; dipakai sebagai 'sekarang' agar sama dengan jam di dalam kontrak."""
    return int(cast("block", "latest", "--field", "timestamp"))


def kategori_bit(teks):
    return sum(KATEGORI[k] for k in teks.split(","))


def kategori_teks(bit):
    return ",".join(k for k, v in KATEGORI.items() if bit & v)
