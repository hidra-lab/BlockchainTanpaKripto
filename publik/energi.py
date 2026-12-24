"""Bab 21.4 - Sertifikat energi terbarukan: laporan meter, pengalihan, dan pensiun sertifikat.

Jalankan dari folder proyek (Anvil berjalan, SertifikatEnergi terpasang):
  python publik/energi.py daftar "PLTS Atap Koperasi Contoh"
  python publik/energi.py lapor 202609 2600
  python publik/energi.py alihkan budi 0 citra
  python publik/energi.py pensiunkan citra 0 "PT Pabrik Contoh, pemakaian listrik 2026"
  python publik/energi.py daftar-sertifikat
Pemilik PLTS adalah Budi (koperasi), pembeli sertifikat adalah Citra (pabrik)."""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from publik.umum import alamat_akun, angka, kirim_sebagai, kontrak, nama_dari_alamat  # noqa: E402
from rantai_cast import panggil  # noqa: E402

PIHAK = ["budi", "citra", "meter"]
LABEL = {"budi": "Koperasi Energi Contoh (Budi)", "citra": "PT Pabrik Contoh (Citra)"}


def label(alamat):
    for nama, teks in LABEL.items():
        if alamat.lower() == alamat_akun(nama).lower():
            return teks
    return nama_dari_alamat(alamat, PIHAK)


def daftar(args):
    kirim_sebagai("instansi", "SertifikatEnergi", "daftarPembangkit(address,address,string)", alamat_akun("meter"),
                  alamat_akun("budi"), args.nama)
    print(f"Registri mendaftarkan meter {alamat_akun('meter')[:10]}... untuk \"{args.nama}\" "
          f"milik {label(alamat_akun('budi'))}")


def lapor(args):
    struk = kirim_sebagai("meter", "SertifikatEnergi", "laporProduksi(uint32,uint64)", args.periode, args.kwh)
    baru = int(struk["logs"][0]["data"][-64:], 16)
    print(f"Meter melaporkan {args.kwh} kWh untuk periode {args.periode}: {baru} sertifikat baru")


def alihkan(args):
    kirim_sebagai(args.oleh, "SertifikatEnergi", "alihkan(uint256,address)", args.id, alamat_akun(args.ke))
    print(f"Sertifikat #{args.id} dialihkan dari {label(alamat_akun(args.oleh))} "
          f"kepada {label(alamat_akun(args.ke))}")


def pensiunkan(args):
    kirim_sebagai(args.oleh, "SertifikatEnergi", "pensiunkan(uint256,string)", args.id, args.atas_nama)
    print(f"Sertifikat #{args.id} DIPENSIUNKAN atas nama \"{args.atas_nama}\"")


def daftar_sertifikat(args):
    jumlah = angka(panggil(kontrak("SertifikatEnergi"), "jumlahSertifikat()(uint256)"))
    print(f"{jumlah} sertifikat (1 sertifikat = 1.000 kWh = 1 MWh):")
    for i in range(jumlah):
        keluaran = panggil(kontrak("SertifikatEnergi"), "sertifikat(uint256)(address,uint32,address,bool,string)", i)
        meter, periode, pemegang, pensiun, atas_nama = re.sub(r" \[[^\]]*\]", "", keluaran).splitlines()
        status = f"dipensiunkan untuk {atas_nama.strip(chr(34))}" if pensiun == "true" else "aktif"
        print(f"  #{i}  periode {periode}  pemegang {label(pemegang):30} {status}")


p = argparse.ArgumentParser(description="Sertifikat energi terbarukan")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("daftar")
s.add_argument("nama")
s.set_defaults(fungsi=daftar)
s = sub.add_parser("lapor")
s.add_argument("periode", type=int, help="tahun dan bulan, misalnya 202610")
s.add_argument("kwh", type=int)
s.set_defaults(fungsi=lapor)
s = sub.add_parser("alihkan")
s.add_argument("oleh", choices=["budi", "citra"])
s.add_argument("id", type=int)
s.add_argument("ke", choices=["budi", "citra"])
s.set_defaults(fungsi=alihkan)
s = sub.add_parser("pensiunkan")
s.add_argument("oleh", choices=["budi", "citra"])
s.add_argument("id", type=int)
s.add_argument("atas_nama")
s.set_defaults(fungsi=pensiunkan)
s = sub.add_parser("daftar-sertifikat")
s.set_defaults(fungsi=daftar_sertifikat)

args = p.parse_args()
args.fungsi(args)
