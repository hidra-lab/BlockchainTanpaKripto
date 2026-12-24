// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {Survei} from "../src/Survei.sol";

/// @notice Uji Bab 22.1: serangan Sybil pada pendaftaran terbuka, dan pertahanannya.
contract SurveiTest is Test {
    function test_SybilMenangPadaPendaftaranTerbuka() public {
        Survei s = new Survei(true);
        for (uint256 i = 1; i <= 3; ++i) {
            address jujur = address(uint160(1000 + i));
            vm.startPrank(jujur);
            s.daftar(jujur);
            s.pilih(0);
            vm.stopPrank();
        }
        for (uint256 i = 1; i <= 10; ++i) {
            address palsu = address(uint160(2000 + i)); // sepuluh alamat milik satu orang
            vm.startPrank(palsu);
            s.daftar(palsu);
            s.pilih(2);
            vm.stopPrank();
        }
        (uint256 a,, uint256 c) = s.hasil();
        assertEq(a, 3);
        assertEq(c, 10);
    }

    function test_PendaftaranTertutupMenolakAlamatBaru() public {
        Survei s = new Survei(false);
        address palsu = address(0xBEEF);
        vm.prank(palsu);
        vm.expectRevert(Survei.BukanPenyelenggara.selector);
        s.daftar(palsu);
        vm.prank(palsu);
        vm.expectRevert(abi.encodeWithSelector(Survei.BukanPeserta.selector, palsu));
        s.pilih(2);
    }

    function test_SatuAlamatSatuSuara() public {
        Survei s = new Survei(false);
        address ani = makeAddr("ani");
        s.daftar(ani);
        vm.startPrank(ani);
        s.pilih(1);
        vm.expectRevert(abi.encodeWithSelector(Survei.SudahMemilih.selector, ani));
        s.pilih(1);
        vm.stopPrank();
    }

    function test_TerbukaHanyaUntukDiriSendiri() public {
        Survei s = new Survei(true);
        vm.expectRevert(Survei.HanyaUntukDiriSendiri.selector);
        s.daftar(address(0xBEEF));
    }
}
