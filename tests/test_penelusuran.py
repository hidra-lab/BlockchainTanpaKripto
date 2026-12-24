"""Uji Bab 8. Jalankan: python -m unittest -v"""
import copy
import unittest

import explorer
from rantai_demo import buat_rantai_demo


class TestPenelusuran(unittest.TestCase):
    def setUp(self):
        self.bc = buat_rantai_demo()

    def test_rantai_demo_valid(self):
        self.assertEqual(len(self.bc.chain), 6)
        self.assertEqual(self.bc.validate(), (True, "Rantai valid"))

    def test_cari_index(self):
        self.assertEqual(self.bc.get_block_by_index(3).index, 3)
        self.assertIsNone(self.bc.get_block_by_index(99))
        self.assertIsNone(self.bc.get_block_by_index(-1))

    def test_cari_hash(self):
        self.assertEqual(self.bc.get_block_by_hash("684d9cdf").index, 4)
        self.assertEqual(self.bc.get_block_by_hash("684D9CDF").index, 4)      # huruf besar
        self.assertEqual(self.bc.get_block_by_hash(self.bc.chain[5].hash).index, 5)
        self.assertIsNone(self.bc.get_block_by_hash("4221"))                  # terlalu pendek

    def test_cari_isi(self):
        self.assertEqual(len(self.bc.search("nim", "2021001")), 3)
        self.assertEqual(len(self.bc.search("nama", "andi", partial=True)), 2)
        self.assertEqual(len(self.bc.search("nama", "andi")), 0)              # persis: tidak cocok

    def test_audit_trail(self):
        riwayat = self.bc.history("nomor", "UNIV-2026-0002")
        self.assertEqual([b.index for b, _ in riwayat], [2, 4, 5])
        self.assertEqual([t.get("aksi", "terbit") for _, t in riwayat], ["terbit", "koreksi", "verifikasi"])

    def test_audit_trail_ditolak_bila_rantai_rusak(self):
        self.bc.chain[2].data["transaksi"][0]["predikat"] = "Cumlaude"
        with self.assertRaises(ValueError):
            self.bc.history("nomor", "UNIV-2026-0002")


class TestExplorer(unittest.TestCase):
    def setUp(self):
        self.asli = explorer.bc
        explorer.bc = copy.deepcopy(self.asli)
        self.web = explorer.app.test_client()

    def tearDown(self):
        explorer.bc = self.asli

    def test_beranda(self):
        r = self.web.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Rantai valid", r.get_data(as_text=True))

    def test_detail_blok(self):
        self.assertIn("684d9cdf0a9a", self.web.get("/blok/4").get_data(as_text=True))
        self.assertEqual(self.web.get("/blok/99").status_code, 404)

    def test_cari_mengarahkan_ke_blok(self):
        self.assertTrue(self.web.get("/cari?q=3").headers["Location"].endswith("/blok/3"))
        self.assertTrue(self.web.get("/cari?q=684d9cdf").headers["Location"].endswith("/blok/4"))

    def test_riwayat(self):
        teks = self.web.get("/riwayat/UNIV-2026-0002").get_data(as_text=True)
        self.assertIn("koreksi", teks)
        self.assertIn("blok #5", teks)

    def test_rantai_rusak_ditandai(self):
        explorer.bc.chain[2].data["transaksi"][0]["predikat"] = "Cumlaude"
        self.assertIn("Rantai TIDAK valid", self.web.get("/").get_data(as_text=True))

    def test_isi_html_di_data_tidak_dijalankan(self):
        explorer.bc.add_block({"transaksi": [{"nomor": "X-1", "nim": "1", "jenis": "Ijazah",
                                             "nama": "<script>alert(1)</script>", "predikat": "-"}]})
        teks = self.web.get(f"/blok/{len(explorer.bc.chain) - 1}").get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", teks)
        self.assertIn("&lt;script&gt;", teks)


if __name__ == "__main__":
    unittest.main()
