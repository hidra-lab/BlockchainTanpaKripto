// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";

/// @notice Uji unit Bab 14.2 untuk RegistriIjazahV3.
contract RegistriIjazahV3Test is Test {
    RegistriIjazahV3 registri;
    bytes32 constant ANDI = 0xa3fff6f490e6a0970697fe2f987c5f490d05e0f1fd37bde8f5fd3f23e0d81541;
    address univA = makeAddr("univA");

    function setUp() public {
        registri = new RegistriIjazahV3();
        registri.aturPenerbit(univA, true);
    }

    function _daftar(uint256 n) internal pure returns (string[] memory nomor, bytes32[] memory sj) {
        nomor = new string[](n);
        sj = new bytes32[](n);
        for (uint256 i = 0; i < n; ++i) {
            nomor[i] = string.concat("UNIV-2026-", vm.toString(i + 1));
            sj[i] = keccak256(abi.encode("ijazah", i));
        }
    }

    function test_PemilikTetap() public view {
        assertEq(registri.pemilik(), address(this));
    }

    function test_SidikJariKosongDitolak() public {
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.SidikJariKosong.selector, "UNIV-2026-0001"));
        registri.terbitkan("UNIV-2026-0001", bytes32(0));
    }

    function test_TerbitkanBanyak() public {
        (string[] memory nomor, bytes32[] memory sj) = _daftar(3);
        vm.prank(univA);
        registri.terbitkanBanyak(nomor, sj);
        assertEq(registri.jumlahIjazah(), 3);
        assertTrue(registri.verifikasi("UNIV-2026-2", sj[1]));
    }

    function test_PanjangTidakSamaDitolak() public {
        (string[] memory nomor,) = _daftar(3);
        (, bytes32[] memory sj) = _daftar(2);
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.PanjangTidakSama.selector, 3, 2));
        registri.terbitkanBanyak(nomor, sj);
    }

    function test_BatchGagalTidakMenyimpanApaPun() public {
        (string[] memory nomor, bytes32[] memory sj) = _daftar(3);
        nomor[2] = nomor[0]; // nomor ganda di dalam satu batch
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.NomorSudahAda.selector, "UNIV-2026-1"));
        registri.terbitkanBanyak(nomor, sj);
        assertEq(registri.jumlahIjazah(), 0);
        assertFalse(registri.verifikasi("UNIV-2026-1", sj[0])); // ijazah pertama ikut dibatalkan
    }

    function test_TerbitkanSatuTetapBekerja() public {
        vm.prank(univA);
        registri.terbitkan("UNIV-2026-0001", ANDI);
        assertTrue(registri.verifikasi("UNIV-2026-0001", ANDI));
        assertEq(registri.jumlahIjazah(), 1);
    }

    function test_AturPenerbitHanyaPemilik() public {
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.BukanPemilik.selector, univA));
        registri.aturPenerbit(univA, false);
    }

    function test_BukanPenerbitDitolak() public {
        address penyusup = makeAddr("penyusup");
        vm.prank(penyusup);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.BukanPenerbit.selector, penyusup));
        registri.terbitkanBanyak(new string[](0), new bytes32[](0));
    }

    function test_CabutDanLihat() public {
        address univB = makeAddr("univB");
        registri.aturPenerbit(univB, true);
        vm.prank(univA);
        registri.terbitkan("UNIV-2026-0001", ANDI);

        vm.prank(univB);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.BukanPenerbitAsli.selector, "UNIV-2026-0001", univA));
        registri.cabut("UNIV-2026-0001", "salah input");

        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.NomorTidakAda.selector, "UNIV-0000"));
        registri.cabut("UNIV-0000", "-");

        vm.prank(univA);
        registri.cabut("UNIV-2026-0001", "salah input");
        RegistriIjazahV3.Ijazah memory ij = registri.lihat("UNIV-2026-0001");
        assertTrue(ij.dicabut);
        assertEq(ij.penerbit, univA);
    }
}
