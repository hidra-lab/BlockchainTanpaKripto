"""Bab 3.5 - Praktik kriptografi dasar. Jalankan: python bab3_praktik.py"""
import hashlib

from blockchaintanpakripto.crypto_utils import generate_keys, sign, verify
from blockchaintanpakripto.merkle import merkle_proof, merkle_root, sha256, verify_proof

print("=== 1. Hash SHA-256 ===")
for teks in ["abc", "Andi - Cumlaude", "Andi - cumlaude"]:
    print(f"{teks!r:20} -> {sha256(teks)}")

print("\n=== 2. Panjang hash selalu 64 karakter ===")
pendek = sha256("A")
panjang = sha256("A" * 1_000_000)          # satu juta karakter
print(len(pendek), len(panjang))

print("\n=== 3. Hash sebuah berkas (sidik jari dokumen) ===")
with open("ijazah_contoh.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("IJAZAH\nNIM: 2021001\nNama: Andi\nPredikat: Cumlaude\n")
with open("ijazah_contoh.txt", "rb") as f:
    print("hash berkas:", hashlib.sha256(f.read()).hexdigest())

print("\n=== 4. Pasangan kunci ECDSA secp256k1 ===")
kunci_privat, kunci_publik = generate_keys()
print(kunci_publik.strip().splitlines()[0], "...")

print("\n=== 5. Tanda tangan digital ===")
ijazah = {"nim": "2021001", "nama": "Andi", "predikat": "Cumlaude"}
ttd = sign(kunci_privat, ijazah)
print("panjang tanda tangan (karakter heksadesimal):", len(ttd))
print("verifikasi data asli     :", verify(kunci_publik, ijazah, ttd))
palsu = dict(ijazah, predikat="Sangat Memuaskan")
print("verifikasi data diubah   :", verify(kunci_publik, palsu, ttd))
_, kunci_publik_lain = generate_keys()
print("verifikasi kunci lain    :", verify(kunci_publik_lain, ijazah, ttd))

print("\n=== 6. Merkle root dan Merkle proof ===")
transaksi = ["Transaksi 1", "Transaksi 2", "Transaksi 3", "Transaksi 4"]
akar = merkle_root(transaksi)
print("Merkle root:", akar)
bukti = merkle_proof(transaksi, 2)          # buktikan Transaksi 3
for h, posisi in bukti:
    print(f"  saudara di {posisi:5}: {h[:16]}...")
print("Transaksi 3 terbukti ada :", verify_proof("Transaksi 3", bukti, akar))
print("Transaksi palsu terbukti :", verify_proof("Transaksi X", bukti, akar))
