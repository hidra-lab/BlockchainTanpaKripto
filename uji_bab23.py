"""Bab 23 - Uji menyeluruh: jejak data yang dihapus, komitmen bergaram, DPIA, dan bukti tanpa pengetahuan.

Syarat: Anvil baru berjalan, privasi/alamat.json, privasi/arsip, dan privasi/rahasia sudah dihapus (Langkah 8).
Jalankan dari folder proyek: python uji_bab23.py"""
import re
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


print("== A. Hak untuk dihapus ==")
J = "privasi/jejak.py"
jalankan(J, "siapkan")
jalankan(J, "catat", "2026150042", "Ani Lestari", "3.42")
jalankan(J, "hapus", "2026150042")
_, out = jalankan(J, "lihat", "2026150042")
periksa("setelah hapus(), state terkini kosong", "nama = ''" in out)
_, out = jalankan(J, "forensik", "2026150042")
periksa("nama masih terbaca dari event, data transaksi, dan state lama", out.count("Ani Lestari") == 3)
B = "privasi/bergaram.py"
jalankan(B, "siapkan")
jalankan(B, "catat", "2026150042", "Ani Lestari", "3.42")
_, out = jalankan(B, "periksa", "2026150042")
periksa("komitmen bergaram cocok selama arsip ada", "cocok dengan blockchain" in out)
_, out = jalankan(B, "forensik")
periksa("blockchain tidak memuat nama", "Ani" not in out and "komitmen 0x" in out)
jalankan(B, "hapus", "2026150042")
_, out = jalankan(B, "periksa", "2026150042")
periksa("setelah arsip dimusnahkan, komitmen tidak bisa dikaitkan", "tidak ada arsip" in out)

print("== B. Penilaian dampak (UU PDP) ==")
_, out = jalankan("privasi/dpia.py")
periksa("catatan naif mendapat 2 temuan tinggi", "Catatan nilai naif (Bab 23): 4 temuan (2 tinggi)" in out)
periksa("rekam medis wajib DPIA (Pasal 34)", re.search(r"TINGGI \] Pasal 34", out) is not None)

print("== C. Bukti tanpa pengetahuan ==")
Z = "privasi/zkp.py"
_, out = jalankan(Z, "interaktif")
periksa("bukti interaktif yang jujur cocok", "COCOK" in out)
_, out = jalankan(Z, "curang", "--putaran", "20")
periksa("penipu tidak lolos 20 putaran", "lolos 0 dari 1000" in out)
_, out = jalankan(Z, "simulasi")
periksa("simulator tanpa x membuat percakapan yang lolos", "yang lolos pemeriksaan: 1000" in out)
_, out = jalankan(Z, "bocor")
periksa("nonce yang dipakai ulang membocorkan rahasia", "SAMA: rahasia bocor" in out)

print("== D. Presensi dengan bukti di blockchain ==")
Pr = "privasi/presensi.py"
jalankan(Pr, "siapkan")
jalankan(Pr, "kunci", "ani")
kode, out = jalankan(Pr, "hadir", "ani", "KULIAH-01")
periksa("bukti Ani diterima kontrak", kode == 0 and "diterima kontrak" in out)
tx = re.search(r"transaksi (0x[0-9a-f]{64})", out).group(1)
kode, out = jalankan(Pr, "salin", "budi", tx, "KULIAH-02")
periksa("bukti yang disalin untuk titip absen ditolak", kode == 1 and "BuktiTidakSah" in out)
kode, out = jalankan(Pr, "hadir", "ani", "KULIAH-01")
periksa("presensi ganda di sesi yang sama ditolak", kode == 1 and "SudahHadir" in out)

print(f"\n{'SEMUA LULUS' if gagal == 0 else f'{gagal} PEMERIKSAAN GAGAL'}")
sys.exit(1 if gagal else 0)
