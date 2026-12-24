"""Bab 12 - Mencatat sidik jari ijazah di blockchain EVM lokal (Anvil).
Jalankan Anvil lebih dulu di terminal lain, lalu: python evm_demo.py"""
import hashlib
import json
import sys
import time

import requests

RPC = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8545"
_id = 0


def rpc(method, *params):
    """Memanggil satu metode JSON-RPC Ethereum dan mengembalikan hasilnya."""
    global _id
    _id += 1
    r = requests.post(RPC, json={"jsonrpc": "2.0", "id": _id, "method": method, "params": list(params)}, timeout=10)
    jawab = r.json()
    if "error" in jawab:
        raise RuntimeError(f"{method}: {jawab['error']['message']}")
    return jawab["result"]


def angka(hex_str):
    return int(hex_str, 16)


def sidik_jari(ijazah):
    teks = json.dumps(ijazah, sort_keys=True, separators=(",", ":"))
    return "0x" + hashlib.sha256(teks.encode("utf-8")).hexdigest()


print("=== 1. Mengenali jaringan ===")
print("  klien     :", rpc("web3_clientVersion"))
print("  chain id  :", angka(rpc("eth_chainId")))
print("  blok ke   :", angka(rpc("eth_blockNumber")))
akun = rpc("eth_accounts")
univ = akun[0]
print("  akun univ :", univ)
saldo_awal = angka(rpc("eth_getBalance", univ, "latest"))
print(f"  saldo     : {saldo_awal / 1e18:,.6f} ETH (uang uji, tidak bernilai)")

print("\n=== 2. Mengirim transaksi berisi sidik jari ijazah ===")
ijazah = {"nomor": "UNIV-2026-0001", "nim": "2021001", "nama": "Andi Pratama", "predikat": "Cumlaude"}
sj = sidik_jari(ijazah)
print("  sidik jari:", sj)
tx_hash = rpc("eth_sendTransaction", {"from": univ, "to": univ, "data": sj})
print("  hash tx   :", tx_hash)

print("\n=== 3. Membaca tanda terima (receipt) ===")
rcp = None
for _ in range(50):                      # tunggu sampai transaksi masuk blok
    rcp = rpc("eth_getTransactionReceipt", tx_hash)
    if rcp:
        break
    time.sleep(0.1)
gas = angka(rcp["gasUsed"])
harga = angka(rcp["effectiveGasPrice"])
print("  status    :", "berhasil" if rcp["status"] == "0x1" else "gagal")
print("  di blok   :", angka(rcp["blockNumber"]))
print("  gas       :", gas)
print(f"  harga gas : {harga / 1e9:.3f} gwei")
print(f"  biaya     : {gas * harga} wei = {gas * harga / 1e18:.9f} ETH")
saldo_akhir = angka(rpc("eth_getBalance", univ, "latest"))
print(f"  saldo turun {saldo_awal - saldo_akhir} wei (sama dengan biaya)")

print("\n=== 4. Membaca blok yang memuat transaksi ===")
blok = rpc("eth_getBlockByNumber", rcp["blockNumber"], False)
print("  nomor     :", angka(blok["number"]))
print("  hash      :", blok["hash"])
print("  parentHash:", blok["parentHash"])
print("  transaksi :", len(blok["transactions"]))
print("  gas blok  :", angka(blok["gasUsed"]), "dari batas", angka(blok["gasLimit"]))

print("\n=== 5. HRD memverifikasi ijazah ===")
tx = rpc("eth_getTransactionByHash", tx_hash)
for judul, data in [("ijazah asli", ijazah), ("ijazah diubah", {**ijazah, "predikat": "Memuaskan"})]:
    cocok = sidik_jari(data) == tx["input"]
    print(f"  {judul:14}: {'COCOK' if cocok else 'TIDAK COCOK'} dengan data di blok {angka(tx['blockNumber'])}, pengirim {tx['from'][:10]}...")
