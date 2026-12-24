"""Bab 18.4 - Pohon Merkle untuk transkrip, sama persis dengan TranskripKredit.sol.

Daun   = sha256(abi.encode(garam, kode, nama, sks, nilai))
Simpul = sha256(kiri || kanan) dengan kedua anak diurutkan lebih dulu (yang lebih kecil di kiri).
Simpul tanpa pasangan di ujung kanan naik ke tingkat berikutnya tanpa di-hash."""
import hashlib


def _kata(n):
    return n.to_bytes(32, "big")


def _teks(s):
    b = s.encode("utf-8")
    return _kata(len(b)) + b + bytes(-len(b) % 32)  # panjang, isi, lalu nol sampai kelipatan 32 byte


def abi_encode_mk(garam, kode, nama, sks, nilai):
    """abi.encode(bytes32, string, string, uint8, string) seperti di Solidity."""
    ekor_kode, ekor_nama, ekor_nilai = _teks(kode), _teks(nama), _teks(nilai)
    kepala = 5 * 32  # lima slot kepala; data string dimulai sesudahnya
    return (bytes.fromhex(garam[2:]) + _kata(kepala) + _kata(kepala + len(ekor_kode)) + _kata(sks)
            + _kata(kepala + len(ekor_kode) + len(ekor_nama)) + ekor_kode + ekor_nama + ekor_nilai)


def daun(mk):
    return hashlib.sha256(abi_encode_mk(mk["garam"], mk["kode"], mk["nama"], mk["sks"], mk["nilai"])).digest()


def _pasangan(a, b):
    return hashlib.sha256(min(a, b) + max(a, b)).digest()


def bangun(daftar_daun):
    """Mengembalikan semua tingkat pohon, dari daun (tingkat 0) sampai akar."""
    tingkat = [list(daftar_daun)]
    while len(tingkat[-1]) > 1:
        bawah = tingkat[-1]
        tingkat.append([_pasangan(bawah[i], bawah[i + 1]) if i + 1 < len(bawah) else bawah[i]
                        for i in range(0, len(bawah), 2)])
    return tingkat


def bukti(tingkat, indeks):
    """Saudara-saudara yang dibutuhkan untuk menghitung ulang akar dari satu daun."""
    hasil = []
    for bawah in tingkat[:-1]:
        saudara = indeks ^ 1
        if saudara < len(bawah):
            hasil.append(bawah[saudara])
        indeks //= 2
    return hasil


def akar_dari(simpul, daftar_bukti):
    for b in daftar_bukti:
        simpul = _pasangan(simpul, b)
    return simpul


def hx(b):
    return "0x" + b.hex()
