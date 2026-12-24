// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Catatan nilai mahasiswa yang menyimpan data pribadi di rantai - CONTOH YANG SALAH (Bab 23.1)
/// @notice Fungsi hapus() memang mengosongkan storage, tetapi data lama tetap bisa dibaca dari data transaksi,
///         dari event, dan dari state blok-blok sebelumnya. JANGAN meniru pola ini untuk data pribadi.
contract CatatanNaif {
    struct Mahasiswa {
        string nama;
        uint16 ipk100; // IPK dikali 100, misalnya 342 berarti 3,42
    }

    address public immutable kampus;
    mapping(string => Mahasiswa) public mahasiswa; // NIM => data

    event Dicatat(string nim, string nama, uint16 ipk100);
    event Dihapus(string nim);

    error BukanKampus();

    constructor() {
        kampus = msg.sender;
    }

    function catat(string calldata nim, string calldata nama, uint16 ipk100) external {
        if (msg.sender != kampus) revert BukanKampus();
        mahasiswa[nim] = Mahasiswa({nama: nama, ipk100: ipk100});
        emit Dicatat(nim, nama, ipk100);
    }

    function hapus(string calldata nim) external {
        if (msg.sender != kampus) revert BukanKampus();
        delete mahasiswa[nim];
        emit Dihapus(nim);
    }
}
