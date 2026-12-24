"""Bab 21 - Fungsi bersama sektor publik: akun para pihak, alamat kontrak, transaksi, dan sidik jari berkas."""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR, cast, kirim  # noqa: E402

ALAMAT = AKAR / "publik" / "alamat.json"  # ditulis oleh publik/pasang.py
RAHASIA = AKAR / "publik" / "rahasia"  # garam milik masing-masing pihak; di dunia nyata disimpan sendiri-sendiri
AKUN = {  # nama: (nomor akun Anvil, alamat, keterangan)
    "instansi": (0, "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266", "Instansi pemerintah"),
    "budi": (1, "0x70997970C51812dc3A010C7d01b50e0d17dc79C8", "Budi"),
    "citra": (2, "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC", "Citra"),
    "pemeriksa": (3, "0x90F79bf6EB2c4f870365E785982E1f101E93b906", "Tim pemeriksa pekerjaan"),
    "cv_a": (4, "0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65", "CV Alfa Konstruksi"),
    "cv_b": (5, "0x9965507D1a55bcC2695C58ba16FB37d819B0A4dc", "CV Bina Karya"),
    "cv_c": (6, "0x976EA74026E726554dB657fA54763abd0C3a0aa9", "CV Cipta Mandiri"),
    "dewi": (7, "0x14dC79964da2C08b23698B3D3cc7Ca32193d9955", "Dewi"),
    "eko": (8, "0x23618e81E3f5cdF7f54C3d65f7FBc0aBf5B21E8f", "Eko"),
    "meter": (9, "0xa0Ee7A142d267C1f36714E4a8F75612F20a79720", "Meter PLTS"),
}


def alamat_akun(nama):
    return AKUN[nama][1]


def nama_dari_alamat(akun, pilihan):
    """Nama pihak untuk sebuah alamat, dicari hanya di antara nama-nama dalam `pilihan`."""
    for nama in pilihan:
        if AKUN[nama][1].lower() == akun.lower():
            return AKUN[nama][2]
    return akun[:10] + "..."


def kontrak(nama):
    """Alamat kontrak dari publik/alamat.json; berhenti bila kontrak belum ada di Anvil yang sedang berjalan."""
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    if nama not in semua or cast("code", semua[nama]) == "0x":  # Anvil baru: alamat lama tidak berisi kode
        sys.exit(f"Kontrak {nama} belum dipasang di Anvil ini: jalankan python publik/pasang.py {nama}")
    return semua[nama]


def kirim_sebagai(siapa, nama_kontrak, fungsi, *argumen):
    """Mengirim transaksi; galat kontrak diringkas menjadi nama custom error-nya."""
    try:
        return kirim(AKUN[siapa][0], kontrak(nama_kontrak), fungsi, *argumen)
    except RuntimeError as galat:
        alasan = re.sub(r" \[[^\]]*\]", "", str(galat).rsplit('": ', 1)[-1])  # buang "[1.7e9]" dari cast
        sys.exit(f"DITOLAK: {alasan}")


def sidik_berkas(berkas):
    """SHA-256 isi berkas apa adanya (byte demi byte), dalam bentuk bytes32."""
    return "0x" + hashlib.sha256(Path(berkas).read_bytes()).hexdigest()


def komitmen_penawaran(id_paket, harga, garam, penyedia):
    """Sama dengan keccak256(abi.encode(id, harga, garam, penyedia)) di PengadaanTerbuka."""
    kode = cast("abi-encode", "f(uint256,uint256,bytes32,address)", str(id_paket), str(harga), garam, penyedia,
                rpc=False)
    return cast("keccak", kode, rpc=False)


def komitmen_suara(kandidat, garam, pemilih):
    """Sama dengan keccak256(abi.encode(kandidat, garam, pemilih)) di PemungutanSuara."""
    kode = cast("abi-encode", "f(uint8,bytes32,address)", str(kandidat), garam, pemilih, rpc=False)
    return cast("keccak", kode, rpc=False)


def rupiah(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


def angka(teks):
    """Angka dari keluaran cast, misalnya '455000000 [4.55e8]' menjadi 455000000."""
    return int(teks.split()[0])
