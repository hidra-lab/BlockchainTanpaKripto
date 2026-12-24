"""Bab 26 - Menerbitkan, menunjukkan, memeriksa, dan mencabut kredensial terverifikasi.

  python kredensial/vc.py siapkan
  python kredensial/vc.py terbitkan ani --nama "Ani Lestari" --nim 2026150042 --mitra "PT Contoh" --nilai A
  python kredensial/vc.py tunjukkan ani 0 --buka nama,mitra --untuk hrd-pt-maju --nonce 81723
  python kredensial/vc.py verifikasi kredensial/presentasi/ani-0.json --untuk hrd-pt-maju --nonce 81723
  python kredensial/vc.py cabut 0          # atau: tangguhkan 0, pulihkan 0

Peran: kampus (penerbit, akun 0), ani dan budi (pemegang, akun 1 dan 2), penyusup (akun 9)."""
import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kredensial.inti import (alamat_dari_did, buat_pengungkapan, buka_pengungkapan, did_dari_alamat,  # noqa: E402
                             klaim_terbuka, pesan_pemegang, pesan_penerbit, susun_kredensial)
from rantai_cast import AKAR, KUNCI_ANVIL  # noqa: E402
from skala.umum import cast_di, nama_galat, pastikan_hidup  # noqa: E402

CHAIN_ID = 31337
FOLDER = AKAR / "kredensial"
ALAMAT = FOLDER / "alamat.json"
DOMPET = FOLDER / "dompet"  # di dunia nyata: aplikasi dompet di ponsel pemegang
PRESENTASI = FOLDER / "presentasi"
TEPERCAYA = AKAR / "data" / "kredensial" / "penerbit-tepercaya.json"
AKUN = {"kampus": 0, "ani": 1, "budi": 2, "penyusup": 9}
TUJUAN = {"revocation": 0, "suspension": 1}


def alamat(siapa):
    return cast_di(None, "wallet", "address", KUNCI_ANVIL[AKUN[siapa]])


def tanda_tangan(siapa, pesan):
    return cast_di(None, "wallet", "sign", "--private-key", KUNCI_ANVIL[AKUN[siapa]], pesan)


def tanda_tangan_sah(alamat_penanda, pesan, tanda):
    hasil = subprocess.run(["cast", "wallet", "verify", "--address", alamat_penanda, pesan, tanda],
                           capture_output=True, text=True)
    return hasil.returncode == 0


def daftar_status():
    pastikan_hidup("A")
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    if "DaftarStatus" not in semua or cast_di("A", "code", semua["DaftarStatus"]) == "0x":
        sys.exit("Kontrak DaftarStatus belum dipasang di Anvil ini. Jalankan 'python kredensial/vc.py siapkan' lebih dulu.")
    return semua["DaftarStatus"]


def siapkan(_args):
    pastikan_hidup("A")
    hasil = subprocess.run(["forge", "create", "src/DaftarStatus.sol:DaftarStatus", "--rpc-url", "http://127.0.0.1:8545",
                            "--private-key", KUNCI_ANVIL[0], "--broadcast"], cwd=AKAR / "kontrak", capture_output=True, text=True)
    baris = [b for b in hasil.stdout.splitlines() if b.startswith("Deployed to:")]
    if hasil.returncode != 0 or not baris:
        sys.exit(hasil.stderr.strip() or hasil.stdout.strip())
    ALAMAT.write_text(json.dumps({"DaftarStatus": baris[0].split()[-1]}, indent=1))
    print(f"DaftarStatus terpasang di {baris[0].split()[-1]}")
    print(f"Penerbit tepercaya menurut pemeriksa: {', '.join(json.loads(TEPERCAYA.read_text()).values())}")


