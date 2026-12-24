"""Bab 21.3 - Bukti keberadaan karya kreatif dan lisensinya.

Jalankan dari folder proyek (Anvil berjalan, BuktiKarya terpasang):
  python publik/karya.py catat dewi data/publik/karya/senja-di-pelabuhan.txt "Senja di Pelabuhan"
  python publik/karya.py periksa data/publik/karya/senja-di-pelabuhan.txt
  python publik/karya.py lisensi dewi data/publik/karya/senja-di-pelabuhan.txt eko --hari 30
  python publik/karya.py cek data/publik/karya/senja-di-pelabuhan.txt eko"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from publik.umum import alamat_akun, angka, kirim_sebagai, kontrak, nama_dari_alamat, sidik_berkas  # noqa: E402
from rantai_cast import cast, panggil  # noqa: E402

PIHAK = ["dewi", "eko"]


def waktu_teks(detik):
    return datetime.fromtimestamp(detik, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def catat(args):
    sidik = sidik_berkas(args.berkas)
    kirim_sebagai(args.oleh, "BuktiKarya", "catat(bytes32,string)", sidik, args.judul)
    print(f"\"{args.judul}\" dicatat oleh {nama_dari_alamat(alamat_akun(args.oleh), PIHAK)}")
    print(f"  sidik jari berkas: {sidik}")


def periksa(args):
    sidik = sidik_berkas(args.berkas)
    pencatat, waktu, judul = panggil(kontrak("BuktiKarya"), "karya(bytes32)(address,uint64,string)",
                                     sidik).splitlines()
    if angka(waktu) == 0:
        print(f"{args.berkas}: belum pernah dicatat (sidik jari {sidik[:18]}...)")
        return
    print(f"{args.berkas}: \"{judul.strip(chr(34))}\" dicatat oleh {nama_dari_alamat(pencatat, PIHAK)} "
          f"pada {waktu_teks(angka(waktu))}")


def lisensi(args):
    sampai = int(cast("block", "latest", "--field", "timestamp")) + args.hari * 86400
    kirim_sebagai(args.oleh, "BuktiKarya", "beriLisensi(bytes32,address,uint64)", sidik_berkas(args.berkas),
                  alamat_akun(args.penerima), sampai)
    print(f"{nama_dari_alamat(alamat_akun(args.oleh), PIHAK)} memberi lisensi kepada "
          f"{nama_dari_alamat(alamat_akun(args.penerima), PIHAK)} sampai {waktu_teks(sampai)}")


def cek(args):
    boleh = panggil(kontrak("BuktiKarya"), "punyaLisensi(bytes32,address)(bool)", sidik_berkas(args.berkas),
                    alamat_akun(args.siapa)) == "true"
    siapa = nama_dari_alamat(alamat_akun(args.siapa), PIHAK)
    print(f"{siapa} {'BOLEH' if boleh else 'TIDAK boleh'} memakai karya ini")


p = argparse.ArgumentParser(description="Bukti keberadaan karya")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("catat")
s.add_argument("oleh", choices=PIHAK)
s.add_argument("berkas")
s.add_argument("judul")
s.set_defaults(fungsi=catat)
s = sub.add_parser("periksa")
s.add_argument("berkas")
s.set_defaults(fungsi=periksa)
s = sub.add_parser("lisensi")
s.add_argument("oleh", choices=PIHAK)
s.add_argument("berkas")
s.add_argument("penerima", choices=PIHAK)
s.add_argument("--hari", type=int, required=True)
s.set_defaults(fungsi=lisensi)
s = sub.add_parser("cek")
s.add_argument("berkas")
s.add_argument("siapa", choices=PIHAK)
s.set_defaults(fungsi=cek)

args = p.parse_args()
args.fungsi(args)
