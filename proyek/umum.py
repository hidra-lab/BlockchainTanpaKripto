"""Bab 25 - Fungsi bersama: peran konsorsium, pemasangan kontrak, transaksi, dan waktu rantai (Anvil port 8545)."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR, KUNCI_ANVIL  # noqa: E402
from skala.umum import cast_di, nama_galat, pastikan_hidup, rpc  # noqa: E402,F401

ALAMAT = AKAR / "proyek" / "alamat.json"  # ditulis oleh pasang()
KELUARAN = AKAR / "proyek" / "keluaran"
PIAGAM = AKAR / "data" / "proyek" / "piagam.md"
PERAN = {  # nama peran: (nomor akun Anvil, alamat)
    "kampus-a": (0, "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"),
    "kampus-b": (1, "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"),
    "kementerian": (2, "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"),
    "industri": (6, "0x976EA74026E726554dB657fA54763abd0C3a0aa9"),
    "penyusup": (9, "0xa0Ee7A142d267C1f36714E4a8F75612F20a79720"),
}


def pasang(nama_kontrak, *argumen_konstruktor, oleh="kampus-a"):
    """Memasang kontrak dengan `forge create`, lalu mencatat alamat dan gas pemasangannya."""
    pastikan_hidup("A")
    perintah = ["forge", "create", f"src/{nama_kontrak}.sol:{nama_kontrak}", "--rpc-url", "http://127.0.0.1:8545",
                "--private-key", KUNCI_ANVIL[PERAN[oleh][0]], "--broadcast", "--json"]
    if argumen_konstruktor:
        perintah += ["--constructor-args", *map(str, argumen_konstruktor)]
    hasil = subprocess.run(perintah, cwd=AKAR / "kontrak", capture_output=True, text=True)
    if hasil.returncode != 0 or "{" not in hasil.stdout:
        sys.exit(hasil.stderr.strip() or hasil.stdout.strip())
    info = json.loads(hasil.stdout[hasil.stdout.index("{"):])
    gas = int(rpc("A", "eth_getTransactionReceipt", info["transactionHash"])["gasUsed"], 16)
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    semua[nama_kontrak] = info["deployedTo"]
    semua[f"gas:{nama_kontrak}"] = gas
    ALAMAT.write_text(json.dumps(semua, indent=1))
    return info["deployedTo"], gas


def kontrak(nama):
    pastikan_hidup("A")
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    if nama not in semua or cast_di("A", "code", semua[nama]) == "0x":
        sys.exit(f"Kontrak {nama} belum dipasang di Anvil ini. Jalankan 'python proyek/tatakelola.py siapkan' lebih dulu.")
    return semua[nama]


def kirim(siapa, nama_kontrak, fungsi, *argumen):
    """Mengirim transaksi sebagai salah satu peran; galat kontrak diringkas menjadi namanya."""
    try:
        keluaran = cast_di("A", "send", kontrak(nama_kontrak), fungsi, *map(str, argumen),
                           "--private-key", KUNCI_ANVIL[PERAN[siapa][0]], "--json")
    except RuntimeError as galat:
        sys.exit(f"DITOLAK: {nama_galat(nama_kontrak, str(galat))}")
    return json.loads(keluaran)


def panggil(nama_kontrak, fungsi, *argumen):
    return cast_di("A", "call", kontrak(nama_kontrak), fungsi, *map(str, argumen))


def hash_piagam():
    """SHA-256 isi berkas piagam, dalam bentuk bytes32; yang dicatat di rantai hanya hash ini."""
    return "0x" + hashlib.sha256(PIAGAM.read_bytes()).hexdigest()


def nama_peran(alamat):
    for nama, (_, a) in PERAN.items():
        if a.lower() == alamat.lower():
            return nama
    return alamat
