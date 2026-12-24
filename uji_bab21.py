"""Bab 21 - Uji menyeluruh: tanah, pengadaan, karya, energi, dan pemungutan suara.

Syarat: Anvil baru berjalan. Skrip ini memasang kelima kontrak sendiri.
Jalankan dari folder proyek: python uji_bab21.py"""
import shutil
import subprocess
import sys

from publik.umum import RAHASIA
from rantai_cast import cast

NIB = "32.04.01.02.00123"
SERTIPIKAT, AKTA = "data/publik/sertipikat-00123.json", "data/publik/akta-jual-beli.json"
BAST = "data/publik/bast-termin-1.json"
KARYA, KARYA_UBAH = "data/publik/karya/senja-di-pelabuhan.txt", "data/publik/karya/senja-diubah.txt"
gagal = 0


def periksa(nama, syarat):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}")
    gagal += not syarat


def jalankan(skrip, *argumen):
    h = subprocess.run([sys.executable, f"publik/{skrip}.py", *map(str, argumen)], capture_output=True, text=True)
    return h.returncode, (h.stdout + h.stderr).strip()


def majukan_waktu(detik):
    cast("rpc", "evm_increaseTime", str(detik))
    cast("rpc", "evm_mine")


shutil.rmtree(RAHASIA, ignore_errors=True)
for k in ["RegistriTanah", "PengadaanTerbuka", "BuktiKarya", "SertifikatEnergi", "PemungutanSuara"]:
    kode, out = jalankan("pasang", k)
    if kode != 0:
        sys.exit(out)

print("== A. Sertifikat tanah ==")
jalankan("tanah", "daftar", NIB, "budi", 240, SERTIPIKAT)
kode, out = jalankan("tanah", "ajukan", "citra", NIB, "budi", AKTA)
periksa("bukan pemegang tidak bisa mengajukan peralihan", kode == 1 and "BukanPemegang" in out)
jalankan("tanah", "ajukan", "budi", NIB, "citra", AKTA)
kode, out = jalankan("tanah", "sahkan", NIB)
periksa("kantor tidak bisa mengesahkan sebelum pembeli menerima", kode == 1 and "BelumDiterima" in out)
jalankan("tanah", "terima", "citra", NIB)
jalankan("tanah", "blokir", NIB, "gugatan perdata (contoh)")
kode, out = jalankan("tanah", "sahkan", NIB)
periksa("bidang yang diblokir tidak bisa beralih", kode == 1 and "SedangDiblokir" in out)
jalankan("tanah", "buka-blokir", NIB)
kode, out = jalankan("tanah", "sahkan", NIB)
periksa("peralihan tiga pihak disahkan", kode == 0 and "Pemegang sekarang: Citra" in out)
kode, _ = jalankan("tanah", "periksa", NIB, SERTIPIKAT)
periksa("sertipikat lama tidak lagi berlaku", kode == 1)

print("== B. Pengadaan ==")
jalankan("pengadaan", "paket", 1, "Rehabilitasi saluran irigasi", 500_000_000, "--hari-tawar", 7, "--hari-buka", 2)
for penyedia, harga in (("cv_a", 470_000_000), ("cv_b", 455_000_000), ("cv_c", 520_000_000)):
    jalankan("pengadaan", "tawar", penyedia, 1, harga)
kode, out = jalankan("pengadaan", "buka", "cv_a", 1)
periksa("penawaran tidak bisa dibuka sebelum batas", kode == 1 and "DiLuarJadwal" in out)
majukan_waktu(7 * 86400 + 1)
kode, out = jalankan("pengadaan", "tawar", "cv_a", 1, 400_000_000)
periksa("penawaran terlambat ditolak", kode == 1 and "DiLuarJadwal" in out)
for penyedia in ("cv_a", "cv_b", "cv_c"):
    kode, out = jalankan("pengadaan", "buka", penyedia, 1)
periksa("penawaran di atas HPS gugur", "GUGUR" in out)
majukan_waktu(2 * 86400)
kode, out = jalankan("pengadaan", "tetapkan", 1)
periksa("harga terendah yang sah menang", kode == 0 and "CV Bina Karya" in out and "455.000.000" in out)
kode, out = jalankan("pengadaan", "bayar", 1, 136_500_000, BAST)
periksa("pembayaran tanpa BAST yang disetujui ditolak", kode == 1 and "BastBelumDisetujui" in out)
jalankan("pengadaan", "bast", 1, BAST)
kode, out = jalankan("pengadaan", "bayar", 1, 460_000_000, BAST)
periksa("pembayaran melebihi nilai kontrak ditolak", kode == 1 and "MelebihiNilaiKontrak" in out)
kode, out = jalankan("pengadaan", "bayar", 1, 136_500_000, BAST)
periksa("pembayaran termin 1 tercatat", kode == 0)
kode, out = jalankan("pengadaan", "bayar", 1, 136_500_000, BAST)
periksa("satu BAST hanya untuk satu pembayaran", kode == 1 and "BastBelumDisetujui" in out)