def terbitkan(args):
    DOMPET.mkdir(parents=True, exist_ok=True)
    nomor_berkas = FOLDER / "nomor-terakhir.txt"
    indeks = int(nomor_berkas.read_text()) + 1 if nomor_berkas.exists() else 0
    penerbit = did_dari_alamat(CHAIN_ID, alamat(args.oleh))
    status = {"type": "BitstringStatusListEntry", "statusPurpose": "revocation", "statusListIndex": str(indeks),
              "statusListCredential": f"eip155:{CHAIN_ID}:{daftar_status()}"}
    klaim = {"nama": args.nama, "nim": args.nim, "program": "Magang Bersertifikat", "mitra": args.mitra,
             "nilai": args.nilai, "periode": args.periode}
    kredensial, pengungkapan = susun_kredensial(penerbit, did_dari_alamat(CHAIN_ID, alamat(args.pemegang)),
                                                "SertifikatMagang", klaim, status,
                                                datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    kredensial["proof"] = {"type": "EthereumPersonalSignature-Eksperimen", "verificationMethod": penerbit,
                           "proofValue": tanda_tangan(args.oleh, pesan_penerbit(kredensial))}
    nomor_berkas.write_text(str(indeks))
    (DOMPET / f"{args.pemegang}-{indeks}.json").write_text(
        json.dumps({"kredensial": kredensial, "pengungkapan": pengungkapan}, indent=1, ensure_ascii=False))
    print(f"Kredensial {indeks} diterbitkan {args.oleh} untuk {args.pemegang}: {len(pengungkapan)} klaim, "
          f"semuanya hanya berupa hash di kredensial")
    print(f"  disimpan di dompet: {(DOMPET / f'{args.pemegang}-{indeks}.json').relative_to(AKAR)}")


def tunjukkan(args):
    berkas = DOMPET / f"{args.pemegang}-{args.indeks}.json"
    if not berkas.exists():
        sys.exit(f"Dompet {args.pemegang} tidak berisi kredensial {args.indeks} ({berkas.relative_to(AKAR)} tidak ada)")
    isi = json.loads(berkas.read_text())
    buka = set(args.buka.split(","))
    dipilih = [p for p in isi["pengungkapan"] if buka_pengungkapan(p)[0] in buka]
    if args.palsukan:  # peragaan: pemegang mengganti satu nilai yang sudah ditandatangani penerbit
        nama, nilai = args.palsukan.split("=", 1)
        dipilih = [p for p in dipilih if buka_pengungkapan(p)[0] != nama] + [buat_pengungkapan(nama, nilai)]
    pesan = pesan_pemegang(isi["kredensial"], dipilih, args.untuk, args.nonce)
    presentasi = {"kredensial": isi["kredensial"], "pengungkapan": dipilih,
                  "pengikat": {"aud": args.untuk, "nonce": args.nonce, "tanda_tangan": tanda_tangan(args.pemegang, pesan)}}
    PRESENTASI.mkdir(parents=True, exist_ok=True)
    tujuan = PRESENTASI / f"{args.pemegang}-{args.indeks}.json"
    tujuan.write_text(json.dumps(presentasi, indent=1, ensure_ascii=False))
    print(f"Presentasi untuk {args.untuk}: membuka {', '.join(sorted(buka_pengungkapan(p)[0] for p in dipilih))}; "
          f"{len(isi['pengungkapan']) - len(dipilih)} klaim lain tetap tersembunyi")
    print(f"  {tujuan.relative_to(AKAR)}")


def verifikasi(args):
    if not Path(args.berkas).exists():
        sys.exit(f"Berkas presentasi {args.berkas} tidak ada. Buat dulu dengan perintah 'tunjukkan'.")
    p = json.loads(Path(args.berkas).read_text())
    k, gagal = p["kredensial"], 0

    def lapor(sehat, pesan):
        nonlocal gagal
        print(f"  {'OK' if sehat else 'GAGAL':6} {pesan}")
        gagal += not sehat

    tepercaya = json.loads(TEPERCAYA.read_text())
    lapor(k["issuer"] in tepercaya, f"penerbit {tepercaya.get(k['issuer'], k['issuer'])} "
          + ("ada di daftar penerbit tepercaya" if k["issuer"] in tepercaya else "TIDAK ada di daftar penerbit tepercaya"))
    lapor(tanda_tangan_sah(alamat_dari_did(k["issuer"]), pesan_penerbit(k), k["proof"]["proofValue"]),
          "tanda tangan penerbit atas kredensial")
    try:
        klaim = klaim_terbuka(k, p["pengungkapan"])
        lapor(True, f"{len(klaim)} pengungkapan cocok dengan hash yang ditandatangani penerbit")
    except ValueError as galat:
        klaim = {}
        lapor(False, str(galat))
    ikat = p["pengikat"]
    lapor(ikat["aud"] == args.untuk and ikat["nonce"] == args.nonce,
          f"presentasi dibuat untuk {ikat['aud']} dengan nonce {ikat['nonce']}")
    lapor(tanda_tangan_sah(alamat_dari_did(k["credentialSubject"]["id"]),
                           pesan_pemegang(k, p["pengungkapan"], ikat["aud"], ikat["nonce"]), ikat["tanda_tangan"]),
          "tanda tangan pemegang (pengikat kunci)")
    status = k["credentialStatus"]
    kontrak = status["statusListCredential"].rsplit(":", 1)[-1]
    for nama, tujuan in TUJUAN.items():
        aktif = cast_di("A", "call", kontrak, "status(address,uint8,uint256)(bool)", alamat_dari_did(k["issuer"]),
                        str(tujuan), status["statusListIndex"]) == "true"
        lapor(not aktif, f"status {nama} untuk indeks {status['statusListIndex']}: {'DIKENAKAN' if aktif else 'tidak'}")
    print("  klaim terbuka: " + ", ".join(f"{n}={v}" for n, v in klaim.items()))
    print("DITERIMA" if gagal == 0 else f"DITOLAK ({gagal} pemeriksaan gagal)")
    sys.exit(1 if gagal else 0)


def ubah_status(tujuan, aktif):
    def jalankan(args):
        try:
            cast_di("A", "send", daftar_status(), "atur(uint8,uint256,bool)", str(TUJUAN[tujuan]), str(args.indeks),
                    str(aktif).lower(), "--private-key", KUNCI_ANVIL[AKUN[args.oleh]])
        except RuntimeError as galat:
            sys.exit(f"DITOLAK: {nama_galat('DaftarStatus', str(galat))}")
        print(f"{args.oleh}: {tujuan} untuk kredensial {args.indeks} {'dikenakan' if aktif else 'dicabut kembali'}")
    return jalankan


p = argparse.ArgumentParser(description="Kredensial terverifikasi untuk sertifikat magang")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
s = sub.add_parser("terbitkan")
s.add_argument("pemegang", choices=["ani", "budi"])
s.add_argument("--oleh", default="kampus", choices=list(AKUN))
s.add_argument("--nama", required=True)
s.add_argument("--nim", required=True)
s.add_argument("--mitra", required=True)
s.add_argument("--nilai", required=True)
s.add_argument("--periode", default="Februari-Juni 2026")
s.set_defaults(fungsi=terbitkan)
s = sub.add_parser("tunjukkan")
s.add_argument("pemegang", choices=["ani", "budi"])
s.add_argument("indeks", type=int)
s.add_argument("--buka", required=True, help="nama klaim yang dibuka, dipisah koma")
s.add_argument("--untuk", required=True)
s.add_argument("--nonce", required=True)
s.add_argument("--palsukan", help="peragaan: ganti nilai satu klaim, misalnya nilai=A")
s.set_defaults(fungsi=tunjukkan)
s = sub.add_parser("verifikasi")
s.add_argument("berkas")
s.add_argument("--untuk", required=True)
s.add_argument("--nonce", required=True)
s.set_defaults(fungsi=verifikasi)
for nama, tujuan, aktif in (("cabut", "revocation", True), ("tangguhkan", "suspension", True),
                            ("pulihkan", "suspension", False), ("batal-cabut", "revocation", False)):
    s = sub.add_parser(nama)
    s.add_argument("indeks", type=int)
    s.add_argument("--oleh", default="kampus", choices=list(AKUN))
    s.set_defaults(fungsi=ubah_status(tujuan, aktif))

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
