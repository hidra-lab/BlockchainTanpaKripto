"""Bab 18 - Uji unit kredensial bergaram dan pohon Merkle transkrip (tanpa blockchain)."""
import shutil
import subprocess
import unittest

from pendidikan import merkle
from pendidikan.kredensial import buat, periksa_isi, sidik_jari

DATA = {"jenis": "Ijazah", "nomor": "UNIV-2026-0101", "nim": "2022014", "nama": "Budi Santoso",
        "program_studi": "Informatika", "predikat": "Sangat Memuaskan", "tanggal_terbit": "2026-10-20",
        "penerbit": "Universitas Contoh"}


def mk(i, nilai="A"):
    return {"garam": "0x" + f"{i:02x}" * 32, "kode": f"IF3{i:02d}", "nama": f"Mata Kuliah {i}", "sks": 3,
            "nilai": nilai}


class TestKredensial(unittest.TestCase):
    def test_urutan_kunci_tidak_berpengaruh(self):
        terbalik = dict(reversed(list(DATA.items())))
        self.assertEqual(sidik_jari(DATA), sidik_jari(terbalik))

    def test_garam_mengubah_sidik_jari(self):
        a, b = buat(DATA), buat(DATA)
        self.assertNotEqual(a["garam"], b["garam"])
        self.assertNotEqual(sidik_jari(a), sidik_jari(b))

    def test_satu_huruf_berubah(self):
        k = buat(DATA)
        self.assertNotEqual(sidik_jari(k), sidik_jari({**k, "predikat": "Cumlaude"}))

    def test_format_salah(self):
        self.assertIn("kolom 'nim' tidak ada", periksa_isi({**DATA, "nim": ""}))
        self.assertTrue(periksa_isi({**DATA, "nomor": "123"}))
        with self.assertRaises(ValueError):
            buat({**DATA, "nama": ""})


class TestMerkle(unittest.TestCase):
    def test_bukti_semua_daun_semua_ukuran(self):
        for n in range(1, 10):
            daftar = [mk(i) for i in range(n)]
            pohon = merkle.bangun([merkle.daun(m) for m in daftar])
            for i, m in enumerate(daftar):
                self.assertEqual(merkle.akar_dari(merkle.daun(m), merkle.bukti(pohon, i)), pohon[-1][0], (n, i))

    def test_nilai_diubah_tidak_cocok(self):
        daftar = [mk(i) for i in range(8)]
        pohon = merkle.bangun([merkle.daun(m) for m in daftar])
        palsu = merkle.daun(mk(3, nilai="AB"))
        self.assertNotEqual(merkle.akar_dari(palsu, merkle.bukti(pohon, 3)), pohon[-1][0])

    @unittest.skipUnless(shutil.which("cast"), "Foundry (cast) tidak terpasang")
    def test_abi_encode_sama_dengan_cast(self):
        m = {**mk(7), "nama": "Interaksi Manusia dan Komputer, kelas paralel"}
        cast = subprocess.run(["cast", "abi-encode", "f(bytes32,string,string,uint8,string)", m["garam"], m["kode"],
                               m["nama"], str(m["sks"]), m["nilai"]], capture_output=True, text=True, check=True)
        self.assertEqual(cast.stdout.strip(), "0x" + merkle.abi_encode_mk(m["garam"], m["kode"], m["nama"], m["sks"],
                                                                          m["nilai"]).hex())


if __name__ == "__main__":
    unittest.main()
