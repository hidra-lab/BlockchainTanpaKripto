"""Bab 21 - Memasang satu kontrak ke Anvil dengan `forge create`, lalu mencatat alamatnya di publik/alamat.json.

  python publik/pasang.py RegistriTanah
Kontrak dipasang dari akun Anvil #0 (instansi pemerintah). Kunci itu kunci uji Anvil yang dipublikasikan;
jangan pernah memakai cara ini untuk jaringan sungguhan."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from publik.umum import ALAMAT, alamat_akun  # noqa: E402
from rantai_cast import AKAR, KUNCI_ANVIL, RPC  # noqa: E402

ARGUMEN = {  # argumen constructor
    "RegistriTanah": [],
    "PengadaanTerbuka": [alamat_akun("pemeriksa")],
    "BuktiKarya": [],
    "SertifikatEnergi": [],
    "PemungutanSuara": [],
}

nama = sys.argv[1] if len(sys.argv) > 1 else ""
if nama not in ARGUMEN:
    sys.exit("Pilih salah satu: " + ", ".join(ARGUMEN))
perintah = ["forge", "create", f"src/{nama}.sol:{nama}", "--rpc-url", RPC, "--private-key", KUNCI_ANVIL[0],
            "--broadcast"]
if ARGUMEN[nama]:
    perintah += ["--constructor-args", *ARGUMEN[nama]]
hasil = subprocess.run(perintah, cwd=AKAR / "kontrak", capture_output=True, text=True)
baris = [b for b in hasil.stdout.splitlines() if b.startswith("Deployed to:")]
if hasil.returncode != 0 or not baris:
    sys.exit(hasil.stderr.strip() or hasil.stdout.strip())
alamat = baris[0].split()[-1]
semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
semua[nama] = alamat
ALAMAT.write_text(json.dumps(semua, indent=1))
print(f"{nama} terpasang di {alamat}")
