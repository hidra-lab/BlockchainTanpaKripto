"""Memastikan kode per tahap (tahap/bab06, tahap/bab07) sama hasilnya dengan versi terakhir."""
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
    def cek(self, tahap, skrip, uji):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            shutil.copytree(ROOT / "tahap" / tahap / "blockchaintanpakripto", d / "blockchaintanpakripto")
            shutil.copytree(ROOT / "data", d / "data", ignore=shutil.ignore_patterns("*.json"), dirs_exist_ok=True)
            shutil.copy(ROOT / "data" / "sertifikat_contoh.json", d / "data")
            shutil.copy(ROOT / skrip, d)
            (d / "tests").mkdir()
            (d / "tests" / "__init__.py").write_text("")
            shutil.copy(ROOT / "tests" / uji, d / "tests")
            self.assertEqual(jalankan(d, skrip), jalankan(ROOT, skrip))
            r = subprocess.run([sys.executable, "-m", "unittest", f"tests.{uji[:-3]}"], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_bab06(self):
        self.cek("bab06", "bab6_praktik.py", "test_block.py")

    def test_bab07(self):
        self.cek("bab07", "bab7_praktik.py", "test_blockchain.py")


if __name__ == "__main__":
    unittest.main()
