"""Bab 19.4 - Simulasi sensor IoT suhu dan kelembapan di truk distributor.

Sensor punya kunci privatnya sendiri. Ia merekam bacaan selama perjalanan, menandatangani ringkasannya,
lalu gateway (di sini akun distributor) mengirim ringkasan bertanda tangan itu ke kontrak.
  python pasok/sensor.py daftar                                  # distributor mendaftarkan sensornya
  python pasok/sensor.py kirim normal KOPI-2026-001-K01 KOPI-2026-001-K02
  python pasok/sensor.py kirim panas KOPI-2026-001-K03"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pasok.rantai import ALAT_SENSOR, kirim_sebagai, kontrak, simpan_dokumen  # noqa: E402
from rantai_cast import KUNCI_ANVIL, cast, panggil  # noqa: E402


def rekam(skenario):
    """Bacaan tiap 10 menit selama 6 jam: (menit ke-, suhu dalam 0,1 derajat C, kelembapan %)."""
    acak = random.Random(skenario)  # benih tetap agar hasilnya bisa diulang
    bacaan = []
    for i in range(37):
        suhu = 245 + acak.randint(-15, 15)
        if skenario == "panas" and 12 <= i <= 20:  # truk tertahan di bawah terik matahari
            suhu = 300 + (i - 12) * 6 - max(0, i - 16) * 9 + acak.randint(0, 4)
        bacaan.append([i * 10, suhu, 58 + acak.randint(-4, 6)])
    return bacaan


def kirim(skenario, ids):
    bacaan = rekam(skenario)
    maks_suhu, maks_lembap = max(b[1] for b in bacaan), max(b[2] for b in bacaan)
    print(f"Sensor {ALAT_SENSOR[1][:10]}...: {len(bacaan)} bacaan, suhu maks {maks_suhu / 10:.1f} C, "
          f"kelembapan maks {maks_lembap}%")
    for id_lot in ids:
        sj = simpan_dokumen({"jenis": "bacaan sensor", "lot": id_lot, "alat": ALAT_SENSOR[1],
                             "kolom": ["menit", "suhu_x10", "kelembapan"], "bacaan": bacaan})
        # 1. Di dalam sensor: hitung pesan lalu tanda tangani dengan kunci perangkat (EIP-191)
        pesan = panggil(kontrak(), "pesanSensor(string,bytes32,uint16,uint8)(bytes32)", id_lot, sj, maks_suhu,
                        maks_lembap)
        tanda = cast("wallet", "sign", "--private-key", KUNCI_ANVIL[ALAT_SENSOR[0]], pesan, rpc=False)
        # 2. Di gateway: kirim ringkasan dan tanda tangan; kontrak memeriksa siapa penandatangannya
        struk = kirim_sebagai("distributor", "catatSensor(string,bytes32,uint16,uint8,bytes)", id_lot, sj,
                              maks_suhu, maks_lembap, tanda)
        peringatan = len(struk["logs"]) > 1  # log kedua = PeringatanSensor
        print(f"  {id_lot}: dicatat, gas {int(struk['gasUsed'], 16):,}"
              + ("  -> PERINGATAN: melewati batas, lot ditandai" if peringatan else ""))


if __name__ == "__main__":
    if sys.argv[1:2] == ["daftar"]:
        kirim_sebagai("distributor", "daftarAlat(address)", ALAT_SENSOR[1])
        print(f"Sensor {ALAT_SENSOR[1]} terdaftar sebagai milik distributor")
    elif len(sys.argv) >= 4 and sys.argv[1] == "kirim" and sys.argv[2] in ("normal", "panas"):
        kirim(sys.argv[2], sys.argv[3:])
    else:
        sys.exit(__doc__)
