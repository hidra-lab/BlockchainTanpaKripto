"""Bab 16.3 - Membuat berkas PDF ijazah dari data JSON (contoh dokumen yang akan disimpan off-chain).

Jalankan dari folder proyek: python arsip/buat_pdf.py data/ijazah/UNIV-2026-0001.json"""
import json
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

sumber = Path(sys.argv[1])
ij = json.loads(sumber.read_text(encoding="utf-8"))
tujuan = Path("arsip/keluaran") / f"{ij['nomor']}.pdf"
tujuan.parent.mkdir(parents=True, exist_ok=True)

# invariant=1: tanpa tanggal pembuatan dan ID acak, sehingga isi PDF selalu sama
# untuk data yang sama. Tanpa ini, sidik jari PDF berubah setiap kali skrip dijalankan.
c = canvas.Canvas(str(tujuan), pagesize=landscape(A4), invariant=1)
lebar, tinggi = landscape(A4)
c.setLineWidth(3)
c.rect(30, 30, lebar - 60, tinggi - 60)
c.setFont("Helvetica-Bold", 28)
c.drawCentredString(lebar / 2, tinggi - 110, ij["penerbit"].upper())
c.setFont("Helvetica", 16)
c.drawCentredString(lebar / 2, tinggi - 150, f"{ij['jenis']} Nomor {ij['nomor']}")
c.drawCentredString(lebar / 2, tinggi - 210, "diberikan kepada")
c.setFont("Helvetica-Bold", 30)
c.drawCentredString(lebar / 2, tinggi - 260, ij["nama"])
c.setFont("Helvetica", 15)
c.drawCentredString(lebar / 2, tinggi - 300, f"NIM {ij['nim']} - Program Studi {ij['program_studi']}")
c.drawCentredString(lebar / 2, tinggi - 330, f"Predikat: {ij['predikat']}")
c.drawCentredString(lebar / 2, tinggi - 380, f"Diterbitkan {ij['tanggal_terbit']}")
c.setFont("Helvetica-Oblique", 10)
c.drawCentredString(lebar / 2, 60, "Contoh dokumen untuk buku Blockchain Tanpa Kripto - bukan ijazah sungguhan")
c.save()
print(f"PDF dibuat: {tujuan} ({tujuan.stat().st_size} byte)")
