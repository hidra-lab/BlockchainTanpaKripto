"""Bab 23.3 - Presensi kuliah dengan bukti Schnorr non-interaktif yang diperiksa kontrak PresensiZK.

  python privasi/presensi.py siapkan
  python privasi/presensi.py kunci ani
  python privasi/presensi.py hadir ani KULIAH-01
  python privasi/presensi.py salin budi 0x<hash transaksi Ani> KULIAH-02
  python privasi/presensi.py riwayat"""
import argparse
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from privasi.umum import AKUN, RAHASIA, kirim_sebagai, kontrak, log_kontrak, pasang  # noqa: E402
from privasi.zkp import G, P, Q, pendek  # noqa: E402
from rantai_cast import cast  # noqa: E402


def tantangan(y, t, sesi, pengirim):
    """Sama dengan PresensiZK.tantangan(): keccak256(abi.encode(y, t, sesi, pengirim)) mod Q."""
    kode = cast("abi-encode", "f(uint256,uint256,string,address)", str(y), str(t), sesi, pengirim, rpc=False)
    return int(cast("keccak", kode, rpc=False), 16) % Q


def siapkan(_args):
    pasang("PresensiZK")


def kunci(args):
    x = secrets.randbelow(Q - 1) + 1  # rahasia mahasiswa, dibuat di dompetnya sendiri
    y = pow(G, x, P)
    RAHASIA.mkdir(parents=True, exist_ok=True)
    (RAHASIA / f"kunci-{args.siapa}.json").write_text(json.dumps({"x": hex(x), "y": hex(y)}))
    kirim_sebagai("kampus", "PresensiZK", "daftarKunci(uint256)", y)
    print(f"Kunci {args.siapa}: rahasia x disimpan di privasi/rahasia/kunci-{args.siapa}.json")
    print(f"Kampus mendaftarkan kunci publik y = {pendek(y)}")


def hadir(args):
    berkas = RAHASIA / f"kunci-{args.siapa}.json"
    if not berkas.exists():
        sys.exit(f"{args.siapa} belum punya kunci. Jalankan: python privasi/presensi.py kunci {args.siapa}")
    data = json.loads(berkas.read_text())
    x, y = int(data["x"], 16), int(data["y"], 16)
    r = secrets.randbelow(Q - 1) + 1  # WAJIB baru dan acak untuk setiap bukti
    t = pow(G, r, P)
    c = tantangan(y, t, args.sesi, AKUN[args.siapa][1])
    s = (r + c * x) % Q
    struk = kirim_sebagai(args.siapa, "PresensiZK", "hadir(uint256,uint256,uint256,string)", y, t, s, args.sesi)
    print(f"{args.siapa} hadir di {args.sesi}: bukti (t = {pendek(t)}, s = {pendek(s)}) diterima kontrak")
    print(f"  transaksi {struk['transactionHash']}, gas {int(struk['gasUsed'], 16):,}")


def salin(args):
    """"Titip absen": bukti milik orang lain disalin dari data transaksi publik dan dikirim untuk sesi lain."""
    masukan = cast("tx", args.hash_tx, "input")
    y, t, s, sesi = cast("decode-calldata", "hadir(uint256,uint256,uint256,string)", masukan,
                         rpc=False).splitlines()
    print(f"{args.siapa} menyalin bukti sesi {sesi} dari transaksi {args.hash_tx[:12]}... untuk sesi {args.sesi}")
    kirim_sebagai(args.siapa, "PresensiZK", "hadir(uint256,uint256,uint256,string)", y.split()[0], t.split()[0],
                  s.split()[0], args.sesi)


def riwayat(_args):
    topik = cast("keccak", "Hadir(uint256,string,address)", rpc=False)
    print("Presensi yang tercatat:")
    for entri in log_kontrak("PresensiZK"):
        if entri["topics"][0] == topik:
            sesi, pengirim = cast("decode-abi", "f()(string,address)", entri["data"], rpc=False).splitlines()
            kunci_publik = pendek(int(entri["topics"][1], 16))
            print(f"  kunci {kunci_publik} hadir di {sesi.strip(chr(34))} (dikirim {pengirim})")


p = argparse.ArgumentParser(description="Presensi dengan bukti tanpa pengetahuan")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
sub.add_parser("riwayat").set_defaults(fungsi=riwayat)
s = sub.add_parser("kunci")
s.add_argument("siapa", choices=["ani", "budi"])
s.set_defaults(fungsi=kunci)
s = sub.add_parser("hadir")
s.add_argument("siapa", choices=["ani", "budi"])
s.add_argument("sesi")
s.set_defaults(fungsi=hadir)
s = sub.add_parser("salin")
s.add_argument("siapa", choices=["ani", "budi"])
s.add_argument("hash_tx")
s.add_argument("sesi")
s.set_defaults(fungsi=salin)

args = p.parse_args()
args.fungsi(args)
