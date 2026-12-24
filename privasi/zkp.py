"""Bab 23.3 - Protokol Schnorr: membuktikan "saya tahu x" tanpa membuka x.

  python privasi/zkp.py interaktif
  python privasi/zkp.py curang --putaran 1
  python privasi/zkp.py curang --putaran 20
  python privasi/zkp.py simulasi
  python privasi/zkp.py bocor
Angka acak di skrip ini memakai benih tetap agar hasilnya bisa diulang. Untuk sistem sungguhan,
bilangan acak WAJIB berasal dari sumber acak kriptografis (modul secrets), seperti di privasi/presensi.py."""
import argparse
import random

P = 2 ** 255 - 46545  # bilangan prima aman: Q = (P - 1) / 2 juga prima
Q = (P - 1) // 2
G = 4  # pembangkit subgrup berorde Q


def pendek(n):
    teks = f"{n:x}"
    return f"0x{teks[:8]}...{teks[-4:]}"


def periksa(y, t, c, s):
    """Pemeriksa hanya memakai data publik: G^s harus sama dengan t * y^c (mod P)."""
    return pow(G, s, P) == t * pow(y, c, P) % P


def interaktif(args):
    acak = random.Random(args.benih)
    x = acak.randrange(1, Q)  # rahasia Ani, misalnya tersimpan di kartu mahasiswa
    y = pow(G, x, P)  # kunci publik, terdaftar di kampus
    print(f"Rahasia Ani x (tidak pernah dikirim)     : {pendek(x)}")
    print(f"Kunci publik y = G^x mod P (terdaftar)   : {pendek(y)}")
    r = acak.randrange(1, Q)
    t = pow(G, r, P)
    print(f"1. Ani memilih r acak, mengirim t = G^r   : {pendek(t)}")
    c = acak.randrange(1, Q)
    print(f"2. Petugas mengirim tantangan acak c      : {pendek(c)}")
    s = (r + c * x) % Q
    print(f"3. Ani mengirim s = r + c*x mod Q         : {pendek(s)}")
    print(f"4. Petugas memeriksa G^s == t * y^c mod P : {'COCOK' if periksa(y, t, c, s) else 'TIDAK COCOK'}")
    print("Yang dilihat petugas hanya y, t, c, dan s. Nilai x tidak pernah dikirim.")


def curang(args):
    """Penipu tanpa x hanya bisa lolos bila menebak tantangan lebih dulu. Tantangan di sini hanya 0 atau 1."""
    acak = random.Random(args.benih)
    y = pow(G, acak.randrange(1, Q), P)
    lolos = 0
    for _ in range(args.percobaan):
        berhasil = True
        for _ in range(args.putaran):
            tebakan = acak.randrange(2)  # penipu menebak tantangan, lalu menyiapkan t yang cocok
            s = acak.randrange(1, Q)
            t = pow(G, s, P) * pow(y, -tebakan, P) % P
            c = acak.randrange(2)  # tantangan sungguhan dari petugas
            berhasil = berhasil and periksa(y, t, c, s)
        lolos += berhasil
    print(f"Penipu tanpa x, tantangan 1 bit, {args.putaran} putaran: lolos {lolos} dari {args.percobaan} percobaan "
          f"({100 * lolos / args.percobaan:.2f}%; teori {100 / 2 ** args.putaran:.4f}%)")


def simulasi(args):
    """Simulator membuat percakapan yang sah tanpa tahu x: pilih c dan s dulu, lalu hitung t."""
    acak = random.Random(args.benih)
    y = pow(G, acak.randrange(1, Q), P)
    sah = 0
    for _ in range(args.percobaan):
        c, s = acak.randrange(1, Q), acak.randrange(1, Q)
        t = pow(G, s, P) * pow(y, -c, P) % P
        sah += periksa(y, t, c, s)
    print(f"Simulator tanpa x membuat {args.percobaan} percakapan (t, c, s); yang lolos pemeriksaan: {sah}")
    print("Percakapan buatan dan percakapan asli sama-sama acak dan sama-sama lolos, jadi percakapan asli")
    print("tidak memberi petunjuk tentang x kepada petugas. Inilah arti 'tanpa pengetahuan' (zero-knowledge).")


def bocor(args):
    """Kesalahan fatal: memakai r yang sama untuk dua tantangan berbeda."""
    acak = random.Random(args.benih)
    x = acak.randrange(1, Q)
    r = acak.randrange(1, Q)
    c1, c2 = acak.randrange(1, Q), acak.randrange(1, Q)
    s1, s2 = (r + c1 * x) % Q, (r + c2 * x) % Q
    tebakan = (s1 - s2) * pow(c1 - c2, -1, Q) % Q
    print(f"Rahasia x yang sebenarnya              : {pendek(x)}")
    print(f"Dua bukti dengan r yang sama           : s1 = {pendek(s1)}, s2 = {pendek(s2)}")
    hasil = "(SAMA: rahasia bocor)" if tebakan == x else ""
    print(f"x = (s1 - s2) / (c1 - c2) mod Q        : {pendek(tebakan)} {hasil}")


p = argparse.ArgumentParser(description="Bukti tanpa pengetahuan Schnorr")
p.add_argument("--benih", type=int, default=2026)
sub = p.add_subparsers(dest="perintah", required=True)
sub.add_parser("interaktif").set_defaults(fungsi=interaktif)
s = sub.add_parser("curang")
s.add_argument("--putaran", type=int, default=1)
s.add_argument("--percobaan", type=int, default=1000)
s.set_defaults(fungsi=curang)
s = sub.add_parser("simulasi")
s.add_argument("--percobaan", type=int, default=1000)
s.set_defaults(fungsi=simulasi)
sub.add_parser("bocor").set_defaults(fungsi=bocor)

if __name__ == "__main__":
    args = p.parse_args()
    args.fungsi(args)
