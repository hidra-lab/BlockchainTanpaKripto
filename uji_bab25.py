"""Bab 25 - Uji menyeluruh: kelayakan, arsitektur, tata kelola konsorsium, biaya, dan pemeriksaan kesehatan.

Syarat: Anvil baru berjalan di port 8545, dan proyek/alamat.json serta proyek/keluaran sudah dihapus.
Jalankan dari folder proyek: python uji_bab25.py"""
import subprocess
import sys

gagal = 0


def periksa(nama, syarat):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}")
    gagal += not syarat


def jalankan(*perintah):
    h = subprocess.run([sys.executable, *perintah], capture_output=True, text=True)
    return h.returncode, (h.stdout + h.stderr).strip()


print("== A. Kelayakan dan arsitektur ==")
_, out = jalankan("proyek/kelayakan.py")
periksa("tiga ide mendapat tiga keputusan berbeda",
        "LANJUT KE PURWARUPA" in out and "HENTIKAN" in out and "PERBAIKI DULU" in out)
kode, out = jalankan("proyek/arsitektur.py", "data/proyek/rancangan-awal.json")
periksa("rancangan awal: 6 masalah ditemukan, kode keluar 1", kode == 1 and "5 dari 11 pemeriksaan lulus" in out)
kode, out = jalankan("proyek/arsitektur.py", "data/proyek/rancangan.json")
periksa("rancangan perbaikan: semua lulus, kode keluar 0", kode == 0 and "10 dari 10 pemeriksaan lulus" in out)

print("== B. Tata kelola konsorsium ==")
T = "proyek/tatakelola.py"
jalankan(T, "siapkan")
_, out = jalankan(T, "catat", "kampus-a", "uji")
periksa("anggota belum bisa mencatat sebelum disetujui", "BukanPenerbit" in out)
jalankan(T, "usul-penerbit", "kampus-a", "kampus-a")
_, out = jalankan(T, "laksanakan", "kampus-a", "0")
periksa("satu dukungan belum cukup", "TidakTerbuka(0, 0)" in out)
jalankan(T, "pilih", "kampus-b", "0", "setuju")
_, out = jalankan(T, "laksanakan", "kampus-a", "0")
periksa("usulan yang disetujui menunggu masa tunda", "BelumBolehDilaksanakan" in out)
jalankan(T, "majukan", "86400")
_, out = jalankan(T, "laksanakan", "kampus-a", "0")
periksa("setelah masa tunda, usulan dilaksanakan", "dilaksanakan oleh kampus-a" in out)
_, out = jalankan(T, "catat", "kampus-a", "uji")
periksa("penerbit yang disetujui bisa mencatat", "mencatat sertifikat" in out)
_, out = jalankan(T, "usul-anggota", "penyusup", "penyusup", "Penyusup")
periksa("bukan anggota tidak bisa mengusulkan", "BukanAnggota" in out)
jalankan(T, "usul-anggota", "kementerian", "industri", "PT Mitra Industri")
jalankan(T, "pilih", "kampus-b", "1", "setuju")
jalankan(T, "majukan", "86400")
jalankan(T, "laksanakan", "kementerian", "1")
jalankan(T, "usul-penerbit", "industri", "industri")
jalankan(T, "pilih", "kampus-a", "2", "tolak")
_, out = jalankan(T, "pilih", "kampus-b", "2", "tolak")
periksa("dua penolakan dari empat anggota menggagalkan usulan", "status kini Ditolak" in out)
_, out = jalankan(T, "status")
periksa("anggota baru menaikkan kuorum menjadi 3 dari 4", "Kuorum: 3 dari 4" in out)

print("== C. Biaya ==")
_, out = jalankan("proyek/biaya.py", "ukur")
periksa("gas pencatatan terukur", "catat_satu_sertifikat" in out)
_, out = jalankan("proyek/biaya.py", "hitung")
periksa("tiga pilihan dihitung beserta titik impas", out.count("Rp") >= 9 and "Titik impas" in out)

print("== D. Pemeriksaan kesehatan ==")
kode, out = jalankan("proyek/sehat.py")
periksa("jaringan sehat setelah skenario", kode == 0 and out.endswith("SEHAT"))
jalankan(T, "usul-penerbit", "kampus-b", "kampus-b")
jalankan(T, "majukan", "518400")
kode, out = jalankan("proyek/sehat.py")
periksa("usulan yang hampir kedaluwarsa diingatkan", kode == 1 and "usulan 3 masih terbuka" in out)
jalankan(T, "pilih", "kampus-a", "3", "setuju")
jalankan(T, "pilih", "kementerian", "3", "setuju")
jalankan(T, "majukan", "86400")
kode, out = jalankan("proyek/sehat.py")
periksa("usulan yang siap tetapi belum dilaksanakan diingatkan", kode == 1 and "belum dilaksanakan" in out)
jalankan(T, "laksanakan", "kampus-b", "3")
kode, out = jalankan("proyek/sehat.py")
periksa("setelah dilaksanakan, jaringan kembali sehat", kode == 0)

print()
print("SEMUA LULUS" if gagal == 0 else f"{gagal} PEMERIKSAAN GAGAL")
sys.exit(1 if gagal else 0)
