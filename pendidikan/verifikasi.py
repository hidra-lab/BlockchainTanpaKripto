"""Bab 18.3 - Verifikasi ijazah digital oleh pemberi kerja.

Pemeriksa hanya membutuhkan berkas kredensial dari lulusan dan akses baca ke blockchain;
ia tidak perlu menghubungi kampus. Jalankan dari folder proyek:
  python pendidikan/verifikasi.py pendidikan/keluaran/UNIV-2026-0001.json"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pendidikan.kredensial import baca, periksa_isi, sidik_jari  # noqa: E402
from rantai_cast import AKAR, alamat, cast, panggil  # noqa: E402

KAMPUS = json.loads((AKAR / "data" / "kampus.json").read_text())


def alasan_pencabutan(registri, nomor):
    """Membaca alasan dari event IjazahDicabut; `nomor` tidak di-index, jadi semua event dibaca."""
    log = json.loads(cast("logs", "--address", registri, "IjazahDicabut(string,address,string)",
                          "--from-block", "0", "--json"))
    for entri in log:
        n, alasan = [s.strip('"') for s in cast("decode-abi", "f()(string,string)", entri["data"],
                                                rpc=False).splitlines()]
        if n == nomor:
            return alasan
    return "(alasan tidak ditemukan)"


def periksa(kred):
    """Mengembalikan (keputusan, daftar (pemeriksaan, lulus, keterangan))."""
    registri = alamat("DeployBab18")["RegistriIjazahV3"]
    hasil = []
    masalah = periksa_isi(kred)
    hasil.append(("Format kredensial", not masalah, "lengkap" if not masalah else "; ".join(masalah)))
    if masalah:
        return "TIDAK SAH", hasil

    teks = panggil(registri, "lihat(string)((bytes32,address,uint64,bool))", kred["nomor"])
    sj, penerbit, waktu, dicabut = [b.strip() for b in teks.strip("()").split(",")]
    waktu = int(waktu.split()[0])
    hasil.append(("Tercatat di blockchain", waktu > 0, "ya" if waktu else f"nomor {kred['nomor']} tidak ada"))
    if not waktu:
        return "TIDAK SAH", hasil

    tanggal = datetime.fromtimestamp(waktu, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    cocok = sj == sidik_jari(kred)
    hasil.append(("Sidik jari cocok", cocok, "isi berkas sama dengan saat diterbitkan" if cocok
                  else "isi berkas berbeda dengan yang diterbitkan"))
    nama = KAMPUS.get(penerbit, "tidak dikenal")
    aktif = panggil(registri, "penerbit(address)(bool)", penerbit) == "true"
    hasil.append(("Penerbit terdaftar dan cocok", aktif and nama == kred["penerbit"],
                  f"{nama} ({penerbit[:10]}...), diterbitkan {tanggal}"))
    hasil.append(("Belum dicabut", dicabut == "false",
                  "masih berlaku" if dicabut == "false" else "dicabut: " + alasan_pencabutan(registri, kred["nomor"])))
    keputusan = "SAH" if all(lulus for _, lulus, _ in hasil) else ("DICABUT" if dicabut == "true" and cocok
                                                                  else "TIDAK SAH")
    return keputusan, hasil


if __name__ == "__main__":
    kred = baca(sys.argv[1])
    keputusan, hasil = periksa(kred)
    print(f"Ijazah {kred.get('nomor')} atas nama {kred.get('nama')}")
    for nama, lulus, ket in hasil:
        print(f"  [{'v' if lulus else 'x'}] {nama:30} {ket}")
    print(f"KEPUTUSAN: {keputusan}")
    sys.exit(0 if keputusan == "SAH" else 1)
