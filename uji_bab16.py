"""Bab 16 - Uji menyeluruh: off-chain IPFS, pola hash-on-chain, dan oracle berkuorum.

Syarat (lihat Langkah 15): Anvil baru dengan DeployBab16, daemon IPFS (`ipfs daemon --offline`),
dan sumber data oracle (`python -m http.server 8090 --directory oracle/sumber`).
Jalankan dari folder proyek: python uji_bab16.py"""
import subprocess
import sys
import time

from rantai_cast import alamat, kirim, panggil

K = alamat()
gagal = 0


def periksa(nama, syarat, info=""):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}{'  | ' + info if info else ''}")
    gagal += not syarat


def jalankan(*perintah):
    """Menjalankan skrip Python Bab 16 dan mengembalikan (kode keluar, baris terakhir keluaran)."""
    h = subprocess.run([sys.executable, *perintah], capture_output=True, text=True)
    return h.returncode, (h.stdout.strip().splitlines() or [h.stderr.strip()])[-1]


print("== A. Data ijazah diterbitkan dan PDF dibuat ==")
sj_data = {"UNIV-2026-0001": "0x255f99ab5bc2b492213ad4157a7aa6bca7b86eaec425c0679a4af5e4da100b03",
           "UNIV-2026-0002": "0x7a369fb42e46d00d55c1e826ad5784268583c51573bab9115e6dd78b7f6dffd3"}
for nomor, sj in sj_data.items():
    kirim(1, K["RegistriIjazahV3"], "terbitkan(string,bytes32)", nomor, sj)
    kode, _ = jalankan("arsip/buat_pdf.py", f"data/ijazah/{nomor}.json")
    periksa(f"PDF {nomor} dibuat", kode == 0)

print("== B. Arsip ke IPFS dan blockchain ==")
for nomor in sj_data:
    kode, baris = jalankan("arsip/arsipkan.py", f"arsip/keluaran/{nomor}.pdf")
    periksa(f"arsipkan {nomor}", kode == 0, baris)
kode, baris = jalankan("arsip/arsipkan.py", "arsip/keluaran/UNIV-2026-0001.pdf")
periksa("arsip ulang tidak menimpa kunci lama", kode == 1 and "sudah diarsipkan" in baris, baris)

print("== C. Verifikasi oleh perusahaan ==")
kunci = "arsip/keluaran/UNIV-2026-0001.kunci"
kode, baris = jalankan("arsip/verifikasi_berkas.py", "UNIV-2026-0001", kunci)
periksa("berkas asli SAH", kode == 0 and "SAH" in baris, baris)
kode, baris = jalankan("arsip/verifikasi_berkas.py", "UNIV-2026-0002", kunci)
periksa("kunci milik ijazah lain ditolak", kode == 1 and "kunci tidak cocok" in baris, baris)
palsu = subprocess.Popen([sys.executable, "arsip/gateway_palsu.py", "arsip/keluaran/UNIV-2026-0002.pdf.enc"],
                         stdout=subprocess.DEVNULL)
time.sleep(1)
kode, baris = jalankan("arsip/verifikasi_berkas.py", "UNIV-2026-0001", kunci, "http://127.0.0.1:8081")
palsu.terminate()
periksa("gateway palsu ketahuan", kode == 1 and "tidak sesuai CID" in baris, baris)
kirim(1, K["RegistriIjazahV3"], "cabut(string,string)", "UNIV-2026-0002", "salah predikat")
kode, baris = jalankan("arsip/verifikasi_berkas.py", "UNIV-2026-0002", "arsip/keluaran/UNIV-2026-0002.kunci")
periksa("ijazah dicabut ditolak", kode == 1 and "dicabut" in baris, baris)

print("== D. Oracle akreditasi dengan kuorum 2 dari 3 ==")
O = K["OracleAkreditasi"]
hasil = "hasil(uint256)((string,bool,string,uint64))"
kirim(2, O, "minta(string)", "SI-UC")
jalankan("oracle/node_oracle.py", "--akun", "3")
jalankan("oracle/node_oracle.py", "--akun", "4", "--bohong")
periksa("1 jujur + 1 curang: belum ada kuorum", ", false," in panggil(O, hasil, 1))
jalankan("oracle/node_oracle.py", "--akun", "5")
akhir = panggil(O, hasil, 1)
periksa("kuorum menetapkan data jujur", '"Baik Sekali"' in akhir and ", true," in akhir, akhir)
kirim(2, O, "minta(string)", "TI-UC")
for akun in ["3", "5"]:
    jalankan("oracle/node_oracle.py", "--akun", akun)
periksa("permintaan kedua selesai oleh 2 node jujur", '"Unggul", 1912982400' in panggil(O, hasil, 2), panggil(O, hasil, 2))

print("\nSemua pemeriksaan lulus." if gagal == 0 else f"\n{gagal} pemeriksaan gagal.")
sys.exit(1 if gagal else 0)
