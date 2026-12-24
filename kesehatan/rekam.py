"""Bab 20.3 - Faskes menambah dan membuka rekam medis; pasien melihat jejak akses dan meminta penghapusan.

Jalankan dari folder proyek (Anvil berjalan, DeployBab20 terpasang):
  python kesehatan/rekam.py tambah puskesmas ani umum data/kesehatan/kunjungan-1.json
  python kesehatan/rekam.py buka rs 0
  python kesehatan/rekam.py darurat rs 0 "pasien tidak sadar di IGD"
  python kesehatan/rekam.py jejak ani
  python kesehatan/rekam.py hapus ani 1"""
import argparse
import json
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kesehatan import brankas  # noqa: E402
from kesehatan.umum import AKUN, KATEGORI, kategori_teks, kirim_sebagai, kontrak, nama_dari_alamat  # noqa: E402
from rantai_cast import cast  # noqa: E402

EVENT = ["IzinDiberikan(address,address,uint8,uint64,bool)", "IzinDicabut(address,address)",
         "RekamDitambahkan(uint256,address,address,uint8)", "Diakses(uint256,address,address)",
         "AksesDarurat(uint256,address,address,string)"]
NAMA_EVENT = {cast("keccak", e, rpc=False): e.split("(")[0] for e in EVENT}  # topik ke-0 => nama event


def tambah(args):
    data = json.loads(Path(args.berkas).read_text(encoding="utf-8"))
    data["garam"] = "0x" + secrets.token_hex(32)  # sidik jari rekam tidak bisa ditebak (Bab 18)
    sj = brankas.simpan_rekam(data)
    try:
        struk = kirim_sebagai(args.faskes, "IzinRekamMedis", "tambahRekam(address,uint8,bytes32)",
                              AKUN[args.pasien][1], KATEGORI[args.kategori], sj)
    except SystemExit:
        brankas.musnahkan(sj)  # transaksi ditolak: jangan tinggalkan berkas terenkripsi tanpa catatan
        raise
    id_rekam = int(struk["logs"][0]["topics"][1], 16)
    print(f"Rekam #{id_rekam} ({args.kategori}) untuk {AKUN[args.pasien][2]} oleh {AKUN[args.faskes][2]}")
    print(f"  sidik jari di blockchain : {sj}")
    print(f"  isi terenkripsi          : kesehatan/brankas/{sj[:18]}...enc")


def tampilkan(data, jenis):
    rincian = {k: v for k, v in data.items() if k != "garam"}
    print(f"  akses {jenis}; isi rekam:")
    for k, v in rincian.items():
        print(f"    {k:12}: {v}")


def buka(args, darurat=False):
    if darurat:
        struk = kirim_sebagai(args.faskes, "IzinRekamMedis", "bukaDarurat(uint256,string)", args.id, args.alasan)
    else:
        struk = kirim_sebagai(args.faskes, "IzinRekamMedis", "bukaRekam(uint256)", args.id)
    print(f"{AKUN[args.faskes][2]} membuka rekam #{args.id}: akses tercatat di blok {int(struk['blockNumber'], 16)}")
    print(f"  bukti akses (hash transaksi): {struk['transactionHash']}")
    try:
        data, jenis = brankas.serahkan_isi(args.id, struk["transactionHash"], AKUN[args.faskes][1])
    except (PermissionError, FileNotFoundError, ValueError) as galat:
        sys.exit(f"  penjaga kunci menolak: {galat}")
    tampilkan(data, jenis)


def jejak(args):
    """Semua peristiwa yang menyangkut pasien, dibaca dari event (pasien adalah topik yang di-index)."""
    pasien_topik = "0x" + AKUN[args.pasien][1][2:].lower().rjust(64, "0")
    log = json.loads(cast("logs", "--address", kontrak("IzinRekamMedis"), "--from-block", "0", "--json"))
    print(f"Jejak rekam medis {AKUN[args.pasien][2]}:")
    for entri in log:
        jenis = NAMA_EVENT[entri["topics"][0]]
        if jenis.startswith("Izin") and entri["topics"][1] != pasien_topik:
            continue
        if not jenis.startswith("Izin") and entri["topics"][2] != pasien_topik:
            continue
        pihak = nama_dari_alamat("0x" + entri["topics"][2 if jenis.startswith("Izin") else 3][-40:])
        blok = json.loads(cast("block", entri["blockNumber"], "--json"))
        waktu = datetime.fromtimestamp(int(blok["timestamp"], 16), timezone.utc).strftime("%Y-%m-%d %H:%M")
        if jenis == "IzinDiberikan":
            kategori, sampai, tulis = cast("decode-abi", "f()(uint8,uint64,bool)", entri["data"], rpc=False).splitlines()
            ket = f"{kategori_teks(int(kategori))}, {'tulis' if tulis == 'true' else 'baca'}"
        elif jenis == "AksesDarurat":
            ket = "alasan: " + cast("decode-abi", "f()(string)", entri["data"], rpc=False).strip('"')
        elif jenis == "RekamDitambahkan" or jenis == "Diakses":
            ket = f"rekam #{int(entri['topics'][1], 16)}"
        else:
            ket = ""
        print(f"  {waktu}  {jenis:17} {pihak:28} {ket}")


def hapus(args):
    info = brankas.info_rekam(args.id)
    if info["pasien"].lower() != AKUN[args.pasien][1].lower():
        sys.exit(f"Rekam #{args.id} bukan milik {AKUN[args.pasien][2]}.")
    ada = brankas.musnahkan(info["sidik"])
    print(f"Rekam #{args.id}: kunci dan isi terenkripsi {'dimusnahkan' if ada else 'sudah tidak ada'}. "
          "Sidik jarinya tetap di blockchain, tetapi isinya tidak bisa dibuka lagi.")


p = argparse.ArgumentParser(description="Rekam medis berbasis izin")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("tambah")
s.add_argument("faskes", choices=["puskesmas", "rs", "lab"])
s.add_argument("pasien", choices=["ani"])
s.add_argument("kategori", choices=KATEGORI)
s.add_argument("berkas")
s.set_defaults(fungsi=tambah)
s = sub.add_parser("buka")
s.add_argument("faskes", choices=["puskesmas", "rs", "lab"])
s.add_argument("id", type=int)
s.set_defaults(fungsi=buka)
s = sub.add_parser("darurat")
s.add_argument("faskes", choices=["puskesmas", "rs", "lab"])
s.add_argument("id", type=int)
s.add_argument("alasan")
s.set_defaults(fungsi=lambda a: buka(a, darurat=True))
s = sub.add_parser("jejak")
s.add_argument("pasien", choices=["ani"])
s.set_defaults(fungsi=jejak)
s = sub.add_parser("hapus")
s.add_argument("pasien", choices=["ani"])
s.add_argument("id", type=int)
s.set_defaults(fungsi=hapus)

args = p.parse_args()
args.fungsi(args)
