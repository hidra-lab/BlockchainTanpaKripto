// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Izin akses rekam medis yang dikendalikan pasien (Bab 20)
/// @notice Isi rekam medis tidak pernah masuk ke blockchain. Kontrak hanya menyimpan sidik jari rekam,
///         izin yang diberikan pasien, dan jejak setiap akses. Penjaga kunci di luar rantai baru
///         menyerahkan kunci dekripsi setelah akses tercatat di kontrak ini.
contract IzinRekamMedis {
    uint8 public constant UMUM = 1;
    uint8 public constant LAB = 2;
    uint8 public constant IMUNISASI = 4;

    struct Faskes {
        string nama;
        bool aktif;
        bool layananDarurat; // boleh membuka rekam tanpa izin dalam keadaan darurat, dengan alasan tercatat
    }

    struct Izin {
        uint8 kategori; // gabungan bit UMUM, LAB, IMUNISASI
        uint64 sampai; // izin berlaku sampai waktu ini
        bool tulis; // boleh menambah rekam baru
    }

    struct Rekam {
        address pasien;
        address pembuat;
        uint8 kategori;
        bytes32 sidikJari; // SHA-256 isi rekam (yang berisi garam acak)
        uint64 waktu;
    }

    address public immutable pemilik;
    mapping(address => Faskes) public faskes;
    mapping(address => mapping(address => Izin)) public izin; // pasien => faskes => izin
    Rekam[] public rekam;

    event IzinDiberikan(address indexed pasien, address indexed faskes, uint8 kategori, uint64 sampai, bool tulis);
    event IzinDicabut(address indexed pasien, address indexed faskes);
    event RekamDitambahkan(uint256 indexed id, address indexed pasien, address indexed pembuat, uint8 kategori);
    event Diakses(uint256 indexed id, address indexed pasien, address indexed faskes);
    event AksesDarurat(uint256 indexed id, address indexed pasien, address indexed faskes, string alasan);

    error BukanPemilik();
    error BukanFaskes(address akun);
    error KategoriTidakSah(uint8 kategori);
    error TanpaIzin(address faskes, uint8 kategori);
    error RekamTidakAda(uint256 id);
    error BukanLayananDarurat(address faskes);
    error AlasanKosong();

    modifier hanyaFaskes() {
        if (!faskes[msg.sender].aktif) revert BukanFaskes(msg.sender);
        _;
    }

    constructor() {
        pemilik = msg.sender;
    }

    function daftarFaskes(address akun, string calldata nama, bool layananDarurat) external {
        if (msg.sender != pemilik) revert BukanPemilik();
        faskes[akun] = Faskes({nama: nama, aktif: true, layananDarurat: layananDarurat});
    }

    /// @notice Dipanggil oleh pasien sendiri. Izin baru menggantikan izin lama untuk faskes yang sama.
    function beriIzin(address untuk, uint8 kategori, uint64 sampai, bool tulis) external {
        if (!faskes[untuk].aktif) revert BukanFaskes(untuk);
        if (kategori == 0 || kategori > 7) revert KategoriTidakSah(kategori);
        izin[msg.sender][untuk] = Izin({kategori: kategori, sampai: sampai, tulis: tulis});
        emit IzinDiberikan(msg.sender, untuk, kategori, sampai, tulis);
    }

    function cabutIzin(address dari) external {
        delete izin[msg.sender][dari];
        emit IzinDicabut(msg.sender, dari);
    }

    function bolehAkses(address pasien, address oleh, uint8 kategori) public view returns (bool) {
        Izin storage i = izin[pasien][oleh];
        return faskes[oleh].aktif && i.sampai >= block.timestamp && (i.kategori & kategori) == kategori;
    }

    function tambahRekam(address pasien, uint8 kategori, bytes32 sidikJari) external hanyaFaskes returns (uint256 id) {
        if (kategori != UMUM && kategori != LAB && kategori != IMUNISASI) revert KategoriTidakSah(kategori);
        if (!bolehAkses(pasien, msg.sender, kategori) || !izin[pasien][msg.sender].tulis) {
            revert TanpaIzin(msg.sender, kategori);
        }
        id = rekam.length;
        rekam.push(
            Rekam({
                pasien: pasien,
                pembuat: msg.sender,
                kategori: kategori,
                sidikJari: sidikJari,
                waktu: uint64(block.timestamp)
            })
        );
        emit RekamDitambahkan(id, pasien, msg.sender, kategori);
    }

    /// @notice Mencatat akses lebih dulu. Transaksi ini yang ditunjukkan faskes kepada penjaga kunci.
    function bukaRekam(uint256 id) external hanyaFaskes {
        if (id >= rekam.length) revert RekamTidakAda(id);
        Rekam storage r = rekam[id];
        if (!bolehAkses(r.pasien, msg.sender, r.kategori)) revert TanpaIzin(msg.sender, r.kategori);
        emit Diakses(id, r.pasien, msg.sender);
    }

    /// @notice Akses darurat tanpa izin, hanya untuk faskes berlayanan darurat, dengan alasan yang tercatat permanen.
    function bukaDarurat(uint256 id, string calldata alasan) external hanyaFaskes {
        if (!faskes[msg.sender].layananDarurat) revert BukanLayananDarurat(msg.sender);
        if (bytes(alasan).length == 0) revert AlasanKosong();
        if (id >= rekam.length) revert RekamTidakAda(id);
        emit AksesDarurat(id, rekam[id].pasien, msg.sender, alasan);
    }

    function jumlahRekam() external view returns (uint256) {
        return rekam.length;
    }
}
