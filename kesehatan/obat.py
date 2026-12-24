"""Bab 20.4 - Ketertelusuran obat dan vaksin dengan nomor seri per kemasan.

Jalankan dari folder proyek (Anvil berjalan, DeployObatBab20 terpasang):
  python kesehatan/obat.py daftar VAKSIN-HB-2026-07 "Vaksin Hepatitis B 10 mcg" --kedaluwarsa-hari 180 --jumlah 5
  python kesehatan/obat.py periksa <NOMOR-SERI>
  python kesehatan/obat.py serahkan <NOMOR-SERI>
  python kesehatan/obat.py tarik VAKSIN-HB-2026-07
Nomor seri asli dicetak di kemasan (misalnya sebagai QR); blockchain hanya menyimpan sidik jarinya
sehingga daftar nomor seri yang sah tidak bisa disalin dari blockchain."""
import argparse
import hashlib
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kesehatan.umum import kirim_sebagai, kontrak, nama_dari_alamat, waktu_blok  # noqa: E402
from rantai_cast import AKAR, cast, panggil  # noqa: E402

KELUARAN = AKAR / "kesehatan" / "keluaran"
STATUS = ["TIDAK TERDAFTAR", "BEREDAR", "SUDAH DISERAHKAN"]


def sidik_seri(seri):
    return "0x" + hashlib.sha256(seri.encode()).hexdigest()


def id_batch(nama):
    return cast("keccak", nama, rpc=False)


def tanggal(detik):
    return datetime.fromtimestamp(detik, timezone.utc).strftime("%Y-%m-%d")


def daftar(args):
    seri = [f"{args.batch}-{secrets.token_hex(5).upper()}" for _ in range(args.jumlah)]
    sampai = waktu_blok() + args.kedaluwarsa_hari * 86400
    daftar_sidik = "[" + ",".join(sidik_seri(s) for s in seri) + "]"
    struk = kirim_sebagai("produsen", "ObatAsli", "daftarBatch(bytes32,string,uint64,bytes32[])",
                          id_batch(args.batch), args.nama, sampai, daftar_sidik)
    KELUARAN.mkdir(parents=True, exist_ok=True)
    (KELUARAN / f"seri-{args.batch}.txt").write_text("\n".join(seri) + "\n")
    print(f"Batch {args.batch} ({args.nama}) didaftarkan: {args.jumlah} kemasan, kedaluwarsa {tanggal(sampai)}, "
          f"gas {int(struk['gasUsed'], 16):,}")
    print(f"  nomor seri untuk dicetak di kemasan: kesehatan/keluaran/seri-{args.batch}.txt")
    for s in seri:
        print("   ", s)


def periksa(args):
    """Pemeriksaan oleh siapa saja (pasien, petugas) tanpa transaksi: cukup membaca."""
    b, status, apotek, waktu = panggil(kontrak("ObatAsli"), "kemasan(bytes32)(bytes32,uint8,address,uint64)",
                                       sidik_seri(args.seri)).splitlines()
    status = int(status)
    print(f"Nomor seri {args.seri}: {STATUS[status]}")
    if status == 0:
        print("  PERINGATAN: kemasan ini tidak dikenal produsen mana pun. Kemungkinan palsu.")
        return
    produsen, nama, kedaluwarsa, ditarik = panggil(kontrak("ObatAsli"), "batch(bytes32)(address,string,uint64,bool)",
                                                   b).splitlines()
    kedaluwarsa = int(kedaluwarsa.split()[0])
    print(f"  produk      : {nama.strip(chr(34))} oleh {nama_dari_alamat(produsen)}")
    print(f"  kedaluwarsa : {tanggal(kedaluwarsa)}{'  <-- SUDAH LEWAT' if kedaluwarsa < waktu_blok() else ''}")
    if ditarik == "true":
        print("  PERINGATAN: batch ini DITARIK dari peredaran. Jangan digunakan.")
    if status == 2:
        print(f"  sudah diserahkan oleh {nama_dari_alamat(apotek)} pada "
              f"{datetime.fromtimestamp(int(waktu.split()[0]), timezone.utc):%Y-%m-%d %H:%M} UTC")
        print("  Jika Anda baru menerima kemasan dengan nomor seri ini, kemasan itu salinan (palsu).")


def serahkan(args):
    kirim_sebagai("apotek", "ObatAsli", "serahkan(bytes32)", sidik_seri(args.seri))
    print(f"Apotek Contoh menyerahkan kemasan {args.seri} kepada pasien. Status: SUDAH DISERAHKAN")


def tarik(args):
    kirim_sebagai("produsen", "ObatAsli", "tarikBatch(bytes32)", id_batch(args.batch))
    print(f"Batch {args.batch} ditarik dari peredaran; semua apotek akan ditolak saat menyerahkannya.")


p = argparse.ArgumentParser(description="Ketertelusuran obat dan vaksin")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("daftar")
s.add_argument("batch")
s.add_argument("nama")
s.add_argument("--kedaluwarsa-hari", type=int, required=True)
s.add_argument("--jumlah", type=int, default=5)
s.set_defaults(fungsi=daftar)
for nama, fungsi in (("periksa", periksa), ("serahkan", serahkan)):
    s = sub.add_parser(nama)
    s.add_argument("seri")
    s.set_defaults(fungsi=fungsi)
s = sub.add_parser("tarik")
s.add_argument("batch")
s.set_defaults(fungsi=tarik)

args = p.parse_args()
args.fungsi(args)
