// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Pemungutan suara commit-reveal untuk organisasi kecil (Bab 21)
/// @notice SENGAJA SEDERHANA untuk memperlihatkan peluang dan risiko e-voting di blockchain.
///         Suara disembunyikan saat pemungutan, tetapi setelah dibuka setiap suara terkait dengan alamat
///         pemilihnya, dan pemilih bisa membuktikan pilihannya kepada orang lain. Jangan dipakai untuk pemilu.
contract PemungutanSuara {
    address public immutable panitia;
    uint8 public jumlahKandidat;
    uint64 public batasMemilih;
    uint64 public batasMembuka;
    mapping(address => bool) public terdaftar;
    mapping(address => bytes32) public komitmen;
    mapping(address => bool) public sudahDibuka;
    mapping(uint8 => uint256) public perolehan;

    event PemilihDidaftarkan(address indexed pemilih);
    event SuaraMasuk(address indexed pemilih);
    event SuaraDibuka(address indexed pemilih, uint8 kandidat);

    error BukanPanitia();
    error SudahDimulai();
    error BukanPemilih(address akun);
    error DiLuarJadwal(uint64 sekarang);
    error SudahMemilih();
    error KomitmenTidakCocok();
    error KandidatTidakAda(uint8 kandidat);

    constructor() {
        panitia = msg.sender;
    }

    function mulai(uint8 kandidat, address[] calldata pemilih, uint64 lamaMemilih, uint64 lamaMembuka) external {
        if (msg.sender != panitia) revert BukanPanitia();
        if (jumlahKandidat != 0) revert SudahDimulai();
        jumlahKandidat = kandidat;
        batasMemilih = uint64(block.timestamp) + lamaMemilih;
        batasMembuka = batasMemilih + lamaMembuka;
        for (uint256 i = 0; i < pemilih.length; ++i) {
            terdaftar[pemilih[i]] = true;
            emit PemilihDidaftarkan(pemilih[i]);
        }
    }

    /// @notice komitmen = keccak256(abi.encode(kandidat, garam, pemilih))
    function pilih(bytes32 komitmen_) external {
        if (!terdaftar[msg.sender]) revert BukanPemilih(msg.sender);
        if (block.timestamp > batasMemilih) revert DiLuarJadwal(uint64(block.timestamp));
        if (komitmen[msg.sender] != bytes32(0)) revert SudahMemilih();
        komitmen[msg.sender] = komitmen_;
        emit SuaraMasuk(msg.sender);
    }

    function buka(uint8 kandidat, bytes32 garam) external {
        if (block.timestamp <= batasMemilih || block.timestamp > batasMembuka) {
            revert DiLuarJadwal(uint64(block.timestamp));
        }
        if (sudahDibuka[msg.sender] || keccak256(abi.encode(kandidat, garam, msg.sender)) != komitmen[msg.sender]) {
            revert KomitmenTidakCocok();
        }
        if (kandidat == 0 || kandidat > jumlahKandidat) revert KandidatTidakAda(kandidat);
        sudahDibuka[msg.sender] = true;
        perolehan[kandidat] += 1;
        emit SuaraDibuka(msg.sender, kandidat);
    }
}
