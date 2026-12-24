"""Bab 24 - Uji unit tanpa blockchain: pohon Merkle batch, akar curang, format pesan jembatan, dan konfigurasi."""
import unittest

from pendidikan.merkle import akar_dari, bangun, bukti
from skala.jembatan import tupel
from skala.rollup import ijazah_fiktif
from skala.umum import AMBANG, RANTAI, RELAYER, nama_galat


def daun_dari(ijazah):
    return [bytes.fromhex(i["sidik"][2:]) for i in ijazah]


class TestRollup(unittest.TestCase):
    def test_ijazah_fiktif_berurutan_dan_unik(self):
        ijazah = ijazah_fiktif(1, 64)
        self.assertEqual(ijazah[0]["nomor"], "IJZ-2026-0001")
        self.assertEqual(ijazah[-1]["nomor"], "IJZ-2026-0064")
        self.assertEqual(len({i["sidik"] for i in ijazah}), 64)

    def test_semua_bukti_batch_cocok(self):
        daun = daun_dari(ijazah_fiktif(1, 64))
        tingkat = bangun(daun)
        for i, d in enumerate(daun):
            jalur = bukti(tingkat, i)
            self.assertEqual(len(jalur), 6)  # 64 daun = 2^6
            self.assertEqual(akar_dari(d, jalur), tingkat[-1][0])

    def test_akar_curang_berbeda_dan_ijazah_palsu_tidak_ada_di_data(self):
        ijazah = ijazah_fiktif(1, 64)
        palsu = ijazah_fiktif(9999, 1)[0]
        daun = daun_dari(ijazah)
        akar_curang = bangun([bytes.fromhex(palsu["sidik"][2:])] + daun[1:])[-1][0]
        self.assertNotEqual(akar_curang, bangun(daun)[-1][0])
        self.assertNotIn(palsu["sidik"], [i["sidik"] for i in ijazah])

    def test_batch_ganjil_tetap_terverifikasi(self):
        daun = daun_dari(ijazah_fiktif(1, 5))
        tingkat = bangun(daun)
        self.assertTrue(all(akar_dari(d, bukti(tingkat, i)) == tingkat[-1][0] for i, d in enumerate(daun)))


class TestJembatan(unittest.TestCase):
    def test_format_tupel_pesan(self):
        p = {"chainAsal": 31337, "gerbangAsal": "0xabc", "nonce": 1, "mahasiswa": "0x01", "kodeMK": "IF201",
             "sks": 3, "nilai": "A"}
        self.assertEqual(tupel(p), "(31337,0xabc,1,0x01,IF201,3,A)")

    def test_konfigurasi_dua_rantai(self):
        self.assertNotEqual(RANTAI["A"][1], RANTAI["B"][1])
        self.assertTrue(1 < AMBANG <= len(RELAYER))

    def test_pesan_tanpa_custom_error_dikembalikan_apa_adanya(self):
        self.assertEqual(nama_galat("GerbangKredit", "connection refused"), "connection refused")


if __name__ == "__main__":
    unittest.main()
