"""Bab 14.4 - Meringkas gas dari hasil `forge script BandingGas --broadcast`.
Anvil harus masih berjalan. Jalankan dari folder kontrak: python ringkas_gas.py"""
import json
from collections import defaultdict
from pathlib import Path

import requests

RPC = "http://127.0.0.1:8545"
data = json.loads(Path("broadcast/BandingGas.s.sol/31337/run-latest.json").read_text())

# Rencana transaksi dari skrip, dikenali lewat nonce: nonce -> nama kontrak dan fungsi
rencana = {}
for tx in data["transactions"]:
    fungsi = (tx["function"] or "deploy").split("(")[0]
    rencana[int(tx["transaction"]["nonce"], 16)] = f"{tx['contractName']}.{fungsi}"

ringkasan = defaultdict(lambda: [0, 0])  # nama -> [jumlah transaksi, total gas]
for r in data["receipts"]:
    tx = requests.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": "eth_getTransactionByHash",
                                  "params": [r["transactionHash"]]}).json()["result"]
    nama = rencana[int(tx["nonce"], 16)]
    ringkasan[nama][0] += 1
    ringkasan[nama][1] += int(r["gasUsed"], 16)

print(f"{'transaksi':34} {'jumlah':>6} {'total gas':>10}")
for nama in sorted(ringkasan):
    n, total = ringkasan[nama]
    print(f"{nama:34} {n:>6} {total:>10}")

lama = ringkasan["RegistriIjazahV2.terbitkan"][1]
baru = ringkasan["RegistriIjazahV3.terbitkanBanyak"][1]
print(f"\n10 ijazah lewat V2 (10 transaksi): {lama:>9} gas, {lama // 10} per ijazah")
print(f"10 ijazah lewat V3 (1 transaksi) : {baru:>9} gas, {baru // 10} per ijazah")
print(f"Penghematan: {lama - baru} gas ({(lama - baru) / lama:.1%})")
