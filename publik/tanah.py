"""Bab 21.1 - Registri bidang tanah: pendaftaran, peralihan tiga pihak, blokir sengketa, dan pemeriksaan dokumen.

Jalankan dari folder proyek (Anvil berjalan, RegistriTanah terpasang):
  python publik/tanah.py daftar 32.04.01.02.00123 budi 240 data/publik/sertipikat-00123.json
  python publik/tanah.py ajukan budi 32.04.01.02.00123 citra data/publik/akta-jual-beli.json
  python publik/tanah.py terima citra 32.04.01.02.00123
  python publik/tanah.py sahkan 32.04.01.02.00123
  python publik/tanah.py lihat 32.04.01.02.00123
  python publik/tanah.py periksa 32.04.01.02.00123 data/publik/akta-jual-beli.json"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from publik.umum import alamat_akun, kirim_sebagai, kontrak, nama_dari_alamat, sidik_berkas  # noqa: E402
from rantai_cast import cast, panggil  # noqa: E402

PIHAK = ["instansi", "budi", "citra"]
EVENT = {  # tanda tangan event => (nama, tipe isi data yang tidak di-index)
    "BidangDidaftarkan(string,address,uint64,bytes32)": ("didaftarkan", "(string,uint64,bytes32)"),
    "PeralihanDiajukan(string,address,address,bytes32)": ("diajukan", "(string,bytes32)"),
    "PeralihanDiterima(string,address)": ("diterima pembeli", "(string)"),
    "HakBeralih(string,address,address,bytes32)": ("DISAHKAN", "(string,bytes32)"),
    "Diblokir(string,bytes32)": ("DIBLOKIR", "(string,bytes32)"),
    "BlokirDibuka(string)": ("blokir dibuka", "(string)"),
}
TOPIK = {cast("keccak", e, rpc=False): nilai for e, nilai in EVENT.items()}


def baca_bidang(nib):
    tipe = "bidang(string)((address,uint64,bytes32,bool,address,bytes32,bool))"
    keluaran = panggil(kontrak("RegistriTanah"), tipe, nib)
    nilai = re.sub(r" \[[^\]]*\]", "", keluaran).strip("()").split(", ")
    kunci = ["pemegang", "luas", "sidik", "diblokir", "calon", "sidik_akta", "diterima"]
    return dict(zip(kunci, nilai))


def daftar(args):
    kirim_sebagai("instansi", "RegistriTanah", "daftarBidang(string,address,uint64,bytes32)", args.nib,
                  alamat_akun(args.pemegang), args.luas, sidik_berkas(args.berkas))
    pemegang = nama_dari_alamat(alamat_akun(args.pemegang), PIHAK)
    print(f"Bidang {args.nib} ({args.luas} m2) didaftarkan atas nama {pemegang}")


def ajukan(args):
    kirim_sebagai(args.oleh, "RegistriTanah", "ajukanPeralihan(string,address,bytes32)", args.nib,
                  alamat_akun(args.pembeli), sidik_berkas(args.akta))
    print(f"{nama_dari_alamat(alamat_akun(args.oleh), PIHAK)} mengajukan peralihan {args.nib} kepada "
          f"{nama_dari_alamat(alamat_akun(args.pembeli), PIHAK)}; menunggu pembeli dan kantor")


def terima(args):
    kirim_sebagai(args.oleh, "RegistriTanah", "terimaPeralihan(string)", args.nib)
    oleh = nama_dari_alamat(alamat_akun(args.oleh), PIHAK)
    print(f"{oleh} menerima peralihan {args.nib}; menunggu pengesahan kantor")


def sahkan(args):
    kirim_sebagai("instansi", "RegistriTanah", "sahkanPeralihan(string)", args.nib)
    b = baca_bidang(args.nib)
    print(f"Kantor pertanahan mengesahkan peralihan {args.nib}. "
          f"Pemegang sekarang: {nama_dari_alamat(b['pemegang'], PIHAK)}")


def blokir(args):
    sidik = "0x" + hashlib.sha256(args.alasan.encode()).hexdigest()  # alasan lengkap disimpan di berkas perkara
    kirim_sebagai("instansi", "RegistriTanah", "blokir(string,bytes32)", args.nib, sidik)
    print(f"Bidang {args.nib} DIBLOKIR: {args.alasan}")


def buka_blokir(args):
    kirim_sebagai("instansi", "RegistriTanah", "bukaBlokir(string)", args.nib)
    print(f"Blokir bidang {args.nib} dibuka")


def lihat(args):
    b = baca_bidang(args.nib)
    print(f"Bidang {args.nib}: {b['luas']} m2, pemegang {nama_dari_alamat(b['pemegang'], PIHAK)}"
          f"{', DIBLOKIR' if b['diblokir'] == 'true' else ''}")
    print(f"  sidik jari dokumen hak : {b['sidik']}")
    print("  riwayat:")
    for entri in json.loads(cast("logs", "--address", kontrak("RegistriTanah"), "--from-block", "0", "--json")):
        jenis, tipe = TOPIK[entri["topics"][0]]
        isi = cast("decode-abi", f"f(){tipe}", entri["data"], rpc=False).splitlines()
        if isi[0].strip('"') != args.nib:
            continue
        pihak = [nama_dari_alamat("0x" + t[-40:], PIHAK) for t in entri["topics"][1:]]
        blok = json.loads(cast("block", entri["blockNumber"], "--json"))
        waktu = datetime.fromtimestamp(int(blok["timestamp"], 16), timezone.utc).strftime("%Y-%m-%d %H:%M")
        print(f"    {waktu}  {jenis:18} {' -> '.join(pihak)}")


def periksa(args):
    """Siapa pun bisa mencocokkan dokumen yang ditunjukkan kepadanya dengan catatan di blockchain."""
    b = baca_bidang(args.nib)
    cocok = sidik_berkas(args.berkas) == b["sidik"]
    hasil = "COCOK dengan dokumen hak yang berlaku" if cocok else "TIDAK COCOK, dokumen palsu atau sudah tidak berlaku"
    print(f"{args.berkas}: {hasil}")
    if not cocok:
        sys.exit(1)


p = argparse.ArgumentParser(description="Registri bidang tanah")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("daftar")
s.add_argument("nib")
s.add_argument("pemegang", choices=["budi", "citra"])
s.add_argument("luas", type=int)
s.add_argument("berkas")
s.set_defaults(fungsi=daftar)
s = sub.add_parser("ajukan")
s.add_argument("oleh", choices=["budi", "citra"])
s.add_argument("nib")
s.add_argument("pembeli", choices=["budi", "citra"])
s.add_argument("akta")
s.set_defaults(fungsi=ajukan)
s = sub.add_parser("terima")
s.add_argument("oleh", choices=["budi", "citra"])
s.add_argument("nib")
s.set_defaults(fungsi=terima)
for nama, fungsi in (("sahkan", sahkan), ("buka-blokir", buka_blokir), ("lihat", lihat)):
    s = sub.add_parser(nama)
    s.add_argument("nib")
    s.set_defaults(fungsi=fungsi)
s = sub.add_parser("blokir")
s.add_argument("nib")
s.add_argument("alasan")
s.set_defaults(fungsi=blokir)
s = sub.add_parser("periksa")
s.add_argument("nib")
s.add_argument("berkas")
s.set_defaults(fungsi=periksa)

args = p.parse_args()
args.fungsi(args)
