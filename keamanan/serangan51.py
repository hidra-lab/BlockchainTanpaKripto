"""Bab 22.1 - Serangan 51%: peluang menyusul (rumus Nakamoto), simulasi, dan peragaan dengan rantai BlockchainTanpaKripto.

  python keamanan/serangan51.py tabel
  python keamanan/serangan51.py peragaan --q 0.3 --z 3 --benih 6
  python keamanan/serangan51.py peragaan --q 0.6 --z 3 --benih 6"""
import argparse
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from blockchaintanpakripto.blockchain import Blockchain  # noqa: E402

CATATAN = {"jenis": "PENCABUTAN", "nomor": "UNIV-2026-0042", "alasan": "ijazah terbukti palsu"}


def peluang_nakamoto(q, z):
    """Peluang penyerang berdaya hitung q akhirnya menyusul rantai jujur yang sudah z blok di depan
    (Nakamoto 2008, bagian 11). Jumlah blok penyerang selama itu didekati dengan sebaran Poisson."""
    p = 1.0 - q
    if q >= p:
        return 1.0
    lam = z * q / p
    total = 1.0
    for k in range(z + 1):
        poisson = math.exp(-lam) * lam ** k / math.factorial(k)
        total -= poisson * (1 - (q / p) ** (z - k))
    return total


def simulasi(q, z, percobaan=20000, benih=2026, batas=40):
    """Monte Carlo: setiap blok berikutnya ditemukan penyerang dengan peluang q, atau jaringan jujur dengan 1 - q."""
    acak = random.Random(benih)
    berhasil = 0
    for _ in range(percobaan):
        jujur = penyerang = 0
        while jujur < z:  # verifikator menunggu z konfirmasi; penyerang menambang diam-diam
            if acak.random() < q:
                penyerang += 1
            else:
                jujur += 1
        while penyerang < jujur and jujur - penyerang < batas:  # balapan sampai menyusul atau menyerah
            if acak.random() < q:
                penyerang += 1
            else:
                jujur += 1
        berhasil += penyerang >= jujur
    return berhasil / percobaan


def tabel(_args):
    print("Peluang penyerang berhasil menyusul (rumus Nakamoto | simulasi 20.000 kali)")
    zs = [1, 3, 6]
    print("   q    " + "".join(f"z = {z:<20}" for z in zs))
    for q in [0.10, 0.25, 0.40, 0.45, 0.51]:
        sel = "".join(f"{peluang_nakamoto(q, z):8.4f} | {simulasi(q, z):<9.4f}  " for z in zs)
        print(f"  {q:.2f}  {sel}")


def tambang(rantai, data, tinggi):
    return rantai.add_block(data, timestamp=tinggi * 600)  # waktu tetap agar hasil bisa diulang


def peragaan(args):
    acak = random.Random(args.benih)
    jujur, rahasia = Blockchain(difficulty=3), Blockchain(difficulty=3)
    print(f"Peragaan serangan 51%: daya hitung penyerang q = {args.q:.2f}, verifikator menunggu z = {args.z} "
          "konfirmasi")
    langkah = 0
    while True:
        langkah += 1
        if acak.random() < args.q:
            b = tambang(rahasia, {"catatan": "blok rahasia penyerang"}, len(rahasia.chain))
            siapa = f"penyerang menambang blok #{b.index} di rantai rahasia"
        else:
            data = CATATAN if len(jujur.chain) == 1 else {"catatan": f"transaksi biasa #{len(jujur.chain)}"}
            b = tambang(jujur, data, len(jujur.chain))
            siapa = f"jaringan jujur menambang blok #{b.index}" + (" (berisi PENCABUTAN)" if data is CATATAN else "")
        tinggi_j, tinggi_r = len(jujur.chain) - 1, len(rahasia.chain) - 1
        print(f"  langkah {langkah:2}: {siapa:52} jujur {tinggi_j}, rahasia {tinggi_r}")
        konfirmasi = tinggi_j - 1  # blok setelah blok #1 yang berisi pencabutan
        if konfirmasi >= args.z and tinggi_r > tinggi_j:
            break
        if tinggi_j - tinggi_r >= args.batas:
            print(f"Penyerang tertinggal {args.batas} blok dan menyerah. Rantai jujur tetap dipakai.")
            return
    print(f"Pencabutan sudah {konfirmasi} kali dikonfirmasi. Penyerang mengumumkan rantai rahasia "
          f"({tinggi_r} blok) yang lebih panjang daripada rantai jujur ({tinggi_j} blok).")
    sah, pesan = Blockchain.is_chain_valid(rahasia.chain, difficulty=3)
    print(f"Node memeriksa rantai rahasia: {pesan}. Aturan rantai terpanjang yang valid: rantai diganti.")
    dipakai = rahasia if sah and len(rahasia.chain) > len(jujur.chain) else jujur
    ada = dipakai.search("nomor", CATATAN["nomor"])
    print(f"Catatan PENCABUTAN {CATATAN['nomor']}: {'masih ada' if ada else 'HILANG'} di rantai yang dipakai node.")


p = argparse.ArgumentParser(description="Serangan 51%")
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("tabel").set_defaults(fungsi=tabel)
s = sub.add_parser("peragaan")
s.add_argument("--q", type=float, required=True, help="porsi daya hitung penyerang, 0 sampai 1")
s.add_argument("--z", type=int, default=3, help="jumlah konfirmasi yang ditunggu verifikator")
s.add_argument("--benih", type=int, default=6, help="benih acak agar hasil bisa diulang")
s.add_argument("--batas", type=int, default=6, help="penyerang menyerah bila tertinggal sejauh ini")
s.set_defaults(fungsi=peragaan)

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
