"""Bab 18 - Uji menyeluruh: ijazah digital bergaram, verifikasi, pencabutan, dan transfer kredit.

Syarat: Anvil baru dan DeployBab18 sudah dipasang (Langkah 2). Jalankan dari folder proyek: python uji_bab18.py"""
import io
import json
import secrets
import subprocess
import sys
from pathlib import Path

from pendidikan import merkle
from pendidikan.kredensial import baca, buat, simpan, sidik_jari
from rantai_cast import alamat, kirim

K = alamat("DeployBab18")
KELUARAN = Path("pendidikan/keluaran")
SEMENTARA = KELUARAN / "uji"
gagal = 0


def periksa(nama, syarat, info=""):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}{'  | ' + info if info else ''}")
    gagal += not syarat


def jalankan(*perintah):
    """Menjalankan skrip Bab 18; mengembalikan (kode keluar, seluruh keluaran)."""
    h = subprocess.run([sys.executable, *perintah], capture_output=True, text=True)
    return h.returncode, (h.stdout + h.stderr).strip()


def akhir(teks):
    return teks.splitlines()[-1]


def tupel(mk):
    """Sama dengan tupel() di pendidikan/transfer_kredit.py."""
    return f'({mk["garam"]},"{mk["kode"]}","{mk["nama"]}",{mk["sks"]},"{mk["nilai"]}")'


print("== A. Penerbitan ==")
kode, out = jalankan("pendidikan/layanan_kampus.py", "terbitkan", "data/ijazah/UNIV-2026-0001.json")
periksa("UnivA menerbitkan ijazah Andi", kode == 0, out.splitlines()[0])
andi = baca(KELUARAN / "UNIV-2026-0001.json")
periksa("kredensial berisi garam 32 byte", len(andi.get("garam", "")) == 66)
kode, out = jalankan("pendidikan/layanan_kampus.py", "wisuda", "data/wisuda_2026.csv")
periksa("wisuda: 5 ijazah dalam 1 transaksi", kode == 0, akhir(out))

print("== B. Verifikasi ==")
kode, out = jalankan("pendidikan/verifikasi.py", str(KELUARAN / "UNIV-2026-0001.json"))
periksa("ijazah asli: SAH", kode == 0 and akhir(out) == "KEPUTUSAN: SAH")
SEMENTARA.mkdir(parents=True, exist_ok=True)
simpan({**andi, "predikat": "Sangat Memuaskan"}, SEMENTARA / "diubah.json")
kode, out = jalankan("pendidikan/verifikasi.py", str(SEMENTARA / "diubah.json"))
periksa("predikat diubah: TIDAK SAH", kode == 1 and "[x] Sidik jari cocok" in out)
simpan({**andi, "nomor": "UNIV-2026-9999"}, SEMENTARA / "karangan.json")
kode, out = jalankan("pendidikan/verifikasi.py", str(SEMENTARA / "karangan.json"))
periksa("nomor karangan: TIDAK SAH", kode == 1 and "[x] Tercatat di blockchain" in out)
# UnivB menerbitkan kredensial yang mengaku dari Universitas Contoh, langsung lewat kontrak
palsu = buat({**baca("data/ijazah/UNIV-2026-0002.json"), "nomor": "UNIV-2026-0777"})
kirim(6, K["RegistriIjazahV3"], "terbitkan(string,bytes32)", palsu["nomor"], sidik_jari(palsu))
simpan(palsu, SEMENTARA / "beda-penerbit.json")
kode, out = jalankan("pendidikan/verifikasi.py", str(SEMENTARA / "beda-penerbit.json"))
periksa("kampus lain mengaku Universitas Contoh: TIDAK SAH", kode == 1 and "[x] Penerbit terdaftar" in out)
kode, out = jalankan("pendidikan/serangan_tebak.py")
periksa("tanpa garam: NIM dan predikat tertebak", "DITEMUKAN setelah" in out)
periksa("dengan garam: tidak tertebak", "tidak ditemukan setelah 15,000" in out)

