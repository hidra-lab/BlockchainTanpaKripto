"""Bab 9 - Konsensus sederhana: Proof of Work dan Proof of Authority.
Jalankan: python bab9_praktik.py   (butuh sekitar satu sampai dua menit)"""
import copy
import json
import time
from pathlib import Path

from blockchaintanpakripto import Blockchain, PoABlockchain
from blockchaintanpakripto.crypto_utils import generate_keys

DATA = Path(__file__).parent / "data"
sertifikat = json.loads((DATA / "sertifikat_contoh.json").read_text(encoding="utf-8"))
T0 = 1789430400                                          # 2026-09-15 00:00 UTC

print("=== 1. Menambang satu blok (kesulitan 3) ===")
bc = Blockchain(difficulty=3)
mulai = time.perf_counter()
blok = bc.add_block({"transaksi": [sertifikat[0]]}, timestamp=T0)
detik = time.perf_counter() - mulai
print("  nonce     :", blok.nonce)
print("  hash      :", blok.hash)
print("  percobaan :", f"{blok.nonce + 1:,}")
print(f"  waktu     : {detik:.3f} detik")
print("  validasi  :", bc.validate())

print("\n=== 2. Pengaruh tingkat kesulitan ===")
print(f"  {'kesulitan':>9} | {'blok':>4} | {'rata-rata percobaan':>19} | {'teori 16^d':>10} | {'detik/blok':>10}")
rata_pow = {}
for d, n in ((1, 20), (2, 20), (3, 20), (4, 20), (5, 4)):
    uji = Blockchain(difficulty=d)
    mulai = time.perf_counter()
    for k in range(n):
        uji.add_block({"transaksi": [sertifikat[0]]}, timestamp=T0 + k)
    detik = (time.perf_counter() - mulai) / n
    coba = sum(b.nonce + 1 for b in uji.chain[1:]) / n
    rata_pow[d] = detik
    print(f"  {d:>9} | {n:>4} | {coba:>19,.0f} | {16 ** d:>10,} | {detik:>10.4f}")

print("\n=== 3. Skenario C dari Bab 7, kini dengan Proof of Work (kesulitan 4) ===")
bc = Blockchain(difficulty=4)
bc.add_block({"transaksi": [sertifikat[0]]}, timestamp=T0)
bc.add_block({"transaksi": [sertifikat[1], sertifikat[2]]}, timestamp=1790812800)
bc.add_block({"transaksi": [{"nomor": "UNIV-2026-0003", "nim": "2021003"}]}, timestamp=1792022400)
print("  rantai asli        :", bc.validate())

palsu = copy.deepcopy(bc)
palsu.chain[1].data["transaksi"][0]["predikat"] = "Memuaskan"
for i in range(1, len(palsu.chain)):                     # sambung ulang TANPA menambang
    palsu.chain[i].previous_hash = palsu.chain[i - 1].hash
    palsu.chain[i].hash = palsu.chain[i].compute_hash()
print("  sambung ulang saja :", palsu.validate())

mulai = time.perf_counter()
percobaan = 0
for i in range(1, len(palsu.chain)):                     # sambung ulang DAN menambang ulang
    palsu.chain[i].previous_hash = palsu.chain[i - 1].hash
    palsu.proof_of_work(palsu.chain[i])
    percobaan += palsu.chain[i].nonce + 1
detik = time.perf_counter() - mulai
print("  tambang ulang      :", palsu.validate())
print(f"  biaya pemalsu      : {percobaan:,} percobaan nonce, {detik:.2f} detik")

print("\n=== 4. Proof of Authority: tiga validator bergiliran ===")
kunci = {nama: generate_keys() for nama in ("Universitas Contoh", "Institut Contoh", "Politeknik Contoh")}
poa = PoABlockchain([(nama, pub) for nama, (_, pub) in kunci.items()])
mulai = time.perf_counter()
for k in range(6):
    nama, _ = poa.giliran(len(poa.chain))
    poa.add_block({"transaksi": [{"nomor": f"POA-{k + 1:04d}"}]}, kunci[nama][0], nama, T0 + k)
detik_poa = (time.perf_counter() - mulai) / 6
for b in poa.chain[1:]:
    print(f"  blok #{b.index} oleh {b.data['validator']:18} | hash {b.hash[:12]}...")
print("  validasi:", poa.validate())

print("\n=== 5. Serangan terhadap rantai PoA ===")
try:
    poa.add_block({"transaksi": []}, kunci["Politeknik Contoh"][0], "Politeknik Contoh", T0 + 9)
except ValueError as e:
    print("  A. menyerobot giliran     ->", e)

luar_priv, _ = generate_keys()
nama, _ = poa.giliran(len(poa.chain))
salinan = copy.deepcopy(poa)
salinan.add_block({"transaksi": [{"nomor": "PALSU-1"}]}, luar_priv, nama, T0 + 9)
print("  B. pihak luar menyamar    ->", salinan.validate())

salinan = copy.deepcopy(poa)
salinan.chain[1].data["transaksi"][0]["nomor"] = "POA-9999"
for i in range(1, len(salinan.chain)):
    salinan.chain[i].previous_hash = salinan.chain[i - 1].hash
    salinan.chain[i].hash = salinan.chain[i].compute_hash()
print("  C. skenario C Bab 7       ->", salinan.validate())

print("\n=== 6. Perbandingan waktu membuat satu blok ===")
print(f"  PoW kesulitan 4 : {rata_pow[4]:.4f} detik/blok")
print(f"  PoW kesulitan 5 : {rata_pow[5]:.4f} detik/blok")
print(f"  PoA             : {detik_poa:.4f} detik/blok")
