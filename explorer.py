"""Bab 8 - Block explorer sederhana berbasis web.
Jalankan: python explorer.py   lalu buka http://127.0.0.1:5000"""
import argparse
import json
import re

from flask import Flask, abort, redirect, render_template, request, url_for

from blockchaintanpakripto import Blockchain
from rantai_demo import buat_rantai_demo, tanggal, uraian

app = Flask(__name__)
app.jinja_env.filters["tanggal"] = tanggal
app.jinja_env.globals["uraian"] = uraian
bc = buat_rantai_demo()


def blok_rusak():
    """Index blok yang hash-nya tidak cocok atau tautannya putus."""
    rusak = set()
    genesis = Blockchain._create_genesis_block().to_dict()
    for i, b in enumerate(bc.chain):
        if b.hash != b.compute_hash():
            rusak.add(i)
        elif i == 0 and b.to_dict() != genesis:
            rusak.add(i)
        elif i > 0 and b.previous_hash != bc.chain[i - 1].hash:
            rusak.add(i)
    return rusak


@app.get("/")
def beranda():
    valid, pesan = bc.validate()
    return render_template("index.html", chain=list(reversed(bc.chain)),
                           valid=valid, pesan=pesan, rusak=blok_rusak())


@app.get("/blok/<int:index>")
def detail_blok(index):
    blok = bc.get_block_by_index(index)
    if blok is None:
        abort(404)
    return render_template("blok.html", blok=blok, jumlah=len(bc.chain),
                           rusak=index in blok_rusak(),
                           mentah=json.dumps(blok.to_dict(), indent=2, ensure_ascii=False))


@app.get("/cari")
def cari():
    q = request.args.get("q", "").strip()
    if q.isdigit() and bc.get_block_by_index(int(q)):
        return redirect(url_for("detail_blok", index=int(q)))
    if re.fullmatch(r"[0-9a-fA-F]{6,64}", q) and bc.get_block_by_hash(q):
        return redirect(url_for("detail_blok", index=bc.get_block_by_hash(q).index))
    hasil, dilihat = [], set()
    for key, partial in (("nomor", False), ("nim", False), ("nama", True)):
        for blok, item in bc.search(key, q, partial=partial) if q else []:
            kunci = (blok.index, json.dumps(item, sort_keys=True))
            if kunci not in dilihat:
                dilihat.add(kunci)
                hasil.append((blok, item))
    return render_template("cari.html", q=q, hasil=hasil)


@app.get("/riwayat/<nomor>")
def riwayat(nomor):
    try:
        catatan, galat = bc.history("nomor", nomor), None
    except ValueError as e:
        catatan, galat = [], str(e)
    return render_template("riwayat.html", nomor=nomor, catatan=catatan, galat=galat)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--palsukan", action="store_true",
                        help="ubah predikat di blok #2 untuk melihat tampilan rantai rusak")
    args = parser.parse_args()
    if args.palsukan:
        bc.chain[2].data["transaksi"][0]["predikat"] = "Cumlaude"
    app.run(host="127.0.0.1", port=args.port)
