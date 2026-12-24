"""Bab 23.1 - Pola yang benar: data pribadi di luar rantai, komitmen bergaram di rantai.

  python privasi/bergaram.py siapkan
  python privasi/bergaram.py catat 2026150042 "Ani Lestari" 3.42
  python privasi/bergaram.py periksa 2026150042
  python privasi/bergaram.py hapus 2026150042
  python privasi/bergaram.py forensik"""
import argparse
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from privasi.umum import kirim_sebagai, kontrak, log_kontrak, pasang, sidik  # noqa: E402
from rantai_cast import AKAR, cast  # noqa: E402

ARSIP = AKAR / "privasi" / "arsip"  # basis data kampus di luar rantai


def siapkan(_args):
    pasang("CatatanBergaram")


def catat(args):
    data = {"nim": args.nim, "nama": args.nama, "ipk": args.ipk, "garam": "0x" + secrets.token_hex(32)}
    komitmen = sidik(data)
    kirim_sebagai("kampus", "CatatanBergaram", "catat(bytes32)", komitmen)
    ARSIP.mkdir(parents=True, exist_ok=True)
    (ARSIP / f"{args.nim}.json").write_text(json.dumps(data, indent=1))
    print(f"Arsip kampus : privasi/arsip/{args.nim}.json (nama, IPK, garam)")
    print(f"Di blockchain: komitmen {komitmen}")


def periksa(args):
    berkas = ARSIP / f"{args.nim}.json"
    if not berkas.exists():
        print(f"{args.nim}: tidak ada arsip. Tanpa data dan garamnya, tidak ada komitmen yang bisa dicocokkan.")
        return
    data = json.loads(berkas.read_text())
    waktu = int(cast("call", kontrak("CatatanBergaram"), "waktuCatat(bytes32)(uint64)", sidik(data)).split()[0])
    print(f"{args.nim}: {data['nama']}, IPK {data['ipk']}; komitmen {'cocok dengan' if waktu else 'TIDAK ada di'} "
          "blockchain")


def hapus(args):
    (ARSIP / f"{args.nim}.json").unlink(missing_ok=True)
    print(f"Arsip {args.nim} beserta garamnya dimusnahkan. Komitmen di blockchain tidak diubah.")


def forensik(_args):
    print("Yang bisa dibaca siapa pun dari blockchain:")
    for entri in log_kontrak("CatatanBergaram"):
        masukan = cast("tx", entri["transactionHash"], "input")
        print(f"  blok {int(entri['blockNumber'], 16)}: komitmen {entri['topics'][1]}")
        print(f"           data transaksi: {masukan[:10]} + {masukan[10:26]}... (hanya selector dan komitmen)")


p = argparse.ArgumentParser(description="Komitmen bergaram")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
sub.add_parser("forensik").set_defaults(fungsi=forensik)
s = sub.add_parser("catat")
s.add_argument("nim")
s.add_argument("nama")
s.add_argument("ipk")
s.set_defaults(fungsi=catat)
for nama, fungsi in (("periksa", periksa), ("hapus", hapus)):
    s = sub.add_parser(nama)
    s.add_argument("nim")
    s.set_defaults(fungsi=fungsi)

args = p.parse_args()
args.fungsi(args)
