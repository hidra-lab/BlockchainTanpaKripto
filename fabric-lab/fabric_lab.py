"""Bab 12 - Jaringan Hyperledger Fabric mini tanpa Docker: 1 orderer, 3 peer universitas.
Jalankan dari folder fabric-lab:  python fabric_lab.py
Program Fabric (cryptogen, configtxgen, orderer, peer, ...) dicari di folder bin/ milik
unduhan Fabric; atur lokasinya dengan variabel lingkungan FABRIC_HOME bila perlu."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
FABRIC_HOME = Path(os.environ.get("FABRIC_HOME", LAB / "fabric"))
BIN, CFG = FABRIC_HOME / "bin", FABRIC_HOME / "config"
ORG = LAB / "organizations"
DATA = LAB / "data"
ART = LAB / "artefak"
KANAL = "ijazah"
ORDERER = ORG / "ordererOrganizations/konsorsium.contoh/orderers/orderer.konsorsium.contoh"
ORDERER_CA = ORDERER / "tls/ca.crt"
UNIV = [  # (nama, MSP ID, domain, port peer)
    ("UnivA", "UnivAMSP", "univa.contoh", 7051),
    ("UnivB", "UnivBMSP", "univb.contoh", 8051),
    ("UnivC", "UnivCMSP", "univc.contoh", 9051),
]
proses = []


def program(nama):
    exe = BIN / (nama + (".exe" if os.name == "nt" else ""))
    if not exe.exists():
        sys.exit(f"Tidak menemukan {exe}. Unduh Fabric (Langkah 6) atau atur FABRIC_HOME.")
    return str(exe)


def jalankan(nama, *args, env=None, boleh_gagal=False):
    hasil = subprocess.run([program(nama), *map(str, args)], cwd=LAB, capture_output=True, text=True,
                           env={**os.environ, "FABRIC_CFG_PATH": str(CFG), "FABRIC_LOGGING_SPEC": "ERROR", **(env or {})})
    if hasil.returncode != 0 and not boleh_gagal:
        sys.exit(f"{nama} gagal:\n{hasil.stdout}{hasil.stderr}")
    return hasil


def ctl(*args):
    """configtxlator: mengubah blok/konfigurasi Fabric antara format biner (protobuf) dan JSON."""
    return jalankan("configtxlator", *args)


def latar(nama, args, env, log):
    berkas = open(DATA / log, "w")
    p = subprocess.Popen([program(nama), *args], cwd=LAB, stdout=berkas, stderr=subprocess.STDOUT,
                         env={**os.environ, "FABRIC_CFG_PATH": str(CFG), **env})
    proses.append(p)
    return p


def env_admin(msp_id, domain, port):
    return {"CORE_PEER_LOCALMSPID": msp_id,
            "CORE_PEER_MSPCONFIGPATH": str(ORG / f"peerOrganizations/{domain}/users/Admin@{domain}/msp"),
            "CORE_PEER_ADDRESS": f"127.0.0.1:{port}", "CORE_PEER_TLS_ENABLED": "true",
            "CORE_PEER_TLS_ROOTCERT_FILE": str(ORG / f"peerOrganizations/{domain}/peers/peer0.{domain}/tls/ca.crt")}


try:
    print("=== 1. Memeriksa program Fabric ===")
    versi = [b.split(":", 1)[1].strip() for b in jalankan("peer", "version").stdout.splitlines() if "Version:" in b][0]
    print(f"  Hyperledger Fabric {versi}, folder {FABRIC_HOME.name}/bin")
    for folder in (ORG, DATA, ART):
        shutil.rmtree(folder, ignore_errors=True)
    DATA.mkdir()
    ART.mkdir()

    print("\n=== 2. Membuat identitas anggota (cryptogen) ===")
    jalankan("cryptogen", "generate", "--config=crypto-config.yaml", f"--output={ORG}")
    for jenis in ("ordererOrganizations", "peerOrganizations"):
        for org in sorted((ORG / jenis).iterdir()):
            sertifikat = len(list(org.rglob("*-cert.pem")))
            print(f"  {org.name:18} {sertifikat} sertifikat")
    from cryptography import x509
    pem = next((ORG / "peerOrganizations/univa.contoh/users/Admin@univa.contoh/msp/signcerts").glob("*.pem"))
    cert = x509.load_pem_x509_certificate(pem.read_bytes())
    print(f"  contoh sertifikat {pem.name}:")
    print(f"    subjek  : {cert.subject.rfc4514_string()}")
    print(f"    penerbit: {cert.issuer.rfc4514_string()}")
    print(f"    berlaku : {cert.not_valid_before_utc:%Y-%m-%d} s.d. {cert.not_valid_after_utc:%Y-%m-%d}")

    print("\n=== 3. Membuat blok genesis kanal (configtxgen) ===")
    blok = ART / f"{KANAL}.block"
    jalankan("configtxgen", "-configPath", LAB, "-profile", "KanalIjazah", "-outputBlock", blok, "-channelID", KANAL)
    print(f"  {blok.name}: {blok.stat().st_size} byte")
    ctl("proto_decode", "--type", "common.Block", "--input", blok, "--output", ART / "ijazah.json")
    konfig = json.loads((ART / "ijazah.json").read_text())
    grup = konfig["data"]["data"][0]["payload"]["data"]["config"]["channel_group"]["groups"]
    print("  anggota aplikasi :", ", ".join(sorted(grup["Application"]["groups"])))
    print("  anggota pengurut :", ", ".join(sorted(grup["Orderer"]["groups"])))
    for nama, pol in sorted(grup["Application"]["policies"].items()):
        aturan = pol["policy"]["value"]
        print(f"  kebijakan {nama:21}: {aturan['rule']} {aturan['sub_policy']}")

    print("\n=== 4. Menyalakan orderer dan membuat kanal ===")
    latar("orderer", [], {
        "ORDERER_GENERAL_LISTENADDRESS": "127.0.0.1", "ORDERER_GENERAL_LISTENPORT": "7050",
        "ORDERER_GENERAL_LOCALMSPID": "KonsorsiumMSP", "ORDERER_GENERAL_LOCALMSPDIR": str(ORDERER / "msp"),
        "ORDERER_GENERAL_TLS_ENABLED": "true", "ORDERER_GENERAL_TLS_PRIVATEKEY": str(ORDERER / "tls/server.key"),
        "ORDERER_GENERAL_TLS_CERTIFICATE": str(ORDERER / "tls/server.crt"),
        "ORDERER_GENERAL_TLS_ROOTCAS": f"[{ORDERER_CA}]", "ORDERER_GENERAL_BOOTSTRAPMETHOD": "none",
        "ORDERER_CHANNELPARTICIPATION_ENABLED": "true", "ORDERER_ADMIN_LISTENADDRESS": "127.0.0.1:7053",
        "ORDERER_ADMIN_TLS_ENABLED": "false", "ORDERER_FILELEDGER_LOCATION": str(DATA / "orderer"),
        "ORDERER_CONSENSUS_WALDIR": str(DATA / "orderer/wal"), "ORDERER_CONSENSUS_SNAPDIR": str(DATA / "orderer/snap"),
        "ORDERER_OPERATIONS_LISTENADDRESS": "127.0.0.1:9443"}, "orderer.log")
    time.sleep(3)
    hasil = jalankan("osnadmin", "channel", "join", "--channelID", KANAL, "--config-block", blok, "-o", "127.0.0.1:7053")
    info = json.loads(hasil.stdout[hasil.stdout.index("{"):])
    print(f"  kanal {info['name']}: status {info['status']}, peran {info['consensusRelation']}, tinggi {info['height']}")

    print("\n=== 5. Menyalakan peer setiap universitas dan bergabung ke kanal ===")
    for nama, msp_id, domain, port in UNIV:
        peer = ORG / f"peerOrganizations/{domain}/peers/peer0.{domain}"
        latar("peer", ["node", "start"], {
            "CORE_PEER_ID": f"peer0.{domain}", "CORE_PEER_ADDRESS": f"127.0.0.1:{port}",
            "CORE_PEER_LISTENADDRESS": f"127.0.0.1:{port}", "CORE_PEER_CHAINCODEADDRESS": f"127.0.0.1:{port + 1}",
            "CORE_PEER_CHAINCODELISTENADDRESS": f"127.0.0.1:{port + 1}",
            "CORE_PEER_GOSSIP_BOOTSTRAP": f"127.0.0.1:{port}", "CORE_PEER_GOSSIP_EXTERNALENDPOINT": f"127.0.0.1:{port}",
            "CORE_PEER_LOCALMSPID": msp_id, "CORE_PEER_MSPCONFIGPATH": str(peer / "msp"),
            "CORE_PEER_TLS_ENABLED": "true", "CORE_PEER_TLS_CERT_FILE": str(peer / "tls/server.crt"),
            "CORE_PEER_TLS_KEY_FILE": str(peer / "tls/server.key"), "CORE_PEER_TLS_ROOTCERT_FILE": str(peer / "tls/ca.crt"),
            "CORE_PEER_FILESYSTEMPATH": str(DATA / f"peer-{nama}"),
            "CORE_OPERATIONS_LISTENADDRESS": f"127.0.0.1:{port + 2393}", "CORE_VM_ENDPOINT": ""}, f"peer-{nama}.log")
    time.sleep(4)
    for nama, msp_id, domain, port in UNIV:
        env = env_admin(msp_id, domain, port)
        jalankan("peer", "channel", "join", "-b", blok, env=env)
        time.sleep(1)
        tinggi = json.loads(jalankan("peer", "channel", "getinfo", "-c", KANAL, env=env).stdout.split("info: ")[1])["height"]
        print(f"  peer0.{domain:13} (port {port}) bergabung ke '{KANAL}', tinggi rantai {tinggi}")

    print("\n=== 6. Siapa yang boleh membaca kanal? ===")
    def baca_kanal(nama, msp_id, domain):
        hasil = jalankan("peer", "channel", "fetch", "config", ART / f"config_{nama}.block", "-c", KANAL,
                         "-o", "127.0.0.1:7050", "--tls", "--cafile", ORDERER_CA,
                         env=env_admin(msp_id, domain, 7051), boleh_gagal=True)
        pesan = "DIIZINKAN, blok konfigurasi diterima" if hasil.returncode == 0 else \
            "DITOLAK: " + hasil.stderr.strip().splitlines()[-1]
        print(f"  admin {nama:5}: {pesan}")
    baca_kanal("UnivB", "UnivBMSP", "univb.contoh")
    baca_kanal("UnivD", "UnivDMSP", "univd.contoh")

    print("\n=== 7. Menerima UnivD sebagai anggota baru (butuh MAYORITAS admin) ===")
    lama = json.loads((ART / "ijazah.json").read_text())   # blok genesis = konfigurasi terakhir
    konfig_lama = lama["data"]["data"][0]["payload"]["data"]["config"]
    univd = json.loads(jalankan("configtxgen", "-configPath", LAB, "-printOrg", "UnivDMSP").stdout)
    konfig_baru = json.loads(json.dumps(konfig_lama))
    konfig_baru["channel_group"]["groups"]["Application"]["groups"]["UnivDMSP"] = univd
    for nama, isi in (("lama", konfig_lama), ("baru", konfig_baru)):
        (ART / f"konfig_{nama}.json").write_text(json.dumps(isi))
        ctl("proto_encode", "--type", "common.Config", "--input", ART / f"konfig_{nama}.json",
            "--output", ART / f"konfig_{nama}.pb")
    ctl("compute_update", "--channel_id", KANAL, "--original", ART / "konfig_lama.pb",
        "--updated", ART / "konfig_baru.pb", "--output", ART / "perubahan.pb")
    ctl("proto_decode", "--type", "common.ConfigUpdate", "--input", ART / "perubahan.pb",
        "--output", ART / "perubahan.json")
    amplop = {"payload": {"header": {"channel_header": {"channel_id": KANAL, "type": 2}},
                          "data": {"config_update": json.loads((ART / "perubahan.json").read_text())}}}
    (ART / "usulan.json").write_text(json.dumps(amplop))
    ctl("proto_encode", "--type", "common.Envelope", "--input", ART / "usulan.json", "--output", ART / "usulan.pb")
    print("  usulan perubahan dibuat: tambahkan UnivDMSP ke grup Application")

    def ajukan(judul, penanda_tangan, pengirim):
        berkas = ART / "usulan_kirim.pb"
        shutil.copy(ART / "usulan.pb", berkas)
        for nama, msp_id, domain, port in penanda_tangan:
            jalankan("peer", "channel", "signconfigtx", "-f", berkas, env=env_admin(msp_id, domain, port))
        nama, msp_id, domain, port = pengirim
        hasil = jalankan("peer", "channel", "update", "-f", berkas, "-c", KANAL, "-o", "127.0.0.1:7050",
                         "--tls", "--cafile", ORDERER_CA, env=env_admin(msp_id, domain, port), boleh_gagal=True)
        if hasil.returncode == 0:
            print(f"  {judul:37}: DITERIMA, blok konfigurasi baru dibuat")
        else:
            alasan = hasil.stderr.strip().splitlines()[-1]
            alasan = alasan[alasan.find("implicit policy"):] if "implicit policy" in alasan else alasan[-110:]
            print(f"  {judul:37}: DITOLAK\n    {alasan}")

    A, B = UNIV[0], UNIV[1]
    D = ("UnivD", "UnivDMSP", "univd.contoh", 7051)
    ajukan("UnivD mengajukan sendiri", [], D)
    ajukan("disetujui UnivA saja (1 dari 3)", [], A)
    ajukan("disetujui UnivA dan UnivB (2 dari 3)", [B], A)
    time.sleep(3)
    for nama, msp_id, domain, port in UNIV:
        tinggi = json.loads(jalankan("peer", "channel", "getinfo", "-c", KANAL,
                                     env=env_admin(msp_id, domain, port)).stdout.split("info: ")[1])["height"]
        print(f"  tinggi rantai di peer0.{domain}: {tinggi}")
    baca_kanal("UnivD", "UnivDMSP", "univd.contoh")
finally:
    for p in proses:
        p.terminate()
    for p in proses:
        p.wait()
