"""Bab 18.4 - Kampus tujuan memeriksa pengajuan transfer kredit lalu mengakuinya di blockchain.

Jalankan dari folder proyek (sebagai Institut Teknologi Contoh, akun Anvil 6):
  python pendidikan/transfer_kredit.py pendidikan/keluaran/pengajuan-2022014.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR, alamat, kirim, panggil  # noqa: E402

AKUN_TUJUAN, ALAMAT_TUJUAN = 6, "0x976EA74026E726554dB657fA54763abd0C3a0aa9"  # Institut Teknologi Contoh
KAMPUS = json.loads((AKAR / "data" / "kampus.json").read_text())
KESETARAAN = json.loads((AKAR / "data" / "kesetaraan_itc.json").read_text())
KONTRAK = alamat("DeployBab18")["TranskripKredit"]
MK = "(bytes32,string,string,uint8,string)"


def tupel(mk):
    """Struct MataKuliah dalam format cast; teks diberi tanda kutip agar boleh berisi koma."""
    return f'({mk["garam"]},"{mk["kode"]}","{mk["nama"]}",{mk["sks"]},"{mk["nilai"]}")'


pengajuan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
idt = pengajuan["id_transkrip"]
info = panggil(KONTRAK, "transkrip(bytes32)(bytes32,bytes32,address,uint16,uint64)", idt).split("\n")
if int(info[4].split()[0]) == 0:
    sys.exit(f"Transkrip {idt} tidak ditemukan di blockchain.")
id_mhs, kampus_asal = info[1], info[2]
print(f"Pengajuan {pengajuan['nama']} dari {KAMPUS.get(kampus_asal, kampus_asal)}, transkrip {idt[:12]}...")

for b in pengajuan["dibuka"]:
    mk, bukti = b["mata_kuliah"], "[" + ",".join(b["bukti"]) + "]"
    sah = panggil(KONTRAK, f"verifikasiMataKuliah(bytes32,{MK},bytes32[])(bool)", idt, tupel(mk), bukti) == "true"
    label = f"  {mk['kode']} {mk['nama']:30} {mk['sks']} SKS nilai {mk['nilai']:2}"
    if not sah:
        print(f"{label} -> bukti TIDAK SAH, ditolak")
    elif mk["kode"] not in KESETARAAN:
        print(f"{label} -> bukti sah, tetapi tidak ada mata kuliah setara")
    else:
        try:
            struk = kirim(AKUN_TUJUAN, KONTRAK, f"akuiKredit(bytes32,{MK},bytes32[],string)", idt, tupel(mk), bukti,
                          KESETARAAN[mk["kode"]])
            print(f"{label} -> diakui sebagai {KESETARAAN[mk['kode']]} (gas {int(struk['gasUsed'], 16):,})")
        except RuntimeError as galat:
            print(f"{label} -> DITOLAK: {str(galat).rsplit(': ', 1)[-1]}")

total = panggil(KONTRAK, "sksDiakui(bytes32,address)(uint256)", id_mhs, ALAMAT_TUJUAN)
print(f"Total SKS yang diakui Institut Teknologi Contoh untuk mahasiswa ini: {total}")
