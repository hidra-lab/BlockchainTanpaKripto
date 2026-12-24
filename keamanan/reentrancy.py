"""Bab 22.1 - Serangan reentrancy pada kontrak voucher pelatihan alumni.

  python keamanan/reentrancy.py siapkan rentan
  python keamanan/reentrancy.py serang rentan
  python keamanan/reentrancy.py ani rentan
Ganti `rentan` dengan `aman` untuk kontrak yang sudah diperbaiki."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from keamanan.umum import alamat_akun, angka, kirim_sebagai, kontrak, pasang  # noqa: E402
from rantai_cast import panggil  # noqa: E402

KUOTA = 10
KONTRAK = {"rentan": "VoucherPelatihan", "aman": "VoucherPelatihanAman"}


def status(versi):
    v, p = kontrak(f"Voucher-{versi}"), kontrak(f"Penyerang-{versi}")
    print(f"  sisa kuota                : {angka(panggil(v, 'sisa()(uint256)'))} dari {KUOTA}")
    print(f"  voucher milik penyerang   : {angka(panggil(v, 'jumlahVoucher(address)(uint256)', p))}")
    ani = alamat_akun("responden1")
    print(f"  voucher milik Ani         : {angka(panggil(v, 'jumlahVoucher(address)(uint256)', ani))}")
    print(f"  kontrak penyerang dipanggil balik: {angka(panggil(p, 'kaliMasuk()(uint256)'))} kali")


def siapkan(args):
    v = pasang(f"Voucher-{args.versi}", KONTRAK[args.versi], KUOTA)
    p = pasang(f"Penyerang-{args.versi}", "PenyerangVoucher", v, oleh="penyerang")
    for alumni in (p, alamat_akun("responden1")):  # dompet kontrak penyerang dan dompet biasa milik Ani
        kirim_sebagai("kampus", f"Voucher-{args.versi}", "daftarAlumni(address)", alumni)
    print(f"{KONTRAK[args.versi]} ({KUOTA} voucher) di {v}")
    print(f"Kontrak penyerang di {p}; keduanya terdaftar sebagai alumni")


def serang(args):
    kirim_sebagai("penyerang", f"Penyerang-{args.versi}", "serang()")
    print(f"Penyerang memanggil klaim() satu kali pada versi {args.versi}:")
    status(args.versi)


def ani(args):
    kirim_sebagai("responden1", f"Voucher-{args.versi}", "klaim()")
    print(f"Ani mengklaim vouchernya pada versi {args.versi}:")
    status(args.versi)


p = argparse.ArgumentParser(description="Peragaan reentrancy")
sub = p.add_subparsers(dest="perintah", required=True)
for nama, fungsi in (("siapkan", siapkan), ("serang", serang), ("ani", ani)):
    s = sub.add_parser(nama)
    s.add_argument("versi", choices=["rentan", "aman"])
    s.set_defaults(fungsi=fungsi)

args = p.parse_args()
args.fungsi(args)
