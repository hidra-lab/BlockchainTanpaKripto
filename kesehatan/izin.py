"""Bab 20.2 - Pasien memberi, mencabut, dan melihat izin akses rekam medisnya.

Jalankan dari folder proyek (Anvil berjalan, DeployBab20 terpasang):
  python kesehatan/izin.py beri ani puskesmas --kategori umum,lab --hari 30 --tulis
  python kesehatan/izin.py beri ani lab --kategori lab --hari 7 --tulis
  python kesehatan/izin.py cabut ani lab
  python kesehatan/izin.py status ani"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kesehatan.umum import AKUN, kategori_bit, kategori_teks, kirim_sebagai, kontrak, waktu_blok  # noqa: E402
from rantai_cast import panggil  # noqa: E402

FASKES = ["puskesmas", "rs", "lab"]


def tanggal(detik):
    return datetime.fromtimestamp(detik, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def beri(args):
    sampai = waktu_blok() + args.hari * 86400
    kirim_sebagai(args.pasien, "IzinRekamMedis", "beriIzin(address,uint8,uint64,bool)", AKUN[args.faskes][1],
                  kategori_bit(args.kategori), sampai, str(args.tulis).lower())
    print(f"{AKUN[args.pasien][2]} memberi izin kepada {AKUN[args.faskes][2]}: {args.kategori}, "
          f"{'baca dan tulis' if args.tulis else 'baca saja'}, sampai {tanggal(sampai)}")


def cabut(args):
    kirim_sebagai(args.pasien, "IzinRekamMedis", "cabutIzin(address)", AKUN[args.faskes][1])
    print(f"{AKUN[args.pasien][2]} mencabut izin {AKUN[args.faskes][2]}")


def status(args):
    sekarang = waktu_blok()
    print(f"Izin milik {AKUN[args.pasien][2]} (waktu blok {tanggal(sekarang)}):")
    for f in FASKES:
        kategori, sampai, tulis = panggil(kontrak("IzinRekamMedis"), "izin(address,address)(uint8,uint64,bool)",
                                          AKUN[args.pasien][1], AKUN[f][1]).splitlines()
        kategori, sampai = int(kategori), int(sampai.split()[0])
        if kategori == 0:
            keadaan = "tidak ada izin"
        elif sampai < sekarang:
            keadaan = f"KEDALUWARSA sejak {tanggal(sampai)}"
        else:
            keadaan = f"{kategori_teks(kategori)}, {'baca dan tulis' if tulis == 'true' else 'baca saja'}, " \
                      f"sampai {tanggal(sampai)}"
        print(f"  {AKUN[f][2]:28} {keadaan}")


p = argparse.ArgumentParser(description="Izin akses rekam medis")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("beri")
s.add_argument("pasien", choices=["ani"])
s.add_argument("faskes", choices=FASKES)
s.add_argument("--kategori", required=True, help="gabungan umum, lab, imunisasi; dipisah koma")
s.add_argument("--hari", type=int, required=True)
s.add_argument("--tulis", action="store_true", help="izinkan faskes menambah rekam baru")
s.set_defaults(fungsi=beri)
s = sub.add_parser("cabut")
s.add_argument("pasien", choices=["ani"])
s.add_argument("faskes", choices=FASKES)
s.set_defaults(fungsi=cabut)
s = sub.add_parser("status")
s.add_argument("pasien", choices=["ani"])
s.set_defaults(fungsi=status)

args = p.parse_args()
args.fungsi(args)
