// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Registri sertifikat sederhana yang pemiliknya multisig (Bab 22.3)
contract RegistriSertifikat {
    address public immutable pemilik;
    mapping(string => bytes32) public sertifikat; // nomor => sidik jari dokumen

    event Diterbitkan(string nomor, bytes32 sidikJari);

    error BukanPemilik(address akun);
    error NomorSudahAda(string nomor);

    constructor(address _pemilik) {
        pemilik = _pemilik;
    }

    function terbitkan(string calldata nomor, bytes32 sidikJari) external {
        if (msg.sender != pemilik) revert BukanPemilik(msg.sender);
        if (sertifikat[nomor] != bytes32(0)) revert NomorSudahAda(nomor);
        sertifikat[nomor] = sidikJari;
        emit Diterbitkan(nomor, sidikJari);
    }
}
