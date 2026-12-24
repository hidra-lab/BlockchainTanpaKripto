"""Uji Bab 9. Jalankan: python -m unittest -v"""
import copy
import json
import unittest
from pathlib import Path

from blockchaintanpakripto import Blockchain, PoABlockchain
from blockchaintanpakripto.crypto_utils import generate_keys

ROOT = Path(__file__).resolve().parent.parent
SERTIFIKAT = json.loads((ROOT / "data" / "sertifikat_contoh.json").read_text(encoding="utf-8"))
T0 = 1789430400


def sambung_ulang(chain, tambang=None):
    for i in range(1, len(chain)):
        chain[i].previous_hash = chain[i - 1].hash
        if tambang:
            tambang(chain[i])
        else:
            chain[i].hash = chain[i].compute_hash()


class TestProofOfWork(unittest.TestCase):
    def test_tanpa_pow_hash_sama_dengan_bab_6(self):
        bc = Blockchain()                                   # difficulty=0
        self.assertTrue(bc.add_block({"transaksi": [SERTIFIKAT[0]]}, timestamp=T0).hash.startswith("e23c8bdc528b"))

    def test_nonce_sama_di_semua_komputer(self):
        blok = Blockchain(difficulty=3).add_block({"transaksi": [SERTIFIKAT[0]]}, timestamp=T0)
        self.assertEqual(blok.nonce, 1234)
        self.assertTrue(blok.hash.startswith("000b61b4ede3"))

    def test_hash_memenuhi_target(self):
        bc = Blockchain(difficulty=2)
        for k in range(3):
            self.assertTrue(bc.add_block({"k": k}, timestamp=T0 + k).hash.startswith("00"))
        self.assertTrue(bc.validate()[0])

    def test_sambung_ulang_tanpa_menambang_gagal(self):
        bc = Blockchain(difficulty=3)
        for k in range(3):
            bc.add_block({"transaksi": [{"nim": str(k)}]}, timestamp=T0 + k)
        bc.chain[1].data["transaksi"][0]["nim"] = "palsu"
        sambung_ulang(bc.chain)
        self.assertEqual(bc.validate(), (False, "Blok #1: tidak memenuhi Proof of Work"))

    def test_tambang_ulang_lolos_tetapi_berbiaya(self):
        bc = Blockchain(difficulty=3)
        for k in range(3):
            bc.add_block({"transaksi": [{"nim": str(k)}]}, timestamp=T0 + k)
        asli = bc.last_block.hash
        bc.chain[1].data["transaksi"][0]["nim"] = "palsu"
        sambung_ulang(bc.chain, tambang=bc.proof_of_work)
        self.assertTrue(bc.validate()[0])
        self.assertNotEqual(bc.last_block.hash, asli)
        self.assertGreater(sum(b.nonce for b in bc.chain[1:]), 0)


class TestProofOfAuthority(unittest.TestCase):
    def setUp(self):
        self.kunci = {n: generate_keys() for n in ("A", "B", "C")}
        self.poa = PoABlockchain([(n, pub) for n, (_, pub) in self.kunci.items()])
        for k in range(4):
            nama, _ = self.poa.giliran(len(self.poa.chain))
            self.poa.add_block({"transaksi": [{"nomor": str(k)}]}, self.kunci[nama][0], nama, T0 + k)

    def test_giliran_dan_valid(self):
        self.assertEqual([b.data["validator"] for b in self.poa.chain[1:]], ["A", "B", "C", "A"])
        self.assertEqual(self.poa.validate(), (True, "Rantai valid (PoA)"))

    def test_menyerobot_giliran_ditolak(self):
        with self.assertRaises(ValueError):
            self.poa.add_block({"transaksi": []}, self.kunci["C"][0], "C", T0 + 9)

    def test_pihak_luar_ditolak(self):
        luar, _ = generate_keys()
        self.poa.add_block({"transaksi": [{"nomor": "x"}]}, luar, "B", T0 + 9)
        self.assertEqual(self.poa.validate(), (False, "Blok #5: tanda tangan B tidak sah"))

    def test_skenario_c_ditolak(self):
        self.poa.chain[1].data["transaksi"][0]["nomor"] = "palsu"
        sambung_ulang(self.poa.chain)
        self.assertEqual(self.poa.validate(), (False, "Blok #1: tanda tangan A tidak sah"))

    def test_isi_diubah_terdeteksi(self):
        self.poa.chain[2].data["transaksi"][0]["nomor"] = "palsu"
        self.assertEqual(self.poa.validate(),
                         (False, "Blok #2: isi blok telah diubah (hash tidak cocok)"))


if __name__ == "__main__":
    unittest.main()
