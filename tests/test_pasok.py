"""Bab 19 - Uji unit rantai pasok tanpa blockchain: dokumen bersidik jari, sensor, dan kode QR."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pasok import rantai
from pasok.lacak import keterangan
from pasok.sensor import rekam


class TestDokumen(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.tambalan = mock.patch.object(rantai, "DOKUMEN", Path(self.folder.name))
        self.tambalan.start()

    def tearDown(self):
        self.tambalan.stop()
        self.folder.cleanup()

    def test_simpan_lalu_baca_cocok(self):
        sj = rantai.simpan_dokumen({"jenis": "panen", "berat_kg": 600})
        data, status = rantai.baca_dokumen(sj)
        self.assertEqual((data["berat_kg"], status), (600, "cocok"))

    def test_dokumen_diubah_terdeteksi(self):
        sj = rantai.simpan_dokumen({"jenis": "olah", "kadar_air_persen": 12})
        berkas = Path(self.folder.name) / f"{sj}.json"
        berkas.write_text(json.dumps({"jenis": "olah", "kadar_air_persen": 11}))
        self.assertEqual(rantai.baca_dokumen(sj)[1], "DIUBAH")

    def test_dokumen_hilang(self):
        self.assertEqual(rantai.baca_dokumen("0x" + "00" * 32), (None, "tidak ada"))


class TestSensor(unittest.TestCase):
    def test_rekaman_bisa_diulang(self):
        self.assertEqual(rekam("normal"), rekam("normal"))

    def test_skenario_panas_melewati_batas(self):
        self.assertLessEqual(max(b[1] for b in rekam("normal")), 300)
        self.assertGreater(max(b[1] for b in rekam("panas")), 300)
        self.assertEqual(len(rekam("panas")), 37)  # 6 jam, tiap 10 menit

    def test_keterangan_sensor(self):
        ket = keterangan({"jenis": "bacaan sensor", "bacaan": [[0, 245, 60], [10, 327, 64]]})
        self.assertEqual(ket, "2 bacaan, suhu maks 32.7 C, kelembapan maks 64%")


class TestQR(unittest.TestCase):
    def test_label_bisa_dibaca_ulang(self):
        try:
            from pasok import qr
        except ImportError:
            self.skipTest("opencv-python tidak terpasang")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(qr, "KELUARAN", Path(folder)):
            berkas, _ = qr.buat_label("KOPI-2026-001-K01")
            self.assertEqual(qr.baca_label(berkas), qr.PORTAL + "KOPI-2026-001-K01")


if __name__ == "__main__":
    unittest.main()
