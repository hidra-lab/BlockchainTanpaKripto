"""Bab 8 - Membaca dan menelusuri isi blok.
Jalankan: python bab8_praktik.py"""
import copy
import json

from rantai_demo import buat_rantai_demo, tanggal, uraian

bc = buat_rantai_demo()

print("=== 1. Menampilkan seluruh rantai (ringkas) ===")
print(f"  {'#':>2} | {'tanggal':10} | {'tx':>2} | {'hash':14} | prev")
for b in bc.chain:
    jumlah = len(b.data.get("transaksi", []))
    print(f"  {b.index:>2} | {tanggal(b.timestamp)} | {jumlah:>2} | {b.hash[:12]}.. | {b.previous_hash[:12]}..")
print("  validasi:", bc.validate())

print("\n=== 2. Menampilkan satu blok (rinci) ===")
print(json.dumps(bc.get_block_by_index(4).to_dict(), indent=2, ensure_ascii=False))

print("\n=== 3. Mencari blok berdasarkan index dan hash ===")
print("  index 3            :", bc.get_block_by_index(3))
print("  index 99           :", bc.get_block_by_index(99))
print("  awalan '684d9cdf'  :", bc.get_block_by_hash("684d9cdf"))
print("  hash lengkap #5    :", bc.get_block_by_hash(bc.chain[5].hash))
print("  awalan '4221'      :", bc.get_block_by_hash("4221"), "(terlalu pendek)")

print("\n=== 4. Mencari berdasarkan isi data ===")
for key, value, partial in (("nim", "2021001", False), ("nama", "andi", True), ("predikat", "Cumlaude", False)):
    hasil = bc.search(key, value, partial=partial)
    cara = "sebagian" if partial else "persis"
    print(f"  {key}={value!r} ({cara}): {len(hasil)} catatan")
    for blok, item in hasil:
        print(f"    blok #{blok.index}: {item['nomor']} | {uraian(item)}")

print("\n=== 5. Audit trail ijazah UNIV-2026-0002 ===")
for blok, item in bc.history("nomor", "UNIV-2026-0002"):
    print(f"  {tanggal(blok.timestamp)} | blok #{blok.index} | {uraian(item)}")

print("\n=== 6. Audit trail pada rantai yang dipalsukan ===")
palsu = copy.deepcopy(bc)
palsu.chain[2].data["transaksi"][0]["predikat"] = "Cumlaude"
try:
    palsu.history("nomor", "UNIV-2026-0002")
except ValueError as e:
    print("  ditolak:", e)
