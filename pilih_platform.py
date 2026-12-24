"""Bab 12 - Membantu memilih platform blockchain.
Bagian 1: alur keputusan Wust & Gervais (2018). Bagian 2: matriks keputusan berbobot.
Jalankan: python pilih_platform.py"""

TIDAK_PERLU = "tidak perlu blockchain"
PERMISSIONLESS = "blockchain tanpa izin (permissionless)"
PUBLIK_BERIZIN = "blockchain berizin publik (public permissioned)"
PRIVAT_BERIZIN = "blockchain berizin privat (private permissioned)"


def perlu_blockchain(simpan_state, banyak_penulis, ada_ttp_online, penulis_dikenal,
                     penulis_dipercaya, verifikasi_publik):
    """Mengikuti urutan pertanyaan Wust & Gervais. Mengembalikan (hasil, alasan)."""
    if not simpan_state:
        return TIDAK_PERLU, "tidak ada data yang perlu disimpan"
    if not banyak_penulis:
        return TIDAK_PERLU, "hanya satu penulis, basis data biasa cukup"
    if ada_ttp_online:
        return TIDAK_PERLU, "ada pihak tepercaya yang selalu daring"
    if not penulis_dikenal:
        return PERMISSIONLESS, "penulis tidak dikenal"
    if penulis_dipercaya:
        return TIDAK_PERLU, "semua penulis saling percaya"
    if verifikasi_publik:
        return PUBLIK_BERIZIN, "penulis dikenal, tidak saling percaya, publik perlu memeriksa"
    return PRIVAT_BERIZIN, "penulis dikenal, tidak saling percaya, data hanya untuk anggota"


SKENARIO = [
    ("Ijazah satu kampus", dict(simpan_state=True, banyak_penulis=False, ada_ttp_online=False,
                                penulis_dikenal=True, penulis_dipercaya=True, verifikasi_publik=True)),
    ("Ijazah lewat satu pangkalan data nasional", dict(simpan_state=True, banyak_penulis=True, ada_ttp_online=True,
                                                       penulis_dikenal=True, penulis_dipercaya=False, verifikasi_publik=True)),
    ("Konsorsium universitas, HRD ikut memeriksa", dict(simpan_state=True, banyak_penulis=True, ada_ttp_online=False,
                                                        penulis_dikenal=True, penulis_dipercaya=False, verifikasi_publik=True)),
    ("Rantai pasok kopi, harga beli rahasia", dict(simpan_state=True, banyak_penulis=True, ada_ttp_online=False,
                                                   penulis_dikenal=True, penulis_dipercaya=False, verifikasi_publik=False)),
    ("Siapa pun boleh mencatat karya terbuka", dict(simpan_state=True, banyak_penulis=True, ada_ttp_online=False,
                                                    penulis_dikenal=False, penulis_dipercaya=False, verifikasi_publik=True)),
]

# Bobot kriteria (jumlah 100) untuk konsorsium ijazah. Ubah sesuai kebutuhan instansi Anda.
BOBOT = {
    "kendali anggota": 20,
    "kerahasiaan data": 15,
    "biaya terprediksi": 15,
    "verifikasi publik": 15,
    "ekosistem & SDM": 15,
    "kemudahan operasi": 10,
    "kedaulatan data": 10,
}

# Nilai 1 (lemah) sampai 5 (kuat). Ini CONTOH penilaian penulis untuk kasus ijazah,
# bukan peringkat resmi; alasannya dibahas di subbab 12.3 dan 12.4.
NILAI = {
    "Ethereum publik":       [1, 1, 2, 5, 5, 4, 1],
    "Polygon PoS":           [1, 1, 4, 4, 4, 4, 1],
    "Avalanche L1 berizin":  [4, 3, 4, 3, 3, 2, 4],
    "Hyperledger Fabric":    [5, 5, 5, 2, 3, 2, 5],
    "Besu jaringan berizin": [5, 3, 5, 2, 4, 3, 5],
    "Corda":                 [5, 5, 5, 1, 2, 2, 5],
}


def skor(bobot, nilai):
    """Skor berbobot 0-100: jumlah (bobot x nilai) dibagi nilai maksimum 5."""
    if sum(bobot.values()) != 100:
        raise ValueError("jumlah bobot harus 100")
    return {p: round(sum(b * n for b, n in zip(bobot.values(), v)) / 5, 1) for p, v in nilai.items()}


def peringkat(bobot, nilai=NILAI):
    return sorted(skor(bobot, nilai).items(), key=lambda x: (-x[1], x[0]))


def cetak_peringkat(judul, bobot):
    print(f"  {judul}")
    for i, (platform, s) in enumerate(peringkat(bobot), 1):
        print(f"    {i}. {platform:22} {s:5.1f}  {'#' * round(s / 4)}")


if __name__ == "__main__":
    print("=== 1. Apakah perlu blockchain? (alur Wust & Gervais) ===")
    for nama, jawaban in SKENARIO:
        hasil, alasan = perlu_blockchain(**jawaban)
        print(f"  {nama}\n    -> {hasil}\n       ({alasan})")

    print("\n=== 2. Matriks keputusan: konsorsium ijazah ===")
    print("  bobot: " + ", ".join(f"{k} {v}" for k, v in BOBOT.items()))
    cetak_peringkat("peringkat (skor 0-100):", BOBOT)

    print("\n=== 3. Uji kepekaan: bila verifikasi publik dan ekosistem lebih penting ===")
    bobot2 = {**BOBOT, "kendali anggota": 10, "kerahasiaan data": 10, "verifikasi publik": 25, "ekosistem & SDM": 20}
    print("  bobot: " + ", ".join(f"{k} {v}" for k, v in bobot2.items()))
    cetak_peringkat("peringkat baru:", bobot2)
