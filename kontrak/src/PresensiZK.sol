// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Presensi dengan bukti tanpa pengetahuan Schnorr (Bab 23.3)
/// @notice Mahasiswa membuktikan bahwa ia memegang rahasia x untuk kunci publik y = G^x mod P yang terdaftar,
///         tanpa mengirim x. Bukti dibuat non-interaktif dengan heuristik Fiat-Shamir: tantangan dihitung dari
///         hash (y, t, sesi, pengirim), sehingga bukti tidak bisa disalin untuk sesi atau pengirim lain.
contract PresensiZK {
    uint256 public constant P = 2 ** 255 - 46545; // bilangan prima aman: Q = (P - 1) / 2 juga prima
    uint256 public constant Q = (P - 1) / 2;
    uint256 public constant G = 4; // pembangkit subgrup berorde Q

    address public immutable kampus;
    mapping(uint256 => bool) public terdaftar; // kunci publik y
    mapping(bytes32 => bool) public sudahHadir; // keccak256(y, sesi)

    event KunciDidaftarkan(uint256 y);
    event Hadir(uint256 indexed y, string sesi, address pengirim);

    error BukanKampus();
    error KunciTidakSah(uint256 y);
    error KunciTidakTerdaftar(uint256 y);
    error SudahHadir(uint256 y, string sesi);
    error BuktiTidakSah();

    constructor() {
        kampus = msg.sender;
    }

    function daftarKunci(uint256 y) external {
        if (msg.sender != kampus) revert BukanKampus();
        if (y <= 1 || y >= P || _modexp(y, Q, P) != 1) revert KunciTidakSah(y); // y harus di subgrup berorde Q
        terdaftar[y] = true;
        emit KunciDidaftarkan(y);
    }

    function tantangan(uint256 y, uint256 t, string calldata sesi, address pengirim) public pure returns (uint256) {
        return uint256(keccak256(abi.encode(y, t, sesi, pengirim))) % Q;
    }

    /// @notice Memeriksa G^s == t * y^c (mod P). Bila benar, pengirim pasti tahu x (kecuali dengan peluang sangat kecil).
    function hadir(uint256 y, uint256 t, uint256 s, string calldata sesi) external {
        if (!terdaftar[y]) revert KunciTidakTerdaftar(y);
        bytes32 kunci = keccak256(abi.encode(y, sesi));
        if (sudahHadir[kunci]) revert SudahHadir(y, sesi);
        if (t == 0 || t >= P) revert BuktiTidakSah();
        uint256 c = tantangan(y, t, sesi, msg.sender);
        if (_modexp(G, s, P) != mulmod(t, _modexp(y, c, P), P)) revert BuktiTidakSah();
        sudahHadir[kunci] = true;
        emit Hadir(y, sesi, msg.sender);
    }

    /// @dev Perpangkatan modular memakai precompile 0x05 (EIP-198).
    function _modexp(uint256 basis, uint256 pangkat, uint256 modulus) internal view returns (uint256) {
        (bool berhasil, bytes memory hasil) =
            address(5).staticcall(abi.encode(uint256(32), uint256(32), uint256(32), basis, pangkat, modulus));
        require(berhasil, "modexp gagal");
        return abi.decode(hasil, (uint256));
    }
}
