// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {VoucherPelatihan} from "../src/VoucherPelatihan.sol";
import {VoucherPelatihanAman} from "../src/VoucherPelatihanAman.sol";
import {PenyerangVoucher} from "../src/PenyerangVoucher.sol";

/// @notice Uji Bab 22.1: serangan reentrancy berhasil pada versi rentan dan gagal pada versi aman.
contract ReentrancyTest is Test {
    address ani = makeAddr("ani");

    function test_VersiRentanTerkuras() public {
        VoucherPelatihan v = new VoucherPelatihan(10);
        PenyerangVoucher p = new PenyerangVoucher(address(v));
        v.daftarAlumni(address(p));
        v.daftarAlumni(ani);
        p.serang();
        assertEq(v.jumlahVoucher(address(p)), 10, "satu alumni mendapat seluruh kuota");
        assertEq(v.sisa(), 0);
        vm.prank(ani);
        vm.expectRevert(VoucherPelatihan.KuotaHabis.selector);
        v.klaim();
    }

    function test_VersiAmanHanyaSatu() public {
        VoucherPelatihanAman v = new VoucherPelatihanAman(10);
        PenyerangVoucher p = new PenyerangVoucher(address(v));
        v.daftarAlumni(address(p));
        v.daftarAlumni(ani);
        p.serang();
        assertEq(v.jumlahVoucher(address(p)), 1);
        assertEq(p.kaliMasuk(), 1, "panggilan bersarang ditolak dan tidak masuk lagi");
        vm.prank(ani);
        v.klaim();
        assertEq(v.sisa(), 8);
    }

    function test_KlaimKeduaDitolak() public {
        VoucherPelatihanAman v = new VoucherPelatihanAman(10);
        v.daftarAlumni(ani);
        vm.startPrank(ani);
        v.klaim();
        vm.expectRevert(abi.encodeWithSelector(VoucherPelatihanAman.SudahKlaim.selector, ani));
        v.klaim();
        vm.stopPrank();
    }

    function test_BukanAlumniDitolak() public {
        VoucherPelatihanAman v = new VoucherPelatihanAman(10);
        vm.prank(ani);
        vm.expectRevert(abi.encodeWithSelector(VoucherPelatihanAman.BukanAlumni.selector, ani));
        v.klaim();
    }
}
