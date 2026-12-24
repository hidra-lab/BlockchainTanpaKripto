"""Bab 25.4 - Estimasi biaya total kepemilikan (TCO) tiga tahun untuk tiga pilihan jaringan.

  python proyek/biaya.py ukur     # mengukur gas operasi sungguhan di Anvil (setelah Langkah 5)
  python proyek/biaya.py hitung   # menghitung biaya dari gas terukur dan data/proyek/asumsi_biaya.json

Gas diukur, bukan ditebak. Harga gas, kurs, dan biaya server adalah ASUMSI yang harus Anda ganti."""
import csv
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from proyek.umum import ALAMAT, KELUARAN, PERAN, cast_di, kirim, kontrak, panggil, pasang  # noqa: E402
from rantai_cast import AKAR  # noqa: E402

ASUMSI = AKAR / "data" / "proyek" / "asumsi_biaya.json"
GAS = KELUARAN / "gas.json"


def ukur(_args):
    if panggil("RegistriPenerbit", "penerbit(address)(bool)", PERAN["kampus-a"][1]) != "true":
        sys.exit("kampus-a belum menjadi penerbit. Jalankan skenario tata kelola di Langkah 5 lebih dulu.")
    alamat = json.loads(ALAMAT.read_text())
    catat = [int(kirim("kampus-a", "RegistriPenerbit", "catat(bytes32)", "0x" + secrets.token_hex(32))["gasUsed"], 16)
             for _ in range(10)]
    _, gas_rollup_pasang = pasang("RollupIjazah", 3600)
    daun = "[" + ",".join("0x" + secrets.token_hex(32) for _ in range(64)) + "]"
    batch = int(kirim("kampus-a", "RollupIjazah", "ajukan(bytes32,bytes32[])", "0x" + secrets.token_hex(32), daun)["gasUsed"], 16)
    hasil = {"pasang_konsorsium": alamat["gas:KonsorsiumTataKelola"] + alamat["gas:RegistriPenerbit"],
             "catat_satu_sertifikat": sum(catat) // len(catat),
             "pasang_rollup": gas_rollup_pasang,
             "rollup_per_sertifikat": batch // 64}
    KELUARAN.mkdir(parents=True, exist_ok=True)
    GAS.write_text(json.dumps(hasil, indent=1))
    for kunci, nilai in hasil.items():
        print(f"  {kunci:24} {nilai:>10,} gas")
    print(f"Hasil ukur disimpan di {GAS.relative_to(AKAR)}")


def rp(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def hitung_biaya(gas, a):
    """Mengembalikan {pilihan: {"awal": .., "per_tahun": [..]}} dalam rupiah."""
    rupiah_per_gas = a["harga_gas_gwei"] * 1e-9 * a["harga_eth_rupiah"]
    admin = 12 * a["admin_jam_per_bulan"] * a["biaya_admin_per_jam"]
    awal = a["pengembangan_awal"] + a["audit_kontrak_awal"]
    return {
        "Jaringan publik (L1)": {
            "awal": awal + gas["pasang_konsorsium"] * rupiah_per_gas,
            "per_tahun": [n * gas["catat_satu_sertifikat"] * rupiah_per_gas + admin for n in a["sertifikat_per_tahun"]]},
        "Rollup di jaringan publik": {
            "awal": awal + (gas["pasang_konsorsium"] + gas["pasang_rollup"]) * rupiah_per_gas,
            "per_tahun": [n * gas["rollup_per_sertifikat"] * rupiah_per_gas + 12 * a["server_operator_rollup_per_bulan"]
                          + admin for n in a["sertifikat_per_tahun"]]},
        "Konsorsium berizin": {
            "awal": awal,
            "per_tahun": [12 * (a["jumlah_node_konsorsium"] * a["server_per_node_per_bulan"] + a["pemantauan_per_bulan"])
                          + admin for _ in a["sertifikat_per_tahun"]]},
    }, rupiah_per_gas


def hitung(_args):
    if not GAS.exists():
        sys.exit("Belum ada hasil ukur. Jalankan 'python proyek/biaya.py ukur' lebih dulu.")
    gas, a = json.loads(GAS.read_text()), json.loads(ASUMSI.read_text())
    biaya, rupiah_per_gas = hitung_biaya(gas, a)
    jumlah = sum(a["sertifikat_per_tahun"])
    print(f"Asumsi: {a['catatan']}")
    print(f"1 gas = {rupiah_per_gas:.2f} rupiah; {len(a['sertifikat_per_tahun'])} tahun, {jumlah:,} sertifikat")
    print(f"{'Pilihan':27} {'Awal':>16} {'Per tahun (rata-rata)':>22} {'Total':>16} {'Per sertifikat':>15}")
    baris_csv = []
    for nama, b in biaya.items():
        total = b["awal"] + sum(b["per_tahun"])
        print(f"{nama:27} {rp(b['awal']):>16} {rp(sum(b['per_tahun']) / len(b['per_tahun'])):>22} "
              f"{rp(total):>16} {rp(total / jumlah):>15}")
        baris_csv.append([nama, round(b["awal"]), *map(round, b["per_tahun"]), round(total)])
    print("Kepekaan total biaya terhadap harga gas:")
    for kali in (0.2, 1, 5):
        b_kali, _ = hitung_biaya(gas, {**a, "harga_gas_gwei": a["harga_gas_gwei"] * kali})
        print(f"  harga gas x{kali:<4}" + "".join(f"  {n.split(' (')[0]}: {rp(b['awal'] + sum(b['per_tahun']))}"
                                                for n, b in b_kali.items()))
    l1 = gas["catat_satu_sertifikat"] * rupiah_per_gas
    tetap_konsorsium = biaya["Konsorsium berizin"]["per_tahun"][0] - 12 * a["admin_jam_per_bulan"] * a["biaya_admin_per_jam"]
    print(f"Titik impas: konsorsium lebih murah daripada L1 bila lebih dari {tetap_konsorsium / l1:,.0f} sertifikat per tahun")
    with (KELUARAN / "biaya.csv").open("w", newline="") as f:
        csv.writer(f).writerows([["pilihan", "awal", *[f"tahun {i + 1}" for i in range(len(a["sertifikat_per_tahun"]))],
                                  "total"], *baris_csv])
    print(f"Rincian disimpan di {(KELUARAN / 'biaya.csv').relative_to(AKAR)}")


if __name__ == "__main__":
    perintah = {"ukur": ukur, "hitung": hitung}
    if len(sys.argv) != 2 or sys.argv[1] not in perintah:
        sys.exit("Pakai: python proyek/biaya.py ukur|hitung")
    perintah[sys.argv[1]](None)
