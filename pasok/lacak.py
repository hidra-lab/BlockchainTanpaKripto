"""Bab 19.4 - Melacak satu kemasan kopi sampai ke kebunnya, sekaligus memeriksa dokumen setiap peristiwa.

Jalankan dari folder proyek: python pasok/lacak.py KOPI-2026-001-K01"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pasok.rantai import baca_dokumen, jam, jejak, nama_aktor  # noqa: E402


def keterangan(data):
    """Ringkasan singkat isi dokumen untuk ditampilkan di samping peristiwa."""
    if data is None:
        return ""
    if data.get("jenis") == "bacaan sensor":
        b = data["bacaan"]
        return f"{len(b)} bacaan, suhu maks {max(x[1] for x in b) / 10:.1f} C, kelembapan maks {max(x[2] for x in b)}%"
    bagian = []
    for kunci, format_ in [("varietas", "{}"), ("ketinggian_mdpl", "{} mdpl"), ("metode", "{}"),
                           ("kadar_air_persen", "kadar air {}%"), ("profil", "profil {}"), ("berat_kg", "{:g} kg"),
                           ("berat_g", "{} g per kemasan"), ("kepada", "kepada {}")]:
        if kunci in data:
            bagian.append(format_.format(data[kunci]))
    return ", ".join(bagian)


def tampilkan(id_lot):
    rantai = jejak(id_lot)
    if rantai is None:
        sys.exit(f"Lot {id_lot} tidak ditemukan di blockchain.")
    akhir = rantai[-1]
    print(f"Jejak {id_lot} ({akhir['berat']:,} g, dipegang {nama_aktor(akhir['pemegang'])})")
    if any(info["ditandai"] for info in rantai):
        print("PERINGATAN: lot ini pernah melewati batas suhu atau kelembapan selama perjalanan")
    semua = sorted((p for info in rantai for p in info["peristiwa"]), key=lambda p: p["waktu"])
    masalah = 0
    for n, p in enumerate(semua, 1):
        data, status = baca_dokumen(p["sidik"])
        masalah += status != "cocok"
        print(f"{n:2}. {jam(p['waktu'])[11:19]}  {p['lot']:18} {nama_aktor(p['aktor'])[:27]:28} {p['jenis']:21} "
              f"[{status}] {keterangan(data)}")
    print(f"Rangkuman: {len(rantai)} lot, {len(semua)} peristiwa, "
          + ("semua dokumen cocok" if masalah == 0 else f"{masalah} dokumen tidak ada atau diubah"))
    return masalah


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(1 if tampilkan(sys.argv[1]) else 0)
