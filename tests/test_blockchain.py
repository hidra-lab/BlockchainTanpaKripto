"""Uji Bab 7. Jalankan: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from blockchaintanpakripto import Blockchain

ROOT = Path(__file__).resolve().parent.parent
SERTIFIKAT = json.loads((ROOT / "data" / "sertifikat_contoh.json").read_text(encoding="utf-8"))


def rantai_contoh():
    bc = Blockchain()
    bc.add_block({"transaksi": [SERTIFIKAT[0]]}, timestamp=1789430400)
    bc.add_block({"transaksi": [SERTIFIKAT[1], SERTIFIKAT[2]]}, timestamp=1790812800)
    return bc


class TestRantai(unittest.TestCase):
    def test_rantai_baru_hanya_genesis(self):
        bc = Blockchain()
        self.assertEqual(len(bc.chain), 1)
        self.assertTrue(bc.chain[0].hash.startswith("962de9922914"))

    def test_blok_terhubung(self):
        bc = rantai_contoh()
        for i in range(1, len(bc.chain)):
            self.assertEqual(bc.chain[i].previous_hash, bc.chain[i - 1].hash)
            self.assertEqual(bc.chain[i].index, i)
        self.assertEqual(bc.validate(), (True, "Rantai valid"))

    def test_hash_sama_dengan_bab_6(self):
        bc = rantai_contoh()
        self.assertTrue(bc.chain[1].hash.startswith("e23c8bdc528b"))
        self.assertTrue(bc.chain[2].hash.startswith("00228c662882"))

    def test_transaction_pool(self):
        bc = rantai_contoh()
        self.assertIsNone(bc.mine_pending())            # antrean kosong
        bc.add_transaction({"nim": "2021003"})
        bc.add_transaction({"nim": "2021004"})
        blok = bc.mine_pending(timestamp=1792022400)
        self.assertEqual(len(blok.data["transaksi"]), 2)
        self.assertEqual(bc.pending, [])
        self.assertTrue(bc.validate()[0])


class TestPemalsuan(unittest.TestCase):
    def setUp(self):
        self.bc = rantai_contoh()
        self.bc.add_block({"transaksi": [{"nim": "2021003"}]}, timestamp=1792022400)

    def test_isi_diubah(self):
        self.bc.chain[1].data["transaksi"][0]["predikat"] = "Memuaskan"
        self.assertEqual(self.bc.validate(),
                         (False, "Blok #1: isi blok telah diubah (hash tidak cocok)"))

    def test_hash_dihitung_ulang(self):
        self.bc.chain[1].data["transaksi"][0]["predikat"] = "Memuaskan"
        self.bc.chain[1].hash = self.bc.chain[1].compute_hash()
        self.assertEqual(self.bc.validate(),
                         (False, "Blok #2: tautan ke blok sebelumnya putus"))

    def test_blok_dihapus(self):
        del self.bc.chain[2]
        self.assertEqual(self.bc.validate(),
                         (False, "Blok #3: tautan ke blok sebelumnya putus"))

    def test_genesis_diganti(self):
        self.bc.chain[0].data["pesan"] = "palsu"
        self.bc.chain[0].hash = self.bc.chain[0].compute_hash()
        self.assertEqual(self.bc.validate(), (False, "Blok #0: genesis block tidak sesuai"))

    def test_sambung_ulang_lolos_tanpa_pow(self):
        # Kelemahan yang sengaja dibiarkan: diperbaiki dengan Proof of Work (Bab 9)
        asli = self.bc.last_block.hash
        ch = self.bc.chain
        ch[1].data["transaksi"][0]["predikat"] = "Memuaskan"
        for i in range(1, len(ch)):
            ch[i].previous_hash = ch[i - 1].hash
            ch[i].hash = ch[i].compute_hash()
        self.assertTrue(self.bc.validate()[0])
        self.assertNotEqual(self.bc.last_block.hash, asli)

    def test_simpan_dan_muat(self):
        dimuat = Blockchain.from_list(json.loads(json.dumps(self.bc.to_list())))
        self.assertEqual(Blockchain.is_chain_valid(dimuat), (True, "Rantai valid"))


if __name__ == "__main__":
    unittest.main()
