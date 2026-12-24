"""Bab 22 - Uji menyeluruh: serangan 51%, Sybil, reentrancy, audit, multisig, dan Shamir.

Syarat: Anvil baru berjalan, keamanan/alamat.json dan keamanan/rahasia sudah dihapus (Langkah 12).
Jalankan dari folder proyek: python uji_bab22.py"""
import json
import subprocess
import sys

from rantai_cast import cast

gagal = 0


def periksa(nama, syarat):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}")
    gagal += not syarat


def jalankan(*perintah):
    h = subprocess.run([sys.executable, *perintah], capture_output=True, text=True)
    return h.returncode, (h.stdout + h.stderr).strip()


print("== A. Serangan 51% ==")
_, out = jalankan("keamanan/serangan51.py", "peragaan", "--q", "0.3", "--z", "3")
periksa("penyerang 30% menyerah, pencabutan tetap ada", "menyerah" in out and "HILANG" not in out)
_, out = jalankan("keamanan/serangan51.py", "peragaan", "--q", "0.6", "--z", "3")
periksa("penyerang 60% menghapus pencabutan dengan rantai yang valid", "Rantai valid" in out and "HILANG" in out)

print("== B. Serangan Sybil ==")
for versi in ("terbuka", "tertutup"):
    jalankan("keamanan/sybil.py", "siapkan", versi)
    jalankan("keamanan/sybil.py", "jujur", versi)
    kode, _ = jalankan("keamanan/sybil.py", "serang", versi, "--identitas", "8")
    _, out = jalankan("keamanan/sybil.py", "hasil", versi)
    parkir = int(out.splitlines()[3].split()[3])
    if versi == "terbuka":
        periksa("pendaftaran terbuka: 8 alamat palsu mengalahkan 5 responden", kode == 0 and parkir == 8)
    else:
        periksa("pendaftaran tertutup: alamat palsu ditolak", kode == 1 and parkir == 0)

print("== C. Reentrancy ==")
for versi in ("rentan", "aman"):
    jalankan("keamanan/reentrancy.py", "siapkan", versi)
    _, out = jalankan("keamanan/reentrancy.py", "serang", versi)
    kode, out_ani = jalankan("keamanan/reentrancy.py", "ani", versi)
    if versi == "rentan":
        periksa("versi rentan: penyerang menguras 10 voucher", "voucher milik penyerang   : 10" in out)
        periksa("versi rentan: Ani tidak kebagian", kode == 1 and "KuotaHabis" in out_ani)
    else:
        periksa("versi aman: penyerang hanya mendapat 1 voucher", "voucher milik penyerang   : 1" in out)
        periksa("versi aman: Ani tetap mendapat voucher", kode == 0 and "voucher milik Ani         : 1" in out_ani)

print("== D. Audit ==")
_, out = jalankan("keamanan/audit.py")
periksa("uji properti menemukan reentrancy pada versi rentan", "versi rentan: GAGAL" in out)
periksa("uji properti lulus pada versi aman", "versi aman  : LULUS" in out)
periksa("laporan audit memuat 4 temuan manual", "Temuan tinjauan manual: 4" in out)

print("== E. Multisig dan Shamir ==")
M = "keamanan/multisig.py"
SERT = "data/keamanan/sertifikat-001.json"
jalankan(M, "siapkan")
kode, out = jalankan(M, "langsung", "rektor", "SERT-2026-001", SERT)
periksa("rektor tidak bisa menulis ke registri secara langsung", kode == 1 and "BukanPemilik" in out)
jalankan(M, "terbitkan", "biro", "SERT-2026-001", SERT)
kode, out = jalankan(M, "jalankan", "biro", "0")
periksa("satu kunci tidak cukup untuk menjalankan usulan", kode == 1 and "BelumCukup(1, 2)" in out)
jalankan(M, "setujui", "rektor", "0")
kode, _ = jalankan(M, "jalankan", "rektor", "0")
_, out = jalankan(M, "status")
periksa("dua dari tiga menerbitkan sertifikat", kode == 0 and "SERT-2026-001  sidik jari" in out)
baru = json.loads(cast("wallet", "new", "--json", rpc=False))[0]
jalankan("keamanan/shamir.py", "bagi", baru["private_key"])
_, out = jalankan("keamanan/shamir.py", "gabung", *[f"keamanan/rahasia/pecahan/pecahan-{i}.txt" for i in (2, 4, 5)])
periksa("tiga pecahan Shamir memulihkan kunci baru", baru["address"] in out)
_, out = jalankan("keamanan/shamir.py", "gabung", *[f"keamanan/rahasia/pecahan/pecahan-{i}.txt" for i in (1, 3)])
periksa("dua pecahan Shamir tidak cukup", baru["address"] not in out)
jalankan(M, "ganti", "rektor", "biro", baru["address"])
jalankan(M, "setujui", "wakil", "1")
jalankan(M, "jalankan", "wakil", "1")
kode, out = jalankan(M, "terbitkan", "biro", "SERT-2026-002", "data/keamanan/sertifikat-002.json")
periksa("kunci biro yang lama tidak berlaku lagi", kode == 1 and "BukanPenandatangan" in out)
cast("rpc", "anvil_setBalance", baru["address"], hex(10**18))
kode, _ = jalankan(M, "--kunci", baru["private_key"], "terbitkan", "kunci", "SERT-2026-002",
                   "data/keamanan/sertifikat-002.json")
jalankan(M, "setujui", "rektor", "2")
jalankan(M, "jalankan", "rektor", "2")
_, out = jalankan(M, "status")
periksa("kunci biro yang baru bisa mengusulkan", kode == 0 and "SERT-2026-002  sidik jari" in out)

print(f"\n{'SEMUA LULUS' if gagal == 0 else f'{gagal} PEMERIKSAAN GAGAL'}")
sys.exit(1 if gagal else 0)
