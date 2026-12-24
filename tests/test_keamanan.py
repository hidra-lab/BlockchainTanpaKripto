"""Bab 22 - Uji unit tanpa blockchain: rumus Nakamoto, simulasi serangan 51%, dan Shamir's Secret Sharing."""
import itertools
import unittest

from keamanan.serangan51 import peluang_nakamoto, simulasi
from keamanan.shamir import bagi, gabung


class TestSerangan51(unittest.TestCase):
    def test_sama_dengan_tabel_nakamoto(self):
        # Nilai dari tabel di bagian 11 makalah Bitcoin (Nakamoto, 2008)
        self.assertAlmostEqual(peluang_nakamoto(0.1, 1), 0.2045873, places=6)
        self.assertAlmostEqual(peluang_nakamoto(0.1, 5), 0.0009137, places=6)
        self.assertAlmostEqual(peluang_nakamoto(0.3, 5), 0.1773523, places=6)

    def test_mayoritas_pasti_menyusul(self):
        self.assertEqual(peluang_nakamoto(0.51, 6), 1.0)

    def test_simulasi_bisa_diulang_dan_mendekati_rumus(self):
        self.assertEqual(simulasi(0.25, 3, 2000), simulasi(0.25, 3, 2000))
        self.assertAlmostEqual(simulasi(0.25, 3), peluang_nakamoto(0.25, 3), delta=0.03)


class TestShamir(unittest.TestCase):
    KUNCI = 0x2ee98b569c268760c4bc09a7f32ddae1d4198e491fbc87b3963bb0bdae4fec29

    def test_tiga_pecahan_mana_pun_cukup(self):
        pecahan = bagi(self.KUNCI, 5, 3)
        for pilihan in itertools.combinations(pecahan, 3):
            self.assertEqual(gabung(list(pilihan)), self.KUNCI)

    def test_dua_pecahan_tidak_cukup(self):
        pecahan = bagi(self.KUNCI, 5, 3)
        self.assertNotEqual(gabung(pecahan[:2]), self.KUNCI)

    def test_pecahan_berbeda_setiap_kali(self):
        self.assertNotEqual(bagi(self.KUNCI, 5, 3), bagi(self.KUNCI, 5, 3))


if __name__ == "__main__":
    unittest.main()
