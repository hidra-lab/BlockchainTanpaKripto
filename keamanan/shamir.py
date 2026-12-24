"""Bab 22.3 - Membagi kunci privat menjadi beberapa pecahan dengan Shamir's Secret Sharing.

  python keamanan/shamir.py bagi 0x<kunci> --n 5 --k 3 --folder keamanan/rahasia/pecahan
  python keamanan/shamir.py gabung keamanan/rahasia/pecahan/pecahan-1.txt ... (minimal k berkas)
Setiap pecahan diserahkan kepada pemegang yang berbeda. k pecahan mana pun bisa memulihkan kunci,
sedangkan k - 1 pecahan tidak memberi informasi apa pun tentang kunci."""
import argparse
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import cast  # noqa: E402

PRIMA = 2 ** 521 - 1  # bilangan prima Mersenne, jauh lebih besar daripada kunci 256 bit


def bagi(rahasia, n, k):
    """Polinomial derajat k-1 dengan f(0) = rahasia; pecahan ke-i adalah (i, f(i))."""
    koefisien = [rahasia] + [secrets.randbelow(PRIMA) for _ in range(k - 1)]
    return [(x, sum(c * pow(x, j, PRIMA) for j, c in enumerate(koefisien)) % PRIMA) for x in range(1, n + 1)]


def gabung(pecahan):
    """Interpolasi Lagrange di x = 0."""
    hasil = 0
    for i, (xi, yi) in enumerate(pecahan):
        pembilang = penyebut = 1
        for j, (xj, _) in enumerate(pecahan):
            if i != j:
                pembilang = pembilang * (-xj) % PRIMA
                penyebut = penyebut * (xi - xj) % PRIMA
        hasil = (hasil + yi * pembilang * pow(penyebut, -1, PRIMA)) % PRIMA
    return hasil


def alamat_dari_kunci(kunci_hex):
    return cast("wallet", "address", "--private-key", kunci_hex, rpc=False)


def perintah_bagi(args):
    kunci = int(args.kunci, 16)
    folder = Path(args.folder)
    folder.mkdir(parents=True, exist_ok=True)
    for x, y in bagi(kunci, args.n, args.k):
        (folder / f"pecahan-{x}.txt").write_text(f"{args.k}-{x}-{y:x}\n")
    print(f"Kunci untuk alamat {alamat_dari_kunci(args.kunci)} dibagi menjadi {args.n} pecahan; "
          f"{args.k} pecahan mana pun cukup untuk memulihkannya.")
    for x in range(1, args.n + 1):
        print(f"  {folder / f'pecahan-{x}.txt'}")


def perintah_gabung(args):
    pecahan = []
    for berkas in args.berkas:
        k, x, y = Path(berkas).read_text().strip().split("-")
        pecahan.append((int(x), int(y, 16)))
    kunci = gabung(pecahan)
    if len(pecahan) < int(k):
        print(f"Peringatan: hanya {len(pecahan)} pecahan, padahal perlu {k}. Hasilnya bukan kunci yang benar.")
    if kunci >= 2 ** 256:
        print("Hasil gabungan bukan kunci privat yang sah (lebih dari 256 bit).")
        return
    kunci_hex = f"0x{kunci:064x}"
    print(f"Kunci hasil gabungan {len(pecahan)} pecahan: {kunci_hex[:10]}...{kunci_hex[-4:]}")
    print(f"Alamatnya: {alamat_dari_kunci(kunci_hex)}")


p = argparse.ArgumentParser(description="Shamir's Secret Sharing untuk kunci privat")
sub = p.add_subparsers(dest="perintah", required=True)
s = sub.add_parser("bagi")
s.add_argument("kunci")
s.add_argument("--n", type=int, default=5)
s.add_argument("--k", type=int, default=3)
s.add_argument("--folder", default="keamanan/rahasia/pecahan")
s.set_defaults(fungsi=perintah_bagi)
s = sub.add_parser("gabung")
s.add_argument("berkas", nargs="+")
s.set_defaults(fungsi=perintah_gabung)

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
