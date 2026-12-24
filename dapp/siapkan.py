"""Bab 15 - Menyiapkan dapp/kontrak.json dari hasil Foundry.

Mengambil ABI dari kontrak/out dan alamat dari kontrak/broadcast (hasil deploy terakhir).
Jalankan dari folder proyek:  python dapp/siapkan.py [chain_id] [rpc_url]"""
import json
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
CHAIN_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 31337
RPC = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8545"

artefak = AKAR / "kontrak/out/RegistriIjazahV3.sol/RegistriIjazahV3.json"
siaran = AKAR / f"kontrak/broadcast/DeployRegistri.s.sol/{CHAIN_ID}/run-latest.json"
for berkas, saran in [(artefak, "jalankan `forge build` di folder kontrak"),
                      (siaran, "jalankan skrip DeployRegistri dengan --broadcast (Bab 14, Langkah 11)")]:
    if not berkas.exists():
        sys.exit(f"Berkas {berkas.relative_to(AKAR)} tidak ada: {saran}.")

abi = json.loads(artefak.read_text())["abi"]
deploy = next(tx for tx in json.loads(siaran.read_text())["transactions"]
              if tx["transactionType"] == "CREATE" and tx["contractName"] == "RegistriIjazahV3")

hasil = {"chainId": CHAIN_ID, "rpc": RPC, "alamat": deploy["contractAddress"], "abi": abi}
tujuan = AKAR / "dapp/kontrak.json"
tujuan.write_text(json.dumps(hasil, indent=2) + "\n")

jenis = {}
for item in abi:
    jenis[item["type"]] = jenis.get(item["type"], 0) + 1
print("Alamat kontrak :", hasil["alamat"])
print("Chain ID       :", CHAIN_ID)
print("Isi ABI        :", ", ".join(f"{n} {k}" for k, n in sorted(jenis.items())))
print("Ditulis ke     :", tujuan.relative_to(AKAR))
