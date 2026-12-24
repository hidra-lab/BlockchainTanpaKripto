"""Bab 25 - Uji unit tanpa blockchain: kelayakan ide, pemeriksaan arsitektur, dan rumus biaya."""
import json
import unittest

from proyek.arsitektur import mermaid, periksa
from proyek.biaya import hitung_biaya
from proyek.kelayakan import nilai_ide
from proyek.umum import hash_piagam
from rantai_cast import AKAR

DATA = AKAR / "data" / "proyek"


def muat(nama):
    return json.loads((DATA / nama).read_text(encoding="utf-8"))


class TestKelayakan(unittest.TestCase):
    def test_tiga_ide_tiga_keputusan(self):
        self.assertEqual(nilai_ide(muat("ide/magang.json"))[0], "LANJUT KE PURWARUPA")
        self.assertEqual(nilai_ide(muat("ide/perpustakaan.json"))[0], "HENTIKAN")
        self.assertEqual(nilai_ide(muat("ide/presensi.json"))[0], "PERBAIKI DULU")

    def test_ide_yang_dihentikan_tidak_dinilai_lebih_lanjut(self):
        self.assertEqual(nilai_ide(muat("ide/perpustakaan.json"))[2], {})


class TestArsitektur(unittest.TestCase):
    def test_rancangan_awal_punya_enam_masalah(self):
        hasil = periksa(muat("rancangan-awal.json"))
        self.assertEqual(sum(not lulus for lulus, _, _ in hasil), 6)

    def test_rancangan_perbaikan_lulus_semua(self):
        self.assertTrue(all(lulus for lulus, _, _ in periksa(muat("rancangan.json"))))

    def test_diagram_memuat_semua_alur(self):
        r = muat("rancangan.json")
        teks = mermaid(r)
        self.assertTrue(teks.startswith("flowchart LR"))
        self.assertEqual(teks.count("-->"), len(r["alur"]))


class TestBiaya(unittest.TestCase):
    GAS = {"pasang_konsorsium": 1_000_000, "catat_satu_sertifikat": 50_000, "pasang_rollup": 500_000,
           "rollup_per_sertifikat": 2_000}

    def test_rumus_biaya(self):
        a = {**muat("asumsi_biaya.json"), "sertifikat_per_tahun": [1000, 2000], "harga_gas_gwei": 10,
             "harga_eth_rupiah": 10_000_000, "admin_jam_per_bulan": 0}
        biaya, per_gas = hitung_biaya(self.GAS, a)
        self.assertAlmostEqual(per_gas, 0.1)
        self.assertAlmostEqual(biaya["Jaringan publik (L1)"]["per_tahun"][0], 1000 * 50_000 * 0.1)
        konsorsium = biaya["Konsorsium berizin"]["per_tahun"]
        self.assertEqual(konsorsium[0], konsorsium[1])  # biaya konsorsium tidak bergantung pada volume


class TestPiagam(unittest.TestCase):
    def test_hash_piagam_berbentuk_bytes32(self):
        h = hash_piagam()
        self.assertTrue(h.startswith("0x"))
        self.assertEqual(len(h), 66)


if __name__ == "__main__":
    unittest.main()
