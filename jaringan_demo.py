"""Bab 11 - Simulasi jaringan tiga node BlockchainTanpaKripto di satu komputer.
Jalankan: python jaringan_demo.py   (selesai dalam beberapa detik)"""
import copy
import json
import subprocess
import sys
import time
from pathlib import Path

import requests

from blockchaintanpakripto import Blockchain

ROOT = Path(__file__).parent
NODE = {"A": "http://127.0.0.1:5001", "B": "http://127.0.0.1:5002", "C": "http://127.0.0.1:5003"}
PENYERANG = "http://127.0.0.1:5004"
proses = []


def jalankan_node(port, peers, berkas=None):
    perintah = [sys.executable, "node.py", "--port", str(port), "--peers", *peers]
    if berkas:
        perintah += ["--berkas", str(berkas)]
    proses.append(subprocess.Popen(perintah, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    for _ in range(100):                                  # tunggu sampai node siap
        try:
            requests.get(f"http://127.0.0.1:{port}/chain", timeout=1)
            return
        except requests.RequestException:
            time.sleep(0.1)
    raise RuntimeError(f"node di port {port} tidak menyala")


def status(judul):
    print(f"  {judul}")
    for nama, url in NODE.items():
        d = requests.get(f"{url}/chain").json()
        print(f"    Node {nama}: {d['length']} blok, ujung {d['chain'][-1]['hash'][:12]}...")


def kirim(nama, tx):
    requests.post(f"{NODE[nama]}/transactions", json=tx)


def tambang(nama):
    return requests.post(f"{NODE[nama]}/mine").json()["block"]


def resolve(nama):
    hasil = requests.get(f"{NODE[nama]}/resolve").json()
    for baris in hasil["laporan"]:
        print(f"    Node {nama} <- {baris['peer'][-4:]}: {baris['hasil']}")


try:
    print("=== 1. Menyalakan tiga node ===")
    for nama, url in NODE.items():
        port = int(url[-4:])
        jalankan_node(port, [u for n, u in NODE.items() if n != nama])
    status("semua node baru berisi genesis block:")

    print("\n=== 2. Node A menambang, lalu B dan C menyinkronkan ===")
    kirim("A", {"nomor": "UNIV-2026-0001", "nim": "2021001", "nama": "Andi Pratama", "predikat": "Cumlaude"})
    kirim("A", {"nomor": "UNIV-2026-0002", "nim": "2021002", "nama": "Sari Wulandari", "predikat": "Sangat Memuaskan"})
    blok = tambang("A")
    print(f"    Node A menambang blok #{blok['index']}, nonce {blok['nonce']}, hash {blok['hash'][:12]}...")
    status("sebelum sinkronisasi:")
    resolve("B")
    resolve("C")
    status("sesudah sinkronisasi:")

    print("\n=== 3. Percabangan: B dan C menambang hampir bersamaan ===")
    kirim("B", {"nomor": "UNIV-2026-0003", "nim": "2021003", "nama": "Rina Kartika", "predikat": "Memuaskan"})
    kirim("C", {"nomor": "UNIV-2026-0004", "nim": "2021004", "nama": "Budi Santoso", "predikat": "Memuaskan"})
    tambang("B")
    tambang("C")
    status("rantai bercabang:")
    kirim("B", {"nomor": "UNIV-2026-0005", "nim": "2021005", "nama": "Dewi Lestari", "predikat": "Cumlaude"})
    tambang("B")
    print("    Node B menambang satu blok lagi, lalu A dan C menyinkronkan:")
    resolve("A")
    resolve("C")
    status("cabang B menang karena paling panjang:")
    cari = requests.get(f"{NODE['C']}/search", params={"key": "nim", "value": "2021004"}).json()
    print(f"    ijazah Budi (dari cabang C) di rantai C sekarang: {len(cari)} catatan")

    print("\n=== 4. Penyerang 1: rantai lebih panjang, tetapi tidak ditambang ulang ===")
    asli = Blockchain.from_list(requests.get(f"{NODE['B']}/chain").json()["chain"])
    palsu = Blockchain(difficulty=3)
    palsu.chain = copy.deepcopy(asli)
    palsu.chain[1].data["transaksi"][0]["predikat"] = "Memuaskan"
    for i in range(1, len(palsu.chain)):
        palsu.chain[i].previous_hash = palsu.chain[i - 1].hash
        palsu.chain[i].hash = palsu.chain[i].compute_hash()
    palsu.chain.append(copy.deepcopy(palsu.chain[-1]))
    palsu.chain[-1].index += 1
    palsu.chain[-1].previous_hash = palsu.chain[-2].hash
    palsu.chain[-1].hash = palsu.chain[-1].compute_hash()
    berkas1 = ROOT / "data" / "rantai_penyerang1.json"
    berkas1.write_text(json.dumps(palsu.to_list(), indent=2), encoding="utf-8")
    jalankan_node(5004, [], berkas1)
    requests.post(f"{NODE['A']}/peers", json={"peers": [PENYERANG]})
    resolve("A")
    proses.pop().terminate()

    print("\n=== 5. Penyerang 2: rantai lebih panjang DAN ditambang ulang ===")
    palsu = Blockchain(difficulty=3)
    palsu.chain = copy.deepcopy(asli)
    palsu.chain[1].data["transaksi"][0]["predikat"] = "Memuaskan"
    mulai = time.perf_counter()
    for i in range(1, len(palsu.chain)):
        palsu.chain[i].previous_hash = palsu.chain[i - 1].hash
        palsu.proof_of_work(palsu.chain[i])
    palsu.add_block({"transaksi": [{"catatan": "blok tambahan penyerang"}]})
    print(f"    penyerang menambang ulang {len(palsu.chain) - 1} blok dalam {time.perf_counter() - mulai:.2f} detik")
    berkas2 = ROOT / "data" / "rantai_penyerang2.json"
    berkas2.write_text(json.dumps(palsu.to_list(), indent=2), encoding="utf-8")
    jalankan_node(5004, [], berkas2)
    resolve("A")
    andi = requests.get(f"{NODE['A']}/search", params={"key": "nim", "value": "2021001"}).json()
    print(f"    predikat Andi di Node A sekarang: {andi[0]['item']['predikat']}")
finally:
    for p in proses:
        p.terminate()
