"""Bab 16 - Uji perhitungan CID di arsip/cid.py."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from arsip.cid import cid_v1_raw


class TestCid(unittest.TestCase):
    def test_vektor_hello_world(self):
        # CID versi 1 untuk teks "hello world" (tanpa baris baru) yang banyak dipakai sebagai contoh
        self.assertEqual(cid_v1_raw(b"hello world"),
                         "bafkreifzjut3te2nhyekklss27nh3k72ysco7y32koao5eei66wof36n5e")

    def test_satu_byte_berubah_cid_berubah(self):
        self.assertNotEqual(cid_v1_raw(b"Predikat: Cumlaude"), cid_v1_raw(b"Predikat: Cumlaudf"))

    def test_berkas_besar_ditolak(self):
        with self.assertRaises(ValueError):
            cid_v1_raw(b"x" * (256 * 1024 + 1))

    @unittest.skipUnless(shutil.which("ipfs"), "Kubo (ipfs) tidak terpasang")
    def test_sama_dengan_kubo(self):
        with tempfile.TemporaryDirectory() as d:
            berkas = Path(d) / "contoh.txt"
            berkas.write_bytes(b"BlockchainTanpaKripto Bab 16\n")
            hasil = subprocess.run(["ipfs", "add", "--cid-version", "1", "-Q", "--only-hash", str(berkas)],
                                   capture_output=True, text=True)
        if hasil.returncode != 0:
            self.skipTest("repo IPFS belum dibuat (jalankan ipfs init dan atur IPFS_PATH)")
        self.assertEqual(hasil.stdout.strip(), cid_v1_raw(b"BlockchainTanpaKripto Bab 16\n"))


if __name__ == "__main__":
    unittest.main()
