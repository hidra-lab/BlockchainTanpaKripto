"""Bab 24.1 - Rollup optimistik untuk sidik ijazah di rantai A.

  python skala/rollup.py siapkan
  python skala/rollup.py satuan --jumlah 64          # pembanding: 64 transaksi, satu ijazah per transaksi
  python skala/rollup.py ajukan --jumlah 64          # satu transaksi berisi 64 ijazah
  python skala/rollup.py ajukan --jumlah 64 --curang # operator menyelipkan ijazah palsu ke dalam akar
  python skala/rollup.py periksa                     # penjaga: hitung ulang setiap batch, sanggah bila curang
  python skala/rollup.py majukan 3600                # memajukan waktu Anvil (khusus peragaan)
  python skala/rollup.py verifikasi 0 IJZ-2026-0007"""
import argparse
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pendidikan.merkle import akar_dari, bangun, bukti, hx  # noqa: E402
from privasi.umum import sidik  # noqa: E402
from rantai_cast import AKAR  # noqa: E402
from skala.umum import ALAMAT_AKUN, KAMPUS, cast_di, kirim_di, kontrak, pasang, rpc, tunggu_struk  # noqa: E402

DATA = AKAR / "skala" / "batch"  # data batch milik operator; daunnya juga ada di data transaksi
MASA_SANGGAH = 3600  # detik
TANDA_AJUKAN = "ajukan(bytes32,bytes32[])"


def ijazah_fiktif(nomor_awal, jumlah):
    """Ijazah contoh; yang masuk rantai hanya sidik bergaramnya."""
    hasil = []
    for i in range(nomor_awal, nomor_awal + jumlah):
        data = {"nomor": f"IJZ-2026-{i:04d}", "nim": f"2026{150000 + i}", "prodi": "Informatika",
                "garam": "0x" + secrets.token_hex(32)}
        hasil.append({"nomor": data["nomor"], "sidik": sidik(data)})
    return hasil


def jumlah_ijazah_tercatat():
    return sum(len(json.loads(f.read_text())["ijazah"]) for f in DATA.glob("batch-*.json"))


def siapkan(_args):
    print(f"RollupIjazah terpasang di {pasang('A', 'RollupIjazah', MASA_SANGGAH)} (masa sanggah {MASA_SANGGAH} detik)")
    print(f"CatatanBergaram terpasang di {pasang('A', 'CatatanBergaram')} (pembanding: satu ijazah per transaksi)")


def satuan(args):
    alamat = kontrak("A", "CatatanBergaram")
    selektor = cast_di(None, "sig", "catat(bytes32)")
    total = 0
    for item in ijazah_fiktif(9000, args.jumlah):
        hash_tx = rpc("A", "eth_sendTransaction", {"from": ALAMAT_AKUN[KAMPUS], "to": alamat,
                                                   "data": selektor + item["sidik"][2:]})
        total += int(tunggu_struk("A", hash_tx)["gasUsed"], 16)
    print(f"{args.jumlah} transaksi, satu ijazah per transaksi: total {total:,} gas, {total // args.jumlah:,} gas per ijazah")


def ajukan(args):
    DATA.mkdir(parents=True, exist_ok=True)
    ijazah = ijazah_fiktif(jumlah_ijazah_tercatat() + 1, args.jumlah)
    daun = [bytes.fromhex(i["sidik"][2:]) for i in ijazah]
    akar = bangun(daun)[-1][0]
    if args.curang:  # akar dihitung dari daftar yang SATU daunnya diganti ijazah palsu; data yang dikirim tetap asli
        palsu = ijazah_fiktif(9999, 1)[0]
        akar = bangun([bytes.fromhex(palsu["sidik"][2:])] + daun[1:])[-1][0]
        print(f"(operator curang: akar memuat {palsu['nomor']} {palsu['sidik'][:18]}... sebagai pengganti {ijazah[0]['nomor']})")
    daftar = "[" + ",".join(i["sidik"] for i in ijazah) + "]"
    struk = kirim_di("A", KAMPUS, "RollupIjazah", TANDA_AJUKAN, hx(akar), daftar)
    nomor = int(cast_di("A", "call", kontrak("A", "RollupIjazah"), "jumlahBatch()(uint256)")) - 1
    (DATA / f"batch-{nomor}.json").write_text(json.dumps({"akar": hx(akar), "ijazah": ijazah}, indent=1))
    gas = int(struk["gasUsed"], 16)
    print(f"Batch {nomor}: {args.jumlah} ijazah dalam 1 transaksi, {gas:,} gas, {gas // args.jumlah:,} gas per ijazah")
    print(f"  akar diklaim : {hx(akar)}")
    print(f"  data daun di transaksi: {len(daun) * 32:,} bita, terbuka bagi siapa pun yang ingin memeriksa")


