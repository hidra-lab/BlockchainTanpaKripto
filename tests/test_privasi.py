"""Bab 23 - Uji unit tanpa blockchain: parameter grup Schnorr, protokol bukti, dan aturan DPIA."""
import random
import unittest

from privasi.dpia import nilai
from privasi.umum import sidik
from privasi.zkp import G, P, Q, periksa


def mungkin_prima(n, ulang=40):
    """Uji Miller-Rabin; peluang salah untuk bilangan komposit paling besar 4^-ulang."""
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    acak = random.Random(7)
    for _ in range(ulang):
        x = pow(acak.randrange(2, n - 1), d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


class TestGrup(unittest.TestCase):
    def test_p_dan_q_prima(self):
        self.assertTrue(mungkin_prima(P))
        self.assertTrue(mungkin_prima(Q))
        self.assertEqual(P, 2 * Q + 1)

    def test_g_berorde_q(self):
        self.assertEqual(pow(G, Q, P), 1)
        self.assertNotEqual(G % P, 1)


class TestSchnorr(unittest.TestCase):
    def test_bukti_jujur_lolos(self):
        x, r, c = 12345, 67890, 424242
        y, t = pow(G, x, P), pow(G, r, P)
        self.assertTrue(periksa(y, t, c, (r + c * x) % Q))

    def test_rahasia_salah_ditolak(self):
        x, r, c = 12345, 67890, 424242
        y, t = pow(G, x, P), pow(G, r, P)
        self.assertFalse(periksa(y, t, c, (r + c * (x + 1)) % Q))


class TestDpia(unittest.TestCase):
    def test_data_asli_di_rantai_berisiko_tinggi(self):
        info = {"jaringan": "publik",
                "data": [{"nama": "nama", "jenis": "umum", "di_rantai": "ya", "bentuk": "asli"}]}
        self.assertEqual(nilai("x", info)[0][:2], ("TINGGI", "Pasal 8, 43, 44"))

    def test_data_spesifik_wajib_dpia(self):
        info = {"jaringan": "berizin",
                "data": [{"nama": "rekam", "jenis": "spesifik", "di_rantai": "tidak", "bentuk": "terenkripsi"}]}
        self.assertIn("Pasal 34", [t[1] for t in nilai("x", info)])

    def test_sidik_tidak_bergantung_urutan_kunci(self):
        self.assertEqual(sidik({"a": 1, "b": 2}), sidik({"b": 2, "a": 1}))


if __name__ == "__main__":
    unittest.main()
