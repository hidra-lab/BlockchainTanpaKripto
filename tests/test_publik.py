"""Bab 21 - Uji unit tanpa blockchain: sidik jari berkas, komitmen tertutup, dan format rupiah."""
import tempfile
import unittest
from pathlib import Path

from publik.umum import alamat_akun, angka, komitmen_penawaran, komitmen_suara, nama_dari_alamat, rupiah, sidik_berkas

GARAM = "0x" + "07" * 32


class TestSidikBerkas(unittest.TestCase):
    def test_satu_huruf_berbeda_sidik_berbeda(self):
        self.assertNotEqual(sidik_berkas("data/publik/karya/senja-di-pelabuhan.txt"),
                            sidik_berkas("data/publik/karya/senja-diubah.txt"))

    def test_isi_sama_sidik_sama(self):
        with tempfile.TemporaryDirectory() as d:
            salinan = Path(d) / "salinan.txt"
            salinan.write_bytes(Path("data/publik/karya/senja-di-pelabuhan.txt").read_bytes())
            self.assertEqual(sidik_berkas(salinan), sidik_berkas("data/publik/karya/senja-di-pelabuhan.txt"))


class TestKomitmen(unittest.TestCase):
    def test_komitmen_penawaran_menyembunyikan_harga(self):
        a = komitmen_penawaran(1, 455_000_000, GARAM, alamat_akun("cv_b"))
        self.assertEqual(a, komitmen_penawaran(1, 455_000_000, GARAM, alamat_akun("cv_b")))
        self.assertNotEqual(a, komitmen_penawaran(1, 455_000_001, GARAM, alamat_akun("cv_b")))
        self.assertNotIn(format(455_000_000, "x"), a)

    def test_komitmen_terikat_pada_pengirim(self):
        self.assertNotEqual(komitmen_penawaran(1, 455_000_000, GARAM, alamat_akun("cv_a")),
                            komitmen_penawaran(1, 455_000_000, GARAM, alamat_akun("cv_b")))
        self.assertNotEqual(komitmen_suara(2, GARAM, alamat_akun("budi")),
                            komitmen_suara(2, GARAM, alamat_akun("citra")))


class TestFormat(unittest.TestCase):
    def test_rupiah(self):
        self.assertEqual(rupiah(455_000_000), "Rp455.000.000")

    def test_angka_dari_cast(self):
        self.assertEqual(angka("455000000 [4.55e8]"), 455_000_000)

    def test_nama_dicari_dalam_kelompoknya(self):
        self.assertEqual(nama_dari_alamat(alamat_akun("cv_b"), ["cv_a", "cv_b"]), "CV Bina Karya")
        self.assertTrue(nama_dari_alamat(alamat_akun("cv_b"), ["budi"]).endswith("..."))


if __name__ == "__main__":
    unittest.main()
