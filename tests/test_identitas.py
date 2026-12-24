"""Uji Bab 10. Jalankan: python -m unittest -v"""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from blockchaintanpakripto import Blockchain, BlockchainTerverifikasi, RegistriPenerbit
from blockchaintanpakripto.identitas import (buat_did, buat_transaksi, kunci_dari_benih, kunci_publik_pem,
                                muat_kunci, simpan_kunci)

ROOT = Path(__file__).resolve().parent.parent
SERTIFIKAT = json.loads((ROOT / "data" / "sertifikat_contoh.json").read_text(encoding="utf-8"))


class TestIdentitas(unittest.TestCase):
    def setUp(self):
        self.univ = kunci_dari_benih("demo-universitas-contoh")
        self.lsp = kunci_dari_benih("demo-lsp-universitas-contoh")
        self.palsu = kunci_dari_benih("demo-universitas-palsu")
        self.reg = RegistriPenerbit()
        self.did_univ = self.reg.daftarkan("Universitas Contoh", kunci_publik_pem(self.univ))
        self.did_lsp = self.reg.daftarkan("LSP Universitas Contoh", kunci_publik_pem(self.lsp))
        self.tx = buat_transaksi(self.univ, self.did_univ, SERTIFIKAT[0])

    def test_did_sama_di_semua_komputer(self):
        self.assertEqual(self.did_univ, "did:blockchaintanpakripto:dabd09c3dae8cb2c0e6d94e17617ffc1")

    def test_simpan_dan_muat_kunci(self):
        with tempfile.TemporaryDirectory() as d:
            berkas = Path(d) / "kunci.pem"
            simpan_kunci(self.univ, berkas, "rahasia")
            self.assertIn(b"ENCRYPTED", berkas.read_bytes())
            self.assertEqual(buat_did(kunci_publik_pem(muat_kunci(berkas, "rahasia"))), self.did_univ)
            with self.assertRaises(ValueError):
                muat_kunci(berkas, "salah")

    def test_verifikasi_pengirim(self):
        self.assertTrue(self.reg.verifikasi(self.tx)[0])
        ubah = copy.deepcopy(self.tx)
        ubah["payload"]["predikat"] = "Memuaskan"
        self.assertEqual(self.reg.verifikasi(ubah), (False, "tanda tangan tidak sah"))
        self.assertEqual(self.reg.verifikasi(dict(self.tx, penerbit=self.did_lsp)),
                         (False, "tanda tangan tidak sah"))
        palsu = buat_transaksi(self.palsu, buat_did(kunci_publik_pem(self.palsu)), SERTIFIKAT[0])
        self.assertEqual(self.reg.verifikasi(palsu), (False, "penerbit tidak terdaftar"))
        self.assertEqual(self.reg.verifikasi({"payload": {}}), (False, "format transaksi tidak lengkap"))

    def test_pool_menolak_palsu_dan_ganda(self):
        bc = BlockchainTerverifikasi(self.reg)
        bc.add_transaction(self.tx)
        palsu = buat_transaksi(self.palsu, buat_did(kunci_publik_pem(self.palsu)), SERTIFIKAT[0])
        with self.assertRaises(ValueError):
            bc.add_transaction(palsu)
        with self.assertRaises(ValueError):
            bc.add_transaction(self.tx)                     # kiriman ganda di antrean
        bc.mine_pending(timestamp=1)
        with self.assertRaises(ValueError):
            bc.add_transaction(self.tx)                     # kiriman ganda setelah tercatat
        self.assertTrue(bc.validate()[0])

    def test_pencabutan_tidak_membatalkan_catatan_lama(self):
        bc = BlockchainTerverifikasi(self.reg)
        bc.add_transaction(buat_transaksi(self.lsp, self.did_lsp, SERTIFIKAT[2]))
        bc.mine_pending(timestamp=1)
        self.reg.cabut(self.did_lsp)
        with self.assertRaises(ValueError):
            bc.add_transaction(buat_transaksi(self.lsp, self.did_lsp, {"nomor": "baru"}))
        self.assertTrue(bc.validate()[0])
        self.assertEqual(bc.periksa_sertifikat("LSP-2026-0107")["status_penerbit"], "dicabut")

    def test_penyusup_lewat_add_block_terdeteksi(self):
        bc = BlockchainTerverifikasi(self.reg)
        palsu = buat_transaksi(self.palsu, buat_did(kunci_publik_pem(self.palsu)), SERTIFIKAT[0])
        Blockchain.add_block(bc, {"transaksi": [palsu]}, timestamp=1)
        self.assertEqual(bc.validate(),
                         (False, "Blok #1: transaksi #0 tidak sah (penerbit tidak terdaftar)"))
        self.assertEqual(bc.periksa_sertifikat("UNIV-2026-0001")["hasil"], "TIDAK DAPAT DIPERCAYA")

    def test_periksa_sertifikat(self):
        bc = BlockchainTerverifikasi(self.reg, difficulty=1)
        bc.add_transaction(self.tx)
        bc.mine_pending(timestamp=1)
        hasil = bc.periksa_sertifikat("UNIV-2026-0001")
        self.assertEqual((hasil["hasil"], hasil["penerbit"], hasil["blok"]), ("ASLI", "Universitas Contoh", 1))
        self.assertEqual(bc.periksa_sertifikat("X")["hasil"], "TIDAK DITEMUKAN")


if __name__ == "__main__":
    unittest.main()
