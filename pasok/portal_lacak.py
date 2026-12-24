"""Bab 19.4 - Halaman lacak untuk konsumen yang memindai kode QR di kemasan kopi.

Jalankan dari folder proyek (Anvil berjalan, DeployBab19 terpasang): python pasok/portal_lacak.py
lalu buka http://127.0.0.1:5019/lacak/KOPI-2026-001-K01"""
import re
import sys
from pathlib import Path

from flask import Flask, abort, render_template_string

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pasok.lacak import keterangan  # noqa: E402
from pasok.rantai import baca_dokumen, jam, jejak, nama_aktor  # noqa: E402

app = Flask(__name__)
POLA_ID = re.compile(r"^[A-Z0-9-]{3,40}$")

HALAMAN = """<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lacak {{ id }}</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:640px;margin:24px auto;padding:0 16px;color:#1f2933}
 h1{font-size:21px;margin-bottom:4px} .kecil{color:#616e7c;font-size:13px}
 .status{border-radius:8px;padding:10px 14px;font-weight:600;margin:14px 0}
 .aman{background:#e3f9e5;color:#0e5814} .waspada{background:#fff3c4;color:#8d2b0b}
 ol{list-style:none;padding:0;border-left:3px solid #cbd2d9;margin-left:8px}
 li{position:relative;padding:0 0 14px 18px} li:before{content:"";position:absolute;left:-8px;top:4px;width:13px;
 height:13px;border-radius:50%;background:#3e7bfa} li.sensor-panas:before{background:#d9822b}
 .jenis{font-weight:600} .rusak{color:#8a041a;font-weight:600}
</style></head><body>
<h1>Kopi {{ asal.get('varietas', '') }} dari {{ asal.get('kebun', '?') }}</h1>
<div class="kecil">Kemasan {{ id }} &middot; {{ berat }} g &middot; ketinggian kebun {{ asal.get('ketinggian_mdpl', '?') }} mdpl</div>
{% if ditandai %}<div class="status waspada">Perhatian: selama pengiriman suhu atau kelembapan pernah melewati batas.</div>
{% else %}<div class="status aman">Perjalanan tercatat lengkap dan semua dokumen cocok.</div>{% endif %}
<ol>{% for p in peristiwa %}
 <li class="{{ 'sensor-panas' if p.panas else '' }}"><span class="jenis">{{ p.jenis }}</span> oleh {{ p.aktor }}<br>
 <span class="kecil">{{ p.waktu }} &middot; lot {{ p.lot }}{% if p.ket %} &middot; {{ p.ket }}{% endif %}</span>
 {% if p.status != 'cocok' %}<br><span class="rusak">Dokumen {{ p.status }}</span>{% endif %}</li>{% endfor %}
</ol>
<div class="kecil">Data dibaca langsung dari kontrak LacakKopi. Setiap dokumen dicocokkan dengan sidik jarinya.</div>
</body></html>"""


@app.route("/lacak/<id_lot>")
def lacak(id_lot):
    if not POLA_ID.match(id_lot):
        abort(404)
    rantai = jejak(id_lot)
    if rantai is None:
        abort(404)
    peristiwa, asal = [], {}
    for p in sorted((p for info in rantai for p in info["peristiwa"]), key=lambda p: p["waktu"]):
        data, status = baca_dokumen(p["sidik"])
        if p["jenis"] == "panen" and data:
            asal = data
        bacaan = data.get("bacaan", []) if data else []
        panas = bool(bacaan) and max(b[1] for b in bacaan) > 300  # 300 = BATAS_SUHU_X10 di kontrak
        peristiwa.append({"jenis": p["jenis"], "aktor": nama_aktor(p["aktor"]), "waktu": jam(p["waktu"]),
                          "lot": p["lot"], "ket": keterangan(data), "status": status, "panas": panas})
    return render_template_string(HALAMAN, id=id_lot, berat=rantai[-1]["berat"], asal=asal, peristiwa=peristiwa,
                                  ditandai=any(info["ditandai"] for info in rantai))


if __name__ == "__main__":
    app.run(port=5019)
