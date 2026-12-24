"""Bab 17 - Jaringan uji Hyperledger Fabric tanpa Docker: 1 orderer, 3 peer universitas, kanal "ijazah".

Perintah (jalankan dari folder fabric-lab):
  python jaringan.py naik     membuat identitas, menyalakan orderer dan peer, membuat kanal
  python jaringan.py status   menampilkan proses dan tinggi rantai setiap peer
  python jaringan.py turun    mematikan semua proses dan menghapus data jaringan
Program Fabric dicari di fabric/bin (Bab 12, Langkah 6); atur FABRIC_HOME bila letaknya lain."""
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
FABRIC_HOME = Path(os.environ.get("FABRIC_HOME", LAB / "fabric"))
BIN = FABRIC_HOME / "bin"
ORG, DATA, ART = LAB / "organizations", LAB / "data", LAB / "artefak"
KONFIG_PEER = DATA / "konfig"  # salinan core.yaml yang menunjuk ke builder ccaas
KANAL = "ijazah"
ORDERER = ORG / "ordererOrganizations/konsorsium.contoh/orderers/orderer.konsorsium.contoh"
ORDERER_CA = ORDERER / "tls/ca.crt"
UNIV = [  # (nama, MSP ID, domain, port peer)
    ("UnivA", "UnivAMSP", "univa.contoh", 7051),
    ("UnivB", "UnivBMSP", "univb.contoh", 8051),
    ("UnivC", "UnivCMSP", "univc.contoh", 9051),
]
PIDS = DATA / "pids.json"


def program(nama):
    exe = BIN / (nama + (".exe" if os.name == "nt" else ""))
    if not exe.exists():
        sys.exit(f"Tidak menemukan {exe}. Unduh Fabric (Bab 12, Langkah 6) atau atur FABRIC_HOME.")
    return str(exe)


def jalankan(nama, *args, env=None):
    hasil = subprocess.run([program(nama), *map(str, args)], cwd=LAB, capture_output=True, text=True,
                           env={**os.environ, "FABRIC_CFG_PATH": str(KONFIG_PEER), **(env or {})})
    if hasil.returncode != 0:
        sys.exit(f"{nama} gagal:\n{hasil.stdout}{hasil.stderr}")
    return hasil


def latar(nama, args, env, log):
    """Menyalakan program Fabric di latar belakang; tetap hidup setelah skrip ini selesai."""
    p = subprocess.Popen([program(nama), *args], cwd=LAB, stdout=open(DATA / log, "w"), stderr=subprocess.STDOUT,
                         env={**os.environ, "FABRIC_CFG_PATH": str(KONFIG_PEER), **env}, start_new_session=True)
    return p.pid


def env_admin(msp_id, domain, port):
    return {"CORE_PEER_LOCALMSPID": msp_id,
            "CORE_PEER_MSPCONFIGPATH": str(ORG / f"peerOrganizations/{domain}/users/Admin@{domain}/msp"),
            "CORE_PEER_ADDRESS": f"127.0.0.1:{port}", "CORE_PEER_TLS_ENABLED": "true",
            "CORE_PEER_TLS_ROOTCERT_FILE": str(ORG / f"peerOrganizations/{domain}/peers/peer0.{domain}/tls/ca.crt")}


def tinggi(msp_id, domain, port):
    keluaran = jalankan("peer", "channel", "getinfo", "-c", KANAL, env=env_admin(msp_id, domain, port)).stdout
    return json.loads(keluaran.split("info: ")[1])["height"]


