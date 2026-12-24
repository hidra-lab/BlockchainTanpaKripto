// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Registri ijazah versi ketiga: penerbitan massal dan hemat gas (Bab 14)
contract RegistriIjazahV3 {
    struct Ijazah {
        bytes32 sidikJari;
        address penerbit;
        uint64 waktuTerbit;
        bool dicabut;
    }

    address public immutable pemilik; // ditetapkan sekali saat deploy, disimpan di kode
    mapping(address => bool) public penerbit;
    mapping(string => Ijazah) private daftar;
    uint256 public jumlahIjazah;

    event PenerbitDiatur(address indexed akun, bool aktif);
    event IjazahDiterbitkan(string nomor, bytes32 indexed sidikJari, address indexed penerbit);
    event IjazahDicabut(string nomor, address indexed oleh, string alasan);

    error BukanPemilik(address pemanggil);
    error BukanPenerbit(address pemanggil);
    error NomorSudahAda(string nomor);
    error NomorTidakAda(string nomor);
    error BukanPenerbitAsli(string nomor, address penerbitAsli);
    error SidikJariKosong(string nomor);
    error PanjangTidakSama(uint256 jumlahNomor, uint256 jumlahSidikJari);

    modifier hanyaPemilik() {
        if (msg.sender != pemilik) revert BukanPemilik(msg.sender);
        _;
    }

    modifier hanyaPenerbit() {
        if (!penerbit[msg.sender]) revert BukanPenerbit(msg.sender);
        _;
    }

    constructor() {
        pemilik = msg.sender;
    }

    function aturPenerbit(address akun, bool aktif) external hanyaPemilik {
        penerbit[akun] = aktif;
        emit PenerbitDiatur(akun, aktif);
    }

    function terbitkan(string calldata nomor, bytes32 sidikJari) external hanyaPenerbit {
        _terbitkan(nomor, sidikJari);
        unchecked {
            jumlahIjazah += 1; // tidak mungkin melewati 2^256 - 1
        }
    }

    /// @notice Menerbitkan banyak ijazah dalam satu transaksi.
    function terbitkanBanyak(string[] calldata nomor, bytes32[] calldata sidikJari) external hanyaPenerbit {
        if (nomor.length != sidikJari.length) revert PanjangTidakSama(nomor.length, sidikJari.length);
        for (uint256 i = 0; i < nomor.length; ++i) {
            _terbitkan(nomor[i], sidikJari[i]);
        }
        unchecked {
            jumlahIjazah += nomor.length;
        }
    }

    function cabut(string calldata nomor, string calldata alasan) external hanyaPenerbit {
        Ijazah storage ij = daftar[nomor];
        if (ij.waktuTerbit == 0) revert NomorTidakAda(nomor);
        if (ij.penerbit != msg.sender) revert BukanPenerbitAsli(nomor, ij.penerbit);
        ij.dicabut = true;
        emit IjazahDicabut(nomor, msg.sender, alasan);
    }

    function verifikasi(string calldata nomor, bytes32 sidikJari) external view returns (bool) {
        Ijazah storage ij = daftar[nomor];
        return ij.waktuTerbit != 0 && !ij.dicabut && ij.sidikJari == sidikJari;
    }

    function lihat(string calldata nomor) external view returns (Ijazah memory) {
        return daftar[nomor];
    }

    function _terbitkan(string calldata nomor, bytes32 sidikJari) private {
        if (sidikJari == bytes32(0)) revert SidikJariKosong(nomor);
        Ijazah storage ij = daftar[nomor];
        if (ij.waktuTerbit != 0) revert NomorSudahAda(nomor);
        ij.sidikJari = sidikJari;
        ij.penerbit = msg.sender;
        ij.waktuTerbit = uint64(block.timestamp);
        emit IjazahDiterbitkan(nomor, sidikJari, msg.sender);
    }
}
