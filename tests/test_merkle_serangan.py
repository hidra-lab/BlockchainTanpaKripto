"""Uji Bab 3 (Merkle) dan Bab 4 (simulasi penyerang)."""
import copy
import unittest

from blockchaintanpakripto import Blockchain
from blockchaintanpakripto.merkle import merkle_proof, merkle_root, sha256, verify_proof
from blockchaintanpakripto.serangan import attacker_success_probability, broken_links, remine_from


class TestMerkle(unittest.TestCase):
    TX = ["Transaksi 1", "Transaksi 2", "Transaksi 3", "Transaksi 4"]

    def test_sha256_vektor_standar(self):
        self.assertEqual(sha256("abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_akar_sesuai_buku(self):
        self.assertEqual(merkle_root(self.TX), "2e3c4ea6795b8fda748daa6e00eb630356089dfbda16349696977e6bd0400a80")

    def test_bukti_semua_daun_dan_jumlah_ganjil(self):
        for items in (self.TX, self.TX[:3], ["satu"]):
            akar = merkle_root(items)
            for i, item in enumerate(items):
                self.assertTrue(verify_proof(item, merkle_proof(items, i), akar))
            self.assertFalse(verify_proof("palsu", merkle_proof(items, 0), akar))


class TestSerangan(unittest.TestCase):
    def rantai(self):
        bc = Blockchain(difficulty=2)
        for i in range(4):
            bc.add_transaction({"nim": str(i)})
            bc.mine_pending()
        return bc

    def test_blok_rusak_dan_tambang_ulang(self):
        jujur = self.rantai()
        bc = copy.deepcopy(jujur)
        bc.chain[2].data["transaksi"][0]["nim"] = "X"
        self.assertEqual(broken_links(bc.chain), [2])
        bc.chain[2].hash = bc.chain[2].compute_hash()
        self.assertEqual(broken_links(bc.chain), [3])
        n, _, _ = remine_from(bc, 2)
        self.assertEqual(n, 3)
        self.assertTrue(bc.validate()[0])
        self.assertNotEqual(bc.chain[-1].hash, jujur.chain[-1].hash)

    def test_peluang_sesuai_makalah_bitcoin(self):
        self.assertAlmostEqual(attacker_success_probability(0.1, 5), 0.0009137, places=7)
        self.assertAlmostEqual(attacker_success_probability(0.3, 5), 0.1773523, places=7)
        self.assertEqual(attacker_success_probability(0.5, 3), 1.0)


if __name__ == "__main__":
    unittest.main()
