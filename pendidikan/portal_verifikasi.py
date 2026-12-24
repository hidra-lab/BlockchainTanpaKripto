"""Bab 18.3 - Portal verifikasi ijazah untuk bagian SDM perusahaan.

Jalankan dari folder proyek (Anvil berjalan, DeployBab18 terpasang): python pendidikan/portal_verifikasi.py
lalu buka http://127.0.0.1:5018 dan unggah berkas kredensial JSON."""
import json
import sys
from pathlib import Path

from flask import Flask, render_template_string, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pendidikan.verifikasi import periksa  # noqa: E402

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # kredensial hanya beberapa ratus byte

HALAMAN = """<!doctype html>
<html lang="id"><head><meta charset="utf-8"><title>Verifikasi Ijazah BlockchainTanpaKripto</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:720px;margin:40px auto;padding:0 16px;color:#1f2933}
 h1{font-size:22px} form{border:1px solid #cbd2d9;border-radius:8px;padding:16px;margin-bottom:24px}
 button{padding:6px 14px} table{border-collapse:collapse;width:100%} td{padding:6px 8px;border-bottom:1px solid #e4e7eb}
 .hasil{border-radius:8px;padding:12px 16px;font-size:20px;font-weight:600;margin:16px 0}
 .SAH{background:#e3f9e5;color:#0e5814} .DICABUT{background:#fff3c4;color:#8d2b0b} .TIDAK{background:#ffe3e3;color:#8a041a}
 .v{color:#0e5814;font-weight:600} .x{color:#8a041a;font-weight:600} .kecil{color:#616e7c;font-size:13px}
</style></head><body>
<h1>Verifikasi Ijazah BlockchainTanpaKripto</h1>
<form method="post" enctype="multipart/form-data">
 <p>Unggah berkas kredensial (.json) yang diberikan pelamar:</p>
 <input type="file" name="berkas" accept=".json" required> <button>Periksa</button>
</form>
{% if galat %}<div class="hasil TIDAK">{{ galat }}</div>{% endif %}
{% if keputusan %}
 <div class="hasil {{ keputusan.split()[0] }}">{{ keputusan }}</div>
 <p><b>{{ kred.nama }}</b> &middot; {{ kred.program_studi }} &middot; {{ kred.predikat }}<br>
 <span class="kecil">Nomor {{ kred.nomor }}, diterbitkan atas nama {{ kred.penerbit }}</span></p>
 <table>{% for nama, lulus, ket in hasil %}
  <tr><td class="{{ 'v' if lulus else 'x' }}">{{ '&#10003;'|safe if lulus else '&#10007;'|safe }}</td>
  <td>{{ nama }}</td><td class="kecil">{{ ket }}</td></tr>{% endfor %}
 </table>
{% endif %}
</body></html>"""


@app.route("/", methods=["GET", "POST"])
def beranda():
    if request.method == "GET":
        return render_template_string(HALAMAN)
    try:
        kred = json.loads(request.files["berkas"].read().decode("utf-8"))
        if not isinstance(kred, dict):
            raise ValueError
    except (KeyError, ValueError, UnicodeDecodeError):
        return render_template_string(HALAMAN, galat="Berkas bukan kredensial JSON yang valid."), 400
    keputusan, hasil = periksa(kred)
    return render_template_string(HALAMAN, keputusan=keputusan, hasil=hasil, kred=kred)


if __name__ == "__main__":
    app.run(port=5018)
