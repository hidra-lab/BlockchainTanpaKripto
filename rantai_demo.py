"""Rantai contoh Bab 8: genesis dan lima blok berisi penerbitan, koreksi, dan verifikasi sertifikat."""
import json
from datetime import datetime, timezone
from pathlib import Path

from blockchaintanpakripto import Blockchain

DATA = Path(__file__).parent / "data"


def buat_rantai_demo():
    s = json.loads((DATA / "sertifikat_contoh.json").read_text(encoding="utf-8"))
    bc = Blockchain()
    bc.add_block({"transaksi": [s[0]]}, timestamp=1789430400)                  # 2026-09-15
    bc.add_block({"transaksi": [s[1], s[2]]}, timestamp=1790812800)            # 2026-10-01
    bc.add_transaction({"nomor": "UNIV-2026-0003", "nim": "2021003", "nama": "Rina Kartika",
                        "program_studi": "Sistem Informasi", "jenis": "Ijazah",
                        "predikat": "Sangat Memuaskan", "tanggal_terbit": "2026-10-15",
                        "penerbit": "Universitas Contoh"})
    bc.add_transaction({"nomor": "UNIV-2026-0004", "nim": "2021004", "nama": "Budi Santoso",
                        "program_studi": "Teknik Informatika", "jenis": "Ijazah",
                        "predikat": "Memuaskan", "tanggal_terbit": "2026-10-15",
                        "penerbit": "Universitas Contoh"})
    bc.mine_pending(timestamp=1792022400)                                       # 2026-10-15
    bc.add_transaction({"aksi": "koreksi", "nomor": "UNIV-2026-0002", "nim": "2021002",
                        "bidang": "program_studi", "lama": "Teknik Informatika",
                        "baru": "Informatika", "alasan": "perubahan nama program studi",
                        "penerbit": "Universitas Contoh"})
    bc.add_transaction({"aksi": "verifikasi", "nomor": "UNIV-2026-0001", "nim": "2021001",
                        "oleh": "PT Maju Bersama", "hasil": "cocok"})
    bc.mine_pending(timestamp=1792627200)                                       # 2026-10-22
    bc.add_transaction({"aksi": "verifikasi", "nomor": "UNIV-2026-0002", "nim": "2021002",
                        "oleh": "Universitas Lanjut (Program Magister)", "hasil": "cocok"})
    bc.mine_pending(timestamp=1792800000)                                       # 2026-10-24
    return bc


def tanggal(ts):
    """Ubah Unix time menjadi tanggal UTC, misalnya 2026-09-15."""
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def uraian(item):
    """Ringkasan satu transaksi dalam satu kalimat."""
    aksi = item.get("aksi", "terbit")
    if aksi == "terbit":
        return f"terbit: {item['jenis']} {item['nama']}, predikat {item['predikat']}"
    if aksi == "koreksi":
        return f"koreksi: {item['bidang']} '{item['lama']}' -> '{item['baru']}' ({item['alasan']})"
    if aksi == "verifikasi":
        return f"verifikasi oleh {item['oleh']}: {item['hasil']}"
    return aksi
