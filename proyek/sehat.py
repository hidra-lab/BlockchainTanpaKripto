"""Bab 25.4 - Pemeriksaan kesehatan rutin untuk jaringan konsorsium yang sudah berjalan.

  python proyek/sehat.py

Keluar dengan kode 0 bila semua sehat dan 1 bila ada PERINGATAN, sehingga bisa dijadwalkan
(misalnya dengan cron setiap jam) dan dihubungkan ke sistem pemantauan."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from proyek.tatakelola import STATUS  # noqa: E402
from proyek.umum import PERAN, hash_piagam, kontrak, panggil, pastikan_hidup, rpc  # noqa: E402

SALDO_MINIMUM = 1.0  # ether; penerbit perlu gas untuk mencatat sertifikat
SISA_WAKTU_MINIMUM = 86400  # detik; usulan yang akan kedaluwarsa dalam 1 hari perlu diingatkan
peringatan = 0


def lapor(sehat, pesan):
    global peringatan
    print(f"  {'OK' if sehat else 'PERINGATAN':10}  {pesan}")
    peringatan += not sehat


pastikan_hidup("A")
blok = rpc("A", "eth_getBlockByNumber", "latest", False)
sekarang = int(blok["timestamp"], 16)
print(f"Pemeriksaan pada blok {int(blok['number'], 16)}")
for nama in ("KonsorsiumTataKelola", "RegistriPenerbit"):
    lapor(True, f"kontrak {nama} ada di {kontrak(nama)}")

n = int(panggil("KonsorsiumTataKelola", "jumlahAnggota()(uint256)"))
lapor(n >= 3, f"{n} anggota, kuorum {panggil('KonsorsiumTataKelola', 'kuorum()(uint256)')}"
      + ("" if n >= 3 else "; kurang dari 3 anggota, satu pihak terlalu menentukan"))

di_rantai = panggil("KonsorsiumTataKelola", "piagam()(bytes32)")
versi = panggil("KonsorsiumTataKelola", "versiPiagam()(uint256)")
lapor(di_rantai == hash_piagam(), f"piagam versi {versi} di rantai "
      + ("sama dengan berkas data/proyek/piagam.md" if di_rantai == hash_piagam()
         else "BERBEDA dengan berkas data/proyek/piagam.md; usulkan perubahan lewat usul-piagam"))

masa_tunda = int(panggil("KonsorsiumTataKelola", "masaTunda()(uint64)").split()[0])
masa_berlaku = int(panggil("KonsorsiumTataKelola", "masaBerlaku()(uint64)").split()[0])  # "604800 [6.048e5]"
for i in range(int(panggil("KonsorsiumTataKelola", "jumlahUsulan()(uint256)"))):
    status = STATUS[int(panggil("KonsorsiumTataKelola", "status(uint256)(uint8)", i))]
    u = panggil("KonsorsiumTataKelola", "usulan(uint256)((address,address,bytes,string,uint64,uint64,uint32,uint32,bool))", i)
    bagian = u.strip("()").split(", ")
    dibuat, disetujui = int(bagian[-5].split()[0]), int(bagian[-4].split()[0])
    if status == "Terbuka":
        sisa = dibuat + masa_berlaku - sekarang
        lapor(sisa > SISA_WAKTU_MINIMUM, f"usulan {i} masih terbuka, kedaluwarsa dalam {sisa // 3600} jam")
    elif status == "Disetujui":
        siap = disetujui + masa_tunda <= sekarang
        lapor(not siap, f"usulan {i} disetujui" + (", sudah boleh dilaksanakan tetapi belum dilaksanakan" if siap
                                                   else f", boleh dilaksanakan dalam {(disetujui + masa_tunda - sekarang) // 3600} jam"))

for nama, (_, alamat) in PERAN.items():
    if panggil("RegistriPenerbit", "penerbit(address)(bool)", alamat) == "true":
        saldo = int(rpc("A", "eth_getBalance", alamat, "latest"), 16) / 1e18
        lapor(saldo >= SALDO_MINIMUM, f"penerbit {nama}: saldo {saldo:,.2f} ether")

print("SEHAT" if peringatan == 0 else f"{peringatan} PERINGATAN")
sys.exit(1 if peringatan else 0)
