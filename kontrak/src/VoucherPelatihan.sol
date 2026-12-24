// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Antarmuka yang dipakai kedua versi kontrak voucher dan kontrak penerima.
interface IVoucher {
    function klaim() external;
    function sisa() external view returns (uint256);
}

/// @notice Dompet kontrak milik alumni boleh diberi tahu saat menerima voucher (seperti kait penerima di token).
interface IPenerimaVoucher {
    function voucherDiterima(uint256 nomor) external;
}

/// @title Voucher pelatihan alumni - VERSI RENTAN (Bab 22.1)
/// @notice Setiap alumni terdaftar boleh mengklaim satu voucher. Kontrak ini sengaja dibuat rentan reentrancy:
///         penerima diberi tahu lewat panggilan eksternal SEBELUM kontrak mencatat bahwa ia sudah mengklaim.
///         JANGAN meniru pola ini.
contract VoucherPelatihan is IVoucher {
    address public immutable kampus;
    uint256 public sisa;
    mapping(address => bool) public alumni;
    mapping(address => bool) public sudahKlaim;
    mapping(address => uint256) public jumlahVoucher;

    event VoucherDiklaim(address indexed alumni, uint256 nomor);

    error BukanKampus();
    error BukanAlumni(address akun);
    error SudahKlaim(address akun);
    error KuotaHabis();

    constructor(uint256 kuota) {
        kampus = msg.sender;
        sisa = kuota;
    }

    function daftarAlumni(address akun) external {
        if (msg.sender != kampus) revert BukanKampus();
        alumni[akun] = true;
    }

    function klaim() external {
        if (!alumni[msg.sender]) revert BukanAlumni(msg.sender);
        if (sudahKlaim[msg.sender]) revert SudahKlaim(msg.sender);
        if (sisa == 0) revert KuotaHabis();
        uint256 nomor = sisa;
        sisa -= 1;
        jumlahVoucher[msg.sender] += 1;
        if (msg.sender.code.length > 0) {
            IPenerimaVoucher(msg.sender).voucherDiterima(nomor); // INTERAKSI terlalu awal
        }
        sudahKlaim[msg.sender] = true; // EFEK terlambat: penerima sudah sempat memanggil klaim() lagi
        emit VoucherDiklaim(msg.sender, nomor);
    }
}
