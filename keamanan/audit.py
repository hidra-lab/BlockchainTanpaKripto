"""Bab 22.2 - Menjalankan alat audit otomatis dan menyusun laporan audit.

  python keamanan/audit.py
Hasil: ringkasan di layar dan laporan lengkap di keamanan/laporan-audit.md. Temuan tinjauan manual
ditulis auditor di data/keamanan/temuan-audit.json; skrip ini menggabungkannya dengan hasil alat."""
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rantai_cast import AKAR  # noqa: E402

KONTRAK = ["VoucherPelatihan", "VoucherPelatihanAman", "Survei", "MultisigInstitusi", "RegistriSertifikat"]
UJI = "ReentrancyTest|AuditVoucherTest|SurveiTest|MultisigInstitusiTest"
LAPORAN = AKAR / "keamanan" / "laporan-audit.md"


def forge(*argumen, env=None):
    hasil = subprocess.run(["forge", *argumen], cwd=AKAR / "kontrak", capture_output=True, text=True,
                           env={**os.environ, **(env or {})})
    return hasil.returncode, hasil.stdout + hasil.stderr


def lint():
    _, keluaran = forge("lint", *[f"src/{k}.sol" for k in KONTRAK])
    return [b for b in keluaran.splitlines() if re.match(r"^(note|warning|error)\[", b)]


def uji_properti(sasaran):
    kode, keluaran = forge("test", "--match-contract", "AuditVoucherTest", env={"AUDIT_SASARAN": sasaran})
    gagal = re.search(r"\[FAIL: ([^;\]]*)", keluaran)
    return ("LULUS", "") if kode == 0 else ("GAGAL", gagal.group(1) if gagal else keluaran.strip()[-200:])


def cakupan():
    _, keluaran = forge("coverage", "--match-contract", UJI, "--report", "summary")
    baris = {}
    for b in keluaran.splitlines():
        m = re.match(r"\|\s*src/(\w+)\.sol\s*\|\s*([\d.]+%)[^|]*\|\s*([\d.]+%)[^|]*\|\s*([\d.]+%)", b)
        if m and m.group(1) in KONTRAK:
            baris[m.group(1)] = m.group(2, 3, 4)
    return baris


def main():
    print("1. Linter (forge lint) ...")
    temuan_lint = lint()
    print(f"   {len(temuan_lint)} temuan")
    print("2. Uji properti 'satu alumni paling banyak satu voucher' ...")
    properti = {s: uji_properti(s) for s in ("rentan", "aman")}
    for s, (hasil, ket) in properti.items():
        print(f"   versi {s:6}: {hasil}{'  (' + ket + ')' if ket else ''}")
    print("3. Cakupan uji (forge coverage) ...")
    tabel = cakupan()
    for k, (baris, _, cabang) in tabel.items():
        print(f"   {k:22} baris {baris:>8}, cabang {cabang:>8}")
    temuan = json.loads((AKAR / "data" / "keamanan" / "temuan-audit.json").read_text(encoding="utf-8"))
    print(f"4. Temuan tinjauan manual: {len(temuan)} (" +
          ", ".join(f"{t['id']} {t['keparahan']}" for t in temuan) + ")")

    md = [f"# Laporan Audit Kontrak Bab 22\n\nTanggal: {date.today().isoformat()}\n",
          "## Ruang lingkup\n", *[f"- `kontrak/src/{k}.sol`" for k in KONTRAK],
          "\n## Hasil alat otomatis\n",
          f"- Linter `forge lint`: {len(temuan_lint)} temuan" + "".join(f"\n  - `{t}`" for t in temuan_lint),
          *[f"- Uji properti pada versi {s}: **{h}**{' - ' + k if k else ''}" for s, (h, k) in properti.items()],
          "\n| Kontrak | Baris | Pernyataan | Cabang |\n| --- | --- | --- | --- |",
          *[f"| {k} | {a} | {b} | {c} |" for k, (a, b, c) in tabel.items()],
          "\n## Temuan tinjauan manual\n",
          "| ID | Keparahan | Kontrak | Temuan | Rekomendasi | Status |\n| --- | --- | --- | --- | --- | --- |",
          *[f"| {t['id']} | {t['keparahan']} | {t['kontrak']} | {t['judul']} | {t['rekomendasi']} | {t['status']} |"
            for t in temuan]]
    LAPORAN.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Laporan ditulis ke {LAPORAN.relative_to(AKAR)}")


main()
