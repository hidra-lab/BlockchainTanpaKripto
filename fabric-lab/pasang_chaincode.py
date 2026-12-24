"""Bab 17.3 - Memasang chaincode registri-ijazah dengan siklus hidup chaincode Fabric.

Langkah: build -> paket ccaas -> install di 3 peer -> jalankan layanan chaincode ->
approve oleh organisasi -> commit. Setiap perintah `peer` yang dijalankan dicetak lebih dulu.
Jalankan dari folder fabric-lab, setelah `python jaringan.py naik`: python pasang_chaincode.py"""
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import time

from jaringan import DATA, KANAL, KONFIG_PEER, LAB, ORDERER_CA, ORG, UNIV, env_admin, program

NAMA, VERSI, URUTAN = "registri-ijazah", "1.0", "1"
SUMBER = LAB / "chaincode" / NAMA
ALAMAT_CC = "127.0.0.1:9999"
A, B, C = UNIV


def peer(univ, *args, boleh_gagal=False):
    nama, msp_id, domain, port = univ
    print(f"  [{nama}] peer {' '.join(args).replace(str(LAB) + '/', '')[:100]}")
    hasil = subprocess.run([program("peer"), *args], cwd=LAB, capture_output=True, text=True,
                           env={**os.environ, "FABRIC_CFG_PATH": str(KONFIG_PEER), "FABRIC_LOGGING_SPEC": "ERROR",
                                **env_admin(msp_id, domain, port)})
    if hasil.returncode != 0 and not boleh_gagal:
        sys.exit(f"gagal:\n{hasil.stdout}{hasil.stderr}")
    return hasil


def tls(univ):
    domain = univ[2]
    return str(ORG / f"peerOrganizations/{domain}/peers/peer0.{domain}/tls/ca.crt")


ORDERER = ["-o", "127.0.0.1:7050", "--tls", "--cafile", str(ORDERER_CA), "-C", KANAL]
DEFINISI = ["--name", NAMA, "--version", VERSI, "--sequence", URUTAN]

print("1. Membangun program chaincode (go build)")
subprocess.run(["go", "build", "-o", NAMA, "."], cwd=SUMBER, check=True)
print(f"  {SUMBER.relative_to(LAB)}/{NAMA}: {(SUMBER / NAMA).stat().st_size // 1024 // 1024} MB")

print("2. Membuat paket chaincode-as-a-service")
paket = DATA / f"{NAMA}.tgz"


def tambah(tar, nama, isi):
    info = tarfile.TarInfo(nama)
    info.size = len(isi)
    tar.addfile(info, io.BytesIO(isi))


kode = io.BytesIO()
with tarfile.open(fileobj=kode, mode="w:gz") as tar:  # code.tar.gz hanya berisi alamat layanan chaincode
    tambah(tar, "connection.json", json.dumps({"address": ALAMAT_CC, "dial_timeout": "10s",
                                               "tls_required": False}).encode())
with tarfile.open(paket, "w:gz") as tar:
    tambah(tar, "metadata.json", json.dumps({"type": "ccaas", "label": f"{NAMA}_{VERSI}"}).encode())
    tambah(tar, "code.tar.gz", kode.getvalue())
print(f"  {paket.name}: {paket.stat().st_size} byte (metadata.json + code.tar.gz)")

print("3. Memasang paket di peer ketiga universitas")
for univ in UNIV:
    peer(univ, "lifecycle", "chaincode", "install", str(paket))
id_paket = peer(A, "lifecycle", "chaincode", "calculatepackageid", str(paket)).stdout.strip()
print(f"  package ID: {id_paket}")

print("4. Menjalankan layanan chaincode")
proses = subprocess.Popen([str(SUMBER / NAMA)], cwd=LAB, start_new_session=True,
                          stdout=open(DATA / "chaincode.log", "w"), stderr=subprocess.STDOUT,
                          env={**os.environ, "CHAINCODE_ID": id_paket, "CHAINCODE_SERVER_ADDRESS": ALAMAT_CC})
(DATA / "chaincode.pid").write_text(str(proses.pid))
time.sleep(1)
print(f"  pid {proses.pid}, {(DATA / 'chaincode.log').read_text().strip().split(' ', 2)[-1]}")


def kesiapan():
    keluaran = peer(A, "lifecycle", "chaincode", "checkcommitreadiness", *ORDERER[-2:], *DEFINISI,
                    "--output", "json").stdout
    return ", ".join(f"{org}={'ya' if ok else 'belum'}" for org, ok in json.loads(keluaran)["approvals"].items())


def komit():
    return peer(A, "lifecycle", "chaincode", "commit", *ORDERER, *DEFINISI,
                "--peerAddresses", "127.0.0.1:7051", "--tlsRootCertFiles", tls(A),
                "--peerAddresses", "127.0.0.1:8051", "--tlsRootCertFiles", tls(B), boleh_gagal=True)


print("5. Persetujuan organisasi (approveformyorg)")
peer(A, "lifecycle", "chaincode", "approveformyorg", *ORDERER, *DEFINISI, "--package-id", id_paket)
time.sleep(3)
print(f"  kesiapan: {kesiapan()}")
hasil = komit()
alasan = re.search(r"chaincode definition not agreed to by this org \((\w+)\)", hasil.stderr)
print(f"  commit dengan 1 persetujuan: DITOLAK ({alasan.group(0) if alasan else hasil.stderr.strip()[-120:]})")
peer(B, "lifecycle", "chaincode", "approveformyorg", *ORDERER, *DEFINISI, "--package-id", id_paket)
time.sleep(3)
print(f"  kesiapan: {kesiapan()}")

print("6. Commit definisi chaincode ke kanal (2 dari 3 organisasi setuju)")
hasil = komit()
if hasil.returncode != 0:
    sys.exit(f"commit gagal:\n{hasil.stderr}")
time.sleep(3)
print("  " + peer(A, "lifecycle", "chaincode", "querycommitted", "-C", KANAL, "--name", NAMA).stdout.strip()
      .replace("\n", "\n  "))
peer(C, "lifecycle", "chaincode", "approveformyorg", *ORDERER, *DEFINISI, "--package-id", id_paket)
time.sleep(3)
print("  UnivC menyusul menyetujui, sehingga peer UnivC juga bisa mengesahkan transaksi.")
