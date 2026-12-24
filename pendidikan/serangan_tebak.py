"""Bab 18.2 - Mengapa kredensial perlu garam: menebak isi ijazah dari sidik jari di blockchain.

Penyerang melihat sidik jari ijazah UNIV-2026-0001 di blockchain dan mengetahui data yang biasa
tertulis di CV (nomor, nama, program studi, penerbit, tanggal wisuda). Ia lalu menebak NIM dan
predikat yang tidak dicantumkan. Tanpa garam, tebakan yang benar cepat ditemukan.
Jalankan dari folder proyek: python pendidikan/serangan_tebak.py"""
import itertools
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pendidikan.kredensial import baca, buat, sidik_jari  # noqa: E402

DIKETAHUI = {"jenis": "Ijazah", "nomor": "UNIV-2026-0001", "nama": "Andi Pratama",
             "program_studi": "Sistem Informasi", "penerbit": "Universitas Contoh", "tanggal_terbit": "2026-09-15"}
ANGKATAN = range(2018, 2023)  # NIM = tahun masuk + 3 digit urut
PREDIKAT = ["Memuaskan", "Sangat Memuaskan", "Cumlaude"]


def tebak(target):
    mulai = time.perf_counter()
    for n, (tahun, urut, predikat) in enumerate(itertools.product(ANGKATAN, range(1000), PREDIKAT), 1):
        calon = {**DIKETAHUI, "nim": f"{tahun}{urut:03d}", "predikat": predikat}
        if sidik_jari(calon) == target:
            return calon, n, time.perf_counter() - mulai
    return None, n, time.perf_counter() - mulai


ruang = len(ANGKATAN) * 1000 * len(PREDIKAT)
print(f"Ruang tebakan: {len(ANGKATAN)} angkatan x 1000 nomor urut x {len(PREDIKAT)} predikat = {ruang:,} kemungkinan")

print("\n1. Ijazah Bab 12 (tanpa garam)")
asli = baca("data/ijazah/UNIV-2026-0001.json")
calon, n, detik = tebak(sidik_jari(asli))
print(f"   sidik jari di blockchain : {sidik_jari(asli)}")
if calon:
    print(f"   DITEMUKAN setelah {n:,} tebakan ({detik:.2f} detik): NIM {calon['nim']}, predikat {calon['predikat']}")

print("\n2. Kredensial Bab 18 (dengan garam 32 byte)")
bergaram = buat(asli)
calon, n, detik = tebak(sidik_jari(bergaram))
print(f"   sidik jari di blockchain : {sidik_jari(bergaram)}")
print(f"   {'DITEMUKAN' if calon else 'tidak ditemukan'} setelah {n:,} tebakan ({detik:.2f} detik)")
print(f"   Untuk berhasil, penyerang juga harus menebak garam: 2^256 = {2**256:.2e} kemungkinan tambahan")
