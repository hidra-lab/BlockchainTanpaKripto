// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {DaftarStatus} from "../src/DaftarStatus.sol";

/// @notice Uji Bab 26: daftar status per penerbit, pencabutan permanen, penangguhan yang bisa dibatalkan.
contract DaftarStatusTest is Test {
    DaftarStatus d;
    address kampus = address(0xA);
    address lain = address(0xB);

    function setUp() public {
        d = new DaftarStatus();
    }

    function test_AwalnyaSemuaAktif() public view {
        assertFalse(d.status(kampus, 0, 7));
        assertFalse(d.status(kampus, 1, 7));
    }

    function test_CabutHanyaMengubahSatuBit() public {
        vm.prank(kampus);
        d.atur(0, 300, true);
        assertTrue(d.status(kampus, 0, 300));
        assertFalse(d.status(kampus, 0, 299));
        assertFalse(d.status(kampus, 0, 301));
        assertEq(d.kata(kampus, 0, 1), uint256(1) << 44); // 300 = 256 + 44
    }

    function test_PencabutanTidakBisaDibatalkan() public {
        vm.startPrank(kampus);
        d.atur(0, 5, true);
        vm.expectRevert(abi.encodeWithSelector(DaftarStatus.PencabutanPermanen.selector, 5));
        d.atur(0, 5, false);
        vm.stopPrank();
    }

    function test_PenangguhanBisaDibatalkan() public {
        vm.startPrank(kampus);
        d.atur(1, 5, true);
        assertTrue(d.status(kampus, 1, 5));
        d.atur(1, 5, false);
        assertFalse(d.status(kampus, 1, 5));
        vm.stopPrank();
    }

    function test_PenerbitLainTidakBisaMengubahDaftarKampus() public {
        vm.prank(lain);
        d.atur(0, 5, true); // hanya mengubah daftar milik `lain` sendiri
        assertFalse(d.status(kampus, 0, 5));
        assertTrue(d.status(lain, 0, 5));
    }

    function test_TujuanTidakDikenal() public {
        vm.expectRevert(abi.encodeWithSelector(DaftarStatus.TujuanTidakDikenal.selector, 2));
        d.atur(2, 0, true);
    }

    function testFuzz_SetiapIndeksBerdiriSendiri(uint256 a, uint256 b) public {
        vm.assume(a != b);
        vm.prank(kampus);
        d.atur(1, a, true);
        assertTrue(d.status(kampus, 1, a));
        assertFalse(d.status(kampus, 1, b));
    }
}
