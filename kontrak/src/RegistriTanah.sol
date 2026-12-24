// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Registri bidang tanah dengan peralihan tiga pihak (Bab 21)
/// @notice Kantor pertanahan mendaftarkan bidang. Peralihan hak butuh tiga langkah: pemegang mengajukan,
///         pembeli menerima, kantor mengesahkan. Bidang yang sedang bersengketa bisa diblokir.
///         Dokumen (sertipikat, akta) tetap di luar rantai; yang dicatat hanya sidik jarinya.
contract RegistriTanah {
    struct Bidang {
        address pemegang;
        uint64 luasM2;
        bytes32 sidikDokumen; // sidik jari dokumen hak yang berlaku sekarang
        bool diblokir;
        address calonPembeli;
        bytes32 sidikAkta; // sidik jari akta peralihan yang sedang diajukan
        bool diterima;
    }

    address public immutable kantor;
    mapping(string => Bidang) private _bidang;

    event BidangDidaftarkan(string nib, address indexed pemegang, uint64 luasM2, bytes32 sidikDokumen);
    event PeralihanDiajukan(string nib, address indexed dari, address indexed ke, bytes32 sidikAkta);
    event PeralihanDiterima(string nib, address indexed ke);
    event HakBeralih(string nib, address indexed dari, address indexed ke, bytes32 sidikAkta);
    event Diblokir(string nib, bytes32 sidikAlasan);
    event BlokirDibuka(string nib);

    error BukanKantor();
    error BidangSudahAda(string nib);
    error BidangTidakAda(string nib);
    error BukanPemegang(string nib);
    error BukanCalonPembeli(string nib);
    error SedangDiblokir(string nib);
    error BelumDiterima(string nib);
    error TidakAdaPengajuan(string nib);

    modifier hanyaKantor() {
        if (msg.sender != kantor) revert BukanKantor();
        _;
    }

    constructor() {
        kantor = msg.sender;
    }

    function bidang(string calldata nib) public view returns (Bidang memory b) {
        b = _bidang[nib];
        if (b.pemegang == address(0)) revert BidangTidakAda(nib);
    }

    function daftarBidang(string calldata nib, address pemegang, uint64 luasM2, bytes32 sidikDokumen)
        external
        hanyaKantor
    {
        if (_bidang[nib].pemegang != address(0)) revert BidangSudahAda(nib);
        _bidang[nib].pemegang = pemegang;
        _bidang[nib].luasM2 = luasM2;
        _bidang[nib].sidikDokumen = sidikDokumen;
        emit BidangDidaftarkan(nib, pemegang, luasM2, sidikDokumen);
    }

    function ajukanPeralihan(string calldata nib, address pembeli, bytes32 sidikAkta) external {
        Bidang storage b = _bidang[nib];
        if (b.pemegang != msg.sender) revert BukanPemegang(nib);
        if (b.diblokir) revert SedangDiblokir(nib);
        b.calonPembeli = pembeli;
        b.sidikAkta = sidikAkta;
        b.diterima = false;
        emit PeralihanDiajukan(nib, msg.sender, pembeli, sidikAkta);
    }

    function terimaPeralihan(string calldata nib) external {
        Bidang storage b = _bidang[nib];
        if (b.calonPembeli == address(0)) revert TidakAdaPengajuan(nib);
        if (b.calonPembeli != msg.sender) revert BukanCalonPembeli(nib);
        b.diterima = true;
        emit PeralihanDiterima(nib, msg.sender);
    }

    function sahkanPeralihan(string calldata nib) external hanyaKantor {
        Bidang storage b = _bidang[nib];
        if (b.calonPembeli == address(0)) revert TidakAdaPengajuan(nib);
        if (b.diblokir) revert SedangDiblokir(nib);
        if (!b.diterima) revert BelumDiterima(nib);
        address dari = b.pemegang;
        b.pemegang = b.calonPembeli;
        b.sidikDokumen = b.sidikAkta;
        b.calonPembeli = address(0);
        b.sidikAkta = bytes32(0);
        b.diterima = false;
        emit HakBeralih(nib, dari, b.pemegang, b.sidikDokumen);
    }

    function blokir(string calldata nib, bytes32 sidikAlasan) external hanyaKantor {
        if (_bidang[nib].pemegang == address(0)) revert BidangTidakAda(nib);
        _bidang[nib].diblokir = true;
        emit Diblokir(nib, sidikAlasan);
    }

    function bukaBlokir(string calldata nib) external hanyaKantor {
        _bidang[nib].diblokir = false;
        emit BlokirDibuka(nib);
    }
}
