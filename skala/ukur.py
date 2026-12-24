"""Bab 24.3 - Mengukur throughput dan latensi di rantai A (Anvil di port 8545).

  python skala/ukur.py teori
  python skala/ukur.py uji --jumlah 60 --blok 0                        # satu blok per transaksi (bawaan Anvil)
  python skala/ukur.py uji --jumlah 60 --blok 2                        # blok setiap 2 detik
  python skala/ukur.py uji --jumlah 60 --blok 2 --batas-gas 300000     # blok kecil: antrean terbentuk
  python skala/ukur.py uji --jumlah 640 --blok 2 --batas-gas 300000 --batch 64  # rollup di blok yang sama kecilnya

Membutuhkan kontrak dari `python skala/rollup.py siapkan`. Setelah selesai, Anvil dikembalikan ke mode bawaannya."""
import argparse
import secrets
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skala.umum import ALAMAT_AKUN, KAMPUS, cast_di, kontrak, rpc  # noqa: E402

BATAS_GAS_BAWAAN = 30_000_000


def atur_penambangan(detik_blok, batas_gas):
    rpc("A", "evm_setBlockGasLimit", hex(batas_gas))
    if detik_blok:
        rpc("A", "evm_setAutomine", False)
        rpc("A", "evm_setIntervalMining", detik_blok)
    else:
        rpc("A", "evm_setIntervalMining", 0)
        rpc("A", "evm_setAutomine", True)


def gas_satu_catat():
    alamat = kontrak("A", "CatatanBergaram")
    data = cast_di(None, "sig", "catat(bytes32)") + secrets.token_hex(32)
    return int(rpc("A", "eth_estimateGas", {"from": ALAMAT_AKUN[KAMPUS], "to": alamat, "data": data}), 16)


def teori(_args):
    batas = int(rpc("A", "eth_getBlockByNumber", "latest", False)["gasLimit"], 16)
    gas = gas_satu_catat()
    print(f"Batas gas per blok: {batas:,}")
    print(f"Gas satu transaksi catat(): {gas:,}  ->  paling banyak {batas // gas:,} transaksi per blok")
    for detik in (1, 2, 12):
        print(f"  blok setiap {detik:>2} detik: throughput maksimum {batas // gas / detik:,.0f} transaksi per detik")


def transaksi(jumlah, batch):
    """Data transaksi yang akan dikirim: satu ijazah per transaksi, atau `batch` ijazah per transaksi rollup."""
    if not batch:
        alamat, selektor = kontrak("A", "CatatanBergaram"), cast_di(None, "sig", "catat(bytes32)")
        return [(alamat, selektor + secrets.token_hex(32), 1) for _ in range(jumlah)]
    alamat = kontrak("A", "RollupIjazah")
    hasil = []
    for _ in range(jumlah // batch):  # akar sembarang: ini hanya mengukur kapasitas, bukan keabsahan
        daun = "[" + ",".join("0x" + secrets.token_hex(32) for _ in range(batch)) + "]"
        hasil.append((alamat, cast_di(None, "calldata", "ajukan(bytes32,bytes32[])", "0x" + secrets.token_hex(32), daun),
                      batch))
    return hasil


def uji(args):
    daftar = transaksi(args.jumlah, args.batch)
    atur_penambangan(args.blok, args.batas_gas)
    try:
        terkirim = {}
        mulai = time.monotonic()
        for alamat, data, isi in daftar:
            hash_tx = rpc("A", "eth_sendTransaction", {"from": ALAMAT_AKUN[KAMPUS], "to": alamat, "data": data})
            terkirim[hash_tx] = (time.monotonic(), isi)
        selesai = {}
        while len(selesai) < len(terkirim):
            for hash_tx in [h for h in terkirim if h not in selesai]:
                struk = rpc("A", "eth_getTransactionReceipt", hash_tx)
                if struk:
                    selesai[hash_tx] = (time.monotonic(), int(struk["blockNumber"], 16), struk["status"] == "0x1")
            time.sleep(0.02)
    finally:
        atur_penambangan(0, BATAS_GAS_BAWAAN)
    latensi = [selesai[h][0] - terkirim[h][0] for h in terkirim]
    durasi = max(t for t, _, _ in selesai.values()) - mulai
    blok = {b for _, b, _ in selesai.values()}
    gagal = sum(not ok for _, _, ok in selesai.values())
    ijazah = sum(isi for _, isi in terkirim.values())
    mode = "satu blok per transaksi" if not args.blok else f"blok setiap {args.blok} detik"
    print(f"{len(terkirim)} transaksi ({ijazah} ijazah), {mode}, batas gas {args.batas_gas:,} per blok")
    print(f"  masuk ke {len(blok)} blok, rata-rata {len(terkirim) / len(blok):.1f} transaksi per blok, {gagal} gagal")
    print(f"  latensi  : median {statistics.median(latensi):.2f} s, maksimum {max(latensi):.2f} s")
    print(f"  throughput: {len(terkirim) / durasi:.1f} transaksi/detik = {ijazah / durasi:.1f} ijazah/detik "
          f"(selesai dalam {durasi:.1f} s)")


p = argparse.ArgumentParser(description="Mengukur throughput dan latensi")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("teori").set_defaults(fungsi=teori)
s = sub.add_parser("uji")
s.add_argument("--jumlah", type=int, default=60, help="jumlah ijazah")
s.add_argument("--blok", type=int, default=0, help="detik per blok; 0 = satu blok per transaksi")
s.add_argument("--batas-gas", type=int, default=BATAS_GAS_BAWAAN)
s.add_argument("--batch", type=int, default=0, help="ijazah per transaksi rollup; 0 = tanpa rollup")
s.set_defaults(fungsi=uji)

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
