"""Bab 19 - Uji menyeluruh: ketertelusuran kopi dari panen sampai kafe, sensor IoT, dan kode QR.

Syarat: Anvil baru dan DeployBab19 sudah dipasang (Langkah 2). Jalankan dari folder proyek: python uji_bab19.py"""
import json
import subprocess
import sys

from pasok.rantai import DOKUMEN, info_lot, jejak

L = "KOPI-2026-001"
K = [f"{L}-K0{i}" for i in range(1, 5)]
gagal = 0


def periksa(nama, syarat, info=""):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}{'  | ' + info if info else ''}")
    gagal += not syarat


def jalankan(*perintah):
    """Menjalankan skrip Bab 19; mengembalikan (kode keluar, seluruh keluaran)."""
    h = subprocess.run([sys.executable, *perintah], capture_output=True, text=True)
    return h.returncode, (h.stdout + h.stderr).strip()


def catat(*argumen):
    return jalankan("pasok/catat.py", *argumen)


print("== A. Dari kebun sampai kemasan ==")
kode, _ = catat("panen", L, "--berat-kg", "600", "--data", "data/kopi/panen.json")
periksa("petani mencatat panen 600 kg", kode == 0 and info_lot(L)["berat"] == 600_000)
kode, out = catat("panen", L, "--berat-kg", "10")
periksa("nomor lot tidak boleh dipakai dua kali", kode == 1 and "LotSudahAda" in out)
kode, _ = catat("olah", "petani", L, "olah basah dan jemur", "--berat-kg", "100", "--data", "data/kopi/olah.json")
periksa("olah basah dan jemur: 100 kg biji hijau", kode == 0 and info_lot(L)["berat"] == 100_000)
catat("serahkan", "petani", "pengolah", L)
periksa("serah terima menunggu konfirmasi", info_lot(L)["pemegang"].lower() == "0x70997970c51812dc3a010c7d01b50e0d17dc79c8")
kode, out = catat("terima", "distributor", L)
periksa("pihak lain tidak bisa mengambil alih", kode == 1 and "BukanCalonPenerima" in out)
catat("terima", "pengolah", L)
kode, out = catat("olah", "petani", L, "sangrai", "--berat-kg", "80")
periksa("petani tidak lagi boleh mencatat setelah menyerahkan", kode == 1 and "BukanPemegang" in out)
catat("olah", "pengolah", L, "sangrai", "--berat-kg", "84", "--data", "data/kopi/sangrai.json")
kode, out = catat("olah", "pengolah", L, "timbang", "--berat-kg", "90")
periksa("berat tidak boleh bertambah", kode == 1 and "BeratBertambah(84000, 90000)" in out)
kode, _ = catat("kemas", L, "--jumlah", "4", "--berat-g", "250")
periksa("dikemas menjadi 4 kemasan 250 g", kode == 0 and info_lot(K[3])["induk"] == L)
kode, out = catat("kemas", L, "--jumlah", "400", "--berat-g", "250")
periksa("kemasan melebihi berat lot ditolak", kode == 1 and "MelebihiBerat(83000, 100000)" in out)

print("== B. Distribusi dan sensor IoT ==")
catat("serahkan", "pengolah", "distributor", *K)
kode, _ = catat("terima", "distributor", *K)
periksa("distributor menerima 4 kemasan sekaligus", kode == 0)
kode, out = jalankan("pasok/sensor.py", "kirim", "normal", K[0])
periksa("sensor belum terdaftar ditolak", kode == 1 and "AlatBukanMilikPemegang" in out)
jalankan("pasok/sensor.py", "daftar")
kode, out = jalankan("pasok/sensor.py", "kirim", "normal", K[0], K[1])
periksa("perjalanan normal tercatat tanpa peringatan", kode == 0 and "PERINGATAN" not in out)
kode, out = jalankan("pasok/sensor.py", "kirim", "panas", K[2], K[3])
periksa("suhu 32,7 C menandai lot", out.count("PERINGATAN") == 2 and info_lot(K[2])["ditandai"])
kode, out = jalankan("pasok/sensor.py", "kirim", "panas", K[2])
periksa("ringkasan sensor yang sama tidak bisa dikirim ulang", kode == 1 and "SensorSudahDicatat" in out)
catat("serahkan", "distributor", "pengecer", *K)
catat("terima", "pengecer", *K)
periksa("kafe memegang semua kemasan", all(info_lot(k)["pemegang"].lower().startswith("0xa0ee") for k in K))

print("== C. Pelacakan, dokumen, dan kode QR ==")
kode, out = jalankan("pasok/lacak.py", K[0])
periksa("jejak K01: 2 lot, 12 peristiwa, dokumen cocok", kode == 0 and "2 lot, 12 peristiwa, semua dokumen cocok" in out)
kode, out = jalankan("pasok/lacak.py", K[2])
periksa("jejak K03 menampilkan peringatan", "PERINGATAN" in out)
olah = next(p for p in jejak(L)[0]["peristiwa"] if p["jenis"] == "olah basah dan jemur")
berkas = DOKUMEN / f"{olah['sidik']}.json"
asli = berkas.read_text()
berkas.write_text(json.dumps({**json.loads(asli), "kadar_air_persen": 11}))
kode, out = jalankan("pasok/lacak.py", K[0])
periksa("dokumen yang diubah terdeteksi", kode == 1 and "[DIUBAH]" in out)
berkas.write_text(asli)
kode, out = jalankan("pasok/qr.py", K[0])
periksa("kode QR dibuat dan terbaca ulang", kode == 0 and "[cocok]" in out)
from pasok.portal_lacak import app  # noqa: E402

klien = app.test_client()
r = klien.get(f"/lacak/{K[0]}")
periksa("portal K01: status aman", r.status_code == 200 and "tercatat lengkap" in r.text)
r = klien.get(f"/lacak/{K[2]}")
periksa("portal K03: status perhatian", r.status_code == 200 and "Perhatian" in r.text)
periksa("portal: lot tidak dikenal -> 404", klien.get("/lacak/KOPI-9999-999").status_code == 404)

print("\nSemua pemeriksaan lulus." if gagal == 0 else f"\n{gagal} pemeriksaan gagal.")
sys.exit(1 if gagal else 0)
