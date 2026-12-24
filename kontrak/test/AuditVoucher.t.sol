// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {VoucherPelatihan} from "../src/VoucherPelatihan.sol";
import {VoucherPelatihanAman} from "../src/VoucherPelatihanAman.sol";
import {PenyerangVoucher} from "../src/PenyerangVoucher.sol";

interface IVoucherDiaudit {
    function daftarAlumni(address akun) external;
    function jumlahVoucher(address akun) external view returns (uint256);
}

/// @notice Uji properti untuk audit (Bab 22.2): "satu alumni paling banyak satu voucher", untuk kuota berapa pun.
/// Sasaran dipilih lewat variabel lingkungan AUDIT_SASARAN (aman atau rentan); bawaannya versi aman.
contract AuditVoucherTest is Test {
    function _pasang(uint256 kuota) internal returns (address) {
        string memory sasaran = vm.envOr("AUDIT_SASARAN", string("aman"));
        if (keccak256(bytes(sasaran)) == keccak256("rentan")) return address(new VoucherPelatihan(kuota));
        return address(new VoucherPelatihanAman(kuota));
    }

    function testFuzz_SatuAlumniPalingBanyakSatuVoucher(uint256 kuota) public {
        kuota = bound(kuota, 1, 50);
        address v = _pasang(kuota);
        PenyerangVoucher p = new PenyerangVoucher(v);
        IVoucherDiaudit(v).daftarAlumni(address(p));
        p.serang();
        assertLe(IVoucherDiaudit(v).jumlahVoucher(address(p)), 1, "satu alumni mendapat lebih dari satu voucher");
    }
}
