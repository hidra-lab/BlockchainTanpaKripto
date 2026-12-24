"""Bab 16.3 - Kampus mengarsipkan PDF ijazah: enkripsi, simpan di IPFS, catat CID di blockchain.

Syarat: Anvil berjalan, DeployBab16 sudah dipasang, ijazah sudah diterbitkan di RegistriIjazahV3,
dan IPFS_PATH menunjuk ke repo IPFS (Langkah 4).
Jalankan dari folder proyek: python arsip/arsipkan.py arsip/keluaran/UNIV-2026-0001.pdf"""
import hashlib
import subprocess
import sys
from pathlib import Path

from cryptography.fernet import Fernet

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from arsip.cid import cid_v1_raw  # noqa: E402
from rantai_cast import alamat, kirim, panggil  # noqa: E402

pdf = Path(sys.argv[1])
nomor = pdf.stem  # nama berkas = nomor ijazah
isi_pdf = pdf.read_bytes()
ARSIP = alamat()["ArsipIjazah"]

# 0. Jangan menimpa arsip lama: kunci lama yang sudah dipegang alumni harus tetap berlaku
if not panggil(ARSIP, "lihatArsip(string)((bytes32,string,uint64))", nomor).endswith(", 0)"):
    sys.exit(f"Ijazah {nomor} sudah diarsipkan sebelumnya; tidak ada yang diubah.")

# 1. Sidik jari PDF asli: inilah yang dicatat di blockchain
sidik_jari = "0x" + hashlib.sha256(isi_pdf).hexdigest()

# 2. Enkripsi: IPFS bersifat publik, jadi yang diunggah adalah berkas terenkripsi
kunci = Fernet.generate_key()
terenkripsi = pdf.with_suffix(".pdf.enc")
terenkripsi.write_bytes(Fernet(kunci).encrypt(isi_pdf))

# 3. Simpan di IPFS dan periksa CID-nya dengan perhitungan sendiri
cid = subprocess.run(["ipfs", "add", "--cid-version", "1", "-Q", str(terenkripsi)],
                     capture_output=True, text=True, check=True).stdout.strip()
assert cid == cid_v1_raw(terenkripsi.read_bytes()), "CID dari IPFS berbeda dengan perhitungan sendiri"

# 4. Catat CID dan sidik jari di kontrak ArsipIjazah (dikirim oleh kampus penerbit, akun #1)
receipt = kirim(1, ARSIP, "arsipkan(string,bytes32,string)", nomor, sidik_jari, cid)

# 5. Kunci disimpan setelah transaksi berhasil, lalu diserahkan ke alumni
#    (misalnya dicetak sebagai kode QR di ijazah atau dikirim lewat surel)
berkas_kunci = pdf.with_suffix(".kunci")
berkas_kunci.write_bytes(kunci)

print(f"Nomor ijazah      : {nomor}")
print(f"Ukuran PDF        : {len(isi_pdf)} byte -> terenkripsi {terenkripsi.stat().st_size} byte")
print(f"Sidik jari PDF    : {sidik_jari}")
print(f"CID di IPFS       : {cid}")
print(f"Transaksi arsip   : blok {int(receipt['blockNumber'], 16)}, gas {int(receipt['gasUsed'], 16):,}")
print(f"Kunci untuk alumni: {berkas_kunci}")
