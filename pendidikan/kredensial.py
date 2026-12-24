"""Bab 18.3 - Kredensial ijazah atau sertifikat digital: membuat, menghitung sidik jari, membaca.

Kredensial adalah berkas JSON yang dipegang lulusan. Yang dicatat di blockchain hanya sidik jarinya.
Sidik jari dihitung dengan cara yang sama seperti Bab 12 sampai 17 (SHA-256 dari JSON kanonik),
tetapi kredensial Bab 18 menambahkan kolom `garam`: 32 byte acak yang membuat isi kredensial
tidak bisa ditebak dari sidik jarinya (lihat serangan_tebak.py)."""
import hashlib
import json
import re
import secrets

KOLOM_WAJIB = ["jenis", "nomor", "nim", "nama", "program_studi", "predikat", "tanggal_terbit", "penerbit"]
POLA_NOMOR = re.compile(r"^[A-Z]+-\d{4}-\d{4}$")


def kanonik(data):
    """JSON tanpa spasi dengan kunci terurut: isi yang sama selalu menghasilkan byte yang sama."""
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sidik_jari(data):
    return "0x" + hashlib.sha256(kanonik(data)).hexdigest()


def periksa_isi(data):
    """Mengembalikan daftar masalah format; daftar kosong berarti format benar."""
    masalah = [f"kolom '{k}' tidak ada" for k in KOLOM_WAJIB if not data.get(k)]
    if data.get("nomor") and not POLA_NOMOR.match(data["nomor"]):
        masalah.append("nomor harus berbentuk KODE-TAHUN-URUT, misalnya UNIV-2026-0101")
    if "garam" in data and not re.fullmatch(r"0x[0-9a-f]{64}", data["garam"]):
        masalah.append("garam harus 0x diikuti 64 karakter heksadesimal")
    return masalah


def buat(data, garam=None):
    """Membuat kredensial baru dari data lulusan, lengkap dengan garam acak."""
    masalah = periksa_isi(data)
    if masalah:
        raise ValueError("; ".join(masalah))
    return {**data, "garam": garam or "0x" + secrets.token_hex(32)}


def baca(berkas):
    with open(berkas, encoding="utf-8") as f:
        return json.load(f)


def simpan(data, berkas):
    with open(berkas, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
