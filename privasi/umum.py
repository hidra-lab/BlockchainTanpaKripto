"""Bab 23 - Fungsi bersama: akun, pemasangan kontrak, pengiriman transaksi, dan sidik jari data."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR, KUNCI_ANVIL, RPC, cast  # noqa: E402

ALAMAT = AKAR / "privasi" / "alamat.json"  # ditulis oleh pasang()
RAHASIA = AKAR / "privasi" / "rahasia"  # kunci ZKP milik mahasiswa; di dunia nyata ada di dompet masing-masing
AKUN = {  # nama: (nomor akun Anvil, alamat)
    "kampus": (0, "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"),
    "ani": (1, "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"),
    "budi": (2, "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"),
}


def pasang(nama_kontrak):
    """Memasang kontrak dari akun kampus dan mencatat alamatnya di privasi/alamat.json."""
    perintah = ["forge", "create", f"src/{nama_kontrak}.sol:{nama_kontrak}", "--rpc-url", RPC,
                "--private-key", KUNCI_ANVIL[0], "--broadcast"]
    hasil = subprocess.run(perintah, cwd=AKAR / "kontrak", capture_output=True, text=True)
    baris = [b for b in hasil.stdout.splitlines() if b.startswith("Deployed to:")]
    if hasil.returncode != 0 or not baris:
        sys.exit(hasil.stderr.strip() or hasil.stdout.strip())
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    semua[nama_kontrak] = baris[0].split()[-1]
    ALAMAT.write_text(json.dumps(semua, indent=1))
    print(f"{nama_kontrak} terpasang di {semua[nama_kontrak]}")


def kontrak(nama):
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    if nama not in semua or cast("code", semua[nama]) == "0x":
        sys.exit(f"Kontrak {nama} belum dipasang di Anvil ini. Jalankan perintah 'siapkan' lebih dulu.")
    return semua[nama]


def kirim_sebagai(siapa, nama_kontrak, fungsi, *argumen):
    """Mengirim transaksi; galat kontrak diringkas menjadi nama custom error-nya."""
    try:
        keluaran = cast("send", kontrak(nama_kontrak), fungsi, *map(str, argumen),
                        "--private-key", KUNCI_ANVIL[AKUN[siapa][0]], "--json")
    except RuntimeError as galat:
        alasan = re.sub(r" \[[^\]]*\]", "", str(galat).rsplit('": ', 1)[-1])  # buang "[1.7e9]" dari cast
        sys.exit(f"DITOLAK: {alasan}")
    return json.loads(keluaran)


def sidik(data):
    """SHA-256 dari JSON kanonik (kunci terurut, tanpa spasi), dalam bentuk bytes32."""
    teks = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "0x" + hashlib.sha256(teks).hexdigest()


def log_kontrak(nama_kontrak):
    return json.loads(cast("logs", "--address", kontrak(nama_kontrak), "--from-block", "0", "--json"))
