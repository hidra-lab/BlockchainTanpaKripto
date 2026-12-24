"""Bab 17 - Uji menyeluruh chaincode registri-ijazah di jaringan Fabric.

Syarat: jaringan baru (python jaringan.py naik) dan chaincode terpasang (python pasang_chaincode.py).
Jalankan dari folder fabric-lab: python uji_bab17.py"""
import json
import os
import subprocess
import sys
import time

from jaringan import KANAL, KONFIG_PEER, LAB, ORDERER_CA, ORG, UNIV, env_admin, program

A, B, C = UNIV
SJ1 = "0x255f99ab5bc2b492213ad4157a7aa6bca7b86eaec425c0679a4af5e4da100b03"
SJ2 = "0x7a369fb42e46d00d55c1e826ad5784268583c51573bab9115e6dd78b7f6dffd3"
gagal = 0


def periksa(nama, syarat, info=""):
    global gagal
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}{'  | ' + info if info else ''}")
    gagal += not syarat


def peer(sebagai, *args):
    nama, msp_id, domain, port = sebagai
    h = subprocess.run([program("peer"), *args], cwd=LAB, capture_output=True, text=True,
                       env={**os.environ, "FABRIC_CFG_PATH": str(KONFIG_PEER), "FABRIC_LOGGING_SPEC": "error",
                            **env_admin(msp_id, domain, port)})
    return h.returncode, (h.stdout + h.stderr).strip()


def invoke(sebagai, pengesah, fungsi, *argumen):
    """Mengirim transaksi, disahkan oleh peer milik organisasi-organisasi di `pengesah`."""
    alamat = []
    for _, _, domain, port in pengesah:
        alamat += ["--peerAddresses", f"127.0.0.1:{port}", "--tlsRootCertFiles",
                   str(ORG / f"peerOrganizations/{domain}/peers/peer0.{domain}/tls/ca.crt")]
    mulai = time.time()
    kode, keluaran = peer(sebagai, "chaincode", "invoke", "-o", "127.0.0.1:7050", "--tls", "--cafile", str(ORDERER_CA),
                          "-C", KANAL, "-n", "registri-ijazah", *alamat, "--waitForEvent",
                          "-c", json.dumps({"function": fungsi, "Args": list(argumen)}))
    return kode, keluaran.splitlines()[-1] if keluaran else "", time.time() - mulai


def query(sebagai, fungsi, *argumen):
    return peer(sebagai, "chaincode", "query", "-C", KANAL, "-n", "registri-ijazah",
                "-c", json.dumps({"function": fungsi, "Args": list(argumen)}))


print("== A. Menerbitkan dan membaca ==")
kode, baris, detik = invoke(A, [A, B], "Terbitkan", "UNIV-2026-0001", SJ1)
periksa("UnivA menerbitkan, disahkan UnivA + UnivB", kode == 0, f"{detik:.1f} detik")
kode, isi = query(C, "Lihat", "UNIV-2026-0001")
periksa("peer UnivC ikut menyimpan data", kode == 0 and json.loads(isi)["penerbit"] == "UnivAMSP", isi[:60] + "…")
periksa("verifikasi sidik jari benar", query(B, "Verifikasi", "UNIV-2026-0001", SJ1) == (0, "true"))
periksa("verifikasi sidik jari lain", query(B, "Verifikasi", "UNIV-2026-0001", SJ2) == (0, "false"))

print("== B. Kebijakan pengesahan (MAJORITY) ==")
kode, baris, _ = invoke(A, [A], "Terbitkan", "UNIV-2026-0002", SJ2)
periksa("disahkan 1 dari 3 organisasi: tidak sah", kode != 0 and "ENDORSEMENT_POLICY_FAILURE" in baris, baris[:80])
kode, isi = query(A, "Lihat", "UNIV-2026-0002")
periksa("transaksi tidak sah tidak mengubah data", kode != 0 and "tidak ditemukan" in isi)
kode, baris, _ = invoke(B, [B, C], "Terbitkan", "UNIV-2026-0002", SJ2)
periksa("UnivB menerbitkan, disahkan UnivB + UnivC", kode == 0)

print("== C. Aturan di dalam chaincode ==")
kode, baris, _ = invoke(A, [A, C], "Terbitkan", "UNIV-2026-0001", SJ1)
periksa("nomor ganda ditolak", kode != 0 and "sudah diterbitkan oleh UnivAMSP" in baris)
kode, baris, _ = invoke(A, [A, B], "Terbitkan", "UNIV-2026-0003", "abc")
periksa("format sidik jari salah ditolak", kode != 0 and "64 karakter" in baris)
kode, baris, _ = invoke(B, [A, B], "Cabut", "UNIV-2026-0001", "coba-coba")
periksa("UnivB tidak boleh mencabut ijazah UnivA", kode != 0 and "hanya UnivAMSP" in baris)
kode, baris, _ = invoke(A, [B, C], "Cabut", "UNIV-2026-0001", "salah input")
periksa("UnivA mencabut ijazahnya sendiri", kode == 0)
periksa("verifikasi setelah dicabut", query(C, "Verifikasi", "UNIV-2026-0001", SJ1) == (0, "false"))

print("== D. Riwayat dan ledger ==")
kode, isi = query(B, "Riwayat", "UNIV-2026-0001")
riwayat = json.loads(isi)
periksa("riwayat berisi 2 versi", len(riwayat) == 2, " -> ".join("dicabut" if r["ijazah"]["dicabut"] else "terbit"
                                                               for r in riwayat))
tinggi = [json.loads(peer(u, "channel", "getinfo", "-c", KANAL)[1].split("info: ")[1])["height"] for u in UNIV]
periksa("ketiga peer punya tinggi rantai sama", len(set(tinggi)) == 1, f"tinggi {tinggi}")

print("\nSemua pemeriksaan lulus." if gagal == 0 else f"\n{gagal} pemeriksaan gagal.")
sys.exit(1 if gagal else 0)
