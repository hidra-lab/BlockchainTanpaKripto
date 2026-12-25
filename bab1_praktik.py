"""Bab 1 - Laboratorium: buku besar bersama dan uji "perlukah blockchain?".

Hanya memakai pustaka bawaan Python, jadi bisa dijalankan sebelum menyiapkan
lingkungan lengkap di Bab 5.

Jalankan:
    python bab1_praktik.py            # bagian A dan B
    python bab1_praktik.py --tanya    # menilai kasus Anda sendiri
"""
import copy
import hashlib
import json
import sys

# ---------------------------------------------------------------------------
# Bagian A - Satu catatan, tiga salinan
# ---------------------------------------------------------------------------

IJAZAH = [
    {"nomor": "UNIV-2026-0001", "nim": "2021001", "nama": "Andi", "predikat": "Memuaskan"},
    {"nomor": "UNIV-2026-0002", "nim": "2021002", "nama": "Budi", "predikat": "Sangat Memuaskan"},
    {"nomor": "UNIV-2026-0003", "nim": "2021003", "nama": "Citra", "predikat": "Cumlaude"},
]


def sidik_jari(data):
    """SHA-256 dari data dalam bentuk JSON yang urutan kuncinya tetap."""
    teks = json.dumps(data, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


def buat_buku_besar(catatan):
    """Setiap baris menyimpan sidik jari baris sebelumnya, sehingga baris-baris saling terkunci."""
    buku, sebelumnya = [], "0" * 64
    for i, isi in enumerate(catatan, start=1):
        baris = {"no": i, "isi": isi, "sidik_sebelumnya": sebelumnya}
        baris["sidik"] = sidik_jari({k: v for k, v in baris.items() if k != "sidik"})
        buku.append(baris)
        sebelumnya = baris["sidik"]
    return buku


def periksa(buku):
    """Mengembalikan nomor baris pertama yang rusak, atau None bila utuh."""
    sebelumnya = "0" * 64
    for baris in buku:
        isi_tanpa_sidik = {k: v for k, v in baris.items() if k != "sidik"}
        if baris["sidik_sebelumnya"] != sebelumnya or baris["sidik"] != sidik_jari(isi_tanpa_sidik):
            return baris["no"]
        sebelumnya = baris["sidik"]
    return None


def bagian_a():
    print("=== A. Satu catatan, tiga salinan ===")
    asli = buat_buku_besar(IJAZAH)
    salinan = {pihak: copy.deepcopy(asli) for pihak in ("Universitas", "Perusahaan", "Kementerian")}
    for baris in asli:
        print(f"baris {baris['no']}: {baris['isi']['nama']:6} {baris['isi']['predikat']:17} "
              f"sidik {baris['sidik'][:12]}...")

    print("\nOknum mengubah predikat Budi di salinan Perusahaan...")
    salinan["Perusahaan"][1]["isi"]["predikat"] = "Cumlaude"

    print("\nPemeriksaan setiap salinan:")
    for pihak, buku in salinan.items():
        rusak = periksa(buku)
        status = "utuh" if rusak is None else f"RUSAK mulai baris {rusak}"
        print(f"  {pihak:12}: {status}")

    print("\nOknum menutupi jejak: semua sidik di salinan Perusahaan dihitung ulang...")
    salinan["Perusahaan"] = buat_buku_besar([baris["isi"] for baris in salinan["Perusahaan"]])
    print("  Perusahaan  :", "utuh" if periksa(salinan["Perusahaan"]) is None else "rusak")

    print("\nMembandingkan sidik baris terakhir antarpihak:")
    ujung = {pihak: buku[-1]["sidik"] for pihak, buku in salinan.items()}
    suara = {}
    for pihak, sidik in ujung.items():
        suara.setdefault(sidik, []).append(pihak)
        print(f"  {pihak:12}: {sidik[:12]}...")
    mayoritas = max(suara.values(), key=len)
    print("Versi yang dipegang mayoritas:", ", ".join(mayoritas))


# ---------------------------------------------------------------------------
# Bagian B - Perlukah blockchain? (Wust dan Gervais, 2018)
# ---------------------------------------------------------------------------

PERTANYAAN = [
    ("state", "Apakah Anda perlu menyimpan data (state)?"),
    ("banyak_penulis", "Apakah ada lebih dari satu pihak yang menulis data?"),
    ("pihak_tepercaya", "Adakah pihak ketiga tepercaya yang selalu daring dan diterima semua pihak?"),
    ("penulis_dikenal", "Apakah semua penulis data dikenal?"),
    ("saling_percaya", "Apakah semua penulis saling percaya?"),
    ("verifikasi_publik", "Apakah publik perlu memverifikasi data?"),
]

TIDAK_PERLU = "Tidak perlu blockchain"


def perlu_blockchain(j):
    """Mengikuti alur keputusan Wust dan Gervais. `j` berisi jawaban True/False per kunci."""
    if not j["state"]:
        return TIDAK_PERLU, "tidak ada data yang perlu disimpan"
    if not j["banyak_penulis"]:
        return TIDAK_PERLU, "hanya satu pihak yang menulis; basis data biasa cukup"
    if j["pihak_tepercaya"]:
        return TIDAK_PERLU, "serahkan pengelolaan data kepada pihak tepercaya itu"
    if not j["penulis_dikenal"]:
        return "Blockchain publik (permissionless)", "penulis tidak dikenal, siapa pun boleh ikut"
    if j["saling_percaya"]:
        return TIDAK_PERLU, "penulis saling percaya; basis data bersama cukup"
    if j["verifikasi_publik"]:
        return "Blockchain berizin publik", "penulis dikenal, tidak saling percaya, publik ikut memeriksa"
    return "Blockchain berizin privat", "penulis dikenal, tidak saling percaya, hanya anggota yang memeriksa"


KASUS = {
    "Sistem akademik satu kampus": dict(
        state=True, banyak_penulis=False, pihak_tepercaya=False,
        penulis_dikenal=True, saling_percaya=True, verifikasi_publik=False),
    "Verifikasi ijazah lewat layanan pusat kementerian": dict(
        state=True, banyak_penulis=True, pihak_tepercaya=True,
        penulis_dikenal=True, saling_percaya=False, verifikasi_publik=True),
    "Konsorsium kampus lintas negara, diperiksa perusahaan": dict(
        state=True, banyak_penulis=True, pihak_tepercaya=False,
        penulis_dikenal=True, saling_percaya=False, verifikasi_publik=True),
    "Catatan donasi terbuka yang boleh ditulis siapa saja": dict(
        state=True, banyak_penulis=True, pihak_tepercaya=False,
        penulis_dikenal=False, saling_percaya=False, verifikasi_publik=True),
}


def bagian_b():
    print("\n=== B. Perlukah blockchain? ===")
    for nama, jawaban in KASUS.items():
        hasil, alasan = perlu_blockchain(jawaban)
        print(f"- {nama}\n    -> {hasil} ({alasan})")


# Jawaban yang langsung mengakhiri alur keputusan.
BERHENTI = {"state": False, "banyak_penulis": False, "pihak_tepercaya": True,
            "penulis_dikenal": False, "saling_percaya": True}


def tanya(masukan=input):
    print("Jawab y (ya) atau t (tidak).")
    jawaban = {}
    for kunci, teks in PERTANYAAN:
        while True:
            isi = masukan(f"{teks} [y/t] ").strip().lower()
            if isi in ("y", "t"):
                jawaban[kunci] = isi == "y"
                break
        if BERHENTI.get(kunci) == jawaban[kunci]:
            break
    lengkap = {k: jawaban.get(k, False) for k, _ in PERTANYAAN}
    hasil, alasan = perlu_blockchain(lengkap)
    print(f"\nHasil: {hasil} ({alasan})")
    return hasil


if __name__ == "__main__":
    if "--tanya" in sys.argv:
        tanya()
    else:
        bagian_a()
        bagian_b()
