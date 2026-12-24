"""Bab 19.3 - Mencatat setiap tahap distribusi kopi ke blockchain.

Contoh (jalankan dari folder proyek, Anvil berjalan dan DeployBab19 sudah dipasang):
  python pasok/catat.py panen KOPI-2026-001 --berat-kg 600 --data data/kopi/panen.json
  python pasok/catat.py olah petani KOPI-2026-001 "olah basah dan jemur" --berat-kg 100 --data data/kopi/olah.json
  python pasok/catat.py serahkan petani pengolah KOPI-2026-001
  python pasok/catat.py terima pengolah KOPI-2026-001
  python pasok/catat.py kemas KOPI-2026-001 --jumlah 4 --berat-g 250
Setiap peristiwa punya dokumen JSON di luar rantai; yang dicatat di blockchain hanya sidik jarinya."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pasok.rantai import AKTOR, kirim_sebagai, simpan_dokumen  # noqa: E402


def dokumen(args, jenis, **tambahan):
    data = json.loads(Path(args.data).read_text(encoding="utf-8")) if args.data else {}
    return simpan_dokumen({"jenis": jenis, **tambahan, **data})


def daftar(ids):
    return "[" + ",".join(f'"{i}"' for i in ids) + "]"


def ringkas(struk):
    return f"blok {int(struk['blockNumber'], 16)}, gas {int(struk['gasUsed'], 16):,}"


def panen(args):
    sj = dokumen(args, "panen", lot=args.id, berat_kg=args.berat_kg)
    struk = kirim_sebagai("petani", "panen(string,uint32,bytes32)", args.id, int(args.berat_kg * 1000), sj)
    print(f"{args.id}: panen {args.berat_kg:g} kg oleh petani ({ringkas(struk)})\n  dokumen {sj[:18]}...")


def olah(args):
    sj = dokumen(args, args.jenis, lot=args.id, berat_kg=args.berat_kg)
    struk = kirim_sebagai(args.sebagai, "olah(string,string,uint32,bytes32)", args.id, args.jenis,
                          int(args.berat_kg * 1000), sj)
    print(f"{args.id}: {args.jenis}, berat menjadi {args.berat_kg:g} kg ({ringkas(struk)})\n  dokumen {sj[:18]}...")


def kemas(args):
    anak = [f"{args.id}-K{i:02d}" for i in range(1, args.jumlah + 1)]
    sj = dokumen(args, "kemas", induk=args.id, kemasan=anak, berat_g=args.berat_g)
    struk = kirim_sebagai("pengolah", "kemas(string,string[],uint32,bytes32)", args.id, daftar(anak),
                          args.berat_g, sj)
    print(f"{args.id}: dikemas menjadi {len(anak)} kemasan @ {args.berat_g} g ({ringkas(struk)})")
    print("  " + ", ".join(anak))


def serahkan(args):
    sj = dokumen(args, "diserahkan", lot=args.ids, kepada=args.ke)
    struk = kirim_sebagai(args.sebagai, "serahkan(string[],address,bytes32)", daftar(args.ids), AKTOR[args.ke][1], sj)
    print(f"{', '.join(args.ids)}: diserahkan {args.sebagai} kepada {args.ke}, menunggu konfirmasi ({ringkas(struk)})")


def terima(args):
    sj = dokumen(args, "diterima", lot=args.ids)
    struk = kirim_sebagai(args.sebagai, "terima(string[],bytes32)", daftar(args.ids), sj)
    print(f"{', '.join(args.ids)}: diterima {args.sebagai} ({ringkas(struk)})")


p = argparse.ArgumentParser(description="Pencatatan rantai pasok kopi")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("panen")
s.add_argument("id")
s.add_argument("--berat-kg", type=float, required=True)
s.set_defaults(fungsi=panen)
s = sub.add_parser("olah")
s.add_argument("sebagai", choices=AKTOR)
s.add_argument("id")
s.add_argument("jenis")
s.add_argument("--berat-kg", type=float, required=True)
s.set_defaults(fungsi=olah)
s = sub.add_parser("kemas")
s.add_argument("id")
s.add_argument("--jumlah", type=int, required=True)
s.add_argument("--berat-g", type=int, required=True)
s.set_defaults(fungsi=kemas)
s = sub.add_parser("serahkan")
s.add_argument("sebagai", choices=AKTOR)
s.add_argument("ke", choices=AKTOR)
s.add_argument("ids", nargs="+")
s.set_defaults(fungsi=serahkan)
s = sub.add_parser("terima")
s.add_argument("sebagai", choices=AKTOR)
s.add_argument("ids", nargs="+")
s.set_defaults(fungsi=terima)
for nama in sub.choices.values():
    nama.add_argument("--data", help="berkas JSON berisi rincian peristiwa (opsional)")

args = p.parse_args()
args.fungsi(args)
