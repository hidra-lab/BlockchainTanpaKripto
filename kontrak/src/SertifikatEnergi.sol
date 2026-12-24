// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Sertifikat energi terbarukan dari laporan meter (Bab 21)
/// @notice Meter terdaftar melaporkan produksi per periode. Setiap 1.000 kWh menjadi satu sertifikat
///         bernomor unik milik pemilik pembangkit. Sertifikat bisa dialihkan, lalu dipensiunkan atas nama
///         pemakai energi. Sertifikat yang sudah dipensiunkan tidak bisa dialihkan atau diklaim lagi,
///         sehingga satu MWh tidak dihitung dua kali.
contract SertifikatEnergi {
    struct Pembangkit {
        address pemilik;
        string nama;
        uint32 periodeTerakhir; // misalnya 202610 untuk Oktober 2026
        uint64 sisaKwh; // produksi yang belum cukup untuk satu sertifikat
    }

    struct Sertifikat {
        address meter;
        uint32 periode;
        address pemegang;
        bool dipensiunkan;
        string atasNama;
    }

    uint64 public constant KWH_PER_SERTIFIKAT = 1000;
    address public immutable registri;
    mapping(address => Pembangkit) public pembangkit; // alamat meter => pembangkit
    Sertifikat[] public sertifikat;

    event ProduksiDilaporkan(address indexed meter, uint32 periode, uint64 kwh, uint256 sertifikatBaru);
    event SertifikatDialihkan(uint256 indexed id, address indexed dari, address indexed ke);
    event SertifikatDipensiunkan(uint256 indexed id, address indexed pemegang, string atasNama);

    error BukanRegistri();
    error BukanMeter(address akun);
    error PeriodeSudahDilaporkan(uint32 periode, uint32 periodeTerakhir);
    error BukanPemegang(uint256 id);
    error SudahDipensiunkan(uint256 id, string atasNama);

    constructor() {
        registri = msg.sender;
    }

    function daftarPembangkit(address meter, address pemilik, string calldata nama) external {
        if (msg.sender != registri) revert BukanRegistri();
        pembangkit[meter] = Pembangkit({pemilik: pemilik, nama: nama, periodeTerakhir: 0, sisaKwh: 0});
    }

    /// @notice Dikirim oleh meter sendiri; kunci privat meter berada di dalam perangkat meter.
    function laporProduksi(uint32 periode, uint64 kwh) external {
        Pembangkit storage p = pembangkit[msg.sender];
        if (p.pemilik == address(0)) revert BukanMeter(msg.sender);
        if (periode <= p.periodeTerakhir) revert PeriodeSudahDilaporkan(periode, p.periodeTerakhir);
        p.periodeTerakhir = periode;
        uint64 total = p.sisaKwh + kwh;
        uint256 baru = total / KWH_PER_SERTIFIKAT;
        p.sisaKwh = total % KWH_PER_SERTIFIKAT;
        for (uint256 i = 0; i < baru; ++i) {
            sertifikat.push(
                Sertifikat({
                    meter: msg.sender, periode: periode, pemegang: p.pemilik, dipensiunkan: false, atasNama: ""
                })
            );
        }
        emit ProduksiDilaporkan(msg.sender, periode, kwh, baru);
    }

    function alihkan(uint256 id, address ke) external {
        Sertifikat storage s = sertifikat[id];
        if (s.pemegang != msg.sender) revert BukanPemegang(id);
        if (s.dipensiunkan) revert SudahDipensiunkan(id, s.atasNama);
        s.pemegang = ke;
        emit SertifikatDialihkan(id, msg.sender, ke);
    }

    function pensiunkan(uint256 id, string calldata atasNama) external {
        Sertifikat storage s = sertifikat[id];
        if (s.pemegang != msg.sender) revert BukanPemegang(id);
        if (s.dipensiunkan) revert SudahDipensiunkan(id, s.atasNama);
        s.dipensiunkan = true;
        s.atasNama = atasNama;
        emit SertifikatDipensiunkan(id, msg.sender, atasNama);
    }

    function jumlahSertifikat() external view returns (uint256) {
        return sertifikat.length;
    }
}
