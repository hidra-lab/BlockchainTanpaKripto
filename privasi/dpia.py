"""Bab 23.2 - Penilaian awal dampak pelindungan data (DPIA) untuk sistem berbasis blockchain.

  python privasi/dpia.py
Membaca data/privasi/inventaris.json, menerapkan aturan yang diturunkan dari UU No. 27 Tahun 2022,
lalu menulis privasi/laporan-dpia.md. Ini alat bantu awal, bukan pengganti kajian hukum."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR  # noqa: E402

INVENTARIS = AKAR / "data" / "privasi" / "inventaris.json"
LAPORAN = AKAR / "privasi" / "laporan-dpia.md"
URUTAN = {"TINGGI": 0, "SEDANG": 1, "CATATAN": 2}
PERTANYAAN_ETIKA = [
    "Siapa yang tidak bisa ikut memakai sistem ini (tanpa ponsel pintar, tanpa internet, tanpa literasi digital)?",
    "Bila ada kesalahan data, siapa yang bisa memperbaikinya, dan berapa lama?",
    "Apakah catatan permanen bisa merugikan seseorang bertahun-tahun kemudian?",
    "Siapa yang bertanggung jawab bila kode kontrak berperilaku keliru?",
]


def nilai(sistem, info):
    """Mengembalikan daftar (tingkat, pasal, temuan) untuk satu sistem."""
    temuan = []
    pribadi = [d for d in info["data"] if d["jenis"] != "bukan pribadi"]
    for d in pribadi:
        if d["di_rantai"] == "ya" and d["bentuk"] == "asli":
            temuan.append(("TINGGI", "Pasal 8, 43, 44",
                           f"'{d['nama']}' disimpan apa adanya di rantai; tidak bisa dihapus atau dimusnahkan"))
        if d["di_rantai"] == "ya" and d["bentuk"] == "sidik tanpa garam":
            temuan.append(("TINGGI", "Pasal 16 ayat (2)",
                           f"'{d['nama']}' tanpa garam bisa dibalik dengan menebak semua kemungkinan (Bab 18)"))
        if d["di_rantai"] == "ya" and d["bentuk"] == "alamat":
            temuan.append(("SEDANG", "Pasal 4 ayat (3)",
                           f"'{d['nama']}' adalah data pribadi bila alamat bisa dikaitkan dengan orangnya"))
    if any(d["jenis"] == "spesifik" for d in pribadi):
        temuan.append(("TINGGI", "Pasal 34",
                       "memproses data pribadi spesifik: penilaian dampak wajib sebelum sistem dipakai"))
    if info["jaringan"] == "publik" and any(d["di_rantai"] == "ya" for d in pribadi):
        temuan.append(("SEDANG", "Pasal 56",
                       "node jaringan publik tersebar di banyak negara: berpotensi dianggap transfer ke luar negeri"))
    if any(d["di_rantai"] == "ya" for d in pribadi):
        temuan.append(("CATATAN", "Pasal 6",
                       "data di rantai tidak bisa dikoreksi di tempat; koreksi harus berupa catatan baru"))
    return sorted(temuan, key=lambda t: URUTAN[t[0]])


def main():
    inventaris = json.loads(INVENTARIS.read_text(encoding="utf-8"))
    md = ["# Penilaian Awal Dampak Pelindungan Data", "",
          "Dasar: UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi.",
          "Hasil alat ini adalah penilaian awal dan wajib ditinjau ahli hukum.", ""]
    for sistem, info in inventaris.items():
        temuan = nilai(sistem, info)
        tinggi = sum(t[0] == "TINGGI" for t in temuan)
        print(f"{sistem}: {len(temuan)} temuan ({tinggi} tinggi)")
        for tingkat, pasal, isi in temuan:
            print(f"  [{tingkat:7}] {pasal:18} {isi}")
        md += [f"## {sistem}", "", f"Tujuan: {info['tujuan']}. Jaringan: {info['jaringan']}.", "",
               "| Tingkat | Rujukan UU PDP | Temuan |", "| --- | --- | --- |",
               *[f"| {t} | {p} | {i} |" for t, p, i in temuan], ""]
    md += ["## Pertanyaan etika untuk dibahas tim", "", *[f"- {q}" for q in PERTANYAAN_ETIKA]]
    LAPORAN.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Laporan ditulis ke {LAPORAN.relative_to(AKAR)}")


if __name__ == "__main__":
    main()
