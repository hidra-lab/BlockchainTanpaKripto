"""Bab 21.2 - Tender tertutup (commit-reveal) dan pembayaran termin yang bisa diawasi publik.

Jalankan dari folder proyek (Anvil berjalan, PengadaanTerbuka terpasang):
  python publik/pengadaan.py paket 1 "Rehabilitasi saluran irigasi" 500000000 --hari-tawar 7 --hari-buka 2
  python publik/pengadaan.py tawar cv_a 1 470000000
  python publik/pengadaan.py buka cv_a 1
  python publik/pengadaan.py tetapkan 1
  python publik/pengadaan.py bast 1 data/publik/bast-termin-1.json
  python publik/pengadaan.py bayar 1 136500000 data/publik/bast-termin-1.json
  python publik/pengadaan.py laporan 1"""
import argparse
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from publik.umum import (RAHASIA, alamat_akun, angka, kirim_sebagai, komitmen_penawaran, kontrak,  # noqa: E402
                         nama_dari_alamat, rupiah, sidik_berkas)
from rantai_cast import cast, panggil  # noqa: E402

PIHAK = ["instansi", "pemeriksa", "cv_a", "cv_b", "cv_c"]
PENYEDIA = ["cv_a", "cv_b", "cv_c"]


def paket(args):
    kirim_sebagai("instansi", "PengadaanTerbuka", "buatPaket(uint256,string,uint256,uint64,uint64)", args.id,
                  args.nama, args.hps, args.hari_tawar * 86400, args.hari_buka * 86400)
    print(f"Paket {args.id} \"{args.nama}\" diumumkan. HPS {rupiah(args.hps)}; penawaran {args.hari_tawar} hari, "
          f"pembukaan {args.hari_buka} hari berikutnya")


def tawar(args):
    garam = "0x" + secrets.token_hex(32)
    k = komitmen_penawaran(args.id, args.harga, garam, alamat_akun(args.penyedia))
    kirim_sebagai(args.penyedia, "PengadaanTerbuka", "ajukanPenawaran(uint256,bytes32)", args.id, k)
    RAHASIA.mkdir(parents=True, exist_ok=True)
    rahasia = {"harga": args.harga, "garam": garam}  # disimpan penyedia sendiri sampai saat pembukaan
    (RAHASIA / f"penawaran-{args.penyedia}-{args.id}.json").write_text(json.dumps(rahasia))
    print(f"{nama_dari_alamat(alamat_akun(args.penyedia), PIHAK)} menyerahkan penawaran tertutup: {k[:18]}...")


def buka(args):
    rahasia = json.loads((RAHASIA / f"penawaran-{args.penyedia}-{args.id}.json").read_text())
    struk = kirim_sebagai(args.penyedia, "PengadaanTerbuka", "bukaPenawaran(uint256,uint256,bytes32)", args.id,
                          rahasia["harga"], rahasia["garam"])
    sah = cast("decode-abi", "f()(uint256,bool)", struk["logs"][0]["data"], rpc=False).splitlines()[1] == "true"
    print(f"{nama_dari_alamat(alamat_akun(args.penyedia), PIHAK)} membuka penawaran: {rupiah(rahasia['harga'])}"
          f"{'' if sah else ' (GUGUR: melebihi HPS)'}")


def tetapkan(args):
    kirim_sebagai("instansi", "PengadaanTerbuka", "tetapkanPemenang(uint256)", args.id)
    p = baca_paket(args.id)
    print(f"Pemenang paket {args.id}: {nama_dari_alamat(p['pemenang'], PIHAK)}, nilai kontrak {rupiah(p['harga'])}")


def bast(args):
    kirim_sebagai("pemeriksa", "PengadaanTerbuka", "setujuiBast(uint256,bytes32)", args.id, sidik_berkas(args.berkas))
    print(f"Tim pemeriksa menyetujui {args.berkas}")


def bayar(args):
    struk = kirim_sebagai("instansi", "PengadaanTerbuka", "catatPembayaran(uint256,uint256,bytes32)", args.id,
                          args.nilai, sidik_berkas(args.berkas))
    total = angka(cast("decode-abi", "f()(uint256,bytes32,uint256)", struk["logs"][0]["data"],
                       rpc=False).splitlines()[2])
    print(f"Pembayaran {rupiah(args.nilai)} dicatat; total dibayar {rupiah(total)}")


