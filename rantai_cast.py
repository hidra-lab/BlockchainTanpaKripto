"""Bab 16 - Pembantu kecil untuk memanggil kontrak lewat `cast` (Foundry) dari Python.

Kunci di bawah adalah kunci akun uji Anvil yang dimuat di dokumentasi publik.
JANGAN pernah memakai kunci ini, atau menulis kunci privat di kode, untuk jaringan sungguhan."""
import json
import subprocess
from pathlib import Path

AKAR = Path(__file__).resolve().parent
RPC = "http://127.0.0.1:8545"
KUNCI_ANVIL = {
    0: "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80",  # pemilik konsorsium
    1: "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d",  # kampus penerbit
    2: "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a",  # perusahaan pemeriksa
    3: "0x7c852118294e51e653712a81e05800f419141751be58f605c371e15141b007a6",  # node oracle A
    4: "0x47e179ec197488593b187f80a00eb0da91f1b9d0b13f8733639f19c30a34926a",  # node oracle B
    5: "0x8b3a350cf5c34c9194ca85829a2df0ec3153be0318b5e2d3348e872092edffba",  # node oracle C
    6: "0x92db14e403b83dfe3df233f83dfa3a0d7096f21ca9b0d6d6b8d88b2b4ec1564e",  # kampus kedua (Bab 18), pengolah kopi (Bab 19)
    7: "0x4bbbf85ce3377467afe5d46f804f221813b2bb87f24d81f60f1fcdbf7cbf4356",  # distributor kopi (Bab 19)
    8: "0xdbda1821b80551c9d65939329250298aa3472ba22feea921c0cf5d620ea67b97",  # sensor IoT di truk (Bab 19)
    9: "0x2a871d0798f97d79848a013d4936a73bf4cc922c825d33c1cf7073dff6d409c6",  # kafe pengecer (Bab 19)
}


def alamat(skrip="DeployBab16"):
    """Alamat kontrak dari hasil `forge script <skrip> --broadcast` terakhir."""
    berkas = AKAR / f"kontrak/broadcast/{skrip}.s.sol/31337/run-latest.json"
    if not berkas.exists():
        raise SystemExit(f"Kontrak belum dipasang: jalankan skrip {skrip} lebih dulu.")
    data = json.loads(berkas.read_text())
    return {tx["contractName"]: tx["contractAddress"]
            for tx in data["transactions"] if tx["transactionType"] == "CREATE"}


def cast(*argumen, rpc=True):
    """Menjalankan `cast ...` dan mengembalikan keluarannya sebagai teks.
    rpc=False untuk perintah yang tidak butuh node, misalnya `cast keccak`."""
    hasil = subprocess.run(["cast", *argumen, *(["--rpc-url", RPC] if rpc else [])], capture_output=True, text=True)
    if hasil.returncode != 0:
        raise RuntimeError(pesan_galat(hasil))
    return hasil.stdout.strip()


def pesan_galat(hasil):
    """Pesan galat `cast`. Dengan --json, Foundry 1.11 menulis galat sebagai JSON di stdout."""
    try:
        return json.loads(hasil.stdout)["errors"][0]["message"]
    except (ValueError, KeyError, IndexError, TypeError):
        baris = (hasil.stderr or hasil.stdout).strip().splitlines()
        return baris[-1] if baris else f"cast gagal (kode keluar {hasil.returncode})"


def kirim(akun, kontrak, fungsi, *argumen):
    """Mengirim transaksi dari akun Anvil ke-`akun` dan mengembalikan receipt (dict)."""
    keluaran = cast("send", kontrak, fungsi, *map(str, argumen), "--private-key", KUNCI_ANVIL[akun], "--json")
    return json.loads(keluaran)


def panggil(kontrak, fungsi, *argumen):
    """Memanggil fungsi view; hasilnya teks seperti yang dicetak `cast call`."""
    return cast("call", kontrak, fungsi, *map(str, argumen))
