"""Bab 26 - Uji unit tanpa blockchain: bentuk kanonik, pengungkapan selektif, dan pesan yang ditandatangani."""
import json
import unittest

from kredensial.inti import (buat_pengungkapan, buka_pengungkapan, dari_b64u, did_dari_alamat, alamat_dari_did,
                             hash_pengungkapan, kanonik, klaim_terbuka, pesan_pemegang, pesan_penerbit,
                             susun_kredensial)

STATUS = {"type": "BitstringStatusListEntry", "statusPurpose": "revocation", "statusListIndex": "0",
          "statusListCredential": "eip155:31337:0x0"}


def contoh():
    return susun_kredensial("did:pkh:eip155:31337:0xA", "did:pkh:eip155:31337:0xB", "SertifikatMagang",
                            {"nama": "Ani", "nilai": "A"}, STATUS, "2026-01-01T00:00:00Z")


class TestKredensial(unittest.TestCase):
    def test_kanonik_tidak_bergantung_urutan_kunci(self):
        self.assertEqual(kanonik({"b": 1, "a": 2}), kanonik({"a": 2, "b": 1}))

    def test_pengungkapan_berisi_garam_nama_nilai(self):
        p = buat_pengungkapan("nama", "Ani")
        garam, nama, nilai = json.loads(dari_b64u(p))
        self.assertEqual((nama, nilai), ("nama", "Ani"))
        self.assertGreaterEqual(len(garam), 20)
        self.assertNotEqual(hash_pengungkapan(p), hash_pengungkapan(buat_pengungkapan("nama", "Ani")))  # garam beda

    def test_kredensial_tidak_memuat_nilai_klaim(self):
        k, _ = contoh()
        self.assertNotIn("Ani", json.dumps(k))
        self.assertEqual(len(k["credentialSubject"]["_sd"]), 2)

    def test_pengungkapan_sebagian_diterima(self):
        k, p = contoh()
        self.assertEqual(klaim_terbuka(k, p[:1]), {"nama": "Ani"})

    def test_pengungkapan_palsu_ditolak(self):
        k, _ = contoh()
        with self.assertRaises(ValueError):
            klaim_terbuka(k, [buat_pengungkapan("nilai", "A+")])

    def test_pesan_penerbit_berubah_bila_kredensial_diubah(self):
        k, _ = contoh()
        asli = pesan_penerbit(k)
        self.assertEqual(asli, pesan_penerbit({**k, "proof": {"proofValue": "0x"}}))  # bagian proof tidak ikut
        self.assertNotEqual(asli, pesan_penerbit({**k, "validFrom": "2027-01-01T00:00:00Z"}))

    def test_pesan_pemegang_terikat_nonce_dan_pemeriksa(self):
        k, p = contoh()
        a = pesan_pemegang(k, p, "hrd", "1")
        self.assertNotEqual(a, pesan_pemegang(k, p, "hrd", "2"))
        self.assertNotEqual(a, pesan_pemegang(k, p, "hrd-lain", "1"))
        self.assertNotEqual(a, pesan_pemegang(k, p[:1], "hrd", "1"))

    def test_did_dan_alamat(self):
        did = did_dari_alamat(31337, "0xAbC")
        self.assertEqual(did, "did:pkh:eip155:31337:0xAbC")
        self.assertEqual(alamat_dari_did(did), "0xAbC")
        self.assertEqual(buka_pengungkapan(buat_pengungkapan("x", 1)), ("x", 1))


if __name__ == "__main__":
    unittest.main()
