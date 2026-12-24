"""Bab 16.4 - Node oracle: membaca permintaan dari blockchain, mengambil data dari luar, lalu menjawab.

Satu kali jalan memproses semua permintaan yang belum dijawab node ini, lalu selesai.
Jalankan: python oracle/node_oracle.py --akun 3 [--bohong] [--sumber http://127.0.0.1:8090]"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import KUNCI_ANVIL, RPC, alamat, cast, kirim, panggil  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--akun", type=int, required=True, help="nomor akun Anvil node ini (3, 4, atau 5)")
p.add_argument("--bohong", action="store_true", help="meniru node curang yang memalsukan jawaban")
p.add_argument("--sumber", default="http://127.0.0.1:8090", help="alamat sumber data akreditasi")
arg = p.parse_args()

ORACLE = alamat()["OracleAkreditasi"]
saya = cast("wallet", "address", "--private-key", KUNCI_ANVIL[arg.akun], rpc=False)
print(f"Node oracle {saya[:10]}… ({'CURANG' if arg.bohong else 'jujur'})")

# 1. Cari event AkreditasiDiminta di blockchain
topik = cast("keccak", "AkreditasiDiminta(uint256,string)", rpc=False)
log = requests.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": "eth_getLogs",
                               "params": [{"address": ORACLE, "fromBlock": "0x0", "topics": [topik]}]}).json()["result"]

for ev in log:
    nomor = int(ev["topics"][1], 16)
    prodi = cast("abi-decode", "f()(string)", ev["data"], rpc=False).strip('"')
    selesai = panggil(ORACLE, "hasil(uint256)((string,bool,string,uint64))", nomor).split(", ")[1] == "true"
    sudah = panggil(ORACLE, "sudahMenjawab(uint256,address)(bool)", nomor, saya) == "true"
    if selesai or sudah:
        print(f"  permintaan #{nomor} ({prodi}): dilewati, {'sudah ditetapkan' if selesai else 'sudah dijawab'}")
        continue

    # 2. Ambil data dari luar blockchain
    data = requests.get(f"{arg.sumber}/akreditasi.json", timeout=10).json()[prodi]
    peringkat, berlaku = data["peringkat"], data["berlaku_sampai"]
    if arg.bohong:
        peringkat, berlaku = "Unggul", "2035-12-31"  # memalsukan data

    # 3. Kirim jawaban ke kontrak
    detik = int(datetime.fromisoformat(berlaku).replace(tzinfo=timezone.utc).timestamp())
    r = kirim(arg.akun, ORACLE, "jawab(uint256,string,uint64)", nomor, peringkat, detik)
    print(f"  permintaan #{nomor} ({prodi}): menjawab {peringkat}, berlaku sampai {berlaku} "
          f"(blok {int(r['blockNumber'], 16)}, gas {int(r['gasUsed'], 16):,})")
