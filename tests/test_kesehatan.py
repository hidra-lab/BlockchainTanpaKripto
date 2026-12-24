"""Bab 20 - Uji unit tanpa blockchain: kategori izin, brankas terenkripsi, dan pemeriksaan bukti akses."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kesehatan import brankas
from kesehatan.umum import kategori_bit, kategori_teks

KONTRAK = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
RS = "0x976EA74026E726554dB657fA54763abd0C3a0aa9"
DIAKSES = "0xbc11eccdfd97069eb4c58a260704966ee383a3d9090d251aa449d9385ea78a70"


def struk(status="0x1", dari=RS, id_rekam=0, topik=DIAKSES):
    return json.dumps({"status": status, "from": dari.lower(), "logs": [{
        "address": KONTRAK.lower(),
        "topics": [topik, hex(id_rekam), "0x" + "00" * 32, "0x" + RS[2:].lower().rjust(64, "0")]}]})


class TestKategori(unittest.TestCase):
    def test_gabungan_kategori_menjadi_bit(self):
        self.assertEqual(kategori_bit("umum,lab,imunisasi"), 7)
        self.assertEqual(kategori_bit("lab"), 2)

    def test_bit_kembali_menjadi_teks(self):
        self.assertEqual(kategori_teks(5), "umum,imunisasi")


class TestBrankas(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.tambalan = [mock.patch.object(brankas, "BRANKAS", Path(self.folder.name)),
                         mock.patch.object(brankas, "kontrak", lambda nama: KONTRAK)]
        for t in self.tambalan:
            t.start()
        self.data = {"jenis": "hasil laboratorium", "hemoglobin": "12,8 g/dL", "garam": "0x01"}
        self.sj = brankas.simpan_rekam(self.data)
        info = {"pasien": "", "pembuat": "", "kategori": 2, "sidik": self.sj, "waktu": 0}
        self.tambalan.append(mock.patch.object(brankas, "info_rekam", lambda i: info))
        self.tambalan[-1].start()

    def tearDown(self):
        for t in self.tambalan:
            t.stop()
        self.folder.cleanup()

    def test_isi_tersimpan_terenkripsi(self):
        sandi = (Path(self.folder.name) / f"{self.sj}.enc").read_bytes()
        self.assertNotIn(b"hemoglobin", sandi)

    def test_garam_berbeda_sidik_berbeda(self):
        self.assertNotEqual(self.sj, brankas.simpan_rekam({**self.data, "garam": "0x02"}))

    def test_bukti_akses_sah_membuka_isi(self):
        with mock.patch.object(brankas, "cast", lambda *a: struk()):
            self.assertEqual(brankas.serahkan_isi(0, "0xaa", RS), (self.data, "biasa"))

    def test_bukti_dipakai_ulang_ditolak(self):
        with mock.patch.object(brankas, "cast", lambda *a: struk()):
            brankas.serahkan_isi(0, "0xaa", RS)
            with self.assertRaisesRegex(PermissionError, "sudah pernah dipakai"):
                brankas.serahkan_isi(0, "0xaa", RS)

    def test_transaksi_gagal_ditolak(self):
        with mock.patch.object(brankas, "cast", lambda *a: struk(status="0x0")):
            self.assertRaises(PermissionError, brankas.serahkan_isi, 0, "0xbb", RS)

    def test_bukti_untuk_rekam_lain_ditolak(self):
        with mock.patch.object(brankas, "cast", lambda *a: struk(id_rekam=5)):
            self.assertRaises(PermissionError, brankas.serahkan_isi, 0, "0xcc", RS)

    def test_kunci_dimusnahkan_isi_tidak_bisa_dibuka(self):
        self.assertTrue(brankas.musnahkan(self.sj))
        with mock.patch.object(brankas, "cast", lambda *a: struk()):
            self.assertRaises(FileNotFoundError, brankas.serahkan_isi, 0, "0xdd", RS)
        self.assertFalse((Path(self.folder.name) / f"{self.sj}.enc").exists())


if __name__ == "__main__":
    unittest.main()
