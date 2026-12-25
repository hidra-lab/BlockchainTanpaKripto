"""Memastikan kode per tahap (tahap/bab06 sampai bab10) sama hasilnya dengan versi terakhir."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def jalankan(folder, skrip):
    out = subprocess.run([sys.executable, skrip], cwd=folder, capture_output=True, text=True, check=True).stdout
    return re.sub(r"\d+\.\d+ milidetik", "X milidetik", out)


class TestTahap(unittest.TestCase):
    def cek(self, tahap, skrip, uji, tambahan=()):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            shutil.copytree(ROOT / "tahap" / tahap / "blockchaintanpakripto", d / "blockchaintanpakripto")
            (d / "data").mkdir()
            shutil.copy(ROOT / "data" / "sertifikat_contoh.json", d / "data")
            for f in tambahan:
                (shutil.copytree if (ROOT / f).is_dir() else shutil.copy)(ROOT / f, d / f)
            (d / "tests").mkdir()
            (d / "tests" / "__init__.py").write_text("")
            for u in uji:
                shutil.copy(ROOT / "tests" / u, d / "tests")
            if skrip:
                shutil.copy(ROOT / skrip, d)
                self.assertEqual(jalankan(d, skrip), jalankan(ROOT, skrip))
            r = subprocess.run([sys.executable, "-m", "unittest", *[f"tests.{u[:-3]}" for u in uji]],
                               cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_bab06(self):
        self.cek("bab06", "bab6_praktik.py", ["test_block.py"])

    def test_bab07(self):
        self.cek("bab07", "bab7_praktik.py", ["test_block.py", "test_blockchain.py"])

    def test_bab08(self):
        self.cek("bab08", "bab8_praktik.py", ["test_blockchain.py", "test_penelusuran.py"],
                 ("rantai_demo.py", "explorer.py", "templates"))

    def test_bab09(self):
        # bab9_praktik.py butuh 1-2 menit; cukup uji otomatisnya
        self.cek("bab09", None, ["test_blockchain.py", "test_penelusuran.py", "test_konsensus.py"],
                 ("rantai_demo.py", "explorer.py", "templates"))

    def test_bab10(self):
        # tanda tangan ECDSA acak, sehingga keluaran skrip tidak dibandingkan baris per baris
        self.cek("bab10", None, ["test_konsensus.py", "test_identitas.py"])


if __name__ == "__main__":
    unittest.main()
