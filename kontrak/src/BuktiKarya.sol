// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Bukti keberadaan karya dan lisensinya (Bab 21)
/// @notice Mencatat sidik jari berkas karya beserta waktu pencatatannya. Pencatatan pertama yang menang:
///         sidik jari yang sama tidak bisa dicatat dua kali. Pencatat bisa memberi lisensi berbatas waktu.
///         Catatan ini bukti waktu, bukan bukti siapa pencipta sebenarnya.
contract BuktiKarya {
    struct Karya {
        address pencatat;
        uint64 waktu;
        string judul;
    }

    mapping(bytes32 => Karya) public karya;
    mapping(bytes32 => mapping(address => uint64)) public lisensiSampai;

    event KaryaDicatat(bytes32 indexed sidik, address indexed pencatat, string judul);
    event LisensiDiberikan(bytes32 indexed sidik, address indexed penerima, uint64 sampai);

    error SudahDicatat(bytes32 sidik, address pencatat, uint64 waktu);
    error KaryaTidakAda(bytes32 sidik);
    error BukanPencatat(bytes32 sidik);

    function catat(bytes32 sidik, string calldata judul) external {
        Karya storage k = karya[sidik];
        if (k.pencatat != address(0)) revert SudahDicatat(sidik, k.pencatat, k.waktu);
        karya[sidik] = Karya({pencatat: msg.sender, waktu: uint64(block.timestamp), judul: judul});
        emit KaryaDicatat(sidik, msg.sender, judul);
    }

    function beriLisensi(bytes32 sidik, address penerima, uint64 sampai) external {
        if (karya[sidik].pencatat == address(0)) revert KaryaTidakAda(sidik);
        if (karya[sidik].pencatat != msg.sender) revert BukanPencatat(sidik);
        lisensiSampai[sidik][penerima] = sampai;
        emit LisensiDiberikan(sidik, penerima, sampai);
    }

    function punyaLisensi(bytes32 sidik, address siapa) external view returns (bool) {
        return karya[sidik].pencatat == siapa || lisensiSampai[sidik][siapa] >= block.timestamp;
    }
}
