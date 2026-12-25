# BlockchainTanpaKripto

Kode praktik buku **Blockchain Tanpa Kripto: Mulai dari Nol hingga Mahir (Teori, Praktik, dan Studi Kasus)**.

Satu proyek tumbuh dari bab ke bab: sebuah blockchain sederhana dalam Python (Bab 3–11), lalu smart contract Solidity dengan Foundry (Bab 13–26). Studi kasusnya mencatat ijazah, rantai pasok, rekam medis, layanan publik, sampai kredensial terverifikasi. Tidak ada mata uang kripto di sini.

## Kode per bab

Setiap bab punya *tag* git. Untuk melihat kode persis seperti di akhir suatu bab:

```bash
git checkout bab-18     # kode sampai akhir Bab 18
git checkout main       # versi terakhir (Bab 26)
```

Kode Bab 3–12 ada di tag `bab-12`; isi paket persis seperti di akhir Bab 6 sampai 10 ada di folder `tahap/`; laboratorium Bab 1 dan 2 ditambahkan kemudian dan ada di `main`.

| Bab | Topik | Berkas atau folder |
| --- | --- | --- |
| 1 | Buku besar bersama dan uji "perlukah blockchain?" (hanya pustaka bawaan Python) | `bab1_praktik.py` |
| 2 | Tur istilah: blok, *mining*, *state*, *Merkle root*, PBFT, *on-chain*/*off-chain* (hanya pustaka bawaan) | `bab2_praktik.py` |
| 3 | Kriptografi: hash, tanda tangan digital, Merkle tree | `bab3_praktik.py`, `blockchaintanpakripto/merkle.py`, `blockchaintanpakripto/crypto_utils.py` |
| 4 | Cara kerja blockchain dan simulasi penyerang | `bab4_praktik.py`, `blockchaintanpakripto/serangan.py` |
| 5 | Menyiapkan lingkungan | `cek_lingkungan.py`, `requirements.txt` |
| 6 | Blok pertama | `bab6_praktik.py`, `blockchaintanpakripto/block.py` |
| 7 | Rantai dan validasi | `bab7_praktik.py`, `blockchaintanpakripto/blockchain.py` |
| 8 | Penelusuran dan explorer | `bab8_praktik.py`, `explorer.py`, `rantai_demo.py`, `templates/` |
| 9 | Konsensus (PoW dan PoA) | `bab9_praktik.py`, `blockchaintanpakripto/poa.py` |
| 10 | Transaksi, tanda tangan, dan identitas (DID) | `bab10_praktik.py`, `blockchaintanpakripto/identitas.py` |
| 11 | Jaringan node | `node.py`, `klien.py`, `jaringan_demo.py`, `Dockerfile`, `docker-compose.yml` |
| 12 | Memilih platform | `pilih_platform.py`, `evm_demo.py` |
| 13–14 | Smart contract Solidity dan Foundry | `kontrak/` |
| 15 | DApp | `dapp/` |
| 16 | Off-chain (IPFS) dan oracle | `arsip/`, `oracle/`, `rantai_cast.py`, `biaya_simpan.py` |
| 17 | Hyperledger Fabric | `fabric-lab/` |
| 18 | Pendidikan | `pendidikan/` |
| 19 | Rantai pasok | `pasok/` |
| 20 | Kesehatan | `kesehatan/` |
| 21 | Sektor publik | `publik/` |
| 22 | Keamanan | `keamanan/` |
| 23 | Privasi, regulasi, dan etika | `privasi/` |
| 24 | Skalabilitas dan interoperabilitas | `skala/` |
| 25 | Merancang proyek dari ide hingga produksi | `proyek/` |
| 26 | Kredensial terverifikasi (VC, DID, daftar status) | `kredensial/` |

Bab 16 dan 18–26 punya skrip uji menyeluruh `uji_babN.py`. Syarat menjalankannya (Anvil baru, kontrak yang harus dipasang lebih dulu, dan sebagainya) tertulis di baris pertama setiap skrip dan di bab bukunya.

## Kebutuhan

- Python 3.10 atau lebih baru (diuji dengan 3.13)
- [Foundry](https://getfoundry.sh) 1.11 atau lebih baru (`forge`, `cast`, `anvil`) untuk Bab 12 ke atas; kompiler solc 0.8.39 diunduh otomatis oleh `forge`
- Opsional, sesuai bab: Docker (Bab 11), Node.js 22 dan ethers.js 6.18.0 (Bab 15), IPFS Kubo 0.43.2 (Bab 16), Go 1.27 dan Hyperledger Fabric 3.1.6 (Bab 12 dan 17; chaincode memakai fabric-contract-api-go 2.2.4)

## Memulai

```bash
git clone https://github.com/hidra-lab/BlockchainTanpaKripto.git
cd BlockchainTanpaKripto
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python cek_lingkungan.py
python -m unittest            # semua uji Python
```

Untuk smart contract, pasang pustaka uji Foundry sekali saja, lalu jalankan uji:

```bash
cd kontrak
forge install foundry-rs/forge-std@v1.17.0 --no-git
forge build
forge selectors cache        # simpan nama custom error agar pesan galat terbaca tanpa internet
forge test
```

## Hasil uji

Di versi terakhir (Python 3.13, Foundry 1.11.0, solc 0.8.39, Fabric 3.1.6):

- `python -m unittest`: 150 uji, semuanya lulus; satu uji dilewati bila IPFS Kubo tidak terpasang. Dua uji di `tests/test_publik.py` membutuhkan `cast` dari Foundry.
- `forge test`: 156 uji lulus.
- `uji_bab16.py` dan `uji_bab18.py` sampai `uji_bab26.py`: semua pemeriksaan lulus dengan Anvil baru (terakhir diperiksa dengan Foundry 1.11.0).

## Catatan

- Semua kunci privat di repositori ini adalah kunci uji Anvil yang diketahui publik. Jangan pernah memakainya di jaringan sungguhan.
- Kode ini untuk belajar. Sebelum dipakai di produksi, lakukan audit keamanan dan penilaian dampak pelindungan data (lihat Bab 22, 23, dan 25).
