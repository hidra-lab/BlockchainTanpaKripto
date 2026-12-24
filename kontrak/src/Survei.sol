// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Survei satu-alamat-satu-suara (Bab 22.1, serangan Sybil)
/// @notice Bila pendaftaran terbuka, siapa pun bisa mendaftarkan alamatnya sendiri, sehingga satu orang dengan
///         banyak alamat mendapat banyak suara. Bila tertutup, hanya penyelenggara yang mendaftarkan peserta
///         setelah memeriksa identitasnya di luar rantai.
contract Survei {
    address public immutable penyelenggara;
    bool public immutable pendaftaranTerbuka;
    mapping(address => bool) public peserta;
    mapping(address => bool) public sudahMemilih;
    uint256[3] public suara;

    event PesertaDidaftarkan(address indexed peserta);
    event Memilih(address indexed peserta, uint8 opsi);

    error BukanPenyelenggara();
    error HanyaUntukDiriSendiri();
    error BukanPeserta(address akun);
    error SudahMemilih(address akun);
    error OpsiTidakAda(uint8 opsi);

    constructor(bool terbuka) {
        penyelenggara = msg.sender;
        pendaftaranTerbuka = terbuka;
    }

    function daftar(address akun) external {
        if (pendaftaranTerbuka) {
            if (akun != msg.sender) revert HanyaUntukDiriSendiri();
        } else if (msg.sender != penyelenggara) {
            revert BukanPenyelenggara();
        }
        peserta[akun] = true;
        emit PesertaDidaftarkan(akun);
    }

    function pilih(uint8 opsi) external {
        if (!peserta[msg.sender]) revert BukanPeserta(msg.sender);
        if (sudahMemilih[msg.sender]) revert SudahMemilih(msg.sender);
        if (opsi > 2) revert OpsiTidakAda(opsi);
        sudahMemilih[msg.sender] = true;
        suara[opsi] += 1;
        emit Memilih(msg.sender, opsi);
    }

    function hasil() external view returns (uint256, uint256, uint256) {
        return (suara[0], suara[1], suara[2]);
    }
}
