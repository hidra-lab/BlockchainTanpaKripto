"""Bab 16.1 - Mengukur gas menyimpan data utuh di blockchain dibanding menyimpan sidik jarinya.

Syarat: Anvil berjalan dan DeployBab16 sudah dipasang. Jalankan: python biaya_simpan.py"""
import csv
import hashlib
from pathlib import Path

from rantai_cast import alamat, kirim

PENYIMPAN = alamat()["PenyimpanData"]
contoh = Path("data/ijazah/UNIV-2026-0001.json").read_bytes()  # 234 byte teks JSON

# Pemanasan: transaksi pertama mengubah `jumlah` dari 0 menjadi 1 (lebih mahal), jangan diukur.
kirim(0, PENYIMPAN, "simpanSidikJari(bytes32)", "0x" + "11" * 32)

baris = []
sj = "0x" + hashlib.sha256(contoh).hexdigest()
gas_sj = int(kirim(0, PENYIMPAN, "simpanSidikJari(bytes32)", sj)["gasUsed"], 16)
baris.append(("sidik jari (bytes32)", 32, gas_sj))

for ukuran in [256, 1024, 4096, 16384]:
    isi = (contoh * (ukuran // len(contoh) + 1))[:ukuran]  # teks ijazah diulang sampai ukuran tertentu
    gas = int(kirim(0, PENYIMPAN, "simpanUtuh(bytes)", "0x" + isi.hex())["gasUsed"], 16)
    baris.append((f"data utuh {ukuran} byte", ukuran, gas))

print(f"Ukuran contoh ijazah JSON: {len(contoh)} byte\n")
print(f"{'yang disimpan':24} {'byte':>6} {'gas':>10} {'gas/byte':>9} {'x sidik jari':>13}")
for nama, ukuran, gas in baris:
    print(f"{nama:24} {ukuran:>6} {gas:>10,} {gas / ukuran:>9.0f} {gas / gas_sj:>12.1f}x")

Path("arsip").mkdir(exist_ok=True)
with open("arsip/biaya_simpan.csv", "w", newline="") as f:
    csv.writer(f).writerows([("yang_disimpan", "byte", "gas"), *baris])
print("\nTabel disimpan ke arsip/biaya_simpan.csv")
