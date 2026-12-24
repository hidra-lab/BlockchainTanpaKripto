"""Bab 19.4 - Membuat label kode QR untuk setiap kemasan, lalu membacanya kembali untuk memastikan.

Kode QR hanya berisi alamat halaman lacak; datanya tetap dibaca dari blockchain saat dipindai.
Jalankan dari folder proyek: python pasok/qr.py KOPI-2026-001-K01 KOPI-2026-001-K02"""
import sys
from pathlib import Path

import cv2

PORTAL = "http://127.0.0.1:5019/lacak/"  # ganti dengan domain sungguhan saat produksi
KELUARAN = Path(__file__).resolve().parent / "keluaran"


def buat_label(id_lot):
    modul = cv2.QRCodeEncoder.create().encode(PORTAL + id_lot)  # 1 piksel per modul
    qr = cv2.resize(modul, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST)
    qr = cv2.copyMakeBorder(qr, 40, 70, 40, 40, cv2.BORDER_CONSTANT, value=255)  # zona tenang + ruang teks
    cv2.putText(qr, id_lot, (40, qr.shape[0] - 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, 0, 2, cv2.LINE_AA)
    KELUARAN.mkdir(exist_ok=True)
    berkas = KELUARAN / f"qr-{id_lot}.png"
    cv2.imwrite(str(berkas), qr)
    return berkas, modul.shape[0]


def baca_label(berkas):
    teks, _, _ = cv2.QRCodeDetector().detectAndDecode(cv2.imread(str(berkas)))
    return teks


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for id_lot in sys.argv[1:]:
        berkas, modul = buat_label(id_lot)
        isi = baca_label(berkas)
        status = "cocok" if isi == PORTAL + id_lot else "TIDAK TERBACA"
        print(f"{berkas.name}: {modul}x{modul} modul, dibaca ulang -> {isi} [{status}]")
