"""Bab 16.2 - Menghitung CID IPFS versi 1 sebuah berkas kecil tanpa IPFS.

Untuk berkas sampai 256 KiB, `ipfs add --cid-version 1` menyimpan berkas sebagai satu blok "raw".
CID-nya tersusun dari: versi (1) + kode isi raw (0x55) + multihash SHA-256 (0x12, panjang 32, hash),
lalu ditulis dengan base32 huruf kecil berawalan "b".
Jalankan: python arsip/cid.py <berkas>..."""
import base64
import hashlib
import sys
from pathlib import Path

BATAS_SATU_BLOK = 256 * 1024  # ukuran potongan bawaan Kubo


def cid_v1_raw(isi: bytes) -> str:
    if len(isi) > BATAS_SATU_BLOK:
        raise ValueError("Berkas lebih dari 256 KiB dipecah menjadi beberapa blok; rumus ini tidak berlaku.")
    multihash = bytes([0x12, 0x20]) + hashlib.sha256(isi).digest()  # 0x12 = sha2-256, 0x20 = 32 byte
    biner = bytes([0x01, 0x55]) + multihash  # 0x01 = CID versi 1, 0x55 = raw
    return "b" + base64.b32encode(biner).decode().lower().rstrip("=")


if __name__ == "__main__":
    for nama in sys.argv[1:]:
        print(cid_v1_raw(Path(nama).read_bytes()), nama)
