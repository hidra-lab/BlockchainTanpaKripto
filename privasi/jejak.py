"""Bab 23.1 - Data pribadi yang "dihapus" dari kontrak masih bisa dibaca dari riwayat blockchain.

  python privasi/jejak.py siapkan
  python privasi/jejak.py catat 2026150042 "Ani Lestari" 3.42
  python privasi/jejak.py hapus 2026150042
  python privasi/jejak.py lihat 2026150042
  python privasi/jejak.py forensik 2026150042"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from privasi.umum import kirim_sebagai, kontrak, log_kontrak, pasang  # noqa: E402
from rantai_cast import cast  # noqa: E402

TOPIK_DICATAT = cast("keccak", "Dicatat(string,string,uint16)", rpc=False)


def ipk(teks):
    return f"{int(teks) / 100:.2f}"


def lihat_state(nim, blok="latest"):
    nama, nilai = cast("call", kontrak("CatatanNaif"), "mahasiswa(string)(string,uint16)", nim,
                       "--block", str(blok)).splitlines()
    return nama.strip('"'), nilai


def siapkan(_args):
    pasang("CatatanNaif")


def catat(args):
    struk = kirim_sebagai("kampus", "CatatanNaif", "catat(string,string,uint16)", args.nim, args.nama,
                          round(float(args.ipk) * 100))
    print(f"Dicatat di blok {int(struk['blockNumber'], 16)}: {args.nim}, {args.nama}, IPK {args.ipk}")


def hapus(args):
    struk = kirim_sebagai("kampus", "CatatanNaif", "hapus(string)", args.nim)
    print(f"hapus({args.nim}) dijalankan di blok {int(struk['blockNumber'], 16)}")


def lihat(args):
    nama, nilai = lihat_state(args.nim)
    print(f"State terkini untuk {args.nim}: nama = {nama!r}, ipk = {ipk(nilai)}")


def forensik(args):
    """Yang bisa dilakukan siapa pun yang punya akses baca ke node: tanpa kunci, tanpa izin kampus."""
    print(f"Jejak NIM {args.nim} yang masih tersimpan di blockchain:")
    for entri in log_kontrak("CatatanNaif"):
        if entri["topics"][0] != TOPIK_DICATAT:
            continue
        nim, nama, nilai = cast("decode-abi", "f()(string,string,uint16)", entri["data"], rpc=False).splitlines()
        if nim.strip('"') != args.nim:
            continue
        blok = int(entri["blockNumber"], 16)
        print(f"  1. dari event Dicatat di blok {blok}: nama {nama}, IPK {ipk(nilai)}")
        masukan = cast("tx", entri["transactionHash"], "input")
        isi = cast("decode-calldata", "catat(string,string,uint16)", masukan, rpc=False).splitlines()
        print(f"  2. dari data transaksi {entri['transactionHash'][:12]}...: {', '.join(isi)}")
        nama_lama, nilai_lama = lihat_state(args.nim, blok)
        print(f"  3. dari state lama (blok {blok}): nama = {nama_lama!r}, ipk = {ipk(nilai_lama)}")


p = argparse.ArgumentParser(description="Data pribadi yang tidak bisa dihapus")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
s = sub.add_parser("catat")
s.add_argument("nim")
s.add_argument("nama")
s.add_argument("ipk")
s.set_defaults(fungsi=catat)
for nama, fungsi in (("hapus", hapus), ("lihat", lihat), ("forensik", forensik)):
    s = sub.add_parser(nama)
    s.add_argument("nim")
    s.set_defaults(fungsi=fungsi)

args = p.parse_args()
args.fungsi(args)
