"""Bab 15 - Menghitung sidik jari berkas ijazah JSON dengan cara yang sama seperti Bab 12.

Dipakai untuk memeriksa bahwa peramban (sidikjari.js) dan Python menghasilkan nilai yang sama.
Jalankan: python dapp/sidik_jari_berkas.py data/ijazah/*.json"""
import hashlib
import json
import sys


def sidik_jari(ijazah):
    teks = json.dumps(ijazah, sort_keys=True, separators=(",", ":"))
    return "0x" + hashlib.sha256(teks.encode("utf-8")).hexdigest()


for nama in sys.argv[1:]:
    with open(nama, encoding="utf-8") as f:
        ijazah = json.load(f)
    print(f"{ijazah['nomor']:15} {sidik_jari(ijazah)}  {nama}")
