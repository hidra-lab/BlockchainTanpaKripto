"""Bab 19 - Fungsi bersama rantai pasok kopi: aktor, dokumen di luar rantai, dan pembacaan jejak lot.

Dokumen setiap peristiwa disimpan sebagai berkas JSON yang namanya adalah sidik jarinya sendiri
(pasok/dokumen/<sidik>.json). Blockchain hanya menyimpan sidik jari itu."""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pendidikan.kredensial import kanonik, sidik_jari  # noqa: E402
from rantai_cast import AKAR, alamat, kirim, panggil  # noqa: E402

DOKUMEN = AKAR / "pasok" / "dokumen"
AKTOR = {  # peran: (nomor akun Anvil, alamat)
    "petani": (1, "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"),
    "pengolah": (6, "0x976EA74026E726554dB657fA54763abd0C3a0aa9"),
    "distributor": (7, "0x14dC79964da2C08b23698B3D3cc7Ca32193d9955"),
    "pengecer": (9, "0xa0Ee7A142d267C1f36714E4a8F75612F20a79720"),
}
ALAT_SENSOR = (8, "0x23618e81E3f5cdF7f54C3d65f7FBc0aBf5B21E8f")  # kunci di dalam perangkat sensor truk


def kontrak():
    return alamat("DeployBab19")["LacakKopi"]


def simpan_dokumen(data):
    """Menyimpan dokumen peristiwa dan mengembalikan sidik jarinya (SHA-256 JSON kanonik)."""
    sj = sidik_jari(data)
    DOKUMEN.mkdir(parents=True, exist_ok=True)
    (DOKUMEN / f"{sj}.json").write_bytes(kanonik(data))
    return sj


def baca_dokumen(sj):
    """Mengembalikan (data, status). Status: 'cocok', 'tidak ada', atau 'DIUBAH'."""
    berkas = DOKUMEN / f"{sj}.json"
    if not berkas.exists():
        return None, "tidak ada"
    data = json.loads(berkas.read_text(encoding="utf-8"))
    return data, "cocok" if sidik_jari(data) == sj else "DIUBAH"


def kirim_sebagai(peran, fungsi, *argumen):
    """Mengirim transaksi sebagai aktor; galat kontrak diringkas menjadi nama custom error-nya."""
    try:
        return kirim(AKTOR[peran][0], kontrak(), fungsi, *argumen)
    except RuntimeError as galat:
        alasan = re.sub(r" \[[^\]]*\]", "", str(galat).rsplit('": ', 1)[-1])  # buang "[8.3e4]" dari cast
        sys.exit(f"DITOLAK: {alasan}")


def nama_aktor(akun):
    if akun.lower() == ALAT_SENSOR[1].lower():
        return "Sensor truk"
    teks = panggil(kontrak(), "aktor(address)(uint8,string)", akun).splitlines()
    return teks[1].strip('"') if len(teks) > 1 and teks[1] != '""' else akun[:10]


def info_lot(id_lot):
    induk, pemegang, calon, berat, dikemas, ditandai = panggil(
        kontrak(), "lot(string)(string,address,address,uint32,uint32,bool)", id_lot).splitlines()
    return {"id": id_lot, "induk": induk.strip('"'), "pemegang": pemegang, "calon": calon,
            "berat": int(berat.split()[0]), "dikemas": int(dikemas.split()[0]), "ditandai": ditandai == "true"}


def peristiwa_lot(id_lot):
    jumlah = int(panggil(kontrak(), "jumlahPeristiwa(string)(uint256)", id_lot).split()[0])
    hasil = []
    for i in range(jumlah):
        teks = panggil(kontrak(), "peristiwa(string,uint256)((address,string,bytes32,uint64))", id_lot, i)
        akun, jenis, sj, waktu = re.match(r'\((0x\w+), "(.*)", (0x\w+), (\d+)', teks).groups()
        hasil.append({"lot": id_lot, "aktor": akun, "jenis": jenis, "sidik": sj, "waktu": int(waktu)})
    return hasil


def jejak(id_lot):
    """Semua lot dari panen sampai lot ini, beserta peristiwanya, urut dari yang tertua."""
    rantai = []
    while id_lot:
        info = info_lot(id_lot)
        if info["pemegang"] == "0x0000000000000000000000000000000000000000":
            return None
        rantai.insert(0, info)
        id_lot = info["induk"]
    for info in rantai:
        info["peristiwa"] = peristiwa_lot(info["id"])
    return rantai


def jam(detik):
    return datetime.fromtimestamp(detik, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
