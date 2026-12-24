// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Multisig M-dari-N untuk institusi (Bab 22.3)
/// @notice Tindakan penting (misalnya menerbitkan sertifikat) baru dijalankan setelah disetujui oleh sejumlah
///         penandatangan. Satu kunci yang bocor tidak cukup untuk bertindak atas nama institusi.
contract MultisigInstitusi {
    struct Usulan {
        address sasaran;
        bytes data;
        string keterangan;
        uint256 setuju;
        bool dijalankan;
    }

    uint256 public immutable ambang;
    address[] public penandatangan;
    mapping(address => bool) public adalahPenandatangan;
    Usulan[] public usulan;
    mapping(uint256 => mapping(address => bool)) public sudahSetuju;

    event UsulanDibuat(uint256 indexed id, address indexed pengusul, address sasaran, string keterangan);
    event Disetujui(uint256 indexed id, address indexed penandatangan, uint256 jumlah);
    event Dijalankan(uint256 indexed id);
    event PenandatanganDiganti(address indexed lama, address indexed baru);

    error BukanPenandatangan(address akun);
    error AmbangTidakSah(uint256 ambang, uint256 jumlah);
    error UsulanTidakAda(uint256 id);
    error SudahMenyetujui(uint256 id, address akun);
    error BelumCukup(uint256 ada, uint256 perlu);
    error SudahDijalankan(uint256 id);
    error GagalDijalankan(bytes alasan);
    error HanyaLewatMultisig();
    error PenandatanganGanda(address akun);

    modifier hanyaPenandatangan() {
        if (!adalahPenandatangan[msg.sender]) revert BukanPenandatangan(msg.sender);
        _;
    }

    constructor(address[] memory daftar, uint256 _ambang) {
        if (_ambang == 0 || _ambang > daftar.length) revert AmbangTidakSah(_ambang, daftar.length);
        for (uint256 i = 0; i < daftar.length; ++i) {
            if (adalahPenandatangan[daftar[i]]) revert PenandatanganGanda(daftar[i]);
            adalahPenandatangan[daftar[i]] = true;
            penandatangan.push(daftar[i]);
        }
        ambang = _ambang;
    }

    /// @notice Mengusulkan satu panggilan ke kontrak sasaran. Pengusul otomatis ikut menyetujui.
    function ajukan(address sasaran, bytes calldata data, string calldata keterangan)
        external
        hanyaPenandatangan
        returns (uint256 id)
    {
        id = usulan.length;
        usulan.push(Usulan({sasaran: sasaran, data: data, keterangan: keterangan, setuju: 0, dijalankan: false}));
        emit UsulanDibuat(id, msg.sender, sasaran, keterangan);
        setujui(id);
    }

    function setujui(uint256 id) public hanyaPenandatangan {
        if (id >= usulan.length) revert UsulanTidakAda(id);
        if (sudahSetuju[id][msg.sender]) revert SudahMenyetujui(id, msg.sender);
        sudahSetuju[id][msg.sender] = true;
        usulan[id].setuju += 1;
        emit Disetujui(id, msg.sender, usulan[id].setuju);
    }

    function jalankan(uint256 id) external hanyaPenandatangan {
        if (id >= usulan.length) revert UsulanTidakAda(id);
        Usulan storage u = usulan[id];
        if (u.dijalankan) revert SudahDijalankan(id);
        if (u.setuju < ambang) revert BelumCukup(u.setuju, ambang);
        u.dijalankan = true; // dicatat sebelum panggilan eksternal (checks-effects-interactions)
        (bool berhasil, bytes memory alasan) = u.sasaran.call(u.data);
        if (!berhasil) revert GagalDijalankan(alasan);
        emit Dijalankan(id);
    }

    /// @notice Rotasi kunci: hanya bisa dipanggil oleh multisig ini sendiri, yaitu lewat usulan yang disetujui.
    function gantiPenandatangan(address lama, address baru) external {
        if (msg.sender != address(this)) revert HanyaLewatMultisig();
        if (!adalahPenandatangan[lama]) revert BukanPenandatangan(lama);
        if (adalahPenandatangan[baru]) revert PenandatanganGanda(baru);
        for (uint256 i = 0; i < penandatangan.length; ++i) {
            if (penandatangan[i] == lama) penandatangan[i] = baru;
        }
        adalahPenandatangan[lama] = false;
        adalahPenandatangan[baru] = true;
        emit PenandatanganDiganti(lama, baru);
    }

    function jumlahUsulan() external view returns (uint256) {
        return usulan.length;
    }
}
