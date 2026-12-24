// Bab 17.3 - Chaincode registri ijazah untuk Hyperledger Fabric.
package main

import (
	"encoding/json"
	"fmt"
	"regexp"
	"time"

	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
)

// Ijazah adalah data yang disimpan di world state, dengan nomor ijazah sebagai kunci.
type Ijazah struct {
	Nomor       string `json:"nomor"`
	SidikJari   string `json:"sidikJari"` // SHA-256 data ijazah, sama seperti Bab 12 sampai 16
	Penerbit    string `json:"penerbit"`  // MSP ID kampus yang menerbitkan, misalnya UnivAMSP
	WaktuTerbit string `json:"waktuTerbit"`
	Dicabut     bool   `json:"dicabut"`
	Alasan      string `json:"alasan,omitempty" metadata:",optional"` // boleh kosong
}

// CatatanRiwayat adalah satu versi data ijazah dari GetHistoryForKey.
type CatatanRiwayat struct {
	TxID   string  `json:"txId"`
	Waktu  string  `json:"waktu"`
	Ijazah *Ijazah `json:"ijazah"`
}

// KontrakIjazah berisi fungsi-fungsi yang bisa dipanggil klien.
type KontrakIjazah struct {
	contractapi.Contract
}

var polaSidikJari = regexp.MustCompile(`^0x[0-9a-f]{64}$`)

// waktuTransaksi memakai stempel waktu dari klien yang tercatat di transaksi, bukan jam peer.
// Semua peer harus menghasilkan data yang sama persis; time.Now() akan berbeda di setiap peer.
func waktuTransaksi(ctx contractapi.TransactionContextInterface) (string, error) {
	ts, err := ctx.GetStub().GetTxTimestamp()
	if err != nil {
		return "", err
	}
	return ts.AsTime().UTC().Format(time.RFC3339), nil
}

func (k *KontrakIjazah) baca(ctx contractapi.TransactionContextInterface, nomor string) (*Ijazah, error) {
	data, err := ctx.GetStub().GetState(nomor)
	if err != nil {
		return nil, fmt.Errorf("gagal membaca world state: %w", err)
	}
	if data == nil {
		return nil, nil
	}
	var ij Ijazah
	if err := json.Unmarshal(data, &ij); err != nil {
		return nil, err
	}
	return &ij, nil
}

func (k *KontrakIjazah) simpan(ctx contractapi.TransactionContextInterface, ij *Ijazah, peristiwa string) error {
	data, err := json.Marshal(ij)
	if err != nil {
		return err
	}
	if err := ctx.GetStub().PutState(ij.Nomor, data); err != nil {
		return err
	}
	return ctx.GetStub().SetEvent(peristiwa, data)
}

// Terbitkan mencatat ijazah baru. Penerbitnya adalah organisasi (MSP) pengirim transaksi.
func (k *KontrakIjazah) Terbitkan(ctx contractapi.TransactionContextInterface, nomor string, sidikJari string) error {
	if !polaSidikJari.MatchString(sidikJari) {
		return fmt.Errorf("sidik jari harus 0x diikuti 64 karakter heksadesimal huruf kecil")
	}
	lama, err := k.baca(ctx, nomor)
	if err != nil {
		return err
	}
	if lama != nil {
		return fmt.Errorf("nomor %s sudah diterbitkan oleh %s", nomor, lama.Penerbit)
	}
	msp, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return err
	}
	waktu, err := waktuTransaksi(ctx)
	if err != nil {
		return err
	}
	return k.simpan(ctx, &Ijazah{Nomor: nomor, SidikJari: sidikJari, Penerbit: msp, WaktuTerbit: waktu},
		"IjazahDiterbitkan")
}

// Cabut menandai ijazah tidak berlaku. Hanya organisasi penerbitnya yang boleh mencabut.
func (k *KontrakIjazah) Cabut(ctx contractapi.TransactionContextInterface, nomor string, alasan string) error {
	ij, err := k.baca(ctx, nomor)
	if err != nil {
		return err
	}
	if ij == nil {
		return fmt.Errorf("nomor %s tidak ditemukan", nomor)
	}
	msp, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return err
	}
	if msp != ij.Penerbit {
		return fmt.Errorf("hanya %s yang boleh mencabut ijazah %s, bukan %s", ij.Penerbit, nomor, msp)
	}
	ij.Dicabut, ij.Alasan = true, alasan
	return k.simpan(ctx, ij, "IjazahDicabut")
}

// Lihat mengembalikan data ijazah.
func (k *KontrakIjazah) Lihat(ctx contractapi.TransactionContextInterface, nomor string) (*Ijazah, error) {
	ij, err := k.baca(ctx, nomor)
	if err != nil {
		return nil, err
	}
	if ij == nil {
		return nil, fmt.Errorf("nomor %s tidak ditemukan", nomor)
	}
	return ij, nil
}

// Verifikasi bernilai true bila ijazah ada, belum dicabut, dan sidik jarinya sama.
func (k *KontrakIjazah) Verifikasi(ctx contractapi.TransactionContextInterface, nomor string, sidikJari string) (bool, error) {
	ij, err := k.baca(ctx, nomor)
	if err != nil {
		return false, err
	}
	return ij != nil && !ij.Dicabut && ij.SidikJari == sidikJari, nil
}

// Riwayat mengembalikan semua versi data ijazah dalam urutan yang diberikan peer
// (di Fabric 3.1.5, versi terbaru lebih dulu).
func (k *KontrakIjazah) Riwayat(ctx contractapi.TransactionContextInterface, nomor string) ([]*CatatanRiwayat, error) {
	iter, err := ctx.GetStub().GetHistoryForKey(nomor)
	if err != nil {
		return nil, err
	}
	defer iter.Close()
	hasil := []*CatatanRiwayat{}
	for iter.HasNext() {
		v, err := iter.Next()
		if err != nil {
			return nil, err
		}
		var ij Ijazah
		if err := json.Unmarshal(v.Value, &ij); err != nil {
			return nil, err
		}
		hasil = append(hasil, &CatatanRiwayat{TxID: v.TxId, Waktu: v.Timestamp.AsTime().UTC().Format(time.RFC3339), Ijazah: &ij})
	}
	return hasil, nil
}
