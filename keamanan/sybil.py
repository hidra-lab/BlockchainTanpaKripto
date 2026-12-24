"""Bab 22.1 - Serangan Sybil: satu orang, banyak alamat, banyak suara.

  python keamanan/sybil.py siapkan terbuka
  python keamanan/sybil.py jujur terbuka
  python keamanan/sybil.py serang terbuka --identitas 8
  python keamanan/sybil.py hasil terbuka
Ganti `terbuka` dengan `tertutup` untuk survei yang pesertanya didaftarkan penyelenggara."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from keamanan.umum import alamat_akun, angka, isi_saldo, kirim_kunci, kirim_sebagai, kontrak, pasang  # noqa: E402
from rantai_cast import cast, panggil  # noqa: E402

OPSI = ["Perpanjang jam perpustakaan", "Tambah ruang belajar", "Tambah lahan parkir"]
JUJUR = {"responden1": 0, "responden2": 0, "responden3": 0, "responden4": 1, "responden5": 1}


def label(versi):
    return "SurveiTerbuka" if versi == "terbuka" else "SurveiTertutup"


def siapkan(args):
    alamat = pasang(label(args.versi), "Survei", "true" if args.versi == "terbuka" else "false")
    print(f"Survei {args.versi} terpasang di {alamat}")
    if args.versi == "tertutup":  # penyelenggara mendaftarkan peserta setelah memeriksa NIM di luar rantai
        for r in JUJUR:
            kirim_sebagai("kampus", label(args.versi), "daftar(address)", alamat_akun(r))
        print(f"Kampus mendaftarkan {len(JUJUR)} responden yang identitasnya sudah diperiksa")


def jujur(args):
    for r, opsi in JUJUR.items():
        if args.versi == "terbuka":
            kirim_sebagai(r, label(args.versi), "daftar(address)", alamat_akun(r))
        kirim_sebagai(r, label(args.versi), "pilih(uint8)", opsi)
    print(f"{len(JUJUR)} responden jujur memilih: 3 untuk '{OPSI[0]}', 2 untuk '{OPSI[1]}'")


def serang(args):
    dompet = json.loads(cast("wallet", "new", "--number", str(args.identitas), "--json", rpc=False))
    print(f"Penyerang membuat {len(dompet)} alamat baru dengan satu perintah, misalnya {dompet[0]['address']}")
    berhasil = 0
    for d in dompet:
        isi_saldo(d["address"])  # di jaringan nyata: dikirimi sedikit saldo dari dompet utama penyerang
        if args.versi == "terbuka":
            kirim_kunci(d["private_key"], kontrak(label(args.versi)), "daftar(address)", d["address"])
        kirim_kunci(d["private_key"], kontrak(label(args.versi)), "pilih(uint8)", 2)
        berhasil += 1
    print(f"{berhasil} alamat palsu memilih '{OPSI[2]}'")


def hasil(args):
    suara = [angka(s) for s in panggil(kontrak(label(args.versi)), "hasil()(uint256,uint256,uint256)").splitlines()]
    print(f"Hasil survei {args.versi}:")
    for nama, n in zip(OPSI, suara):
        print(f"  {nama:30} {n:3} suara  {'#' * n}")


p = argparse.ArgumentParser(description="Peragaan serangan Sybil")
sub = p.add_subparsers(dest="perintah", required=True)
for nama, fungsi in (("siapkan", siapkan), ("jujur", jujur), ("serang", serang), ("hasil", hasil)):
    s = sub.add_parser(nama)
    s.add_argument("versi", choices=["terbuka", "tertutup"])
    if nama == "serang":
        s.add_argument("--identitas", type=int, default=8)
    s.set_defaults(fungsi=fungsi)

args = p.parse_args()
args.fungsi(args)
