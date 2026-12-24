# Bab 17 - Mengatur variabel lingkungan agar perintah `peer` berjalan sebagai admin universitas tertentu.
# Pakai dari folder fabric-lab:  source sebagai.sh UnivA   (atau UnivB, UnivC)
case "$1" in
  UnivA) D=univa.contoh; P=7051 ;;
  UnivB) D=univb.contoh; P=8051 ;;
  UnivC) D=univc.contoh; P=9051 ;;
  *) echo "Pakai: source sebagai.sh UnivA|UnivB|UnivC"; return 1 ;;
esac
LAB=$(pwd)
ORGS=$LAB/organizations/peerOrganizations
export PATH=$LAB/fabric/bin:$PATH
export FABRIC_CFG_PATH=$LAB/data/konfig
export FABRIC_LOGGING_SPEC="chaincodeCmd=info:grpc=error:warning"  # sembunyikan catatan teknis gRPC
export CORE_PEER_TLS_ENABLED=true
export CORE_PEER_LOCALMSPID=${1}MSP
export CORE_PEER_ADDRESS=127.0.0.1:$P
export CORE_PEER_MSPCONFIGPATH=$ORGS/$D/users/Admin@$D/msp
export CORE_PEER_TLS_ROOTCERT_FILE=$ORGS/$D/peers/peer0.$D/tls/ca.crt
export ORDERER_CA=$LAB/organizations/ordererOrganizations/konsorsium.contoh/orderers/orderer.konsorsium.contoh/tls/ca.crt
export TLS_A=$ORGS/univa.contoh/peers/peer0.univa.contoh/tls/ca.crt
export TLS_B=$ORGS/univb.contoh/peers/peer0.univb.contoh/tls/ca.crt
export TLS_C=$ORGS/univc.contoh/peers/peer0.univc.contoh/tls/ca.crt
echo "Bertindak sebagai admin $1 ($CORE_PEER_LOCALMSPID) melalui peer $CORE_PEER_ADDRESS"
