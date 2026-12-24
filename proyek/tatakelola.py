"""Bab 25.3 - Menjalankan tata kelola konsorsium sertifikat magang.

  python proyek/tatakelola.py siapkan
  python proyek/tatakelola.py usul-penerbit kampus-a kampus-a
  python proyek/tatakelola.py pilih kampus-b 0 setuju
  python proyek/tatakelola.py laksanakan kampus-a 0
  python proyek/tatakelola.py majukan 86400
  python proyek/tatakelola.py usul-anggota kementerian industri "PT Mitra Industri"
  python proyek/tatakelola.py catat kampus-a "sertifikat magang contoh"
  python proyek/tatakelola.py status

Peran: kampus-a, kampus-b, kementerian (anggota awal), industri, penyusup."""
import argparse
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from privasi.umum import sidik  # noqa: E402
from proyek.umum import PERAN, cast_di, hash_piagam, kirim, kontrak, nama_peran, panggil, pasang, rpc  # noqa: E402

MASA_TUNDA = 86400  # 1 hari
MASA_BERLAKU = 7 * 86400  # 7 hari
STATUS = ["Terbuka", "Disetujui", "Ditolak", "Dilaksanakan", "Kedaluwarsa"]
ANGGOTA_AWAL = [("kampus-a", "Kampus A"), ("kampus-b", "Kampus B"), ("kementerian", "Kementerian")]


def siapkan(_args):
    akun = "[" + ",".join(PERAN[p][1] for p, _ in ANGGOTA_AWAL) + "]"
    nama = "[" + ",".join(f'"{n}"' for _, n in ANGGOTA_AWAL) + "]"
    alamat, gas = pasang("KonsorsiumTataKelola", akun, nama, hash_piagam(), MASA_TUNDA, MASA_BERLAKU)
    print(f"KonsorsiumTataKelola terpasang di {alamat} ({gas:,} gas)")
    alamat_r, gas_r = pasang("RegistriPenerbit", alamat)
    print(f"RegistriPenerbit terpasang di {alamat_r} ({gas_r:,} gas), dikendalikan konsorsium")
    print(f"Anggota awal: {', '.join(n for _, n in ANGGOTA_AWAL)}; masa tunda 1 hari; usulan berlaku 7 hari")


def usul(siapa, sasaran, data, keterangan):
    struk = kirim(siapa, "KonsorsiumTataKelola", "usulkan(address,bytes,string)", kontrak(sasaran), data, keterangan)
    nomor = int(struk["logs"][0]["topics"][1], 16)
    print(f"Usulan {nomor} dibuat oleh {siapa}: {keterangan} (otomatis didukung pengusul)")


def usul_penerbit(args):
    data = cast_di(None, "calldata", "tambahPenerbit(address)", PERAN[args.akun][1])
    usul(args.oleh, "RegistriPenerbit", data, f"jadikan {args.akun} penerbit sertifikat")


def usul_anggota(args):
    data = cast_di(None, "calldata", "tambahAnggota(address,string)", PERAN[args.akun][1], args.nama)
    usul(args.oleh, "KonsorsiumTataKelola", data, f"terima {args.nama} sebagai anggota")


def usul_piagam(args):
    data = cast_di(None, "calldata", "gantiPiagam(bytes32)", hash_piagam())
    usul(args.oleh, "KonsorsiumTataKelola", data, "berlakukan piagam sesuai berkas data/proyek/piagam.md")


def pilih(args):
    kirim(args.siapa, "KonsorsiumTataKelola", "pilih(uint256,bool)", args.id, str(args.pilihan == "setuju").lower())
    print(f"{args.siapa} memilih {args.pilihan} untuk usulan {args.id}: status kini {status_usulan(args.id)}")


def laksanakan(args):
    kirim(args.siapa, "KonsorsiumTataKelola", "laksanakan(uint256)", args.id)
    print(f"Usulan {args.id} dilaksanakan oleh {args.siapa}")


def mundur(args):
    kirim(args.siapa, "KonsorsiumTataKelola", "mundur()")
    print(f"{args.siapa} mundur dari konsorsium")


def majukan(args):
    rpc("A", "evm_increaseTime", args.detik)
    rpc("A", "evm_mine")
    print(f"Waktu rantai dimajukan {args.detik} detik")


def catat(args):
    s = sidik({"sertifikat": args.teks, "garam": "0x" + secrets.token_hex(32)})
    kirim(args.siapa, "RegistriPenerbit", "catat(bytes32)", s)
    print(f"{args.siapa} mencatat sertifikat {s[:18]}...")


def status_usulan(nomor):
    return STATUS[int(panggil("KonsorsiumTataKelola", "status(uint256)(uint8)", nomor))]


def status(_args):
    n = int(panggil("KonsorsiumTataKelola", "jumlahAnggota()(uint256)"))
    anggota = [panggil("KonsorsiumTataKelola", "anggota(uint256)(address)", i) for i in range(n)]
    print(f"Anggota ({n}): {', '.join(nama_peran(a) for a in anggota)}")
    print(f"Kuorum: {panggil('KonsorsiumTataKelola', 'kuorum()(uint256)')} dari {n}; "
          f"piagam versi {panggil('KonsorsiumTataKelola', 'versiPiagam()(uint256)')}")
    penerbit = [p for p in PERAN if panggil("RegistriPenerbit", "penerbit(address)(bool)", PERAN[p][1]) == "true"]
    print(f"Penerbit aktif: {', '.join(penerbit) or '(belum ada)'}")
    for i in range(int(panggil("KonsorsiumTataKelola", "jumlahUsulan()(uint256)"))):
        u = panggil("KonsorsiumTataKelola", "usulan(uint256)((address,address,bytes,string,uint64,uint64,uint32,uint32,bool))", i)
        bagian = u.strip("()").split(", ")
        keterangan = ", ".join(bagian[3:-5]).strip('"')
        print(f"  usulan {i}: {status_usulan(i):12} setuju {bagian[-3]}, tolak {bagian[-2]}  {keterangan}")


p = argparse.ArgumentParser(description="Tata kelola konsorsium sertifikat magang")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
sub.add_parser("status").set_defaults(fungsi=status)
peran = list(PERAN)
s = sub.add_parser("usul-penerbit")
s.add_argument("oleh", choices=peran)
s.add_argument("akun", choices=peran)
s.set_defaults(fungsi=usul_penerbit)
s = sub.add_parser("usul-anggota")
s.add_argument("oleh", choices=peran)
s.add_argument("akun", choices=peran)
s.add_argument("nama")
s.set_defaults(fungsi=usul_anggota)
s = sub.add_parser("usul-piagam")
s.add_argument("oleh", choices=peran)
s.set_defaults(fungsi=usul_piagam)
s = sub.add_parser("pilih")
s.add_argument("siapa", choices=peran)
s.add_argument("id", type=int)
s.add_argument("pilihan", choices=["setuju", "tolak"])
s.set_defaults(fungsi=pilih)
s = sub.add_parser("laksanakan")
s.add_argument("siapa", choices=peran)
s.add_argument("id", type=int)
s.set_defaults(fungsi=laksanakan)
s = sub.add_parser("mundur")
s.add_argument("siapa", choices=peran)
s.set_defaults(fungsi=mundur)
s = sub.add_parser("majukan")
s.add_argument("detik", type=int)
s.set_defaults(fungsi=majukan)
s = sub.add_parser("catat")
s.add_argument("siapa", choices=peran)
s.add_argument("teks")
s.set_defaults(fungsi=catat)

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
