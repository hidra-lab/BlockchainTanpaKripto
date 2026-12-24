// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Registri penerbit dan sidik sertifikat magang, dikendalikan konsorsium (Bab 25)
/// @notice Hanya kontrak tata kelola yang boleh menambah atau mencabut penerbit. Penerbit aktif mencatat sidik
///         bergaram sertifikat; datanya sendiri disimpan penerbit di luar rantai (Bab 23).
contract RegistriPenerbit {
    address public immutable pengelola; // kontrak KonsorsiumTataKelola
    mapping(address => bool) public penerbit;
    mapping(bytes32 => address) public diterbitkanOleh;

    event PenerbitDitambah(address indexed akun);
    event PenerbitDicabut(address indexed akun);
    event SertifikatDicatat(bytes32 indexed sidik, address indexed penerbit);

    error BukanPengelola();
    error BukanPenerbit(address akun);
    error SudahDicatat(bytes32 sidik);

    constructor(address pengelola_) {
        pengelola = pengelola_;
    }

    function tambahPenerbit(address akun) external {
        if (msg.sender != pengelola) revert BukanPengelola();
        penerbit[akun] = true;
        emit PenerbitDitambah(akun);
    }

    function cabutPenerbit(address akun) external {
        if (msg.sender != pengelola) revert BukanPengelola();
        penerbit[akun] = false;
        emit PenerbitDicabut(akun);
    }

    function catat(bytes32 sidik) external {
        if (!penerbit[msg.sender]) revert BukanPenerbit(msg.sender);
        if (diterbitkanOleh[sidik] != address(0)) revert SudahDicatat(sidik);
        diterbitkanOleh[sidik] = msg.sender;
        emit SertifikatDicatat(sidik, msg.sender);
    }
}
