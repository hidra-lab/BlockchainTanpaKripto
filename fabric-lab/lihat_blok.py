"""Bab 17.3 - Mengambil satu blok dari orderer dan menampilkan transaksi di dalamnya.

Jalankan dari folder fabric-lab: python lihat_blok.py <nomor-blok>"""
import base64
import json
import os
import subprocess
import sys

from jaringan import ART, KANAL, KONFIG_PEER, LAB, ORDERER_CA, UNIV, env_admin, program

nomor = sys.argv[1]
berkas = ART / f"blok{nomor}.block"
lingkungan = {**os.environ, "FABRIC_CFG_PATH": str(KONFIG_PEER), "FABRIC_LOGGING_SPEC": "error", **env_admin(*UNIV[0][1:])}
subprocess.run([program("peer"), "channel", "fetch", nomor, str(berkas), "-c", KANAL, "-o", "127.0.0.1:7050",
                "--tls", "--cafile", str(ORDERER_CA)], cwd=LAB, env=lingkungan, check=True, capture_output=True)
blok = json.loads(subprocess.run([program("configtxlator"), "proto_decode", "--type", "common.Block",
                                  "--input", str(berkas)], capture_output=True, text=True, check=True).stdout)

JENIS = {1: "konfigurasi", 3: "transaksi chaincode"}


def msp_pengesah(endorser):
    """`endorser` adalah identitas protobuf: byte 0x0a, panjang, lalu nama MSP."""
    data = base64.b64decode(endorser)
    return data[2:2 + data[1]].decode()


print(f"Blok {blok['header']['number']}, {len(blok['data']['data'])} transaksi")
for amplop in blok["data"]["data"]:
    muatan = amplop["payload"]
    kepala = muatan["header"]["channel_header"]
    teks = f"  tx {kepala['tx_id'][:16] or '-':16} {JENIS.get(kepala['type'], kepala['type'])}"
    if kepala["type"] == 3:
        aksi = muatan["data"]["actions"][0]["payload"]
        argumen = [base64.b64decode(a).decode(errors="replace") for a in
                   aksi["chaincode_proposal_payload"]["input"]["chaincode_spec"]["input"]["args"]]
        argumen = [a if a.isprintable() else "<biner>" for a in argumen]  # argumen lifecycle berupa protobuf
        pengesah = ", ".join(msp_pengesah(e["endorser"]) for e in aksi["action"]["endorsements"])
        teks += f": {argumen[0]}({', '.join(argumen[1:])[:40]}), disahkan {pengesah}"
    print(teks)
