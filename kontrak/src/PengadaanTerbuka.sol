// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Tender tertutup dan pembayaran termin yang terbuka untuk publik (Bab 21)
/// @notice Penyedia menyerahkan komitmen harga (harga tersembunyi) sebelum batas penawaran, lalu membukanya
///         setelah batas itu lewat. Harga terendah yang tidak melebihi HPS menang. Setiap pembayaran harus
///         didahului berita acara serah terima (BAST) yang disetujui pemeriksa, dan totalnya tidak boleh
///         melebihi nilai kontrak.
contract PengadaanTerbuka {
    struct Paket {
        string nama;
        uint256 hps; // harga perkiraan sendiri, dalam rupiah
        uint64 batasPenawaran;
        uint64 batasPembukaan;
        address pemenang;
        uint256 hargaTerendah;
        bool ditetapkan;
        uint256 dibayar;
    }

    address public immutable ppk; // pejabat pembuat komitmen
    address public immutable pemeriksa;
    mapping(uint256 => Paket) public paket;
    mapping(uint256 => mapping(address => bytes32)) public komitmen;
    mapping(uint256 => mapping(bytes32 => bool)) public bastDisetujui;

    event PaketDibuat(uint256 indexed id, string nama, uint256 hps, uint64 batasPenawaran, uint64 batasPembukaan);
    event PenawaranMasuk(uint256 indexed id, address indexed penyedia);
    event PenawaranDibuka(uint256 indexed id, address indexed penyedia, uint256 harga, bool sah);
    event PemenangDitetapkan(uint256 indexed id, address indexed pemenang, uint256 nilaiKontrak);
    event BastDisetujui(uint256 indexed id, bytes32 sidikBast);
    event Dibayar(uint256 indexed id, uint256 nilai, bytes32 sidikBast, uint256 totalDibayar);

    error BukanPpk();
    error BukanPemeriksa();
    error PaketSudahAda(uint256 id);
    error DiLuarJadwal(uint64 sekarang);
    error SudahMenawar();
    error KomitmenTidakCocok();
    error SudahDitetapkan();
    error BelumDitetapkan();
    error BastBelumDisetujui(bytes32 sidikBast);
    error MelebihiNilaiKontrak(uint256 total, uint256 nilaiKontrak);

    constructor(address pemeriksa_) {
        ppk = msg.sender;
        pemeriksa = pemeriksa_;
    }

    function buatPaket(uint256 id, string calldata nama, uint256 hps, uint64 lamaPenawaran, uint64 lamaPembukaan)
        external
    {
        if (msg.sender != ppk) revert BukanPpk();
        if (paket[id].hps != 0) revert PaketSudahAda(id);
        uint64 b1 = uint64(block.timestamp) + lamaPenawaran;
        paket[id] = Paket({
            nama: nama,
            hps: hps,
            batasPenawaran: b1,
            batasPembukaan: b1 + lamaPembukaan,
            pemenang: address(0),
            hargaTerendah: 0,
            ditetapkan: false,
            dibayar: 0
        });
        emit PaketDibuat(id, nama, hps, b1, b1 + lamaPembukaan);
    }

    /// @notice komitmen = keccak256(abi.encode(id, harga, garam, penyedia))
    function ajukanPenawaran(uint256 id, bytes32 komitmen_) external {
        if (block.timestamp > paket[id].batasPenawaran) revert DiLuarJadwal(uint64(block.timestamp));
        if (komitmen[id][msg.sender] != bytes32(0)) revert SudahMenawar();
        komitmen[id][msg.sender] = komitmen_;
        emit PenawaranMasuk(id, msg.sender);
    }

    function bukaPenawaran(uint256 id, uint256 harga, bytes32 garam) external {
        Paket storage p = paket[id];
        if (block.timestamp <= p.batasPenawaran || block.timestamp > p.batasPembukaan) {
            revert DiLuarJadwal(uint64(block.timestamp));
        }
        if (keccak256(abi.encode(id, harga, garam, msg.sender)) != komitmen[id][msg.sender]) {
            revert KomitmenTidakCocok();
        }
        delete komitmen[id][msg.sender]; // satu penawaran hanya bisa dibuka sekali
        bool sah = harga > 0 && harga <= p.hps;
        if (sah && (p.pemenang == address(0) || harga < p.hargaTerendah)) {
            p.pemenang = msg.sender;
            p.hargaTerendah = harga;
        }
        emit PenawaranDibuka(id, msg.sender, harga, sah);
    }

    function tetapkanPemenang(uint256 id) external {
        Paket storage p = paket[id];
        if (msg.sender != ppk) revert BukanPpk();
        if (block.timestamp <= p.batasPembukaan) revert DiLuarJadwal(uint64(block.timestamp));
        if (p.ditetapkan) revert SudahDitetapkan();
        p.ditetapkan = true;
        emit PemenangDitetapkan(id, p.pemenang, p.hargaTerendah);
    }

    function setujuiBast(uint256 id, bytes32 sidikBast) external {
        if (msg.sender != pemeriksa) revert BukanPemeriksa();
        if (!paket[id].ditetapkan) revert BelumDitetapkan();
        bastDisetujui[id][sidikBast] = true;
        emit BastDisetujui(id, sidikBast);
    }

    function catatPembayaran(uint256 id, uint256 nilai, bytes32 sidikBast) external {
        Paket storage p = paket[id];
        if (msg.sender != ppk) revert BukanPpk();
        if (!bastDisetujui[id][sidikBast]) revert BastBelumDisetujui(sidikBast);
        if (p.dibayar + nilai > p.hargaTerendah) revert MelebihiNilaiKontrak(p.dibayar + nilai, p.hargaTerendah);
        bastDisetujui[id][sidikBast] = false; // satu BAST untuk satu pembayaran
        p.dibayar += nilai;
        emit Dibayar(id, nilai, sidikBast, p.dibayar);
    }
}
