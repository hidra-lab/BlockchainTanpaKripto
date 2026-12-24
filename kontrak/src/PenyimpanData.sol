// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Kontrak percobaan Bab 16.1: membandingkan biaya menyimpan data utuh dan sidik jari
/// @notice Hanya untuk mengukur gas. Jangan dipakai untuk data sungguhan.
contract PenyimpanData {
    mapping(uint256 => bytes) public dataUtuh;
    mapping(uint256 => bytes32) public sidikJari;
    uint256 public jumlah;

    function simpanUtuh(bytes calldata isi) external {
        dataUtuh[jumlah] = isi;
        jumlah += 1;
    }

    function simpanSidikJari(bytes32 sj) external {
        sidikJari[jumlah] = sj;
        jumlah += 1;
    }
}
