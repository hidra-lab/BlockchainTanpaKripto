"""Uji awal Bab 5. Jalankan: python -m unittest -v"""
import hashlib
import json
import unittest
from pathlib import Path

import blockchaintanpakripto

ROOT = Path(__file__).resolve().parent.parent


class TestLingkungan(unittest.TestCase):
    def test_paket_blockchaintanpakripto_terbaca(self):
        self.assertEqual(blockchaintanpakripto.__version__, "0.1.0")

    def test_sha256_vektor_nist(self):
        self.assertEqual(hashlib.sha256(b"abc").hexdigest(),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_pustaka_terpasang(self):
        import cryptography, flask, requests  # noqa: F401

    def test_data_contoh(self):
        data = json.loads((ROOT / "data" / "sertifikat_contoh.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data), 3)
        for s in data:
            self.assertTrue({"nomor", "nim", "nama", "program_studi", "jenis",
                             "predikat", "tanggal_terbit", "penerbit"} <= s.keys())


if __name__ == "__main__":
    unittest.main()
