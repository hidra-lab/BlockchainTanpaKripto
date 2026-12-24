"""Uji Bab 6. Jalankan: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from blockchaintanpakripto import Block

ROOT = Path(__file__).resolve().parent.parent
SERTIFIKAT = json.loads((ROOT / "data" / "sertifikat_contoh.json").read_text(encoding="utf-8"))


def genesis():
    return Block(0, {"pesan": "Genesis Block BlockchainTanpaKripto"}, "0" * 64, timestamp=0)


class TestBlock(unittest.TestCase):
    def test_hash_genesis_sama_di_semua_komputer(self):
        self.assertEqual(genesis().hash,
                         "962de9922914a7a2f6f0e315c9b3daae029f9b6503a44e38e923a2b04cf510d7")

    def test_hash_blok_1(self):
        b1 = Block(1, {"transaksi": [SERTIFIKAT[0]]}, genesis().hash, timestamp=1789430400)
        self.assertEqual(b1.hash,
                         "e23c8bdc528b83f28c52b1695a5321109ac9d0e7b4681c5e3cd20dedb781a41c")

    def test_hash_64_karakter_heksadesimal(self):
        h = genesis().hash
        self.assertEqual(len(h), 64)
        int(h, 16)  # gagal bila ada karakter bukan heksadesimal

    def test_data_berubah_hash_berubah(self):
        asli = Block(1, {"predikat": "Cumlaude"}, "0" * 64, timestamp=1)
        palsu = Block(1, {"predikat": "Memuaskan"}, "0" * 64, timestamp=1)
        self.assertNotEqual(asli.hash, palsu.hash)

    def test_urutan_kunci_tidak_berpengaruh(self):
        a = Block(1, {"nim": "1", "nama": "A"}, "0" * 64, timestamp=1)
        b = Block(1, {"nama": "A", "nim": "1"}, "0" * 64, timestamp=1)
        self.assertEqual(a.hash, b.hash)

    def test_simpan_dan_muat_ulang(self):
        b1 = Block(1, {"transaksi": SERTIFIKAT}, genesis().hash, timestamp=1789430400)
        salinan = Block.from_dict(json.loads(json.dumps(b1.to_dict())))
        self.assertEqual(salinan.hash, b1.hash)
        self.assertEqual(salinan.compute_hash(), b1.hash)

    def test_pemalsuan_terdeteksi_setelah_dimuat(self):
        d = Block(1, {"transaksi": [SERTIFIKAT[0]]}, genesis().hash, timestamp=1789430400).to_dict()
        d["data"]["transaksi"][0]["predikat"] = "Memuaskan"   # disunting di berkas
        blok = Block.from_dict(d)
        self.assertNotEqual(blok.hash, blok.compute_hash())


if __name__ == "__main__":
    unittest.main()
