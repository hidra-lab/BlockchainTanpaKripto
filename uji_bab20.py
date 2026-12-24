"""Bab 20 - Uji menyeluruh: izin rekam medis, akses darurat, hak hapus, dan keaslian obat.

Syarat: Anvil baru, lalu DeployBab20 (Langkah 4) dan DeployObatBab20 (Langkah 10) sudah dipasang.
Jalankan dari folder proyek: python uji_bab20.py"""
import json
import subprocess
import sys

from kesehatan import brankas
from kesehatan.umum import AKUN
from rantai_cast import cast

gagal = 0


def periksa(nama, syarat, info=""):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}{'  | ' + info if info else ''}")
    gagal += not syarat


def jalankan(*perintah):
    h = subprocess.run([sys.executable, *perintah], capture_output=True, text=True)
    return h.returncode, (h.stdout + h.stderr).strip()


def izin(*a):
    return jalankan("kesehatan/izin.py", *a)


def rekam(*a):
    return jalankan("kesehatan/rekam.py", *a)


def obat(*a):
    return jalankan("kesehatan/obat.py", *a)


def majukan_waktu(hari):
    cast("rpc", "evm_increaseTime", str(hari * 86400))
    cast("rpc", "evm_mine")


print("== A. Persetujuan pasien ==")
kode, out = rekam("tambah", "puskesmas", "ani", "umum", "data/kesehatan/kunjungan-1.json")
periksa("tanpa izin, puskesmas tidak bisa menulis rekam", kode == 1 and "TanpaIzin" in out)
izin("beri", "ani", "puskesmas", "--kategori", "umum,lab,imunisasi", "--hari", "365", "--tulis")
kode, out = rekam("tambah", "puskesmas", "ani", "umum", "data/kesehatan/kunjungan-1.json")
periksa("dengan izin tulis, rekam #0 tercatat", kode == 0 and "Rekam #0" in out)
izin("beri", "ani", "lab", "--kategori", "lab", "--hari", "7", "--tulis")
kode, out = rekam("tambah", "lab", "ani", "lab", "data/kesehatan/lab-1.json")
periksa("laboratorium menulis hasil lab (rekam #1)", kode == 0 and "Rekam #1" in out)
kode, out = rekam("tambah", "lab", "ani", "umum", "data/kesehatan/kunjungan-1.json")
periksa("laboratorium tidak boleh menulis kategori umum", kode == 1 and "TanpaIzin" in out)
periksa("rekam yang ditolak tidak meninggalkan berkas di brankas", len(list(brankas.BRANKAS.glob("*.enc"))) == 2)

print("== B. Akses berbasis izin dan jejak audit ==")
izin("beri", "ani", "rs", "--kategori", "lab", "--hari", "30")
kode, out = rekam("buka", "rs", "1")
periksa("RS membuka hasil lab yang diizinkan", kode == 0 and "hemoglobin" in out and "akses biasa" in out)
kode, out = rekam("buka", "rs", "0")
periksa("RS tidak boleh membuka rekam umum", kode == 1 and "TanpaIzin" in out)
kode, out = rekam("tambah", "rs", "ani", "lab", "data/kesehatan/lab-1.json")
periksa("izin baca saja tidak bisa menulis", kode == 1 and "TanpaIzin" in out)
log = json.loads(cast("logs", "--address", brankas.kontrak("IzinRekamMedis"), "--from-block", "0", "--json"))
tx_akses = [e["transactionHash"] for e in log if e["topics"][0] in brankas.TOPIK]  # transaksi bukaRekam
try:
    brankas.serahkan_isi(1, tx_akses[-1], AKUN["rs"][1])
    periksa("bukti akses yang sama tidak bisa dipakai ulang", False)
except PermissionError as g:
    periksa("bukti akses yang sama tidak bisa dipakai ulang", "sudah pernah" in str(g))
try:
    brankas.serahkan_isi(1, tx_akses[-1], AKUN["puskesmas"][1])
    periksa("bukti milik RS tidak bisa dipakai puskesmas", False)
