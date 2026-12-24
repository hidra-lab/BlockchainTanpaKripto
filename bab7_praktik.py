"""Bab 7 - Merangkai blok menjadi rantai dan mendeteksi pemalsuan.
Jalankan: python bab7_praktik.py"""
import copy
import json
import time
from pathlib import Path

from blockchaintanpakripto import Block, Blockchain

DATA = Path(__file__).parent / "data"
sertifikat = json.loads((DATA / "sertifikat_contoh.json").read_text(encoding="utf-8"))


def ringkas(bc):
    for b in bc.chain:
        jumlah = len(b.data.get("transaksi", []))
        print(f"  #{b.index} | prev {b.previous_hash[:12]}... | hash {b.hash[:12]}... | {jumlah} transaksi")


print("=== 1. Membangun rantai ===")
bc = Blockchain()
bc.add_block({"transaksi": [sertifikat[0]]}, timestamp=1789430400)
bc.add_block({"transaksi": [sertifikat[1], sertifikat[2]]}, timestamp=1790812800)
ringkas(bc)
print("  validasi:", bc.validate())

print("\n=== 2. Transaction pool ===")
bc.add_transaction({"nomor": "UNIV-2026-0003", "nim": "2021003", "nama": "Rina Kartika",
                    "program_studi": "Sistem Informasi", "jenis": "Ijazah",
                    "predikat": "Sangat Memuaskan", "tanggal_terbit": "2026-10-15",
                    "penerbit": "Universitas Contoh"})
bc.add_transaction({"nomor": "UNIV-2026-0004", "nim": "2021004", "nama": "Budi Santoso",
                    "program_studi": "Teknik Informatika", "jenis": "Ijazah",
                    "predikat": "Memuaskan", "tanggal_terbit": "2026-10-15",
                    "penerbit": "Universitas Contoh"})
print("  antrean sebelum dikemas:", len(bc.pending), "transaksi")
blok = bc.mine_pending(timestamp=1792022400)
print("  blok baru:", blok, "berisi", len(blok.data["transaksi"]), "transaksi")
print("  antrean sesudah dikemas:", len(bc.pending), "transaksi")
ringkas(bc)
print("  validasi:", bc.validate())

print("\n=== 3. Eksperimen pemalsuan ===")
asli_ujung = bc.last_block.hash


def coba(judul, ubah):
    salinan = copy.deepcopy(bc)
    ubah(salinan.chain)
    print(f"  {judul:38} -> {salinan.validate()}")
    return salinan


def ubah_isi(chain):
    chain[1].data["transaksi"][0]["predikat"] = "Memuaskan"


def ubah_dan_hitung_ulang(chain):
    ubah_isi(chain)
    chain[1].hash = chain[1].compute_hash()


def sambung_ulang_semua(chain):
    ubah_isi(chain)
    for i in range(1, len(chain)):
        chain[i].previous_hash = chain[i - 1].hash
        chain[i].hash = chain[i].compute_hash()


def hapus_blok_2(chain):
    del chain[2]


def ubah_genesis(chain):
    chain[0].data["pesan"] = "Genesis palsu"
    chain[0].hash = chain[0].compute_hash()


coba("A. ubah predikat di blok #1", ubah_isi)
coba("B. A + hitung ulang hash blok #1", ubah_dan_hitung_ulang)
t0 = time.perf_counter()
palsu = coba("C. A + sambung ulang semua blok", sambung_ulang_semua)
detik = time.perf_counter() - t0
coba("D. hapus blok #2", hapus_blok_2)
coba("E. ganti isi genesis block", ubah_genesis)
print(f"  skenario C hanya butuh {detik * 1000:.2f} milidetik")
print("  ujung rantai asli :", asli_ujung[:16] + "...")
print("  ujung rantai palsu:", palsu.last_block.hash[:16] + "...")

print("\n=== 4. Jebakan: data yang dipakai bersama ===")
s = dict(sertifikat[0])
langsung = Block(1, {"transaksi": [s]}, "0" * 64, timestamp=1789430400)
lewat_rantai = Blockchain()
lewat_rantai.add_block({"transaksi": [s]}, timestamp=1789430400)
s["predikat"] = "Memuaskan"                  # dict asli diubah SETELAH blok dibuat
print("  Block langsung      : hash cocok?", langsung.hash == langsung.compute_hash())
print("  lewat add_block()   : hash cocok?", lewat_rantai.validate()[0])

print("\n=== 5. Menyimpan dan memuat rantai ===")
berkas = DATA / "rantai_bab7.json"
berkas.write_text(json.dumps(bc.to_list(), indent=2, ensure_ascii=False), encoding="utf-8")
dimuat = Blockchain.from_list(json.loads(berkas.read_text(encoding="utf-8")))
print("  blok dimuat:", len(dimuat))
print("  validasi   :", Blockchain.is_chain_valid(dimuat))
