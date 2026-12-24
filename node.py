"""Bab 11 - Node jaringan BlockchainTanpaKripto dengan REST API (Flask).

Contoh menjalankan tiga node di tiga terminal:
    python node.py --port 5001 --peers http://127.0.0.1:5002 http://127.0.0.1:5003
    python node.py --port 5002 --peers http://127.0.0.1:5001 http://127.0.0.1:5003
    python node.py --port 5003 --peers http://127.0.0.1:5001 http://127.0.0.1:5002
"""
import argparse
import json
from pathlib import Path

import requests
from flask import Flask, jsonify, request

from blockchaintanpakripto import Blockchain

app = Flask(__name__)
bc = Blockchain(difficulty=3)
peers = set()
berkas = None                                   # tempat menyimpan rantai (opsional)


def simpan():
    if berkas:
        berkas.write_text(json.dumps(bc.to_list(), indent=2, ensure_ascii=False), encoding="utf-8")


# ---------- 11.1 Membaca dan menulis ----------
@app.get("/chain")
def get_chain():
    return jsonify({"length": len(bc.chain), "chain": bc.to_list()})


@app.post("/transactions")
def new_tx():
    tx = request.get_json(silent=True)
    if not isinstance(tx, dict) or not tx:
        return jsonify({"error": "data transaksi harus berupa objek JSON yang tidak kosong"}), 400
    bc.add_transaction(tx)
    return jsonify({"message": "transaksi masuk antrean", "pending": len(bc.pending)}), 201


@app.post("/mine")
def mine():
    blok = bc.mine_pending()
    if blok is None:
        return jsonify({"message": "tidak ada transaksi untuk ditambang"}), 200
    simpan()
    return jsonify({"message": "blok baru dibuat", "block": blok.to_dict()}), 201


@app.get("/validate")
def validate():
    ok, pesan = bc.validate()
    return jsonify({"valid": ok, "message": pesan})


@app.get("/search")
def search():
    key, value = request.args.get("key", ""), request.args.get("value", "")
    return jsonify([{"block": b.index, "item": item} for b, item in bc.search(key, value)])


# ---------- 11.2 Mendaftarkan node lain ----------
@app.get("/peers")
def list_peers():
    return jsonify({"peers": sorted(peers)})


@app.post("/peers")
def register_peers():
    data = request.get_json(silent=True) or {}
    for p in data.get("peers", []):
        peers.add(p.rstrip("/"))
    return jsonify({"peers": sorted(peers)}), 201


# ---------- 11.3 Sinkronisasi dan resolusi konflik ----------
@app.get("/resolve")
def resolve():
    """Ambil rantai terpanjang yang VALID dari semua peer (longest valid chain)."""
    laporan = []
    for peer in sorted(peers):
        try:
            data = requests.get(f"{peer}/chain", timeout=5).json()
        except requests.RequestException:
            laporan.append({"peer": peer, "hasil": "tidak bisa dihubungi"})
            continue
        kandidat = Blockchain.from_list(data["chain"])
        ok, pesan = Blockchain.is_chain_valid(kandidat, bc.difficulty)
        if not ok:
            laporan.append({"peer": peer, "hasil": f"ditolak: {pesan}"})
        elif len(kandidat) <= len(bc.chain):
            laporan.append({"peer": peer, "hasil": f"tidak lebih panjang ({len(kandidat)} blok)"})
        else:
            bc.chain = kandidat
            laporan.append({"peer": peer, "hasil": f"diambil ({len(kandidat)} blok)"})
    simpan()
    return jsonify({"length": len(bc.chain), "tip": bc.last_block.hash[:12], "laporan": laporan})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5001)
    ap.add_argument("--peers", nargs="*", default=[], help="alamat node lain")
    ap.add_argument("--berkas", help="berkas JSON untuk menyimpan dan memuat rantai")
    args = ap.parse_args()
    peers.update(p.rstrip("/") for p in args.peers)
    if args.berkas:
        berkas = Path(args.berkas)
        if berkas.exists():
            bc.chain = Blockchain.from_list(json.loads(berkas.read_text(encoding="utf-8")))
            ok, pesan = bc.validate()
            print(f"Rantai dimuat dari {berkas}: {len(bc.chain)} blok, {pesan}")
    app.run(host=args.host, port=args.port)
