// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Daftar status kredensial berbentuk bitstring di rantai (Bab 26)
/// @notice Gagasannya mengikuti W3C Bitstring Status List: setiap kredensial mendapat satu nomor urut, dan status
///         kredensial itu adalah satu bit. Setiap penerbit punya daftarnya sendiri, sehingga tidak ada admin pusat.
///         Pencabutan (revocation) tidak bisa dibatalkan; penangguhan (suspension) bisa dibatalkan.
///         Kontrak tidak menyimpan apa pun tentang isi kredensial atau pemegangnya.
contract DaftarStatus {
    uint8 public constant PENCABUTAN = 0;
    uint8 public constant PENANGGUHAN = 1;

    // penerbit => tujuan => nomor kata (256 bit per kata) => kata
    mapping(address => mapping(uint8 => mapping(uint256 => uint256))) private _bit;

    event StatusDiubah(address indexed penerbit, uint8 indexed tujuan, uint256 indeks, bool aktif);

    error TujuanTidakDikenal(uint8 tujuan);
    error PencabutanPermanen(uint256 indeks);

    function status(address penerbit, uint8 tujuan, uint256 indeks) public view returns (bool) {
        return (_bit[penerbit][tujuan][indeks >> 8] >> (indeks & 255)) & 1 == 1;
    }

    /// @notice Hanya penerbit sendiri yang bisa mengubah bit di daftarnya, karena kuncinya adalah msg.sender.
    function atur(uint8 tujuan, uint256 indeks, bool aktif) external {
        if (tujuan > PENANGGUHAN) revert TujuanTidakDikenal(tujuan);
        if (tujuan == PENCABUTAN && !aktif && status(msg.sender, tujuan, indeks)) revert PencabutanPermanen(indeks);
        uint256 masker = uint256(1) << (indeks & 255);
        if (aktif) {
            _bit[msg.sender][tujuan][indeks >> 8] |= masker;
        } else {
            _bit[msg.sender][tujuan][indeks >> 8] &= ~masker;
        }
        emit StatusDiubah(msg.sender, tujuan, indeks, aktif);
    }

    /// @notice Satu kata berisi 256 status sekaligus; pemeriksa bisa mengambil satu kata untuk banyak kredensial.
    function kata(address penerbit, uint8 tujuan, uint256 nomorKata) external view returns (uint256) {
        return _bit[penerbit][tujuan][nomorKata];
    }
}
