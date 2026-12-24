"""Bab 21.5 - Pemungutan suara commit-reveal untuk organisasi kecil, beserta peragaan risikonya.

Jalankan dari folder proyek (Anvil berjalan, PemungutanSuara terpasang):
  python publik/suara.py mulai 3 --hari-pilih 1 --hari-buka 1
  python publik/suara.py pilih budi 2
  python publik/suara.py buka budi
  python publik/suara.py hasil
  python publik/suara.py bukti budi      (RISIKO: pemilih bisa membuktikan pilihannya kepada pihak lain)
  python publik/suara.py lacak           (RISIKO: setelah dibuka, setiap suara terkait dengan alamat pemilihnya)"""
import argparse
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from publik.umum import (RAHASIA, alamat_akun, angka, kirim_sebagai, komitmen_suara, kontrak,  # noqa: E402
                         nama_dari_alamat)
from rantai_cast import cast, panggil  # noqa: E402

PEMILIH = ["budi", "citra", "pemeriksa", "cv_a", "cv_b"]  # lima anggota organisasi contoh
LABEL = {"budi": "Anggota 1", "citra": "Anggota 2", "pemeriksa": "Anggota 3", "cv_a": "Anggota 4",
         "cv_b": "Anggota 5"}


def label(alamat):
    for nama in PEMILIH:
        if alamat.lower() == alamat_akun(nama).lower():
            return LABEL[nama]
    return nama_dari_alamat(alamat, [])


def mulai(args):
    daftar = "[" + ",".join(alamat_akun(n) for n in PEMILIH) + "]"
    kirim_sebagai("instansi", "PemungutanSuara", "mulai(uint8,address[],uint64,uint64)", args.kandidat, daftar,
                  args.hari_pilih * 86400, args.hari_buka * 86400)
    print(f"Pemilihan dimulai: {args.kandidat} kandidat, {len(PEMILIH)} pemilih terdaftar")


def pilih(args):
    garam = "0x" + secrets.token_hex(32)
    kirim_sebagai(args.pemilih, "PemungutanSuara", "pilih(bytes32)",
                  komitmen_suara(args.kandidat, garam, alamat_akun(args.pemilih)))
    RAHASIA.mkdir(parents=True, exist_ok=True)
    (RAHASIA / f"suara-{args.pemilih}.json").write_text(json.dumps({"kandidat": args.kandidat, "garam": garam}))
    print(f"{LABEL[args.pemilih]} memberikan suara tertutup")


def buka(args):
    r = json.loads((RAHASIA / f"suara-{args.pemilih}.json").read_text())
    kirim_sebagai(args.pemilih, "PemungutanSuara", "buka(uint8,bytes32)", r["kandidat"], r["garam"])
    print(f"{LABEL[args.pemilih]} membuka suaranya")


def hasil(args):
    n = angka(panggil(kontrak("PemungutanSuara"), "jumlahKandidat()(uint8)"))
    masuk = sum(panggil(kontrak("PemungutanSuara"), "komitmen(address)(bytes32)", alamat_akun(p)) != "0x" + "00" * 32
                for p in PEMILIH)
    dibuka = sum(panggil(kontrak("PemungutanSuara"), "sudahDibuka(address)(bool)", alamat_akun(p)) == "true"
                 for p in PEMILIH)
    print(f"Suara masuk {masuk}, sudah dibuka {dibuka}, belum atau tidak dibuka {masuk - dibuka}")
    for k in range(1, n + 1):
        print(f"  kandidat {k}: {angka(panggil(kontrak('PemungutanSuara'), 'perolehan(uint8)(uint256)', k))} suara")


def bukti(args):
    """Peragaan risiko: pemilih menyerahkan garamnya, dan siapa pun bisa memastikan pilihannya."""
    r = json.loads((RAHASIA / f"suara-{args.pemilih}.json").read_text())
    tercatat = panggil(kontrak("PemungutanSuara"), "komitmen(address)(bytes32)", alamat_akun(args.pemilih))
    cocok = komitmen_suara(r["kandidat"], r["garam"], alamat_akun(args.pemilih)) == tercatat
    print(f"Dengan garam milik {LABEL[args.pemilih]}, pihak lain memastikan: memilih kandidat {r['kandidat']} -> "
          f"{'TERBUKTI' if cocok else 'tidak cocok'}")


def lacak(args):
    """Peragaan risiko: setelah dibuka, pilihan setiap alamat terbaca oleh siapa pun."""
    topik = cast("keccak", "SuaraDibuka(address,uint8)", rpc=False)
    print("Pilihan yang terbaca dari blockchain:")
    for entri in json.loads(cast("logs", "--address", kontrak("PemungutanSuara"), "--from-block", "0", "--json")):
        if entri["topics"][0] == topik:
            print(f"  {label('0x' + entri['topics'][1][-40:])} ({'0x' + entri['topics'][1][-40:][:8]}...) "
                  f"memilih kandidat {int(entri['data'], 16)}")


p = argparse.ArgumentParser(description="Pemungutan suara commit-reveal")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("mulai")
s.add_argument("kandidat", type=int)
s.add_argument("--hari-pilih", type=int, default=1)
s.add_argument("--hari-buka", type=int, default=1)
s.set_defaults(fungsi=mulai)
s = sub.add_parser("pilih")
s.add_argument("pemilih", choices=PEMILIH)
s.add_argument("kandidat", type=int)
s.set_defaults(fungsi=pilih)
for nama, fungsi in (("buka", buka), ("bukti", bukti)):
    s = sub.add_parser(nama)
    s.add_argument("pemilih", choices=PEMILIH)
    s.set_defaults(fungsi=fungsi)
for nama, fungsi in (("hasil", hasil), ("lacak", lacak)):
    sub.add_parser(nama).set_defaults(fungsi=fungsi)

args = p.parse_args()
args.fungsi(args)
