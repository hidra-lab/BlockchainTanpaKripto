// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Registri ijazah sederhana (Bab 13.2)
/// @notice Menyimpan sidik jari ijazah; isi ijazah tetap di basis data kampus.
contract RegistriIjazah {
    struct Ijazah {
        bytes32 sidikJari; // SHA-256 isi ijazah, sama seperti Bab 10 dan 12
        uint64 waktuTerbit; // detik sejak 1 Januari 1970 (0 = belum ada)
        bool dicabut;
    }

    address public pemilik;
    uint256 public jumlahIjazah;
    mapping(string => Ijazah) private daftar;

    constructor() {
        pemilik = msg.sender;
    }

    function terbitkan(string calldata nomor, bytes32 sidikJari) external {
        require(msg.sender == pemilik, "hanya pemilik");
        require(sidikJari != bytes32(0), "sidik jari kosong");
        require(daftar[nomor].waktuTerbit == 0, "nomor sudah dipakai");
        daftar[nomor] = Ijazah({sidikJari: sidikJari, waktuTerbit: uint64(block.timestamp), dicabut: false});
        jumlahIjazah += 1;
    }

    function cabut(string calldata nomor) external {
        require(msg.sender == pemilik, "hanya pemilik");
        require(daftar[nomor].waktuTerbit != 0, "nomor tidak ada");
        daftar[nomor].dicabut = true;
    }

    function verifikasi(string calldata nomor, bytes32 sidikJari) external view returns (bool) {
        Ijazah memory ij = daftar[nomor];
        return ij.waktuTerbit != 0 && !ij.dicabut && ij.sidikJari == sidikJari;
    }

    function lihat(string calldata nomor) external view returns (Ijazah memory) {
        return daftar[nomor];
    }
}
