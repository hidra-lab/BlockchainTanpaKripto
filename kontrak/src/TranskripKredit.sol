// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {RegistriIjazahV3} from "./RegistriIjazahV3.sol";

/// @title Transkrip berbentuk akar Merkle dan pengakuan kredit antarkampus (Bab 18)
/// @notice Kampus asal hanya menyimpan satu akar Merkle per transkrip. Mahasiswa membuka
///         mata kuliah yang ingin diakui beserta bukti Merkle-nya; kampus tujuan memeriksa
///         bukti itu di kontrak lalu mencatat pengakuan kredit.
contract TranskripKredit {
    struct MataKuliah {
        bytes32 garam; // angka acak per mata kuliah, agar isi daun tidak bisa ditebak
        string kode;
        string nama;
        uint8 sks;
        string nilai;
    }

    struct Transkrip {
        bytes32 akar;
        bytes32 idMahasiswa; // sha256 dari NIM dan garam, bukan NIM itu sendiri
        address kampus;
        uint16 jumlahSks;
        uint64 waktu;
    }

    RegistriIjazahV3 public immutable registri; // daftar kampus penerbit dari Bab 14
    mapping(bytes32 => Transkrip) public transkrip;
    mapping(bytes32 => mapping(bytes32 => bool)) public sudahDiakui; // idTranskrip => daun => sudah?
    mapping(bytes32 => mapping(address => uint256)) public sksDiakui; // idMahasiswa => kampus tujuan => SKS

    event TranskripDiterbitkan(
        bytes32 indexed idTranskrip, bytes32 indexed idMahasiswa, address indexed kampus, uint16 periode, bytes32 akar
    );
    event KreditDiakui(
        bytes32 indexed idTranskrip, address indexed kampusTujuan, string kodeAsal, uint8 sks, string kodeTujuan
    );

    error BukanKampus(address pemanggil);
    error TranskripSudahAda(bytes32 idTranskrip);
    error TranskripTidakAda(bytes32 idTranskrip);
    error KampusAsalSendiri();
    error BuktiTidakSah(string kode);
    error SudahDiakui(string kode);

    modifier hanyaKampus() {
        if (!registri.penerbit(msg.sender)) revert BukanKampus(msg.sender);
        _;
    }

    constructor(RegistriIjazahV3 registri_) {
        registri = registri_;
    }

    function idTranskrip(address kampus, bytes32 idMahasiswa, uint16 periode) public pure returns (bytes32) {
        return keccak256(abi.encode(kampus, idMahasiswa, periode));
    }

    /// @notice Daun Merkle satu mata kuliah. Python menghitung nilai yang sama (pendidikan/merkle.py).
    function daun(MataKuliah calldata mk) public pure returns (bytes32) {
        return sha256(abi.encode(mk.garam, mk.kode, mk.nama, mk.sks, mk.nilai));
    }

    function terbitkanTranskrip(bytes32 idMahasiswa, uint16 periode, bytes32 akar, uint16 jumlahSks)
        external
        hanyaKampus
        returns (bytes32 id)
    {
        id = idTranskrip(msg.sender, idMahasiswa, periode);
        if (transkrip[id].waktu != 0) revert TranskripSudahAda(id);
        transkrip[id] = Transkrip({
            akar: akar,
            idMahasiswa: idMahasiswa,
            kampus: msg.sender,
            jumlahSks: jumlahSks,
            waktu: uint64(block.timestamp)
        });
        emit TranskripDiterbitkan(id, idMahasiswa, msg.sender, periode, akar);
    }

    function verifikasiMataKuliah(bytes32 id, MataKuliah calldata mk, bytes32[] calldata bukti)
        public
        view
        returns (bool)
    {
        Transkrip storage t = transkrip[id];
        return t.waktu != 0 && _akarDari(daun(mk), bukti) == t.akar;
    }

    function akuiKredit(bytes32 id, MataKuliah calldata mk, bytes32[] calldata bukti, string calldata kodeTujuan)
        external
        hanyaKampus
    {
        Transkrip storage t = transkrip[id];
        if (t.waktu == 0) revert TranskripTidakAda(id);
        if (t.kampus == msg.sender) revert KampusAsalSendiri();
        bytes32 d = daun(mk);
        if (_akarDari(d, bukti) != t.akar) revert BuktiTidakSah(mk.kode);
        if (sudahDiakui[id][d]) revert SudahDiakui(mk.kode);
        sudahDiakui[id][d] = true;
        sksDiakui[t.idMahasiswa][msg.sender] += mk.sks;
        emit KreditDiakui(id, msg.sender, mk.kode, mk.sks, kodeTujuan);
    }

    /// @dev Pasangan diurutkan dulu sebelum di-hash, jadi bukti tidak perlu menyimpan arah kiri/kanan.
    function _akarDari(bytes32 simpul, bytes32[] calldata bukti) private pure returns (bytes32) {
        for (uint256 i = 0; i < bukti.length; ++i) {
            bytes32 b = bukti[i];
            simpul = simpul < b ? sha256(abi.encodePacked(simpul, b)) : sha256(abi.encodePacked(b, simpul));
        }
        return simpul;
    }
}
