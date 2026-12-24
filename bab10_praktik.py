"""Bab 10 - Transaksi bertanda tangan, verifikasi pengirim, dan identitas digital.
Jalankan: python bab10_praktik.py"""
import copy
import json
from pathlib import Path

from blockchaintanpakripto import Blockchain, BlockchainTerverifikasi, RegistriPenerbit
from blockchaintanpakripto.identitas import (buat_did, buat_transaksi, kunci_dari_benih, kunci_publik_pem,
                                muat_kunci, simpan_kunci)

DATA = Path(__file__).parent / "data"
sertifikat = json.loads((DATA / "sertifikat_contoh.json").read_text(encoding="utf-8"))
T0 = 1789430400

print("=== 1. Kunci dan identitas (DID) penerbit ===")
univ = kunci_dari_benih("demo-universitas-contoh")       # hanya untuk contoh buku
lsp = kunci_dari_benih("demo-lsp-universitas-contoh")
palsu = kunci_dari_benih("demo-universitas-palsu")
registri = RegistriPenerbit()
did_univ = registri.daftarkan("Universitas Contoh", kunci_publik_pem(univ))
did_lsp = registri.daftarkan("LSP Universitas Contoh", kunci_publik_pem(lsp))
did_palsu = buat_did(kunci_publik_pem(palsu))           # TIDAK didaftarkan
print("  Universitas Contoh     :", did_univ)
print("  LSP Universitas Contoh :", did_lsp)
print("  Universitas Palsu      :", did_palsu, "(tidak terdaftar)")
dok = registri.dokumen_did(did_univ)
dok["verificationMethod"][0]["publicKeyPem"] = dok["verificationMethod"][0]["publicKeyPem"][:40] + "..."
print(json.dumps(dok, indent=2))

print("\n=== 2. Menyimpan dan memuat kunci privat ===")
berkas = DATA / "kunci_universitas.pem"
simpan_kunci(univ, berkas, "ganti-sandi-ini")
print("  baris pertama berkas :", berkas.read_text().splitlines()[0])
dimuat = muat_kunci(berkas, "ganti-sandi-ini")
print("  DID kunci yang dimuat:", buat_did(kunci_publik_pem(dimuat)))
try:
    muat_kunci(berkas, "sandi-salah")
except ValueError as e:
    print("  sandi salah          : ditolak (" + type(e).__name__ + ")")

print("\n=== 3. Membuat transaksi bertanda tangan ===")
tx_andi = buat_transaksi(univ, did_univ, sertifikat[0])
tampil = dict(tx_andi, tanda_tangan=tx_andi["tanda_tangan"][:24] + "...")
print(json.dumps(tampil, indent=2, ensure_ascii=False))

print("\n=== 4. Verifikasi pengirim ===")
ubah_isi = copy.deepcopy(tx_andi)
ubah_isi["payload"]["predikat"] = "Memuaskan"
ganti_penerbit = dict(tx_andi, penerbit=did_lsp)
dari_palsu = buat_transaksi(palsu, did_palsu, sertifikat[0])
tak_lengkap = {"payload": sertifikat[0]}
for judul, tx in (("A. transaksi asli", tx_andi), ("B. predikat diubah", ubah_isi),
                  ("C. penerbit diganti ke LSP", ganti_penerbit),
                  ("D. ditandatangani penerbit palsu", dari_palsu), ("E. tanpa tanda tangan", tak_lengkap)):
    print(f"  {judul:33} -> {registri.verifikasi(tx)}")

print("\n=== 5. Transaction pool yang memverifikasi ===")
bc = BlockchainTerverifikasi(registri, difficulty=2)
bc.add_transaction(tx_andi)
bc.add_transaction(buat_transaksi(lsp, did_lsp, sertifikat[2]))
bc.add_transaction(buat_transaksi(univ, did_univ, sertifikat[1]))
print("  antrean berisi       :", len(bc.pending), "transaksi sah")
for judul, tx in (("dari penerbit palsu", dari_palsu), ("kiriman ganda", tx_andi)):
    try:
        bc.add_transaction(tx)
    except ValueError as e:
        print(f"  {judul:20} : {e}")
blok = bc.mine_pending(timestamp=T0)
print("  blok baru            :", blok, "berisi", len(blok.data["transaksi"]), "transaksi")
print("  validasi             :", bc.validate())

registri.cabut(did_lsp)
try:
    bc.add_transaction(buat_transaksi(lsp, did_lsp, {"nomor": "LSP-2026-0200", "nim": "2021009"}))
except ValueError as e:
    print("  LSP setelah dicabut  :", e)
print("  validasi setelahnya  :", bc.validate())

print("\n=== 6. Penyusup yang melewati antrean ===")
penyusup = copy.deepcopy(bc)
Blockchain.add_block(penyusup, {"transaksi": [dari_palsu]}, timestamp=T0 + 1)
print("  validasi:", penyusup.validate())

print("\n=== 7. Verifikasi ijazah oleh pihak ketiga ===")
for nomor in ("UNIV-2026-0001", "LSP-2026-0107", "UNIV-2026-9999"):
    h = bc.periksa_sertifikat(nomor)
    if h["hasil"] == "ASLI":
        print(f"  {nomor}: ASLI | {h['nama']}, {h['predikat']} | {h['penerbit']} "
              f"(status {h['status_penerbit']}) | blok #{h['blok']}")
    else:
        print(f"  {nomor}: {h['hasil']}")
