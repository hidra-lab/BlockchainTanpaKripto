// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Gerbang pengakuan kredit antara dua blockchain kampus (Bab 24.2)
/// @notice Kontrak yang sama dipasang di kedua rantai. Di rantai asal, kampus memancarkan pesan kredit.
///         Di rantai tujuan, pesan itu diterima bila ditandatangani paling sedikit `ambang` relayer terdaftar.
///         Tanda tangan mengikat rantai asal, gerbang asal, rantai tujuan, gerbang tujuan, nomor pesan, dan isinya,
///         sehingga pesan tidak bisa dikirim ulang, dipindah ke rantai lain, atau diubah isinya.
contract GerbangKredit {
    struct Pesan {
        uint256 chainAsal;
        address gerbangAsal;
        uint256 nonce;
        bytes32 mahasiswa;
        string kodeMK;
        uint8 sks;
        string nilai;
    }

    struct Kredit {
        uint256 chainAsal;
        string kodeMK;
        uint8 sks;
        string nilai;
    }

    address public immutable kampus;
    uint8 public immutable ambang;
    mapping(address => bool) public relayer;
    mapping(uint256 => address) public mitra; // chain id => alamat gerbang di rantai itu
    uint256 public nonceKeluar;
    mapping(bytes32 => bool) public sudahDiproses;
    mapping(bytes32 => Kredit[]) private _kredit; // mahasiswa (sidik bergaram) => kredit yang diakui
    mapping(bytes32 => uint256) public totalSks;

    event KreditDikirim(
        uint256 indexed nonce, uint256 chainTujuan, bytes32 indexed mahasiswa, string kodeMK, uint8 sks, string nilai
    );
    event KreditDiterima(bytes32 indexed id, uint256 chainAsal, uint256 nonce, bytes32 indexed mahasiswa, uint8 sks);

    error BukanKampus();
    error AmbangTidakSah();
    error MitraTidakDikenal(uint256 chainAsal, address gerbangAsal);
    error SudahDiproses(bytes32 id);
    error BukanRelayer(address penanda);
    error UrutanTandaTangan();
    error TandaTanganRusak();
    error TandaTanganKurang(uint256 sah, uint256 ambang);

    constructor(address[] memory relayer_, uint8 ambang_) {
        if (ambang_ == 0 || ambang_ > relayer_.length) revert AmbangTidakSah();
        kampus = msg.sender;
        ambang = ambang_;
        for (uint256 i = 0; i < relayer_.length; i++) {
            relayer[relayer_[i]] = true;
        }
    }

    function daftarMitra(uint256 chainId, address gerbang) external {
        if (msg.sender != kampus) revert BukanKampus();
        mitra[chainId] = gerbang;
    }

    function kirimKredit(uint256 chainTujuan, bytes32 mahasiswa, string calldata kodeMK, uint8 sks, string calldata nilai)
        external
    {
        if (msg.sender != kampus) revert BukanKampus();
        emit KreditDikirim(++nonceKeluar, chainTujuan, mahasiswa, kodeMK, sks, nilai);
    }

    /// @notice Pesan yang harus ditandatangani setiap relayer (sebelum awalan EIP-191).
    function idPesan(Pesan memory p) public view returns (bytes32) {
        return keccak256(
            abi.encode(
                p.chainAsal, p.gerbangAsal, block.chainid, address(this), p.nonce, p.mahasiswa, p.kodeMK, p.sks, p.nilai
            )
        );
    }

    function terimaKredit(Pesan calldata p, bytes[] calldata tandaTangan) external {
        if (p.gerbangAsal == address(0) || mitra[p.chainAsal] != p.gerbangAsal) {
            revert MitraTidakDikenal(p.chainAsal, p.gerbangAsal);
        }
        bytes32 id = idPesan(p);
        if (sudahDiproses[id]) revert SudahDiproses(id);
        _periksaTandaTangan(id, tandaTangan);
        sudahDiproses[id] = true;
        _kredit[p.mahasiswa].push(Kredit(p.chainAsal, p.kodeMK, p.sks, p.nilai));
        totalSks[p.mahasiswa] += p.sks;
        emit KreditDiterima(id, p.chainAsal, p.nonce, p.mahasiswa, p.sks);
    }

    function _periksaTandaTangan(bytes32 id, bytes[] calldata tandaTangan) private view {
        bytes32 h = keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", id));
        address sebelumnya = address(0);
        for (uint256 i = 0; i < tandaTangan.length; i++) {
            address penanda = _pulihkan(h, tandaTangan[i]);
            if (!relayer[penanda]) revert BukanRelayer(penanda);
            if (penanda <= sebelumnya) revert UrutanTandaTangan(); // urut naik: tidak ada relayer yang dihitung dua kali
            sebelumnya = penanda;
        }
        if (tandaTangan.length < ambang) revert TandaTanganKurang(tandaTangan.length, ambang);
    }

    function kreditDiakui(bytes32 mahasiswa) external view returns (Kredit[] memory) {
        return _kredit[mahasiswa];
    }

    function _pulihkan(bytes32 h, bytes calldata sig) private pure returns (address penanda) {
        if (sig.length != 65) revert TandaTanganRusak();
        bytes32 r = bytes32(sig[0:32]);
        bytes32 s = bytes32(sig[32:64]);
        uint8 v = uint8(sig[64]);
        // Tolak s di separuh atas agar satu tanda tangan tidak punya dua bentuk yang sama-sama sah (EIP-2)
        if (uint256(s) > 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0) revert TandaTanganRusak();
        penanda = ecrecover(h, v, r, s);
        if (penanda == address(0)) revert TandaTanganRusak();
    }
}
