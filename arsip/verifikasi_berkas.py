"""Bab 16.3 - Perusahaan memverifikasi PDF ijazah yang disimpan off-chain.

Yang dibutuhkan pemeriksa hanya nomor ijazah dan kunci dari alumni. Alamat berkas (CID) dan
sidik jari PDF diambil dari blockchain, berkasnya diunduh dari gateway IPFS mana pun.
Jalankan: python arsip/verifikasi_berkas.py UNIV-2026-0001 arsip/keluaran/UNIV-2026-0001.kunci [gateway]"""
import hashlib
import re
import sys
from pathlib import Path

import requests
from cryptography.fernet import Fernet, InvalidToken

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from arsip.cid import cid_v1_raw  # noqa: E402
from rantai_cast import alamat, panggil  # noqa: E402

nomor, berkas_kunci = sys.argv[1], Path(sys.argv[2])
gateway = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:8080"
kontrak = alamat()


def gagal(pesan):
    print("HASIL              : TIDAK SAH -", pesan)
    sys.exit(1)


# 1. Baca catatan on-chain: status ijazah dan arsip berkasnya
status = panggil(kontrak["RegistriIjazahV3"], "lihat(string)((bytes32,address,uint64,bool))", nomor)
if status.endswith("true)"):
    gagal("ijazah sudah dicabut oleh penerbitnya")
catatan = panggil(kontrak["ArsipIjazah"], "lihatArsip(string)((bytes32,string,uint64))", nomor)
sidik_jari, cid, waktu = re.match(r'\((0x[0-9a-f]{64}), "(.*)", (\d+)', catatan).groups()
if waktu == "0":
    gagal(f"berkas ijazah {nomor} belum diarsipkan")
print(f"CID dari blockchain: {cid}")

# 2. Unduh dari gateway, lalu pastikan isinya benar-benar milik CID itu
unduhan = requests.get(f"{gateway}/ipfs/{cid}", timeout=30)
unduhan.raise_for_status()
print(f"Diunduh dari       : {gateway} ({len(unduhan.content)} byte)")
if cid_v1_raw(unduhan.content) != cid:
    gagal("isi dari gateway tidak sesuai CID (gateway curang atau rusak)")
print("Pemeriksaan CID    : cocok")

# 3. Dekripsi dengan kunci dari alumni, lalu bandingkan sidik jari PDF dengan blockchain
try:
    pdf = Fernet(berkas_kunci.read_bytes().strip()).decrypt(unduhan.content)
except InvalidToken:
    gagal("kunci tidak cocok untuk berkas ini")
sj_pdf = "0x" + hashlib.sha256(pdf).hexdigest()
print(f"Sidik jari PDF     : {sj_pdf}")
if sj_pdf != sidik_jari:
    gagal("sidik jari PDF berbeda dengan catatan blockchain")

hasil = berkas_kunci.with_name(f"terverifikasi-{nomor}.pdf")
hasil.write_bytes(pdf)
print(f"HASIL              : SAH - PDF disimpan di {hasil}")
