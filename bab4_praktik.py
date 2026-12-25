"""Bab 4 - Cara kerja blockchain: anatomi blok, manipulasi, dan biaya menutupinya.
Jalankan: python bab4_praktik.py"""
import copy
import json

from blockchaintanpakripto import Blockchain
from blockchaintanpakripto.merkle import merkle_root
from blockchaintanpakripto.serangan import attacker_success_probability, broken_links, remine_from

WAKTU = 1767225600      # 1 Januari 2026 00:00 UTC; waktu tetap agar hash dan nonce sama di semua komputer


def buat_rantai(kesulitan, jumlah_blok=6):
    bc = Blockchain(difficulty=kesulitan)
    for i in range(1, jumlah_blok):
        bc.add_transaction({"nim": f"20210{i:02d}", "nama": f"Mahasiswa {i}", "predikat": "Memuaskan"})
        bc.add_transaction({"nim": f"20211{i:02d}", "nama": f"Mahasiswa {i}B", "predikat": "Cumlaude"})
        bc.mine_pending(timestamp=WAKTU + i * 600)     # satu blok setiap 10 menit
    return bc


print("=== 1. Anatomi blok #1 ===")
bc = buat_rantai(kesulitan=3)
b = bc.chain[1]
print("KEPALA (header)")
print("  index        :", b.index)
print("  timestamp    :", b.timestamp)
print("  previous_hash:", b.previous_hash[:16] + "...")
print("  nonce        :", b.nonce)
print("  hash         :", b.hash[:16] + "...")
print("BADAN (body)   :", len(b.data["transaksi"]), "transaksi")
daun = [json.dumps(tx, sort_keys=True) for tx in b.data["transaksi"]]
print("Merkle root badan:", merkle_root(daun)[:16] + "...")

print("\n=== 2. Manipulasi blok #2 ===")
print("sebelum :", bc.validate())
bc.chain[2].data["transaksi"][0]["predikat"] = "Cumlaude"
print("sesudah :", bc.validate())
print("blok rusak:", broken_links(bc.chain))
bc.chain[2].hash = bc.chain[2].compute_hash()          # penyerang menghitung ulang hash blok #2
print("hash #2 dihitung ulang:", bc.validate())
print("tautan rusak sekarang :", broken_links(bc.chain))

print("\n=== 3. Penyerang menambang ulang blok #2 sampai ujung ===")
for k in (3, 4):
    jujur = buat_rantai(kesulitan=k)
    penyerang = copy.deepcopy(jujur)
    penyerang.chain[2].data["transaksi"][0]["predikat"] = "Cumlaude"
    n, coba, detik = remine_from(penyerang, 2)
    ribuan = f"{coba:,}".replace(",", ".")
    print(f"kesulitan {k}: {n} blok, {ribuan} percobaan nonce, {detik:.2f} detik")
    print(f"             valid sendiri: {penyerang.validate()[0]}"
          f" | sama dengan node jujur: {penyerang.chain[-1].hash == jujur.chain[-1].hash}")

print("\n=== 4. Tiga node membandingkan ujung rantai ===")
jujur = buat_rantai(kesulitan=3)
node = {"Node A": jujur, "Node B": copy.deepcopy(jujur), "Penyerang": copy.deepcopy(jujur)}
node["Penyerang"].chain[2].data["transaksi"][0]["predikat"] = "Cumlaude"
remine_from(node["Penyerang"], 2)
suara = {}
for nama, rantai in node.items():
    ujung = rantai.chain[-1].hash[:12]
    suara.setdefault(ujung, []).append(nama)
    print(f"{nama:10}: ujung rantai {ujung}...")
mayoritas = max(suara.values(), key=len)
print("versi mayoritas dipegang:", ", ".join(mayoritas))

print("\n=== 5. Peluang penyerang berhasil (rumus makalah Bitcoin) ===")
for q, zs in ((0.1, range(0, 11)), (0.3, range(0, 51, 5))):
    baris = "  ".join(f"z={z}:{attacker_success_probability(q, z):.7f}" for z in zs)
    print(f"q={q}: {baris}")

print("\n=== 6. Berapa blok harus ditunggu agar peluang penyerang < 0,1%? ===")
for q in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45):
    z = 0
    while attacker_success_probability(q, z) >= 0.001:
        z += 1
    print(f"penyerang {q:.0%} daya komputasi -> tunggu {z} blok")
