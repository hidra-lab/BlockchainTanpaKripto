// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {RegistriIjazahV3} from "./RegistriIjazahV3.sol";

/// @title Arsip dokumen ijazah: CID IPFS dan sidik jari berkas (Bab 16.3)
/// @notice Berkas PDF disimpan terenkripsi di IPFS (off-chain). Kontrak ini hanya menyimpan
///         alamat berkas (CID) dan SHA-256 berkas PDF asli (on-chain).
contract ArsipIjazah {
    struct Arsip {
        bytes32 sidikJariBerkas; // SHA-256 berkas PDF sebelum dienkripsi
        string cid; // alamat berkas terenkripsi di IPFS
        uint64 waktu;
    }

    RegistriIjazahV3 public immutable registri;
    mapping(string => Arsip) private arsip;

    event BerkasDiarsipkan(string nomor, bytes32 indexed sidikJariBerkas, string cid);

    error BukanPenerbitAsli(string nomor, address pemanggil);
    error CidKosong();
    error SudahDiarsipkan(string nomor);

    constructor(RegistriIjazahV3 registri_) {
        registri = registri_;
    }

    /// @notice Hanya kampus yang menerbitkan ijazah di RegistriIjazahV3 yang boleh mengarsipkan berkasnya.
    function arsipkan(string calldata nomor, bytes32 sidikJariBerkas, string calldata cid) external {
        RegistriIjazahV3.Ijazah memory ij = registri.lihat(nomor); // memanggil kontrak lain
        if (ij.waktuTerbit == 0 || ij.penerbit != msg.sender) revert BukanPenerbitAsli(nomor, msg.sender);
        if (bytes(cid).length == 0) revert CidKosong();
        if (arsip[nomor].waktu != 0) revert SudahDiarsipkan(nomor);
        arsip[nomor] = Arsip({sidikJariBerkas: sidikJariBerkas, cid: cid, waktu: uint64(block.timestamp)});
        emit BerkasDiarsipkan(nomor, sidikJariBerkas, cid);
    }

    function lihatArsip(string calldata nomor) external view returns (Arsip memory) {
        return arsip[nomor];
    }
}
