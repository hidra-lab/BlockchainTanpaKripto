// Bab 17.3 - Menjalankan chaincode sebagai layanan (chaincode-as-a-service, CCaaS).
// Peer tidak membangun atau menjalankan chaincode ini; peer yang menghubunginya lewat alamat
// CHAINCODE_SERVER_ADDRESS. CHAINCODE_ID adalah package ID dari `peer lifecycle chaincode install`.
package main

import (
	"log"
	"os"

	"github.com/hyperledger/fabric-chaincode-go/v2/shim"
	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
)

func main() {
	cc, err := contractapi.NewChaincode(&KontrakIjazah{})
	if err != nil {
		log.Fatalf("gagal membuat chaincode: %v", err)
	}
	server := &shim.ChaincodeServer{
		CCID:     os.Getenv("CHAINCODE_ID"),
		Address:  os.Getenv("CHAINCODE_SERVER_ADDRESS"),
		CC:       cc,
		TLSProps: shim.TLSProperties{Disabled: true}, // cukup untuk satu komputer; gunakan TLS di jaringan sungguhan
	}
	log.Printf("chaincode registri-ijazah mendengarkan di %s", server.Address)
	if err := server.Start(); err != nil {
		log.Fatalf("gagal menjalankan chaincode: %v", err)
	}
}
