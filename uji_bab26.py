"""Bab 26 - Uji menyeluruh: menerbitkan, menunjukkan, memeriksa, menangguhkan, dan mencabut kredensial.

Syarat: Anvil baru berjalan di port 8545, dan berkas serta folder kredensial dari percobaan sebelumnya sudah dihapus
(lihat Langkah 6). Jalankan dari folder proyek: python uji_bab26.py"""
import subprocess
import sys

gagal = 0
V = "kredensial/vc.py"


def periksa(nama, syarat):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}")
    gagal += not syarat


def jalankan(*argumen):
    h = subprocess.run([sys.executable, V, *argumen], capture_output=True, text=True)
    return h.returncode, (h.stdout + h.stderr).strip()


def verifikasi(berkas, untuk, nonce):
    return jalankan("verifikasi", f"kredensial/presentasi/{berkas}.json", "--untuk", untuk, "--nonce", nonce)


print("== A. Menerbitkan dan memeriksa ==")
jalankan("siapkan")
_, out = jalankan("terbitkan", "ani", "--nama", "Ani Lestari", "--nim", "2026150042", "--mitra", "PT Contoh", "--nilai", "A")
periksa("kredensial 0 diterbitkan untuk ani", "Kredensial 0 diterbitkan" in out)
jalankan("tunjukkan", "ani", "0", "--buka", "nama,mitra,nilai", "--untuk", "hrd-pt-maju", "--nonce", "81723")
kode, out = verifikasi("ani-0", "hrd-pt-maju", "81723")
periksa("presentasi yang sah diterima", kode == 0 and out.endswith("DITERIMA"))
periksa("hanya klaim yang dipilih yang terbuka", "nim=" not in out and "nama=Ani Lestari" in out)

print("== B. Serangan ==")
kode, out = verifikasi("ani-0", "hrd-pt-lain", "5555")
periksa("presentasi yang dipakai ulang untuk pemeriksa lain ditolak", kode == 1 and "GAGAL  presentasi dibuat untuk" in out)
jalankan("tunjukkan", "ani", "0", "--buka", "nama,nilai", "--untuk", "hrd-pt-maju", "--nonce", "99", "--palsukan", "nilai=A+")
kode, out = verifikasi("ani-0", "hrd-pt-maju", "99")
periksa("nilai yang dipalsukan pemegang ditolak", kode == 1 and "tidak cocok dengan kredensial: nilai" in out)
jalankan("terbitkan", "budi", "--oleh", "penyusup", "--nama", "Budi", "--nim", "2026150077", "--mitra", "PT Palsu", "--nilai", "A")
jalankan("tunjukkan", "budi", "1", "--buka", "nama,nilai", "--untuk", "hrd-pt-maju", "--nonce", "7")
kode, out = verifikasi("budi-1", "hrd-pt-maju", "7")
periksa("kredensial dari penerbit yang tidak tepercaya ditolak", kode == 1 and "TIDAK ada di daftar penerbit tepercaya" in out)

print("== C. Status di rantai ==")
jalankan("tunjukkan", "ani", "0", "--buka", "nama", "--untuk", "hrd-pt-maju", "--nonce", "8")
jalankan("tangguhkan", "0")
kode, out = verifikasi("ani-0", "hrd-pt-maju", "8")
periksa("kredensial yang ditangguhkan ditolak", kode == 1 and "suspension untuk indeks 0: DIKENAKAN" in out)
jalankan("pulihkan", "0")
kode, _ = verifikasi("ani-0", "hrd-pt-maju", "8")
periksa("setelah dipulihkan, kredensial diterima lagi", kode == 0)
jalankan("cabut", "0")
_, out = jalankan("batal-cabut", "0")
periksa("pencabutan tidak bisa dibatalkan", "PencabutanPermanen(0)" in out)
kode, out = verifikasi("ani-0", "hrd-pt-maju", "8")
periksa("kredensial yang dicabut ditolak", kode == 1 and "revocation untuk indeks 0: DIKENAKAN" in out)

print()
print("SEMUA LULUS" if gagal == 0 else f"{gagal} PEMERIKSAAN GAGAL")
sys.exit(1 if gagal else 0)