def naik():
    if PIDS.exists():
        sys.exit("Jaringan sudah menyala. Jalankan 'python jaringan.py turun' dulu bila ingin mengulang.")
    versi = subprocess.run([program("peer"), "version"], capture_output=True, text=True).stdout
    print("Hyperledger Fabric", [b.split(":", 1)[1].strip() for b in versi.splitlines() if "Version:" in b][0])
    for folder in (ORG, DATA, ART):
        shutil.rmtree(folder, ignore_errors=True)
    KONFIG_PEER.mkdir(parents=True)
    ART.mkdir()

    # core.yaml bawaan menunjuk builder ccaas di /opt/hyperledger; arahkan ke folder unduhan Fabric
    core = (FABRIC_HOME / "config/core.yaml").read_text()
    (KONFIG_PEER / "core.yaml").write_text(core.replace("/opt/hyperledger/ccaas_builder",
                                                        str(FABRIC_HOME / "builders/ccaas")))
    for berkas in ("orderer.yaml", "configtx.yaml"):
        shutil.copy(FABRIC_HOME / "config" / berkas, KONFIG_PEER)

    print("1. Identitas anggota (cryptogen)")
    jalankan("cryptogen", "generate", "--config=crypto-config.yaml", f"--output={ORG}")
    print("2. Blok genesis kanal (configtxgen)")
    blok = ART / f"{KANAL}.block"
    jalankan("configtxgen", "-configPath", LAB, "-profile", "KanalIjazah", "-outputBlock", blok, "-channelID", KANAL)

    print("3. Orderer (Raft) di 127.0.0.1:7050")
    pid = {"orderer": latar("orderer", [], {
        "ORDERER_GENERAL_LISTENADDRESS": "127.0.0.1", "ORDERER_GENERAL_LISTENPORT": "7050",
        "ORDERER_GENERAL_LOCALMSPID": "KonsorsiumMSP", "ORDERER_GENERAL_LOCALMSPDIR": str(ORDERER / "msp"),
        "ORDERER_GENERAL_TLS_ENABLED": "true", "ORDERER_GENERAL_TLS_PRIVATEKEY": str(ORDERER / "tls/server.key"),
        "ORDERER_GENERAL_TLS_CERTIFICATE": str(ORDERER / "tls/server.crt"),
        "ORDERER_GENERAL_TLS_ROOTCAS": f"[{ORDERER_CA}]", "ORDERER_GENERAL_BOOTSTRAPMETHOD": "none",
        "ORDERER_CHANNELPARTICIPATION_ENABLED": "true", "ORDERER_ADMIN_LISTENADDRESS": "127.0.0.1:7053",
        "ORDERER_ADMIN_TLS_ENABLED": "false", "ORDERER_FILELEDGER_LOCATION": str(DATA / "orderer"),
        "ORDERER_CONSENSUS_WALDIR": str(DATA / "orderer/wal"), "ORDERER_CONSENSUS_SNAPDIR": str(DATA / "orderer/snap"),
        "ORDERER_OPERATIONS_LISTENADDRESS": "127.0.0.1:9443"}, "orderer.log")}
    time.sleep(3)
    jalankan("osnadmin", "channel", "join", "--channelID", KANAL, "--config-block", blok, "-o", "127.0.0.1:7053")

    print("4. Peer universitas")
    for nama, msp_id, domain, port in UNIV:
        peer = ORG / f"peerOrganizations/{domain}/peers/peer0.{domain}"
        pid[f"peer0.{domain}"] = latar("peer", ["node", "start"], {
            "CORE_PEER_ID": f"peer0.{domain}", "CORE_PEER_ADDRESS": f"127.0.0.1:{port}",
            "CORE_PEER_LISTENADDRESS": f"127.0.0.1:{port}", "CORE_PEER_CHAINCODEADDRESS": f"127.0.0.1:{port + 1}",
            "CORE_PEER_CHAINCODELISTENADDRESS": f"127.0.0.1:{port + 1}",
            "CORE_PEER_GOSSIP_BOOTSTRAP": f"127.0.0.1:{port}", "CORE_PEER_GOSSIP_EXTERNALENDPOINT": f"127.0.0.1:{port}",
            "CORE_PEER_LOCALMSPID": msp_id, "CORE_PEER_MSPCONFIGPATH": str(peer / "msp"),
            "CORE_PEER_TLS_ENABLED": "true", "CORE_PEER_TLS_CERT_FILE": str(peer / "tls/server.crt"),
            "CORE_PEER_TLS_KEY_FILE": str(peer / "tls/server.key"), "CORE_PEER_TLS_ROOTCERT_FILE": str(peer / "tls/ca.crt"),
            "CORE_PEER_FILESYSTEMPATH": str(DATA / f"peer-{nama}"),
            "CORE_OPERATIONS_LISTENADDRESS": f"127.0.0.1:{port + 2393}", "CORE_VM_ENDPOINT": ""}, f"peer-{nama}.log")
    PIDS.write_text(json.dumps(pid, indent=2))
    time.sleep(4)

    print(f"5. Peer bergabung ke kanal '{KANAL}'")
    for nama, msp_id, domain, port in UNIV:
        jalankan("peer", "channel", "join", "-b", blok, env=env_admin(msp_id, domain, port))
    time.sleep(2)
    status()


def status():
    if not PIDS.exists():
        sys.exit("Jaringan belum menyala. Jalankan 'python jaringan.py naik'.")
    for nama, pid in json.loads(PIDS.read_text()).items():
        hidup = Path(f"/proc/{pid}").exists() if os.name != "nt" else True
        print(f"  {nama:20} pid {pid:<7} {'berjalan' if hidup else 'MATI'}")
    for nama, msp_id, domain, port in UNIV:
        print(f"  peer0.{domain:13} kanal {KANAL}, tinggi rantai {tinggi(msp_id, domain, port)}")


def turun():
    if PIDS.exists():
        for nama, pid in json.loads(PIDS.read_text()).items():
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    cc = DATA / "chaincode.pid"
    if cc.exists():
        try:
            os.kill(int(cc.read_text()), signal.SIGTERM)
        except ProcessLookupError:
            pass
    time.sleep(1)
    for folder in (ORG, DATA, ART):
        shutil.rmtree(folder, ignore_errors=True)
    print("Jaringan dimatikan dan datanya dihapus.")


if __name__ == "__main__":
    perintah = {"naik": naik, "status": status, "turun": turun}
    if len(sys.argv) != 2 or sys.argv[1] not in perintah:
        sys.exit(__doc__)
    perintah[sys.argv[1]]()
