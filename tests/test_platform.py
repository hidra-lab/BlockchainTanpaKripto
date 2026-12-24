"""Uji Bab 12: alur keputusan dan matriks pemilihan platform."""
import unittest

from pilih_platform import (BOBOT, NILAI, PERMISSIONLESS, PRIVAT_BERIZIN, PUBLIK_BERIZIN, SKENARIO,
                            TIDAK_PERLU, perlu_blockchain, peringkat, skor)


class TestAlurKeputusan(unittest.TestCase):
    def test_lima_skenario(self):
        hasil = [perlu_blockchain(**j)[0] for _, j in SKENARIO]
        self.assertEqual(hasil, [TIDAK_PERLU, TIDAK_PERLU, PUBLIK_BERIZIN, PRIVAT_BERIZIN, PERMISSIONLESS])

    def test_tanpa_state_tidak_perlu(self):
        hasil, _ = perlu_blockchain(False, True, False, False, False, True)
        self.assertEqual(hasil, TIDAK_PERLU)

    def test_penulis_saling_percaya(self):
        hasil, alasan = perlu_blockchain(True, True, False, True, True, True)
        self.assertEqual(hasil, TIDAK_PERLU)
        self.assertIn("percaya", alasan)


class TestMatriks(unittest.TestCase):
    def test_bobot_seratus(self):
        self.assertEqual(sum(BOBOT.values()), 100)
        with self.assertRaises(ValueError):
            skor({**BOBOT, "kedaulatan data": 11}, NILAI)

    def test_nilai_lengkap_dan_dalam_rentang(self):
        for platform, nilai in NILAI.items():
            self.assertEqual(len(nilai), len(BOBOT), platform)
            self.assertTrue(all(1 <= n <= 5 for n in nilai), platform)

    def test_skor_maksimum_100(self):
        self.assertEqual(skor(BOBOT, {"ideal": [5] * 7})["ideal"], 100.0)

    def test_peringkat_berubah_dengan_bobot(self):
        self.assertEqual(peringkat(BOBOT)[0][0], "Hyperledger Fabric")
        bobot2 = {**BOBOT, "kendali anggota": 10, "kerahasiaan data": 10, "verifikasi publik": 25, "ekosistem & SDM": 20}
        self.assertEqual(peringkat(bobot2)[0][0], "Besu jaringan berizin")


if __name__ == "__main__":
    unittest.main()
