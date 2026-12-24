// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IVoucher, IPenerimaVoucher} from "./VoucherPelatihan.sol";

/// @title Voucher pelatihan alumni - VERSI AMAN (Bab 22.1)
/// @notice Dua lapis pertahanan: urutan checks-effects-interactions dan kunci reentrancy (mutex).
contract VoucherPelatihanAman is IVoucher {
    address public immutable kampus;
    uint256 public sisa;
    mapping(address => bool) public alumni;
    mapping(address => bool) public sudahKlaim;
    mapping(address => uint256) public jumlahVoucher;
    bool private terkunci;

    event VoucherDiklaim(address indexed alumni, uint256 nomor);

    error BukanKampus();
    error BukanAlumni(address akun);
    error SudahKlaim(address akun);
    error KuotaHabis();
    error PanggilanBersarang();

    modifier tanpaReentrancy() {
        if (terkunci) revert PanggilanBersarang();
        terkunci = true;
        _;
        terkunci = false;
    }

    constructor(uint256 kuota) {
        kampus = msg.sender;
        sisa = kuota;
    }

    function daftarAlumni(address akun) external {
        if (msg.sender != kampus) revert BukanKampus();
        alumni[akun] = true;
    }

    function klaim() external tanpaReentrancy {
        // 1. CHECKS: semua syarat diperiksa lebih dulu
        if (!alumni[msg.sender]) revert BukanAlumni(msg.sender);
        if (sudahKlaim[msg.sender]) revert SudahKlaim(msg.sender);
        if (sisa == 0) revert KuotaHabis();
        // 2. EFFECTS: semua perubahan state dicatat sebelum memanggil pihak luar
        uint256 nomor = sisa;
        sisa -= 1;
        jumlahVoucher[msg.sender] += 1;
        sudahKlaim[msg.sender] = true;
        emit VoucherDiklaim(msg.sender, nomor);
        // 3. INTERACTIONS: panggilan eksternal paling akhir
        if (msg.sender.code.length > 0) {
            IPenerimaVoucher(msg.sender).voucherDiterima(nomor);
        }
    }
}