except PermissionError:
    periksa("bukti milik RS tidak bisa dipakai puskesmas", True)

print("== C. Akses darurat (break-glass) ==")
kode, out = rekam("darurat", "puskesmas", "0", "pasien pingsan")
periksa("faskes tanpa layanan darurat ditolak", kode == 1 and "BukanLayananDarurat" in out)
kode, out = rekam("darurat", "rs", "0", "")
periksa("akses darurat wajib menyebut alasan", kode == 1 and "AlasanKosong" in out)
kode, out = rekam("darurat", "rs", "0", "pasien tidak sadar di IGD")
periksa("IGD membuka rekam umum tanpa izin, ditandai darurat", kode == 0 and "akses darurat" in out)

print("== D. Masa berlaku dan pencabutan ==")
majukan_waktu(8)
kode, out = izin("status", "ani")
periksa("izin laboratorium kedaluwarsa setelah 8 hari", "KEDALUWARSA" in out)
kode, out = rekam("tambah", "lab", "ani", "lab", "data/kesehatan/lab-1.json")
periksa("izin kedaluwarsa tidak bisa dipakai", kode == 1 and "TanpaIzin" in out)
izin("cabut", "ani", "rs")
kode, out = rekam("buka", "rs", "1")
periksa("setelah dicabut, RS tidak bisa membuka lagi", kode == 1 and "TanpaIzin" in out)
kode, out = rekam("jejak", "ani")
periksa("jejak mencatat akses biasa, darurat, dan pencabutan",
        out.count("Diakses") == 1 and "alasan: pasien tidak sadar di IGD" in out and "IzinDicabut" in out)

print("== E. Hak hapus (crypto-shredding) ==")
kode, out = rekam("hapus", "ani", "1")
periksa("pasien meminta rekam #1 dihapus", kode == 0 and "dimusnahkan" in out)
kode, out = rekam("buka", "puskesmas", "1")
periksa("isi rekam #1 tidak bisa dibuka lagi", kode == 1 and "dimusnahkan" in out)
kode, out = rekam("buka", "puskesmas", "0")
periksa("rekam lain tetap utuh", kode == 0 and "ISPA" in out)

print("== F. Keaslian obat dan vaksin ==")
kode, out = obat("daftar", "VAKSIN-HB-2026-07", "Vaksin Hepatitis B 10 mcg", "--kedaluwarsa-hari", "180")
seri = open("kesehatan/keluaran/seri-VAKSIN-HB-2026-07.txt").read().split()
periksa("produsen mendaftarkan 5 kemasan vaksin", kode == 0 and len(seri) == 5)
kode, out = obat("serahkan", seri[0])
periksa("apotek menyerahkan kemasan asli", kode == 0)
kode, out = obat("serahkan", seri[0])
periksa("kemasan salinan (seri sama) ditolak", kode == 1 and "SudahDiserahkan" in out)
kode, out = obat("periksa", "VAKSIN-HB-2026-07-0000000000")
periksa("nomor seri karangan terdeteksi", "TIDAK TERDAFTAR" in out)
obat("daftar", "AMOKS-2026-03", "Amoksisilin 500 mg", "--kedaluwarsa-hari", "30", "--jumlah", "1")
majukan_waktu(31)
amoks = open("kesehatan/keluaran/seri-AMOKS-2026-03.txt").read().split()
kode, out = obat("serahkan", amoks[0])
periksa("obat kedaluwarsa tidak bisa diserahkan", kode == 1 and "Kedaluwarsa" in out)
obat("tarik", "VAKSIN-HB-2026-07")
kode, out = obat("serahkan", seri[1])
periksa("batch yang ditarik tidak bisa diserahkan", kode == 1 and "BatchDitarikKembali" in out)

print(f"\n{'SEMUA LULUS' if gagal == 0 else f'{gagal} PEMERIKSAAN GAGAL'}")
sys.exit(1 if gagal else 0)
