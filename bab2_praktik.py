"""Bab 2 - Laboratorium: tur istilah blockchain dalam satu program.

Hanya memakai pustaka bawaan Python. Kelas `Blok` di sini menghitung hash
persis seperti kelas `Block` milik paket blockchaintanpakripto yang dibangun di
Bab 6, jadi nilai-nilai di bawah sama dengan yang akan Anda temui nanti.

Jalankan:
    python bab2_praktik.py
"""
import hashlib
import json

GENESIS_DATA = {"pesan": "Genesis Block BlockchainTanpaKripto"}
WAKTU = 1767225600          # 1 Januari 2026 00:00:00 UTC, tetap agar hasilnya sama di semua komputer


def sha256(teks):
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


class Blok:
    """Enam bidang sebuah blok (2.1)."""

    def __init__(self, index, data, previous_hash, timestamp, nonce=0):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = self.hitung_hash()

    def hitung_hash(self):
        isi = {"index": self.index, "timestamp": self.timestamp, "data": self.data,
               "previous_hash": self.previous_hash, "nonce": self.nonce}
        return sha256(json.dumps(isi, sort_keys=True, ensure_ascii=False))

    def tambang(self, kesulitan):
        """Proof of Work (2.2.2 dan 2.5.1): naikkan nonce sampai hash diawali sejumlah nol."""
        self.nonce = 0
        self.hash = self.hitung_hash()
        while not self.hash.startswith("0" * kesulitan):
            self.nonce += 1
            self.hash = self.hitung_hash()
        return self.nonce + 1           # jumlah percobaan


SERTIFIKAT = {"nim": "2021001", "nama": "Andi", "program": "Informatika", "predikat": "Cumlaude"}


def bagian_blok():
    print("=== 2.1 Blok, rantai, dan genesis block ===")
    genesis = Blok(0, GENESIS_DATA, "0" * 64, timestamp=0)
    satu = Blok(1, SERTIFIKAT, genesis.hash, timestamp=WAKTU)
    satu.tambang(3)
    dua = Blok(2, {"nim": "2021002", "nama": "Budi", "predikat": "Sangat Memuaskan"}, satu.hash, timestamp=WAKTU + 60)
    dua.tambang(3)
    rantai = [genesis, satu, dua]
    for b in rantai:
        print(f"Blok #{b.index}: previous_hash={b.previous_hash[:12]}...  nonce={b.nonce:<5} hash={b.hash[:12]}...")
    print("Bidang blok #1:", ", ".join(vars(satu)))
    tautan = all(rantai[i].previous_hash == rantai[i - 1].hash for i in range(1, len(rantai)))
    print("Semua tautan cocok:", tautan)

    satu.data = dict(SERTIFIKAT, predikat="Memuaskan")
    print("\nIsi blok #1 diubah diam-diam...")
    print("  hash tersimpan blok #1 masih cocok dengan isinya?", satu.hash == satu.hitung_hash())
    print("  previous_hash blok #2 masih menunjuk hash yang benar?", dua.previous_hash == satu.hitung_hash())
    return genesis


def bagian_hash():
    print("\n=== 2.2.1 Hash: efek longsor ===")
    a, b = sha256("Andi - Cumlaude"), sha256("Andi - cumlaude")
    print("'Andi - Cumlaude' ->", a)
    print("'Andi - cumlaude' ->", b)
    beda = sum(x != y for x, y in zip(a, b))
    print(f"Karakter yang berbeda: {beda} dari 64")


def bagian_nonce(genesis):
    print("\n=== 2.2.2 Nonce dan tingkat kesulitan ===")
    print(f"{'kesulitan':>9} | {'nonce':>9} | {'percobaan':>9} | {'rata-rata teori':>15} | hash")
    for k in range(1, 6):
        blok = Blok(1, SERTIFIKAT, genesis.hash, timestamp=WAKTU)
        coba = blok.tambang(k)
        print(f"{k:>9} | {blok.nonce:>9,} | {coba:>9,} | {16 ** k:>15,} | {blok.hash[:16]}...".replace(",", "."))


def bagian_state():
    print("\n=== 2.4 Ledger (riwayat) dan state (kondisi terkini) ===")
    ledger = [
        {"aksi": "terbit", "nim": "2021001", "dokumen": "IJZ-001"},
        {"aksi": "cabut", "nim": "2021001", "dokumen": "IJZ-001", "alasan": "salah cetak"},
        {"aksi": "terbit", "nim": "2021001", "dokumen": "IJZ-001A"},
    ]
    state = {}
    for no, tx in enumerate(ledger, start=1):
        state[tx["dokumen"]] = "aktif" if tx["aksi"] == "terbit" else "dicabut"
        print(f"Transaksi {no}: {tx['aksi']:6} {tx['dokumen']:8} -> state: {state}")
    print("Jumlah transaksi di ledger tetap", len(ledger), "(tidak ada yang dihapus)")


def merkle_root(items):
    level = [sha256(str(x)) for x in items]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [sha256(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]


def bagian_merkle():
    print("\n=== 2.4.3 Merkle root ===")
    tx = ["Transaksi 1", "Transaksi 2", "Transaksi 3", "Transaksi 4"]
    print("Merkle root 4 transaksi   :", merkle_root(tx))
    print("Bila Transaksi 3 diubah   :", merkle_root(["Transaksi 1", "Transaksi 2", "Transaksi X", "Transaksi 4"]))


def bagian_konsensus():
    print("\n=== 2.5 PBFT: berapa validator curang yang masih ditoleransi? ===")
    for n in (4, 7, 10, 13):
        f = (n - 1) // 3
        print(f"{n:>2} validator -> tahan hingga {f} curang; butuh {2 * f + 1} suara setuju")


def bagian_offchain():
    print("\n=== 2.8 On-chain dan off-chain ===")
    # Berkas tiruan seukuran PDF hasil pindai (± 200 KB): teks ijazah + isi gambar.
    berkas = "IJAZAH\nNIM: 2021001\nNama: Andi\nPredikat: Cumlaude\n".encode("utf-8") + bytes(200_000)
    catatan_on_chain = {"dokumen": "IJZ-001A", "sha256": hashlib.sha256(berkas).hexdigest()}
    print("Disimpan di blockchain    :", catatan_on_chain)
    print("Berkas asli cocok?        :", hashlib.sha256(berkas).hexdigest() == catatan_on_chain["sha256"])
    palsu = berkas.replace(b"Cumlaude", b"Summa Cum Laude")
    print("Berkas diubah cocok?      :", hashlib.sha256(palsu).hexdigest() == catatan_on_chain["sha256"])
    print(f"Ukuran on-chain vs berkas : {len(catatan_on_chain['sha256'])} karakter vs {len(berkas):,} bita".replace(",", "."))


if __name__ == "__main__":
    g = bagian_blok()
    bagian_hash()
    bagian_nonce(g)
    bagian_state()
    bagian_merkle()
    bagian_konsensus()
    bagian_offchain()
