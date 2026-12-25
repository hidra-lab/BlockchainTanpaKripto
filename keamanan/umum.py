"""Bab 22 - Fungsi bersama: akun para pihak, pemasangan kontrak, dan pengiriman transaksi.

Semua kunci di sini adalah kunci uji Anvil atau kunci baru yang dibuat untuk latihan.
JANGAN memakai kunci seperti ini, atau menyimpan kunci privat di kode, untuk jaringan sungguhan."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR, KUNCI_ANVIL, RPC, cast  # noqa: E402

ALAMAT = AKAR / "keamanan" / "alamat.json"  # ditulis oleh pasang()
AKUN = {  # nama: (nomor akun Anvil, alamat, keterangan)
    "kampus": (0, "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266", "Kampus (penyelenggara)"),
    "responden1": (1, "0x70997970C51812dc3A010C7d01b50e0d17dc79C8", "Responden 1"),
    "responden2": (2, "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC", "Responden 2"),
    "responden3": (3, "0x90F79bf6EB2c4f870365E785982E1f101E93b906", "Responden 3"),
    "responden4": (4, "0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65", "Responden 4"),
    "responden5": (5, "0x9965507D1a55bcC2695C58ba16FB37d819B0A4dc", "Responden 5"),
    "penyerang": (6, "0x976EA74026E726554dB657fA54763abd0C3a0aa9", "Penyerang"),
    "rektor": (7, "0x14dC79964da2C08b23698B3D3cc7Ca32193d9955", "Rektor"),
    "wakil": (8, "0x23618e81E3f5cdF7f54C3d65f7FBc0aBf5B21E8f", "Wakil Rektor"),
    "biro": (9, "0xa0Ee7A142d267C1f36714E4a8F75612F20a79720", "Kepala Biro Akademik"),
}


def alamat_akun(nama):
    return AKUN[nama][1]


def nama_dari_alamat(akun):
    for _, alamat_, ket in AKUN.values():
        if alamat_.lower() == akun.lower():
            return ket
    return akun[:10] + "..."


def pasang(label, nama_kontrak, *argumen, oleh="kampus"):
    """Memasang kontrak dengan `forge create` dan mencatat alamatnya di keamanan/alamat.json dengan nama `label`."""
    perintah = ["forge", "create", f"src/{nama_kontrak}.sol:{nama_kontrak}", "--rpc-url", RPC,
                "--private-key", KUNCI_ANVIL[AKUN[oleh][0]], "--broadcast"]
    if argumen:
        perintah += ["--constructor-args", *map(str, argumen)]
    hasil = subprocess.run(perintah, cwd=AKAR / "kontrak", capture_output=True, text=True)
    baris = [b for b in hasil.stdout.splitlines() if b.startswith("Deployed to:")]
    if hasil.returncode != 0 or not baris:
        sys.exit(hasil.stderr.strip() or hasil.stdout.strip())
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    semua[label] = baris[0].split()[-1]
    ALAMAT.write_text(json.dumps(semua, indent=1))
    return semua[label]


def kontrak(label):
    """Alamat kontrak berlabel `label`; berhenti bila belum ada di Anvil yang sedang berjalan."""
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    if label not in semua or cast("code", semua[label]) == "0x":
        sys.exit(f"Kontrak {label} belum dipasang di Anvil ini. Jalankan langkah 'siapkan' lebih dulu.")
    return semua[label]


def kirim_kunci(kunci, tujuan, fungsi, *argumen):
    """Mengirim transaksi dengan kunci privat tertentu; galat kontrak diringkas menjadi nama custom error-nya."""
    try:
        keluaran = cast("send", tujuan, fungsi, *map(str, argumen), "--private-key", kunci, "--json")
    except RuntimeError as galat:
        alasan = re.sub(r" \[[^\]]*\]", "", str(galat).rsplit('": ', 1)[-1])  # buang "[1.7e9]" dari cast
        sys.exit(f"DITOLAK: {alasan}")
    return json.loads(keluaran)


def kirim_sebagai(siapa, label, fungsi, *argumen):
    return kirim_kunci(KUNCI_ANVIL[AKUN[siapa][0]], kontrak(label), fungsi, *argumen)


def dompet_baru(jumlah=1):
    """Daftar dompet baru dari `cast wallet new --json`, masing-masing berisi address dan private_key.
    Foundry 1.11 membungkus hasilnya: {"schema_version": 1, "success": true, "data": [...]}."""
    hasil = json.loads(cast("wallet", "new", "--number", str(jumlah), "--json", rpc=False))
    return hasil["data"] if isinstance(hasil, dict) else hasil


def isi_saldo(alamat):
    """Khusus Anvil: memberi saldo uji agar alamat baru bisa membayar biaya transaksi."""
    cast("rpc", "anvil_setBalance", alamat, hex(10**18))


def angka(teks):
    """Angka dari keluaran cast, misalnya '10 [1e1]' menjadi 10."""
    return int(teks.split()[0])
