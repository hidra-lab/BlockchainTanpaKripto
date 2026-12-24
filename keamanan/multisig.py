"""Bab 22.3 - Multisig 2-dari-3: rektor, wakil rektor, dan kepala biro akademik.

  python keamanan/multisig.py siapkan
  python keamanan/multisig.py terbitkan rektor SERT-2026-001 data/keamanan/sertifikat-001.json
  python keamanan/multisig.py setujui wakil 0
  python keamanan/multisig.py jalankan wakil 0
  python keamanan/multisig.py ganti rektor biro 0x<alamat baru>
  python keamanan/multisig.py --kunci 0x<kunci> setujui kunci 2
  python keamanan/multisig.py status
Penandatangan bernama `kunci` memakai kunci privat dari opsi --kunci (misalnya kunci hasil gabungan Shamir)."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from keamanan.umum import AKUN, alamat_akun, angka, kirim_kunci, kontrak, nama_dari_alamat, pasang  # noqa: E402
from rantai_cast import KUNCI_ANVIL, cast, panggil  # noqa: E402

PENANDATANGAN = ["rektor", "wakil", "biro"]
SIAPA = PENANDATANGAN + ["kunci"]


def kunci_dari(args):
    if args.siapa == "kunci":
        if not args.kunci:
            sys.exit("Penandatangan 'kunci' memerlukan opsi --kunci 0x...")
        return args.kunci
    return KUNCI_ANVIL[AKUN[args.siapa][0]]


def kirim(args, fungsi, *argumen):
    return kirim_kunci(kunci_dari(args), kontrak("Multisig"), fungsi, *argumen)


def ajukan(args, sasaran, data, keterangan):
    struk = kirim(args, "ajukan(address,bytes,string)", sasaran, data, keterangan)
    id_usulan = int(struk["logs"][0]["topics"][1], 16)
    print(f"Usulan #{id_usulan} dibuat: {keterangan} (1 dari 2 persetujuan)")


def siapkan(_args):
    daftar = "[" + ",".join(alamat_akun(n) for n in PENANDATANGAN) + "]"
    ms = pasang("Multisig", "MultisigInstitusi", daftar, 2)
    reg = pasang("Registri", "RegistriSertifikat", ms)
    print(f"MultisigInstitusi (2 dari 3: rektor, wakil rektor, kepala biro) di {ms}")
    print(f"RegistriSertifikat dengan pemilik = multisig, di {reg}")


def terbitkan(args):
    sidik = "0x" + hashlib.sha256(Path(args.berkas).read_bytes()).hexdigest()
    data = cast("calldata", "terbitkan(string,bytes32)", args.nomor, sidik, rpc=False)
    ajukan(args, kontrak("Registri"), data, f"terbitkan {args.nomor}")


def langsung(args):
    sidik = "0x" + hashlib.sha256(Path(args.berkas).read_bytes()).hexdigest()
    kirim_kunci(kunci_dari(args), kontrak("Registri"), "terbitkan(string,bytes32)", args.nomor, sidik)


def ganti(args):
    data = cast("calldata", "gantiPenandatangan(address,address)", alamat_akun(args.lama), args.baru, rpc=False)
    ajukan(args, kontrak("Multisig"), data, f"ganti kunci {args.lama} menjadi {args.baru[:10]}...")


def setujui(args):
    struk = kirim(args, "setujui(uint256)", args.id)
    print(f"Usulan #{args.id} disetujui ({int(struk['logs'][0]['data'], 16)} dari 2 persetujuan)")


def jalankan(args):
    kirim(args, "jalankan(uint256)", args.id)
    print(f"Usulan #{args.id} dijalankan")


def status(_args):
    ms = kontrak("Multisig")
    nama = [nama_dari_alamat(panggil(ms, "penandatangan(uint256)(address)", i)) for i in range(3)]
    print("Penandatangan (2 dari 3): " + ", ".join(nama))
    for i in range(angka(panggil(ms, "jumlahUsulan()(uint256)"))):
        _, _, ket, setuju, dijalankan = panggil(ms, "usulan(uint256)(address,bytes,string,uint256,bool)",
                                                i).splitlines()
        print(f"  usulan #{i}: {ket.strip(chr(34)):45} {angka(setuju)} setuju, "
              f"{'sudah dijalankan' if dijalankan == 'true' else 'belum dijalankan'}")
    log = json.loads(cast("logs", "--address", kontrak("Registri"), "--from-block", "0", "--json"))
    print("Sertifikat di registri:" + ("" if log else " belum ada"))
    for entri in log:
        nomor, sidik = cast("decode-abi", "f()(string,bytes32)", entri["data"], rpc=False).splitlines()
        print(f"  {nomor.strip(chr(34))}  sidik jari {sidik[:18]}...")


p = argparse.ArgumentParser(description="Multisig institusi")
p.add_argument("--kunci", help="kunci privat untuk penandatangan bernama 'kunci'")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
sub.add_parser("status").set_defaults(fungsi=status)
for nama, fungsi in (("terbitkan", terbitkan), ("langsung", langsung)):
    s = sub.add_parser(nama)
    s.add_argument("siapa", choices=SIAPA)
    s.add_argument("nomor")
    s.add_argument("berkas")
    s.set_defaults(fungsi=fungsi)
for nama, fungsi in (("setujui", setujui), ("jalankan", jalankan)):
    s = sub.add_parser(nama)
    s.add_argument("siapa", choices=SIAPA)
    s.add_argument("id", type=int)
    s.set_defaults(fungsi=fungsi)
s = sub.add_parser("ganti")
s.add_argument("siapa", choices=SIAPA)
s.add_argument("lama", choices=PENANDATANGAN)
s.add_argument("baru")
s.set_defaults(fungsi=ganti)

args = p.parse_args()
args.fungsi(args)
