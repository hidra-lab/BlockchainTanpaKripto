"""Bab 24 - Fungsi bersama untuk dua rantai kampus: rantai A (port 8545) dan rantai B (port 8546)."""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR, KUNCI_ANVIL  # noqa: E402

RANTAI = {  # nama: (alamat RPC, chain id)
    "A": ("http://127.0.0.1:8545", 31337),
    "B": ("http://127.0.0.1:8546", 31338),
}
ALAMAT = AKAR / "skala" / "alamat.json"  # ditulis oleh pasang()
KAMPUS = 0  # akun Anvil ke-0 di kedua rantai: kampus A di rantai A, kampus B di rantai B
RELAYER = [3, 4, 5]  # akun Anvil yang menjadi relayer jembatan
AMBANG = 2  # minimal tanda tangan relayer


def cast_di(rantai, *argumen):
    """Menjalankan `cast ...` terhadap rantai A atau B; rantai=None untuk perintah tanpa node (keccak, calldata)."""
    rpc_url = ["--rpc-url", RANTAI[rantai][0]] if rantai else []
    hasil = subprocess.run(["cast", *argumen, *rpc_url], capture_output=True, text=True)
    if hasil.returncode != 0:
        pesan = hasil.stderr.strip().splitlines()
        raise RuntimeError(pesan[-1] if pesan else "cast gagal")
    return hasil.stdout.strip()


def pastikan_hidup(rantai):
    """Berhenti dengan pesan yang jelas bila node mati atau dijalankan dengan chain id yang salah."""
    url, chain_id = RANTAI[rantai]
    perintah = "anvil" if rantai == "A" else f"anvil --port 8546 --chain-id {chain_id}"
    try:
        jawaban = int(rpc(rantai, "eth_chainId"), 16)
    except OSError:
        sys.exit(f"Rantai {rantai} ({url}) tidak bisa dihubungi. Jalankan di terminal lain: {perintah}")
    if jawaban != chain_id:
        sys.exit(f"Rantai {rantai} menjawab dengan chain id {jawaban}, seharusnya {chain_id}. Jalankan ulang: {perintah}")


def pasang(rantai, nama_kontrak, *argumen_konstruktor):
    """Memasang kontrak ke satu rantai dari akun kampus dan mencatat alamatnya."""
    pastikan_hidup(rantai)
    perintah = ["forge", "create", f"src/{nama_kontrak}.sol:{nama_kontrak}", "--rpc-url", RANTAI[rantai][0],
                "--private-key", KUNCI_ANVIL[KAMPUS], "--broadcast"]
    if argumen_konstruktor:
        perintah += ["--constructor-args", *map(str, argumen_konstruktor)]
    hasil = subprocess.run(perintah, cwd=AKAR / "kontrak", capture_output=True, text=True)
    baris = [b for b in hasil.stdout.splitlines() if b.startswith("Deployed to:")]
    if hasil.returncode != 0 or not baris:
        sys.exit(hasil.stderr.strip() or hasil.stdout.strip())
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    semua[f"{nama_kontrak}@{rantai}"] = baris[0].split()[-1]
    ALAMAT.write_text(json.dumps(semua, indent=1))
    return semua[f"{nama_kontrak}@{rantai}"]


def kontrak(rantai, nama):
    pastikan_hidup(rantai)
    semua = json.loads(ALAMAT.read_text()) if ALAMAT.exists() else {}
    kunci = f"{nama}@{rantai}"
    if kunci not in semua or cast_di(rantai, "code", semua[kunci]) == "0x":
        sys.exit(f"Kontrak {nama} belum dipasang di rantai {rantai}. Jalankan perintah 'siapkan' lebih dulu.")
    return semua[kunci]


def kirim_di(rantai, akun, nama_kontrak, fungsi, *argumen):
    """Mengirim transaksi; galat kontrak diringkas menjadi nama custom error-nya."""
    try:
        keluaran = cast_di(rantai, "send", kontrak(rantai, nama_kontrak), fungsi, *map(str, argumen),
                           "--private-key", KUNCI_ANVIL[akun], "--json")
    except RuntimeError as galat:
        sys.exit(f"DITOLAK: {nama_galat(nama_kontrak, str(galat))}")
    return json.loads(keluaran)


def nama_galat(nama_kontrak, pesan):
    """Menerjemahkan 'custom error 0x...' dari node menjadi nama galat beserta argumennya, memakai ABI hasil kompilasi."""
    cocok = re.search(r'custom error (0x[0-9a-f]{8}).*data: "(0x[0-9a-f]*)"', pesan)
    if not cocok:
        return pesan
    abi = json.loads((AKAR / "kontrak" / "out" / f"{nama_kontrak}.sol" / f"{nama_kontrak}.json").read_text())["abi"]
    for galat in (g for g in abi if g["type"] == "error"):
        tipe = ",".join(i["type"] for i in galat["inputs"])
        if cast_di(None, "sig", f"{galat['name']}({tipe})") == cocok.group(1):
            if not tipe:
                return galat["name"]
            nilai = cast_di(None, "decode-abi", f"f()({tipe})", "0x" + cocok.group(2)[10:]).splitlines()
            nilai = [re.sub(r" \[[^\]]*\]", "", v) for v in nilai]  # buang "[1e2]" dari cast
            return f"{galat['name']}({', '.join(nilai)})"
    return pesan


_TANPA_PROKSI = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # node ada di komputer sendiri


def rpc(rantai, metode, *params):
    """Memanggil JSON-RPC node secara langsung; jauh lebih cepat daripada menjalankan `cast` berkali-kali."""
    badan = json.dumps({"jsonrpc": "2.0", "id": 1, "method": metode, "params": list(params)}).encode()
    permintaan = urllib.request.Request(RANTAI[rantai][0], badan, {"Content-Type": "application/json"})
    with _TANPA_PROKSI.open(permintaan, timeout=30) as jawaban:
        hasil = json.loads(jawaban.read())
    if "error" in hasil:
        raise RuntimeError(hasil["error"].get("message", str(hasil["error"])))
    return hasil["result"]


ALAMAT_AKUN = {  # alamat akun uji Anvil; sama di kedua rantai karena kuncinya sama
    0: "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266",
    3: "0x90F79bf6EB2c4f870365E785982E1f101E93b906",
    4: "0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65",
    5: "0x9965507D1a55bcC2695C58ba16FB37d819B0A4dc",
    9: "0xa0Ee7A142d267C1f36714E4a8F75612F20a79720",
}


def tunggu_struk(rantai, hash_tx, batas_detik=60):
    """Menunggu sampai transaksi masuk blok, lalu mengembalikan struknya (receipt)."""
    mulai = time.monotonic()
    while time.monotonic() - mulai < batas_detik:
        struk = rpc(rantai, "eth_getTransactionReceipt", hash_tx)
        if struk:
            return struk
        time.sleep(0.02)
    raise TimeoutError(f"{hash_tx} belum masuk blok setelah {batas_detik} detik")
