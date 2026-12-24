// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Registri ijazah dengan event, modifier, dan kontrol akses (Bab 13.4)
contract RegistriIjazahV2 {
    struct Ijazah {
        bytes32 sidikJari;
        address penerbit; // akun kampus yang menerbitkan
        uint64 waktuTerbit;
        bool dicabut;
    }

    address public pemilik; // pengelola konsorsium
    mapping(address => bool) public penerbit; // kampus yang boleh menerbitkan
    mapping(string => Ijazah) private daftar;
    uint256 public jumlahIjazah;

    event PenerbitDiatur(address indexed akun, bool aktif);
    event IjazahDiterbitkan(string nomor, bytes32 indexed sidikJari, address indexed penerbit);
    event IjazahDicabut(string nomor, address indexed oleh, string alasan);

    error BukanPemilik(address pemanggil);
    error BukanPenerbit(address pemanggil);
    error NomorSudahAda(string nomor);
    error NomorTidakAda(string nomor);
    error BukanPenerbitAsli(string nomor, address penerbitAsli);

    modifier hanyaPemilik() {
        if (msg.sender != pemilik) revert BukanPemilik(msg.sender);
        _;
    }

    modifier hanyaPenerbit() {
        if (!penerbit[msg.sender]) revert BukanPenerbit(msg.sender);
        _;
    }

    constructor() {
        pemilik = msg.sender;
    }

    function aturPenerbit(address akun, bool aktif) external hanyaPemilik {
        penerbit[akun] = aktif;
        emit PenerbitDiatur(akun, aktif);
    }

    function terbitkan(string calldata nomor, bytes32 sidikJari) external hanyaPenerbit {
        if (daftar[nomor].waktuTerbit != 0) revert NomorSudahAda(nomor);
        daftar[nomor] =
            Ijazah({sidikJari: sidikJari, penerbit: msg.sender, waktuTerbit: uint64(block.timestamp), dicabut: false});
        jumlahIjazah += 1;
        emit IjazahDiterbitkan(nomor, sidikJari, msg.sender);
    }

    function cabut(string calldata nomor, string calldata alasan) external hanyaPenerbit {
        Ijazah storage ij = daftar[nomor];
        if (ij.waktuTerbit == 0) revert NomorTidakAda(nomor);
        if (ij.penerbit != msg.sender) revert BukanPenerbitAsli(nomor, ij.penerbit);
        ij.dicabut = true;
        emit IjazahDicabut(nomor, msg.sender, alasan);
    }

    function verifikasi(string calldata nomor, bytes32 sidikJari) external view returns (bool) {
        Ijazah memory ij = daftar[nomor];
        return ij.waktuTerbit != 0 && !ij.dicabut && ij.sidikJari == sidikJari;
    }

    function lihat(string calldata nomor) external view returns (Ijazah memory) {
        return daftar[nomor];
    }
}
