"""Bab 5 - Memeriksa apakah lingkungan kerja siap untuk membangun BlockchainTanpaKripto.
Jalankan: python cek_lingkungan.py"""
import hashlib
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version

hasil = []


def cek(nama, lulus, keterangan):
    hasil.append(lulus)
    print(f"[{'OK' if lulus else 'GAGAL':5}] {nama:22} {keterangan}")


# 1. Versi Python
v = sys.version_info
cek("Versi Python", v >= (3, 11), f"{v.major}.{v.minor}.{v.micro} (minimal 3.11)")

# 2. Berjalan di dalam virtual environment?
di_venv = sys.prefix != sys.base_prefix
cek("Virtual environment", di_venv, sys.prefix if di_venv else "belum aktif, jalankan perintah activate")

# 3. SHA-256 bekerja benar (vektor uji resmi NIST untuk "abc")
h = hashlib.sha256(b"abc").hexdigest()
cek("SHA-256", h.startswith("ba7816bf"), h[:16] + "...")

# 4. Pustaka pihak ketiga dari requirements.txt
for paket in ("cryptography", "flask", "requests"):
    try:
        cek(f"Pustaka {paket}", True, version(paket))
    except PackageNotFoundError:
        cek(f"Pustaka {paket}", False, "belum terpasang, jalankan pip install -r requirements.txt")

# 5. Git tersedia
git = shutil.which("git")
if git:
    out = subprocess.run([git, "--version"], capture_output=True, text=True).stdout.strip()
    cek("Git", True, out)
else:
    cek("Git", False, "tidak ditemukan di PATH")

print("-" * 60)
if all(hasil):
    print(f"Semua {len(hasil)} pemeriksaan lulus. Lingkungan siap untuk Bab 6.")
else:
    print(f"{hasil.count(False)} pemeriksaan gagal. Lihat subbab 5.4 untuk solusinya.")
    sys.exit(1)
