"""Uji Bab 11: menjalankan node sungguhan. Jalankan: python -m unittest -v"""
import json
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import requests

from blockchaintanpakripto import Blockchain

ROOT = Path(__file__).resolve().parent.parent


def port_bebas():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Jaringan:
    def __init__(self):
        self.proses = []

    def nyalakan(self, port, peers=(), berkas=None):
        cmd = [sys.executable, "node.py", "--port", str(port), "--peers", *peers]
        if berkas:
            cmd += ["--berkas", str(berkas)]
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.proses.append(p)
        for _ in range(100):
            try:
                requests.get(f"http://127.0.0.1:{port}/chain", timeout=1)
                return p
            except requests.RequestException:
                time.sleep(0.1)
        raise RuntimeError("node tidak menyala")

    def matikan(self):
        for p in self.proses:
            p.terminate()
            p.wait()


class TestJaringan(unittest.TestCase):
    def setUp(self):
        self.net = Jaringan()
        self.pa, self.pb, self.pc = port_bebas(), port_bebas(), port_bebas()
        self.a, self.b, self.c = (f"http://127.0.0.1:{p}" for p in (self.pa, self.pb, self.pc))
        self.net.nyalakan(self.pa, [self.b, self.c])
        self.net.nyalakan(self.pb, [self.a, self.c])
        self.net.nyalakan(self.pc, [self.a, self.b])

    def tearDown(self):
        self.net.matikan()

    def tambang(self, url, nim):
        requests.post(f"{url}/transactions", json={"nim": nim})
        return requests.post(f"{url}/mine").json()["block"]

    def test_sinkronisasi(self):
        blok = self.tambang(self.a, "1")
        self.assertTrue(blok["hash"].startswith("000"))
        hasil = requests.get(f"{self.b}/resolve").json()
        self.assertEqual(hasil["length"], 2)
        self.assertEqual(hasil["tip"], blok["hash"][:12])

    def test_cabang_terpanjang_menang(self):
        self.tambang(self.b, "b1")
        self.tambang(self.c, "c1")
        self.tambang(self.b, "b2")
        hasil = requests.get(f"{self.c}/resolve").json()
        self.assertEqual(hasil["length"], 3)
        self.assertEqual(requests.get(f"{self.c}/search", params={"key": "nim", "value": "c1"}).json(), [])

    def test_rantai_tidak_valid_ditolak(self):
        palsu = Blockchain()                                 # tanpa Proof of Work
        for k in range(3):
            palsu.add_block({"transaksi": [{"nim": str(k)}]})
        with tempfile.TemporaryDirectory() as d:
            berkas = Path(d) / "palsu.json"
            berkas.write_text(json.dumps(palsu.to_list()))
            pd = port_bebas()
            self.net.nyalakan(pd, [], berkas)
            requests.post(f"{self.a}/peers", json={"peers": [f"http://127.0.0.1:{pd}"]})
            hasil = requests.get(f"{self.a}/resolve").json()
        self.assertEqual(hasil["length"], 1)
        self.assertTrue(any("tidak memenuhi Proof of Work" in r["hasil"] for r in hasil["laporan"]))

    def test_transaksi_kosong_ditolak(self):
        r = requests.post(f"{self.a}/transactions", data="bukan json")
        self.assertEqual(r.status_code, 400)

    def test_rantai_tersimpan_ke_berkas(self):
        with tempfile.TemporaryDirectory() as d:
            berkas = Path(d) / "node.json"
            pd = port_bebas()
            p = self.net.nyalakan(pd, [], berkas)
            self.tambang(f"http://127.0.0.1:{pd}", "x")
            p.terminate()
            p.wait()
            self.net.nyalakan(pd, [], berkas)                # nyalakan ulang
            self.assertEqual(requests.get(f"http://127.0.0.1:{pd}/chain").json()["length"], 2)


if __name__ == "__main__":
    unittest.main()
