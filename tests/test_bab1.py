"""Uji Bab 1: buku besar bersama dan alur keputusan Wust-Gervais."""
import copy
import unittest

import bab1_praktik as b1


class TestBukuBesar(unittest.TestCase):
    def test_buku_utuh_dan_rusak(self):
        buku = b1.buat_buku_besar(b1.IJAZAH)
        self.assertIsNone(b1.periksa(buku))
        rusak = copy.deepcopy(buku)
        rusak[1]["isi"]["predikat"] = "Cumlaude"
        self.assertEqual(b1.periksa(rusak), 2)

    def test_sidik_baris_terakhir_berubah_bila_dihitung_ulang(self):
        asli = b1.buat_buku_besar(b1.IJAZAH)
        ubah = copy.deepcopy(b1.IJAZAH)
        ubah[1]["predikat"] = "Cumlaude"
        self.assertNotEqual(b1.buat_buku_besar(ubah)[-1]["sidik"], asli[-1]["sidik"])


class TestPerluBlockchain(unittest.TestCase):
    def test_kasus_contoh(self):
        hasil = {n: b1.perlu_blockchain(j)[0] for n, j in b1.KASUS.items()}
        self.assertEqual(list(hasil.values()), [b1.TIDAK_PERLU, b1.TIDAK_PERLU,
                                                "Blockchain berizin publik", "Blockchain publik (permissionless)"])

    def test_tujuh_ujung(self):
        import itertools
        kunci = [k for k, _ in b1.PERTANYAAN]
        ujung = {b1.perlu_blockchain(dict(zip(kunci, v))) for v in itertools.product([True, False], repeat=6)}
        self.assertEqual(len(ujung), 7)
        self.assertEqual(sum(1 for h, _ in ujung if h == b1.TIDAK_PERLU), 4)

    def test_mode_tanya(self):
        jawab = iter(["y", "y", "t", "y", "t", "t"])
        self.assertEqual(b1.tanya(lambda _: next(jawab)), "Blockchain berizin privat")
        jawab = iter(["y", "t"])                       # berhenti setelah dua pertanyaan
        self.assertEqual(b1.tanya(lambda _: next(jawab)), b1.TIDAK_PERLU)


if __name__ == "__main__":
    unittest.main()
