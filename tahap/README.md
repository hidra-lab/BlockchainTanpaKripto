# Kode per tahap (Bab 6 sampai 13)

Tag git di repositori ini dimulai dari `bab-12`. Untuk Bab 6 sampai 10 (dan pengaturan Bab 13), folder ini
menyimpan isi paket `blockchaintanpakripto` persis seperti di akhir bab itu,
sesuai listing di buku. Versi di folder utama adalah versi terakhir (Bab 26),
yang sudah ditambah fitur bab-bab berikutnya tanpa mengubah hasil bab-bab ini.

| Folder | Isi paket |
| --- | --- |
| `bab06/` | `Block` |
| `bab07/` | `Block`, `Blockchain` (tanpa Proof of Work dan pencarian) |
| `bab08/` | `Blockchain` ditambah pencarian dan *audit trail* (tanpa Proof of Work) |
| `bab09/` | `Blockchain` dengan Proof of Work, `crypto_utils`, dan `PoABlockchain` |
| `bab10/` | ditambah `identitas.py`: DID, `RegistriPenerbit`, `BlockchainTerverifikasi` |
| `bab13/` | hanya `foundry.toml` versi Bab 13 untuk folder `kontrak/` (versi di folder utama sudah versi Bab 14) |

Uji `tests/test_tahap.py` memastikan setiap tahap menghasilkan keluaran yang sama
dengan versi terakhir.
