"""Bab 25.2 - Memeriksa rancangan arsitektur dan membuat diagramnya.

  python proyek/arsitektur.py data/proyek/rancangan-awal.json
  python proyek/arsitektur.py data/proyek/rancangan.json

Setiap aturan berasal dari pelajaran bab-bab sebelumnya. Diagram ditulis dalam format Mermaid ke
proyek/keluaran/<nama berkas>.mmd; tempelkan isinya ke https://mermaid.live atau ubah menjadi gambar
dengan `mmdc -i <berkas>.mmd -o <berkas>.png` bila Mermaid CLI terpasang."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from proyek.umum import KELUARAN  # noqa: E402

BATAS_PAKAI = 0.5  # beban puncak paling banyak separuh kapasitas, menyisakan ruang untuk lonjakan


def periksa(r):
    """Mengembalikan daftar (lulus, aturan, keterangan)."""
    hasil = []
    for d in r["data"]:
        aman = not d["pribadi"] or d["letak"] == "luar" or d.get("bentuk") == "sidik bergaram"
        hasil.append((aman, "Data pribadi tidak ditulis ke rantai (Bab 23)",
                      f"{d['nama']}: {d['letak']}" + (f", {d['bentuk']}" if d.get("bentuk") else "")))
    for k in (k for k in r["komponen"] if k["letak"] == "rantai"):
        hasil.append(("pemeliharaan" in k, "Setiap kontrak punya cara pemeliharaan",
                      f"{k['nama']}: {k.get('pemeliharaan', 'belum ditentukan')}"))
    for p in (p for p in r["peran"] if p["pegang_kunci"]):
        hasil.append(("pemulihan_kunci" in p, "Setiap pemegang kunci punya rencana pemulihan (Bab 22)",
                      f"{p['nama']}: {p.get('pemulihan_kunci', 'belum ada')}"))
    for s in r["sumber_luar"]:
        hasil.append((len(s["sumber"]) >= 2, "Data dari luar rantai punya lebih dari satu sumber",
                      f"{s['nama']}: {len(s['sumber'])} sumber"))
    j, b = r["jaringan"], r["beban"]
    kapasitas = j["batas_gas"] // b["gas_per_transaksi"] / j["waktu_blok_detik"] * 86400
    pakai = b["transaksi_puncak_per_hari"] / kapasitas
    hasil.append((pakai <= BATAS_PAKAI, "Beban puncak paling banyak 50% kapasitas (Bab 24)",
                  f"{b['transaksi_puncak_per_hari']:,} dari {kapasitas:,.0f} transaksi/hari ({pakai:.1%})"))
    hasil.append((len(j["validator"]) >= 3, "Minimal tiga validator dari lembaga berbeda",
                  f"{len(j['validator'])} validator: {', '.join(j['validator'])}"))
    return hasil


def mermaid(r):
    """Diagram alir: komponen di luar rantai, di rantai, dan peran."""
    def kode(nama):
        return re.sub(r"\W", "_", nama)
    baris = ["flowchart LR"]
    for judul, kelompok in (("Peran", [p["nama"] for p in r["peran"]]),
                            ("Di luar rantai", [k["nama"] for k in r["komponen"] if k["letak"] == "luar"]),
                            (f"Di rantai: {r['jaringan']['jenis']}", [k["nama"] for k in r["komponen"] if k["letak"] == "rantai"])):
        baris.append(f'  subgraph {kode(judul)}["{judul}"]')
        baris += [f'    {kode(n)}["{n}"]' for n in kelompok]
        baris.append("  end")
    baris += [f'  {kode(a)} -->|"{label}"| {kode(b)}' for a, b, label in r["alur"]]
    return "\n".join(baris) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pakai: python proyek/arsitektur.py <berkas rancangan .json>")
    berkas = Path(sys.argv[1])
    r = json.loads(berkas.read_text(encoding="utf-8"))
    print(f"== {r['nama']} ==")
    hasil = periksa(r)
    for lulus, aturan, ket in hasil:
        print(f"  {'OK' if lulus else 'PERBAIKI':8}  {aturan}: {ket}")
    gagal = sum(not lulus for lulus, _, _ in hasil)
    print(f"  {len(hasil) - gagal} dari {len(hasil)} pemeriksaan lulus")
    KELUARAN.mkdir(parents=True, exist_ok=True)
    tujuan = KELUARAN / f"{berkas.stem}.mmd"
    tujuan.write_text(mermaid(r), encoding="utf-8")
    print(f"  diagram: {tujuan.relative_to(KELUARAN.parent.parent)}")
    sys.exit(1 if gagal else 0)