def periksa(_args):
    """Yang dilakukan penjaga (watcher): siapa pun bisa menjalankannya, cukup dengan akses baca ke rantai A."""
    alamat = kontrak("A", "RollupIjazah")
    topik = cast_di(None, "keccak", "BatchDiajukan(uint256,bytes32,uint32)")
    log = json.loads(cast_di("A", "logs", "--address", alamat, "--from-block", "0", "--json", topik))
    for entri in log:
        nomor = int(entri["topics"][1], 16)
        masukan = cast_di("A", "tx", entri["transactionHash"], "input")
        akar_klaim, daftar = cast_di(None, "decode-calldata", TANDA_AJUKAN, masukan).splitlines()
        daun = [bytes.fromhex(d.strip()[2:]) for d in daftar.strip("[]").split(",")]
        akar_hitung = hx(bangun(daun)[-1][0])
        status = cast_di("A", "call", alamat, "batch(uint256)(bytes32,bytes32,uint64,uint32,bool)", str(nomor))
        dibatalkan = status.splitlines()[-1] == "true"
        if dibatalkan:
            print(f"Batch {nomor}: sudah dibatalkan")
        elif akar_hitung == akar_klaim:
            final = cast_di("A", "call", alamat, "sudahFinal(uint256)(bool)", str(nomor)) == "true"
            print(f"Batch {nomor}: {len(daun)} daun, akar cocok ({'final' if final else 'menunggu masa sanggah'})")
        else:
            print(f"Batch {nomor}: {len(daun)} daun, AKAR TIDAK COCOK")
            print(f"  diklaim : {akar_klaim}")
            print(f"  dihitung: {akar_hitung}")
            struk = kirim_di("A", 9, "RollupIjazah", "sanggah(uint256,bytes32[])", nomor, daftar.strip())
            print(f"  sanggahan dikirim dari akun 9: batch dibatalkan, {int(struk['gasUsed'], 16):,} gas")


def majukan(args):
    rpc("A", "evm_increaseTime", args.detik)
    rpc("A", "evm_mine")
    print(f"Waktu rantai A dimajukan {args.detik} detik")


def verifikasi(args):
    berkas = DATA / f"batch-{args.batch}.json"
    if not berkas.exists():
        sys.exit(f"Tidak ada data batch {args.batch} di {berkas.relative_to(AKAR)}")
    ijazah = json.loads(berkas.read_text())["ijazah"]
    cocok = [i for i, item in enumerate(ijazah) if item["nomor"] == args.nomor]
    if not cocok:
        sys.exit(f"{args.nomor} tidak ada di batch {args.batch}")
    tingkat = bangun([bytes.fromhex(i["sidik"][2:]) for i in ijazah])
    jalur = bukti(tingkat, cocok[0])
    daun = ijazah[cocok[0]]["sidik"]
    assert akar_dari(bytes.fromhex(daun[2:]), jalur) == tingkat[-1][0]
    sah = cast_di("A", "call", kontrak("A", "RollupIjazah"), "verifikasi(uint256,bytes32,bytes32[])(bool)",
                  str(args.batch), daun, "[" + ",".join(hx(b) for b in jalur) + "]")
    print(f"{args.nomor} di batch {args.batch}: bukti {len(jalur)} simpul, "
          f"{'SAH' if sah == 'true' else 'BELUM SAH (batch belum final atau dibatalkan)'}")


p = argparse.ArgumentParser(description="Rollup optimistik untuk sidik ijazah")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("siapkan").set_defaults(fungsi=siapkan)
sub.add_parser("periksa").set_defaults(fungsi=periksa)
s = sub.add_parser("satuan")
s.add_argument("--jumlah", type=int, default=64)
s.set_defaults(fungsi=satuan)
s = sub.add_parser("ajukan")
s.add_argument("--jumlah", type=int, default=64)
s.add_argument("--curang", action="store_true")
s.set_defaults(fungsi=ajukan)
s = sub.add_parser("majukan")
s.add_argument("detik", type=int)
s.set_defaults(fungsi=majukan)
s = sub.add_parser("verifikasi")
s.add_argument("batch", type=int)
s.add_argument("nomor")
s.set_defaults(fungsi=verifikasi)

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