print("== C. Karya kreatif ==")
jalankan("karya", "catat", "dewi", KARYA, "Senja di Pelabuhan")
kode, out = jalankan("karya", "catat", "eko", KARYA, "Senja versi Eko")
periksa("berkas yang sama tidak bisa dicatat ulang", kode == 1 and "SudahDicatat" in out)
kode, out = jalankan("karya", "periksa", KARYA_UBAH)
periksa("satu kata diubah: sidik jari berbeda", "belum pernah dicatat" in out)
kode, out = jalankan("karya", "lisensi", "eko", KARYA, "eko", "--hari", 30)
periksa("hanya pencatat yang bisa memberi lisensi", kode == 1 and "BukanPencatat" in out)
jalankan("karya", "lisensi", "dewi", KARYA, "eko", "--hari", 30)
kode, out = jalankan("karya", "cek", KARYA, "eko")
periksa("penerima lisensi boleh memakai karya", "BOLEH" in out)
majukan_waktu(31 * 86400)
kode, out = jalankan("karya", "cek", KARYA, "eko")
periksa("lisensi berakhir setelah 30 hari", "TIDAK boleh" in out)

print("== D. Sertifikat energi ==")
kode, out = jalankan("energi", "lapor", 202609, 2600)
periksa("meter yang belum terdaftar ditolak", kode == 1 and "BukanMeter" in out)
jalankan("energi", "daftar", "PLTS Atap Koperasi Contoh")
kode, out = jalankan("energi", "lapor", 202609, 2600)
periksa("2.600 kWh menjadi 2 sertifikat", kode == 0 and "2 sertifikat baru" in out)
kode, out = jalankan("energi", "lapor", 202609, 2600)
periksa("periode yang sama tidak bisa dilaporkan ulang", kode == 1 and "PeriodeSudahDilaporkan" in out)
kode, out = jalankan("energi", "lapor", 202610, 1500)
periksa("sisa 600 kWh dibawa ke periode berikutnya", "2 sertifikat baru" in out)
jalankan("energi", "alihkan", "budi", 0, "citra")
jalankan("energi", "pensiunkan", "citra", 0, "PT Pabrik Contoh 2026")
kode, out = jalankan("energi", "pensiunkan", "citra", 0, "klaim kedua")
periksa("sertifikat tidak bisa diklaim dua kali", kode == 1 and "SudahDipensiunkan" in out)
kode, out = jalankan("energi", "alihkan", "citra", 0, "budi")
periksa("sertifikat pensiun tidak bisa dialihkan", kode == 1 and "SudahDipensiunkan" in out)

print("== E. Pemungutan suara ==")
jalankan("suara", "mulai", 3)
for pemilih, kandidat in (("budi", 2), ("citra", 1), ("pemeriksa", 2), ("cv_a", 3)):
    jalankan("suara", "pilih", pemilih, kandidat)
kode, out = jalankan("suara", "pilih", "budi", 1)
periksa("satu pemilih satu suara", kode == 1 and "SudahMemilih" in out)
kode, out = jalankan("suara", "bukti", "budi")
periksa("RISIKO: pilihan bisa dibuktikan sebelum dibuka", "TERBUKTI" in out)
majukan_waktu(86400 + 1)
for pemilih in ("budi", "citra", "pemeriksa"):
    jalankan("suara", "buka", pemilih)
kode, out = jalankan("suara", "hasil")
periksa("perolehan dihitung dari suara yang dibuka", "kandidat 2: 2 suara" in out and "kandidat 1: 1 suara" in out)
kode, out = jalankan("suara", "lacak")
periksa("RISIKO: pilihan setiap alamat terbaca publik", "Anggota 2" in out and "memilih kandidat 1" in out)
majukan_waktu(86400)
kode, out = jalankan("suara", "buka", "cv_a")
periksa("RISIKO: suara yang tidak dibuka tepat waktu hangus", kode == 1 and "DiLuarJadwal" in out)

print(f"\n{'SEMUA LULUS' if gagal == 0 else f'{gagal} PEMERIKSAAN GAGAL'}")
sys.exit(1 if gagal else 0)
