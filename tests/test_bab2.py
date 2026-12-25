"""Uji Bab 2: kelas Blok di laboratorium menghitung hash sama persis dengan paket."""
import unittest

import bab2_praktik as b2
from blockchaintanpakripto import Block, Blockchain


class TestBab2(unittest.TestCase):
    def test_genesis_sama_dengan_paket(self):
        g = b2.Blok(0, b2.GENESIS_DATA, "0" * 64, timestamp=0)
        self.assertEqual(g.hash, Blockchain().chain[0].hash)

    def test_hash_blok_sama_dengan_paket(self):
        a = b2.Blok(1, b2.SERTIFIKAT, "ab" * 32, timestamp=b2.WAKTU, nonce=7)
        b = Block(1, b2.SERTIFIKAT, "ab" * 32, timestamp=b2.WAKTU, nonce=7)
        self.assertEqual(a.hash, b.hash)

    def test_tambang_sama_dengan_proof_of_work_paket(self):
        bc = Blockchain(difficulty=3)
        blok = bc.add_block(b2.SERTIFIKAT, timestamp=b2.WAKTU)
        lab = b2.Blok(1, b2.SERTIFIKAT, bc.chain[0].hash, timestamp=b2.WAKTU)
        lab.tambang(3)
        self.assertEqual((lab.nonce, lab.hash), (blok.nonce, blok.hash))

    def test_merkle_sama_dengan_modul_merkle(self):
        from blockchaintanpakripto.merkle import merkle_root
        for n in range(1, 8):
            tx = [f"t{i}" for i in range(n)]
            self.assertEqual(b2.merkle_root(tx), merkle_root(tx))


if __name__ == "__main__":
    unittest.main()
