"""Bab 24 - Uji menyeluruh: rollup optimistik, jembatan dua rantai, serta throughput dan latensi.

Syarat: dua Anvil baru berjalan (port 8545 dan port 8546 dengan --chain-id 31338),
dan skala/alamat.json, skala/batch, serta skala/rahasia sudah dihapus (Langkah 6).
Jalankan dari folder proyek: python uji_bab24.py"""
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


def angka(pola, teks):
    cocok = re.search(pola, teks)
    return float(cocok.group(1).replace(",", "")) if cocok else float("nan")


print("== A. Rollup optimistik ==")
R = "skala/rollup.py"
jalankan(R, "siapkan")
_, out = jalankan(R, "satuan", "--jumlah", "64")
gas_satuan = angka(r"([\d,]+) gas per ijazah", out)
_, out = jalankan(R, "ajukan", "--jumlah", "64")
gas_batch = angka(r"([\d,]+) gas per ijazah", out)
periksa("batch 64 ijazah paling sedikit 10 kali lebih hemat gas per ijazah", gas_batch * 10 < gas_satuan)
_, out = jalankan(R, "verifikasi", "0", "IJZ-2026-0007")
periksa("ijazah belum sah selama masa sanggah", "BELUM SAH" in out)
jalankan(R, "ajukan", "--jumlah", "64", "--curang")
_, out = jalankan(R, "periksa")
periksa("penjaga menemukan batch curang dan membatalkannya", "AKAR TIDAK COCOK" in out and "batch dibatalkan" in out)
periksa("batch jujur tidak disanggah", "Batch 0: 64 daun, akar cocok" in out)
jalankan(R, "majukan", "3600")
_, out = jalankan(R, "verifikasi", "0", "IJZ-2026-0007")
periksa("setelah masa sanggah, ijazah di batch jujur sah", out.endswith("SAH") and "BELUM" not in out)
_, out = jalankan(R, "verifikasi", "1", "IJZ-2026-0070")
periksa("ijazah di batch yang dibatalkan tidak sah", "BELUM SAH" in out)

print("== B. Jembatan dua rantai ==")
J = "skala/jembatan.py"
_, out = jalankan(J, "siapkan")
periksa("gerbang terpasang di rantai A dan B", "chain id 31337" in out and "chain id 31338" in out)
jalankan(J, "kirim", "2026150042", "IF201", "3", "A")
jalankan(J, "kirim", "2026150042", "IF305", "2", "B")
_, out = jalankan(J, "relai", "--relayer", "3")
periksa("satu tanda tangan ditolak", "TandaTanganKurang(1, 2)" in out)
_, out = jalankan(J, "relai", "--relayer", "3", "9")
periksa("tanda tangan bukan relayer ditolak", "BukanRelayer(0xa0Ee7A142d267C1f36714E4a8F75612F20a79720)" in out)
_, out = jalankan(J, "relai", "--relayer", "3", "4", "--ubah-sks", "6")
periksa("isi yang diubah setelah ditandatangani ditolak", "DITOLAK: BukanRelayer" in out)
_, out = jalankan(J, "relai", "--relayer", "3", "4")
periksa("dua tanda tangan sah: kedua pesan diterima", out.count("diterima di rantai B") == 2)
_, out = jalankan(J, "relai", "--relayer", "4", "5", "--ulang", "1")
periksa("pesan yang sama tidak bisa diterima dua kali", "SudahDiproses" in out)
_, out = jalankan(J, "lihat", "2026150042")
periksa("rantai B mengakui 5 SKS", "total 5 SKS diakui" in out and "IF305: 2 SKS, nilai B" in out)

print("== C. Throughput dan latensi ==")
U = "skala/ukur.py"
_, out = jalankan(U, "teori")
periksa("batas teoretis dihitung dari batas gas", "paling banyak 661 transaksi per blok" in out)
_, out = jalankan(U, "uji", "--jumlah", "30", "--blok", "2", "--batas-gas", "300000")
periksa("blok kecil: paling banyak 6 transaksi per blok", angka(r"masuk ke (\d+) blok", out) >= 5 and "0 gagal" in out)
tps_satuan = angka(r"= ([\d.]+) ijazah/detik", out)
_, out = jalankan(U, "uji", "--jumlah", "320", "--blok", "2", "--batas-gas", "300000", "--batch", "64")
periksa("rollup memuat lebih banyak ijazah per detik di blok yang sama", angka(r"= ([\d.]+) ijazah/detik", out) > 5 * tps_satuan)

print()
print("SEMUA LULUS" if gagal == 0 else f"{gagal} PEMERIKSAAN GAGAL")
sys.exit(1 if gagal else 0)
