"""Bab 25.1 - Menilai kelayakan ide proyek blockchain dalam dua tahap.

Tahap 1 (gerbang): alur Wust & Gervais dari Bab 12 - apakah blockchain memang dibutuhkan?
Tahap 2: nilai 1-5 untuk empat area lain dari kerangka Spencer-Hicken dkk.: rancangan, adopsi, ekonomi,
dan nilai bisnis. Semua nilai adalah penilaian tim, bukan angka objektif; alat ini hanya membuat
penilaian itu tertulis, konsisten, dan bisa dibandingkan.

  python proyek/kelayakan.py                          # semua ide di data/proyek/ide
  python proyek/kelayakan.py data/proyek/ide/magang.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pilih_platform import TIDAK_PERLU, perlu_blockchain  # noqa: E402
from rantai_cast import AKAR  # noqa: E402

AREA = {"rancangan": "Rancangan", "adopsi": "Adopsi", "ekonomi": "Ekonomi", "nilai_bisnis": "Nilai bisnis"}
BATAS_LEMAH = 2.5  # area dengan rata-rata di bawah ini harus diperbaiki sebelum lanjut
BATAS_LANJUT = 3.5  # rata-rata keseluruhan minimal untuk langsung membuat purwarupa


def nilai_ide(ide):
    """Mengembalikan (keputusan, jenis blockchain atau alasan, rata-rata per area)."""
    jenis, alasan = perlu_blockchain(**ide["kecocokan"])
    if jenis == TIDAK_PERLU:
        return "HENTIKAN", f"tidak perlu blockchain: {alasan}", {}
    rata = {a: sum(ide["nilai"][a].values()) / len(ide["nilai"][a]) for a in AREA}
    lemah = [AREA[a] for a, r in rata.items() if r < BATAS_LEMAH]
    keseluruhan = sum(rata.values()) / len(rata)
    if lemah:
        return "PERBAIKI DULU", f"{jenis}; area lemah: {', '.join(lemah)}", rata
    if keseluruhan >= BATAS_LANJUT:
        return "LANJUT KE PURWARUPA", jenis, rata
    return "LANJUT DENGAN CATATAN", jenis, rata


def cetak(berkas):
    ide = json.loads(Path(berkas).read_text(encoding="utf-8"))
    keputusan, keterangan, rata = nilai_ide(ide)
    print(f"== {ide['nama']} ==")
    for area, r in rata.items():
        print(f"  {AREA[area]:13} {'#' * round(r * 4):20} {r:.1f}")
        for pertanyaan, n in ide["nilai"][area].items():
            if n <= 2:
                print(f"      lemah: {pertanyaan} ({n})")
    print(f"  KEPUTUSAN: {keputusan} ({keterangan})")
    return keputusan


if __name__ == "__main__":
    daftar = sys.argv[1:] or sorted(str(p) for p in (AKAR / "data" / "proyek" / "ide").glob("*.json"))
    for berkas in daftar:
        cetak(berkas)
