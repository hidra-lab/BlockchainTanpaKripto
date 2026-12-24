"""Bab 18.3 - Layanan kampus: menerbitkan dan mencabut ijazah digital.

Perintah (jalankan dari folder proyek, Anvil berjalan dan DeployBab18 sudah dipasang):
  python pendidikan/layanan_kampus.py terbitkan data/ijazah/UNIV-2026-0001.json
  python pendidikan/layanan_kampus.py wisuda data/wisuda_2026.csv
  python pendidikan/layanan_kampus.py cabut UNIV-2026-0001 "alasan pencabutan"
Pilihan --akun N memilih akun Anvil kampus (bawaan 1 = Universitas Contoh)."""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pendidikan.kredensial import buat, simpan, sidik_jari  # noqa: E402
from rantai_cast import AKAR, alamat, kirim  # noqa: E402

KELUARAN = AKAR / "pendidikan" / "keluaran"
KAMPUS = json.loads((AKAR / "data" / "kampus.json").read_text())
NAMA_AKUN = {1: "0x70997970C51812dc3A010C7d01b50e0d17dc79C8", 6: "0x976EA74026E726554dB657fA54763abd0C3a0aa9"}


def ringkas(struk):
    return f"blok {int(struk['blockNumber'], 16)}, gas {int(struk['gasUsed'], 16):,}"


def terbitkan(args):
    with open(args.berkas, encoding="utf-8") as f:
        data = {k: v for k, v in json.load(f).items() if k != "garam"}
    kred = buat({**data, "penerbit": KAMPUS[NAMA_AKUN[args.akun]]})  # nama penerbit diisi oleh kampus sendiri
    struk = kirim(args.akun, REGISTRI, "terbitkan(string,bytes32)", kred["nomor"], sidik_jari(kred))
    KELUARAN.mkdir(exist_ok=True)
    simpan(kred, KELUARAN / f"{kred['nomor']}.json")
    print(f"{kred['nomor']} diterbitkan oleh {KAMPUS[NAMA_AKUN[args.akun]]}: {ringkas(struk)}")
    print(f"  sidik jari : {sidik_jari(kred)}")
    print(f"  kredensial : pendidikan/keluaran/{kred['nomor']}.json (diserahkan kepada lulusan)")


def wisuda(args):
    with open(args.berkas, encoding="utf-8") as f:
        daftar = [buat({**baris, "jenis": "Ijazah", "penerbit": KAMPUS[NAMA_AKUN[args.akun]]})
                  for baris in csv.DictReader(f)]
    nomor = "[" + ",".join(k["nomor"] for k in daftar) + "]"
    sidik = "[" + ",".join(sidik_jari(k) for k in daftar) + "]"
    struk = kirim(args.akun, REGISTRI, "terbitkanBanyak(string[],bytes32[])", nomor, sidik)
    KELUARAN.mkdir(exist_ok=True)
    for k in daftar:
        simpan(k, KELUARAN / f"{k['nomor']}.json")
        print(f"  {k['nomor']}  {k['nama']:15} {sidik_jari(k)[:18]}...")
    gas = int(struk["gasUsed"], 16)
    print(f"{len(daftar)} ijazah dalam 1 transaksi: {ringkas(struk)} ({gas // len(daftar):,} gas per ijazah)")


def cabut(args):
    struk = kirim(args.akun, REGISTRI, "cabut(string,string)", args.nomor, args.alasan)
    print(f"{args.nomor} dicabut ({args.alasan}): {ringkas(struk)}")


pengurai = argparse.ArgumentParser(description="Layanan kampus BlockchainTanpaKripto")
pengurai.add_argument("--akun", type=int, default=1, choices=sorted(NAMA_AKUN))
sub = pengurai.add_subparsers(dest="perintah", required=True)
p = sub.add_parser("terbitkan")
p.add_argument("berkas")
p.set_defaults(fungsi=terbitkan)
p = sub.add_parser("wisuda")
p.add_argument("berkas")
p.set_defaults(fungsi=wisuda)
p = sub.add_parser("cabut")
p.add_argument("nomor")
p.add_argument("alasan")
p.set_defaults(fungsi=cabut)

args = pengurai.parse_args()
REGISTRI = alamat("DeployBab18")["RegistriIjazahV3"]
try:
    args.fungsi(args)
except RuntimeError as galat:
    alasan = str(galat).rsplit('": ', 1)[-1]  # bagian akhir pesan cast = custom error yang sudah diurai
    sys.exit(f"DITOLAK: {alasan}")
