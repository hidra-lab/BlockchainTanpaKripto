"""Bab 24.2 - Jembatan pengakuan kredit dari rantai kampus A ke rantai kampus B.

  python skala/jembatan.py siapkan
  python skala/jembatan.py kirim 2026150042 IF201 3 A        # kampus A mengirim kredit (rantai A)
  python skala/jembatan.py relai --relayer 3 4              # relayer menandatangani dan meneruskan ke rantai B
  python skala/jembatan.py relai --relayer 3                # hanya satu tanda tangan
  python skala/jembatan.py relai --relayer 3 4 --ulang 1    # mengirim ulang pesan nomor 1
  python skala/jembatan.py relai --relayer 3 4 --ubah-sks 6 # mengubah isi pesan setelah ditandatangani
  python skala/jembatan.py lihat 2026150042                 # kredit yang diakui kampus B"""
import argparse
import json
import re
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from privasi.umum import sidik  # noqa: E402
from rantai_cast import AKAR, KUNCI_ANVIL  # noqa: E402
from skala.umum import ALAMAT_AKUN, AMBANG, KAMPUS, RANTAI, RELAYER, cast_di, kirim_di, kontrak, pasang  # noqa: E402

GARAM = AKAR / "skala" / "rahasia"  # garam per mahasiswa, disimpan kampus A di luar rantai
TANDA_KIRIM = "KreditDikirim(uint256,uint256,bytes32,string,uint8,string)"
TIPE_PESAN = "(uint256,address,uint256,bytes32,string,uint8,string)"


def mahasiswa(nim):
    """Identitas mahasiswa di rantai: sidik bergaram (Bab 23), bukan NIM."""
    GARAM.mkdir(parents=True, exist_ok=True)
    berkas = GARAM / f"{nim}.txt"
    if not berkas.exists():
        berkas.write_text("0x" + secrets.token_hex(32))
    return sidik({"nim": nim, "garam": berkas.read_text().strip()})


def siapkan(_args):
    daftar = "[" + ",".join(ALAMAT_AKUN[r] for r in RELAYER) + "]"
    for nama in RANTAI:
        print(f"Rantai {nama} (chain id {RANTAI[nama][1]}): GerbangKredit di {pasang(nama, 'GerbangKredit', daftar, AMBANG)}")
    for asal, tujuan in (("A", "B"), ("B", "A")):
        kirim_di(tujuan, KAMPUS, "GerbangKredit", "daftarMitra(uint256,address)", RANTAI[asal][1], kontrak(asal, "GerbangKredit"))
    print(f"Relayer: akun {', '.join(map(str, RELAYER))}; ambang {AMBANG} dari {len(RELAYER)} tanda tangan")


def kirim(args):
    struk = kirim_di("A", KAMPUS, "GerbangKredit", "kirimKredit(uint256,bytes32,string,uint8,string)",
                     RANTAI["B"][1], mahasiswa(args.nim), args.kode, args.sks, args.nilai)
    nonce = int(struk["logs"][0]["topics"][1], 16)
    print(f"Rantai A, blok {int(struk['blockNumber'], 16)}: pesan {nonce} dikirim ke rantai B "
          f"({args.kode}, {args.sks} SKS, nilai {args.nilai})")


def pesan_dari_rantai_a():
    """Membaca semua event KreditDikirim dari rantai A."""
    gerbang_a = kontrak("A", "GerbangKredit")
    topik = cast_di(None, "keccak", TANDA_KIRIM)
    hasil = []
    for entri in json.loads(cast_di("A", "logs", "--address", gerbang_a, "--from-block", "0", "--json", topik)):
        _, kode, sks, nilai = cast_di(None, "decode-abi", "f()(uint256,string,uint8,string)", entri["data"]).splitlines()
        hasil.append({"chainAsal": RANTAI["A"][1], "gerbangAsal": gerbang_a, "nonce": int(entri["topics"][1], 16),
                      "mahasiswa": entri["topics"][2], "kodeMK": kode.strip('"'), "sks": int(sks), "nilai": nilai.strip('"')})
    return hasil


def tupel(p):
    return f"({p['chainAsal']},{p['gerbangAsal']},{p['nonce']},{p['mahasiswa']},{p['kodeMK']},{p['sks']},{p['nilai']})"


def relai(args):
    gerbang_b = kontrak("B", "GerbangKredit")
    diteruskan = 0
    for p in pesan_dari_rantai_a():
        if args.ulang is None and cast_di("B", "call", gerbang_b, "sudahDiproses(bytes32)(bool)",
                                         cast_di("B", "call", gerbang_b, f"idPesan({TIPE_PESAN})(bytes32)", tupel(p))) == "true":
            continue  # sudah diteruskan sebelumnya
        if args.ulang is not None and p["nonce"] != args.ulang:
            continue
        id_pesan = cast_di("B", "call", gerbang_b, f"idPesan({TIPE_PESAN})(bytes32)", tupel(p))
        tanda = sorted((ALAMAT_AKUN[r].lower(), cast_di(None, "wallet", "sign", "--private-key", KUNCI_ANVIL[r], id_pesan))
                       for r in args.relayer)  # kontrak meminta urutan naik menurut alamat penanda
        if args.ubah_sks is not None:
            print(f"(isi pesan {p['nonce']} diubah setelah ditandatangani: {p['sks']} SKS menjadi {args.ubah_sks} SKS)")
            p = {**p, "sks": args.ubah_sks}
        print(f"Pesan {p['nonce']}: {p['kodeMK']} {p['sks']} SKS, ditandatangani relayer {', '.join(map(str, args.relayer))}")
        struk = kirim_di("B", args.relayer[0], "GerbangKredit", f"terimaKredit({TIPE_PESAN},bytes[])", tupel(p),
                         "[" + ",".join(t for _, t in tanda) + "]")
        print(f"  diterima di rantai B, blok {int(struk['blockNumber'], 16)}, {int(struk['gasUsed'], 16):,} gas")
        diteruskan += 1
    if not diteruskan:
        print("Tidak ada pesan baru dari rantai A")


def lihat(args):
    gerbang_b = kontrak("B", "GerbangKredit")
    mhs = mahasiswa(args.nim)
    total = cast_di("B", "call", gerbang_b, "totalSks(bytes32)(uint256)", mhs)
    daftar = cast_di("B", "call", gerbang_b, "kreditDiakui(bytes32)((uint256,string,uint8,string)[])", mhs)
    print(f"Rantai B, mahasiswa {args.nim} (di rantai: {mhs[:18]}...): total {total} SKS diakui")
    for asal, kode, sks, nilai in re.findall(r'\((\d+)[^,]*, "([^"]*)", (\d+), "([^"]*)"\)', daftar):
        print(f"  {kode}: {sks} SKS, nilai {nilai}, dari rantai {asal}")


p = argparse.ArgumentParser(description="Jembatan pengakuan kredit antar-rantai kampus")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
s = sub.add_parser("kirim")
s.add_argument("nim")
s.add_argument("kode")
s.add_argument("sks", type=int)
s.add_argument("nilai")
s.set_defaults(fungsi=kirim)
s = sub.add_parser("relai")
s.add_argument("--relayer", type=int, nargs="+", default=[3, 4], choices=RELAYER + [9])
s.add_argument("--ulang", type=int, help="kirim ulang pesan bernomor ini walaupun sudah diproses")
s.add_argument("--ubah-sks", type=int, help="ubah jumlah SKS setelah pesan ditandatangani")
s.set_defaults(fungsi=relai)
s = sub.add_parser("lihat")
s.add_argument("nim")
s.set_defaults(fungsi=lihat)

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
