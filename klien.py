"""Bab 11 - Klien baris perintah untuk berbicara dengan node BlockchainTanpaKripto (berjalan di Windows, macOS, Linux).

Contoh:
    python klien.py 5001 tx --nomor UNIV-2026-0001 --nim 2021001 --nama "Andi Pratama" --predikat Cumlaude
    python klien.py 5001 mine
    python klien.py 5002 resolve
    python klien.py 5002 chain
    python klien.py 5002 cari nim 2021001
"""
import argparse
import json

import requests

ap = argparse.ArgumentParser()
ap.add_argument("port", type=int)
sub = ap.add_subparsers(dest="perintah", required=True)
tx = sub.add_parser("tx", help="kirim transaksi sertifikat")
for bidang in ("nomor", "nim", "nama", "predikat"):
    tx.add_argument(f"--{bidang}", required=True)
sub.add_parser("mine", help="tambang antrean menjadi blok")
sub.add_parser("resolve", help="sinkronkan dengan peer")
sub.add_parser("chain", help="tampilkan ringkasan rantai")
sub.add_parser("validate", help="periksa validitas rantai")
sub.add_parser("peers", help="tampilkan daftar peer")
cari = sub.add_parser("cari", help="cari catatan")
cari.add_argument("key")
cari.add_argument("value")
a = ap.parse_args()

url = f"http://127.0.0.1:{a.port}"
if a.perintah == "tx":
    data = {"nomor": a.nomor, "nim": a.nim, "nama": a.nama, "predikat": a.predikat}
    hasil = requests.post(f"{url}/transactions", json=data).json()
elif a.perintah == "mine":
    hasil = requests.post(f"{url}/mine").json()
elif a.perintah == "chain":
    d = requests.get(f"{url}/chain").json()
    hasil = {"length": d["length"], "blok": [f"#{b['index']} {b['hash'][:12]}... "
                                             f"{len(b['data'].get('transaksi', []))} transaksi" for b in d["chain"]]}
elif a.perintah == "cari":
    hasil = requests.get(f"{url}/search", params={"key": a.key, "value": a.value}).json()
else:
    hasil = requests.get(f"{url}/{a.perintah}").json()
print(json.dumps(hasil, indent=2, ensure_ascii=False))
