"""Bab 6 - Membuat blok pertama BlockchainTanpaKripto.
Jalankan: python bab6_praktik.py"""
import hashlib
import json
from pathlib import Path

from blockchaintanpakripto import Block

DATA = Path(__file__).parent / "data"
sertifikat = json.loads((DATA / "sertifikat_contoh.json").read_text(encoding="utf-8"))


def tampilkan(blok):
    for kunci, nilai in blok.to_dict().items():
        if kunci == "data":
            nilai = json.dumps(nilai, ensure_ascii=False)
            nilai = nilai if len(nilai) <= 60 else nilai[:57] + "..."
        print(f"  {kunci:13}: {nilai}")


print("=== 1. Genesis block ===")
genesis = Block(0, {"pesan": "Genesis Block BlockchainTanpaKripto"}, "0" * 64, timestamp=0)
tampilkan(genesis)

print("\n=== 2. Mengapa sort_keys=True ===")
a = {"nim": "2021001", "nama": "Andi Pratama"}
b = {"nama": "Andi Pratama", "nim": "2021001"}          # isi sama, urutan beda
for label, opsi in (("tanpa sort_keys", False), ("dengan sort_keys", True)):
    ha = hashlib.sha256(json.dumps(a, sort_keys=opsi).encode()).hexdigest()
    hb = hashlib.sha256(json.dumps(b, sort_keys=opsi).encode()).hexdigest()
    print(f"  {label:17}: a={ha[:12]}...  b={hb[:12]}...  sama? {ha == hb}")

print("\n=== 3. Blok #1: ijazah Andi ===")
blok1 = Block(1, {"transaksi": [sertifikat[0]]}, genesis.hash, timestamp=1789430400)
tampilkan(blok1)

print("\n=== 4. Satu kata diubah, hash berubah total ===")
palsu = Block(1, {"transaksi": [dict(sertifikat[0], predikat="Memuaskan")]},
              genesis.hash, timestamp=1789430400)
beda_hex = sum(x != y for x, y in zip(blok1.hash, palsu.hash))
beda_bit = bin(int(blok1.hash, 16) ^ int(palsu.hash, 16)).count("1")
print("  asli :", blok1.hash)
print("  palsu:", palsu.hash)
print(f"  karakter berbeda: {beda_hex} dari 64 | bit berbeda: {beda_bit} dari 256")

print("\n=== 5. Blok #2: dua sertifikat sekaligus ===")
blok2 = Block(2, {"transaksi": [sertifikat[1], sertifikat[2]]}, blok1.hash, timestamp=1790812800)
tampilkan(blok2)
print("  terhubung ke blok #1?", blok2.previous_hash == blok1.hash)

print("\n=== 6. Menyimpan dan memuat ulang ===")
berkas = DATA / "blok_bab6.json"
berkas.write_text(json.dumps([b.to_dict() for b in (genesis, blok1, blok2)],
                             indent=2, ensure_ascii=False), encoding="utf-8")
dimuat = [Block.from_dict(d) for d in json.loads(berkas.read_text(encoding="utf-8"))]
for blok in dimuat:
    print(f"  {blok} | hash cocok dengan isi: {blok.hash == blok.compute_hash()}")

print("\n=== 7. Membaca isi blok: semua sertifikat NIM 2021001 ===")
for blok in dimuat:
    for s in blok.data.get("transaksi", []):
        if s["nim"] == "2021001":
            print(f"  blok #{blok.index}: {s['nomor']} | {s['jenis']} | {s['predikat']} | {s['penerbit']}")
