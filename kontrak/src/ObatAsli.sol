// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Verifikasi keaslian kemasan obat dan vaksin dengan nomor seri (Bab 20)
/// @notice Produsen mendaftarkan sidik jari nomor seri setiap kemasan. Apotek menandai kemasan saat
///         diserahkan kepada pasien. Nomor seri yang sama tidak bisa diserahkan dua kali, sehingga
///         kemasan palsu yang menyalin label kemasan asli akan terdeteksi.
contract ObatAsli {
    enum Peran {
        Tidak,
        Produsen,
        Apotek
    }

    enum Status {
        TidakTerdaftar,
        Beredar,
        Diserahkan
    }

    struct Batch {
        address produsen;
        string nama;
        uint64 kedaluwarsa;
        bool ditarik;
    }

    struct Kemasan {
        bytes32 batch;
        Status status;
        address apotek;
        uint64 waktuDiserahkan;
    }

    address public immutable pemilik;
    mapping(address => Peran) public peran;
    mapping(bytes32 => Batch) public batch;
    mapping(bytes32 => Kemasan) public kemasan; // sidik jari nomor seri => kemasan

    event BatchDidaftarkan(bytes32 indexed batch, string nama, uint64 kedaluwarsa, uint256 jumlah);
    event Diserahkan(bytes32 indexed seri, bytes32 indexed batch, address indexed apotek);
    event BatchDitarik(bytes32 indexed batch);

    error BukanPemilik();
    error PeranSalah(Peran dibutuhkan);
    error BatchSudahAda(bytes32 batch);
    error SeriSudahAda(bytes32 seri);
    error SeriTidakTerdaftar(bytes32 seri);
    error SudahDiserahkan(bytes32 seri, address apotek, uint64 waktu);
    error Kedaluwarsa(uint64 kedaluwarsa);
    error BatchDitarikKembali(bytes32 batch);
    error BukanProdusenBatch();

    modifier sebagai(Peran p) {
        if (peran[msg.sender] != p) revert PeranSalah(p);
        _;
    }

    constructor() {
        pemilik = msg.sender;
    }

    function aturPeran(address akun, Peran p) external {
        if (msg.sender != pemilik) revert BukanPemilik();
        peran[akun] = p;
    }

    function daftarBatch(bytes32 idBatch, string calldata nama, uint64 kedaluwarsa, bytes32[] calldata seri)
        external
        sebagai(Peran.Produsen)
    {
        if (batch[idBatch].produsen != address(0)) revert BatchSudahAda(idBatch);
        batch[idBatch] = Batch({produsen: msg.sender, nama: nama, kedaluwarsa: kedaluwarsa, ditarik: false});
        for (uint256 i = 0; i < seri.length; ++i) {
            if (kemasan[seri[i]].status != Status.TidakTerdaftar) revert SeriSudahAda(seri[i]);
            kemasan[seri[i]] = Kemasan({batch: idBatch, status: Status.Beredar, apotek: address(0), waktuDiserahkan: 0});
        }
        emit BatchDidaftarkan(idBatch, nama, kedaluwarsa, seri.length);
    }

    function serahkan(bytes32 seri) external sebagai(Peran.Apotek) {
        Kemasan storage k = kemasan[seri];
        if (k.status == Status.TidakTerdaftar) revert SeriTidakTerdaftar(seri);
        if (k.status == Status.Diserahkan) revert SudahDiserahkan(seri, k.apotek, k.waktuDiserahkan);
        Batch storage b = batch[k.batch];
        if (b.ditarik) revert BatchDitarikKembali(k.batch);
        if (block.timestamp > b.kedaluwarsa) revert Kedaluwarsa(b.kedaluwarsa);
        k.status = Status.Diserahkan;
        k.apotek = msg.sender;
        k.waktuDiserahkan = uint64(block.timestamp);
        emit Diserahkan(seri, k.batch, msg.sender);
    }

    function tarikBatch(bytes32 idBatch) external {
        if (batch[idBatch].produsen != msg.sender) revert BukanProdusenBatch();
        batch[idBatch].ditarik = true;
        emit BatchDitarik(idBatch);
    }
}
