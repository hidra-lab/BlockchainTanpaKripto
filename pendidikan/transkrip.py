"""Bab 18.4 - Transkrip sebagai pohon Merkle: kampus asal menerbitkan, mahasiswa membuka sebagian.

Kampus asal (akun Anvil 1):
  python pendidikan/transkrip.py terbitkan data/transkrip_budi.json
Mahasiswa memilih mata kuliah yang dibuka untuk kampus tujuan:
  python pendidikan/transkrip.py buka pendidikan/keluaran/transkrip-2022014-20251.json IF301 IF305"""
import hashlib
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pendidikan import merkle  # noqa: E402
from rantai_cast import AKAR, alamat, kirim  # noqa: E402

KELUARAN = AKAR / "pendidikan" / "keluaran"


def id_mahasiswa(nim, garam):
    """NIM tidak ditulis ke blockchain; yang ditulis hanya hash NIM bergaram."""
    return "0x" + hashlib.sha256(f"{nim}:{garam}".encode()).hexdigest()


def terbitkan(berkas):
    data = json.loads(Path(berkas).read_text(encoding="utf-8"))
    data["garam"] = "0x" + secrets.token_hex(32)
    for mk in data["mata_kuliah"]:
        mk["garam"] = "0x" + secrets.token_hex(32)
    pohon = merkle.bangun([merkle.daun(mk) for mk in data["mata_kuliah"]])
    akar, sks = merkle.hx(pohon[-1][0]), sum(mk["sks"] for mk in data["mata_kuliah"])
    idm = id_mahasiswa(data["nim"], data["garam"])
    kontrak = alamat("DeployBab18")["TranskripKredit"]
    struk = kirim(1, kontrak, "terbitkanTranskrip(bytes32,uint16,bytes32,uint16)", idm, data["periode"], akar, sks)
    data["id_transkrip"] = struk["logs"][0]["topics"][1]  # topics[0] = tanda event, topics[1] = idTranskrip
    KELUARAN.mkdir(exist_ok=True)
    keluar = KELUARAN / f"transkrip-{data['nim']}-{data['periode']}.json"
    keluar.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Transkrip {data['nama']} periode {data['periode']}: {len(data['mata_kuliah'])} mata kuliah, {sks} SKS")
    for i, (mk, d) in enumerate(zip(data["mata_kuliah"], pohon[0])):
        print(f"  daun {i}  {mk['kode']}  {mk['nama']:31} {mk['sks']} SKS  {mk['nilai']:2}  {merkle.hx(d)[:14]}...")
    print(f"  tingkat pohon : {' -> '.join(str(len(t)) for t in pohon)} simpul")
    print(f"  akar Merkle   : {akar}")
    print(f"  id mahasiswa  : {idm}")
    print(f"  id transkrip  : {data['id_transkrip']}")
    print(f"Dicatat di blockchain: blok {int(struk['blockNumber'], 16)}, gas {int(struk['gasUsed'], 16):,}")
    print(f"Salinan lengkap untuk mahasiswa: {keluar.relative_to(AKAR)}")


def buka(berkas, kode_dipilih):
    data = json.loads(Path(berkas).read_text(encoding="utf-8"))
    semua = data["mata_kuliah"]
    pohon = merkle.bangun([merkle.daun(mk) for mk in semua])
    dibuka = []
    for kode in kode_dipilih:
        i = next((i for i, mk in enumerate(semua) if mk["kode"] == kode), None)
        if i is None:
            sys.exit(f"Mata kuliah {kode} tidak ada di transkrip.")
        dibuka.append({"mata_kuliah": semua[i], "bukti": [merkle.hx(b) for b in merkle.bukti(pohon, i)]})
    pengajuan = {"id_transkrip": data["id_transkrip"], "nama": data["nama"], "dibuka": dibuka}
    keluar = KELUARAN / f"pengajuan-{data['nim']}.json"
    keluar.write_text(json.dumps(pengajuan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Dibuka {len(dibuka)} dari {len(semua)} mata kuliah; {len(semua) - len(dibuka)} lainnya tetap tertutup.")
    for b in dibuka:
        mk = b["mata_kuliah"]
        print(f"  {mk['kode']} {mk['nama']} ({mk['sks']} SKS, nilai {mk['nilai']}): bukti {len(b['bukti'])} hash")
    print(f"Berkas pengajuan untuk kampus tujuan: {keluar.relative_to(AKAR)}")


if __name__ == "__main__":
    perintah = sys.argv[1] if len(sys.argv) > 1 else ""
    if perintah == "terbitkan" and len(sys.argv) == 3:
        terbitkan(sys.argv[2])
    elif perintah == "buka" and len(sys.argv) >= 4:
        buka(sys.argv[2], sys.argv[3:])
    else:
        sys.exit(__doc__)
