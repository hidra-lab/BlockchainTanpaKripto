// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Rollup optimistik sederhana untuk sidik ijazah (Bab 24.1)
/// @notice Operator mengirim banyak sidik ijazah sekaligus dalam satu batch. Kontrak hanya menyimpan hash datanya
///         dan akar Merkle yang DIKLAIM operator, tanpa menghitung ulang. Selama masa sanggah, siapa pun bisa
///         mengirim ulang data batch; kontrak lalu menghitung akarnya sendiri dan membatalkan batch bila klaimnya salah.
///         Pohon Merkle sama dengan Bab 18: sha256, pasangan diurutkan, simpul tanpa pasangan naik apa adanya.
contract RollupIjazah {
    struct Batch {
        bytes32 akar; // akar yang diklaim operator
        bytes32 hashData; // keccak256 dari seluruh daun; datanya sendiri hanya ada di data transaksi
        uint64 waktu;
        uint32 jumlah;
        bool dibatalkan;
    }

    address public immutable operator;
    uint64 public immutable masaSanggah; // detik
    Batch[] public batch;

    event BatchDiajukan(uint256 indexed id, bytes32 akar, uint32 jumlah);
    event BatchDibatalkan(uint256 indexed id, address penyanggah, bytes32 akarSebenarnya);

    error BukanOperator();
    error BatchKosong();
    error DataTidakCocok();
    error MasaSanggahLewat(uint256 id);
    error KlaimBenar(uint256 id);
    error SudahDibatalkan(uint256 id);

    constructor(uint64 masaSanggah_) {
        operator = msg.sender;
        masaSanggah = masaSanggah_;
    }

    /// @param daun sidik ijazah; sengaja dikirim sebagai calldata agar tersedia bagi siapa pun yang ingin memeriksa
    function ajukan(bytes32 akar, bytes32[] calldata daun) external returns (uint256 id) {
        if (msg.sender != operator) revert BukanOperator();
        if (daun.length == 0) revert BatchKosong();
        id = batch.length;
        batch.push(Batch(akar, keccak256(abi.encodePacked(daun)), uint64(block.timestamp), uint32(daun.length), false));
        emit BatchDiajukan(id, akar, uint32(daun.length));
    }

    /// @notice Bukti kecurangan: kirim ulang daun batch; bila akar hasil hitungan berbeda dari klaim, batch dibatalkan.
    function sanggah(uint256 id, bytes32[] calldata daun) external {
        Batch storage b = batch[id];
        if (b.dibatalkan) revert SudahDibatalkan(id);
        if (block.timestamp >= b.waktu + masaSanggah) revert MasaSanggahLewat(id);
        if (keccak256(abi.encodePacked(daun)) != b.hashData) revert DataTidakCocok();
        bytes32 sebenarnya = akarMerkle(daun);
        if (sebenarnya == b.akar) revert KlaimBenar(id);
        b.dibatalkan = true;
        emit BatchDibatalkan(id, msg.sender, sebenarnya);
    }

    function sudahFinal(uint256 id) public view returns (bool) {
        Batch storage b = batch[id];
        return !b.dibatalkan && block.timestamp >= b.waktu + masaSanggah;
    }

    function jumlahBatch() external view returns (uint256) {
        return batch.length;
    }

    /// @notice Ijazah sah bila batch-nya sudah final dan bukti Merkle-nya cocok dengan akar batch.
    function verifikasi(uint256 id, bytes32 daun, bytes32[] calldata bukti) external view returns (bool) {
        if (!sudahFinal(id)) return false;
        bytes32 simpul = daun;
        for (uint256 i = 0; i < bukti.length; i++) {
            simpul = _pasangan(simpul, bukti[i]);
        }
        return simpul == batch[id].akar;
    }

    function akarMerkle(bytes32[] memory daun) public pure returns (bytes32) {
        uint256 n = daun.length;
        while (n > 1) {
            uint256 m = 0;
            for (uint256 i = 0; i < n; i += 2) {
                daun[m++] = i + 1 < n ? _pasangan(daun[i], daun[i + 1]) : daun[i];
            }
            n = m;
        }
        return daun[0];
    }

    function _pasangan(bytes32 a, bytes32 b) private pure returns (bytes32) {
        return a < b ? sha256(abi.encodePacked(a, b)) : sha256(abi.encodePacked(b, a));
    }
}