def baca_paket(id_paket):
    tipe = "paket(uint256)(string,uint256,uint64,uint64,address,uint256,bool,uint256)"
    nilai = panggil(kontrak("PengadaanTerbuka"), tipe, id_paket).splitlines()
    return {"nama": nilai[0].strip('"'), "hps": angka(nilai[1]), "pemenang": nilai[4], "harga": angka(nilai[5]),
            "ditetapkan": nilai[6] == "true", "dibayar": angka(nilai[7])}


def laporan(args):
    """Laporan publik: siapa pun bisa membuatnya sendiri dari blockchain, tanpa meminta data ke instansi."""
    p = baca_paket(args.id)
    print(f"Paket {args.id}: {p['nama']}  (HPS {rupiah(p['hps'])})")
    topik_id = "0x" + format(args.id, "064x")
    tanda = {cast("keccak", e, rpc=False): e for e in
             ["PenawaranMasuk(uint256,address)", "PenawaranDibuka(uint256,address,uint256,bool)",
              "Dibayar(uint256,uint256,bytes32,uint256)"]}
    for entri in json.loads(cast("logs", "--address", kontrak("PengadaanTerbuka"), "--from-block", "0", "--json")):
        jenis = tanda.get(entri["topics"][0])
        if jenis is None or entri["topics"][1] != topik_id:
            continue
        if jenis.startswith("PenawaranMasuk"):
            print(f"  penawaran tertutup masuk  : {nama_dari_alamat('0x' + entri['topics'][2][-40:], PIHAK)}")
        elif jenis.startswith("PenawaranDibuka"):
            harga, sah = cast("decode-abi", "f()(uint256,bool)", entri["data"], rpc=False).splitlines()
            print(f"  penawaran dibuka          : {nama_dari_alamat('0x' + entri['topics'][2][-40:], PIHAK):18} "
                  f"{rupiah(angka(harga)):>15}{'' if sah == 'true' else '  gugur'}")
        else:
            nilai, sidik, total = cast("decode-abi", "f()(uint256,bytes32,uint256)", entri["data"],
                                       rpc=False).splitlines()
            print(f"  pembayaran                : {rupiah(angka(nilai)):>15}  BAST {sidik[:12]}...")
    if p["ditetapkan"]:
        print(f"  pemenang                  : {nama_dari_alamat(p['pemenang'], PIHAK)}, kontrak {rupiah(p['harga'])}")
        print(f"  sudah dibayar             : {rupiah(p['dibayar'])} ({p['dibayar'] * 100 // p['harga']}% kontrak)")


p = argparse.ArgumentParser(description="Pengadaan terbuka")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("paket")
s.add_argument("id", type=int)
s.add_argument("nama")
s.add_argument("hps", type=int)
s.add_argument("--hari-tawar", type=int, default=7)
s.add_argument("--hari-buka", type=int, default=2)
s.set_defaults(fungsi=paket)
s = sub.add_parser("tawar")
s.add_argument("penyedia", choices=PENYEDIA)
s.add_argument("id", type=int)
s.add_argument("harga", type=int)
s.set_defaults(fungsi=tawar)
s = sub.add_parser("buka")
s.add_argument("penyedia", choices=PENYEDIA)
s.add_argument("id", type=int)
s.set_defaults(fungsi=buka)
for nama, fungsi in (("tetapkan", tetapkan), ("laporan", laporan)):
    s = sub.add_parser(nama)
    s.add_argument("id", type=int)
    s.set_defaults(fungsi=fungsi)
s = sub.add_parser("bast")
s.add_argument("id", type=int)
s.add_argument("berkas")
s.set_defaults(fungsi=bast)
s = sub.add_parser("bayar")
s.add_argument("id", type=int)
s.add_argument("nilai", type=int)
s.add_argument("berkas")
s.set_defaults(fungsi=bayar)

args = p.parse_args()
args.fungsi(args)