print("== C. Pencabutan ==")
kode, out = jalankan("pendidikan/layanan_kampus.py", "--akun", "6", "cabut", "UNIV-2026-0101", "coba")
periksa("UnivB tidak boleh mencabut ijazah UnivA", kode == 1 and "BukanPenerbitAsli" in out, out)
kode, out = jalankan("pendidikan/layanan_kampus.py", "cabut", "UNIV-2026-0103", "salah input predikat")
periksa("UnivA mencabut ijazahnya sendiri", kode == 0)
kode, out = jalankan("pendidikan/verifikasi.py", str(KELUARAN / "UNIV-2026-0103.json"))
periksa("verifikasi menampilkan alasan pencabutan", akhir(out) == "KEPUTUSAN: DICABUT" and "salah input" in out)
from pendidikan.portal_verifikasi import app  # noqa: E402

klien = app.test_client()
for berkas, harapan in [("UNIV-2026-0001.json", "SAH"), ("UNIV-2026-0103.json", "DICABUT")]:
    with open(KELUARAN / berkas, "rb") as f:
        r = klien.post("/", data={"berkas": (f, berkas)}, content_type="multipart/form-data")
    periksa(f"portal: {berkas} -> {harapan}", r.status_code == 200 and f'class="hasil {harapan}"' in r.text)
r = klien.post("/", data={"berkas": (io.BytesIO(b"bukan json"), "x.json")}, content_type="multipart/form-data")
periksa("portal: berkas bukan JSON ditolak", r.status_code == 400)

print("== D. Transkrip dan transfer kredit ==")
kode, out = jalankan("pendidikan/transkrip.py", "terbitkan", "data/transkrip_budi.json")
periksa("UnivA menerbitkan akar Merkle transkrip", kode == 0, akhir(out.split("\nSalinan")[0]))
gas8 = int(out.split("gas ")[-1].split()[0].replace(",", ""))
kode, out = jalankan("pendidikan/transkrip.py", "buka", str(KELUARAN / "transkrip-2022014-20251.json"),
                     "IF301", "IF305", "IF306")
periksa("Budi membuka 3 dari 8 mata kuliah", kode == 0)
pengajuan = KELUARAN / "pengajuan-2022014.json"
kode, out = jalankan("pendidikan/transfer_kredit.py", str(pengajuan))
periksa("UnivB mengakui 2 mata kuliah setara (5 SKS)", akhir(out).endswith(": 5") and out.count("diakui sebagai") == 2)
kode, out = jalankan("pendidikan/transfer_kredit.py", str(pengajuan))
periksa("pengakuan ulang ditolak", out.count("SudahDiakui") == 2 and akhir(out).endswith(": 5"))
isi = json.loads(pengajuan.read_text())
isi["dibuka"][2]["mata_kuliah"]["nilai"] = "A"  # nilai asli IF306 adalah B
(SEMENTARA / "pengajuan-diubah.json").write_text(json.dumps(isi))
kode, out = jalankan("pendidikan/transfer_kredit.py", str(SEMENTARA / "pengajuan-diubah.json"))
periksa("nilai diubah: bukti tidak sah", "IF306" in out and "bukti TIDAK SAH" in out)
mk = isi["dibuka"][0]
try:
    kirim(1, K["TranskripKredit"], "akuiKredit(bytes32,(bytes32,string,string,uint8,string),bytes32[],string)",
          isi["id_transkrip"], tupel(mk["mata_kuliah"]), "[" + ",".join(mk["bukti"]) + "]", "IF301")
    periksa("kampus asal tidak boleh mengakui transkripnya sendiri", False)
except RuntimeError as galat:
    periksa("kampus asal tidak boleh mengakui transkripnya sendiri", "KampusAsalSendiri" in str(galat))
daun64 = [merkle.daun({"garam": "0x" + secrets.token_hex(32), "kode": f"MK{i:03d}", "nama": "Contoh", "sks": 2,
                       "nilai": "A"}) for i in range(64)]
akar64 = merkle.hx(merkle.bangun(daun64)[-1][0])
struk = kirim(1, K["TranskripKredit"], "terbitkanTranskrip(bytes32,uint16,bytes32,uint16)",
              "0x" + secrets.token_hex(32), 20251, akar64, 128)
gas64 = int(struk["gasUsed"], 16)
periksa("biaya akar tidak bergantung jumlah mata kuliah", abs(gas64 - gas8) < 500,
        f"8 mata kuliah {gas8:,} gas, 64 mata kuliah {gas64:,} gas")

print("\nSemua pemeriksaan lulus." if gagal == 0 else f"\n{gagal} pemeriksaan gagal.")
sys.exit(1 if gagal else 0)
