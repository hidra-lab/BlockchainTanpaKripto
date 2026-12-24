// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {PemungutanSuara} from "../src/PemungutanSuara.sol";

/// @notice Uji Bab 21.5: commit-reveal, pemilih terdaftar, dan penghitungan.
contract PemungutanSuaraTest is Test {
    PemungutanSuara ps;
    address a = makeAddr("a");
    address b = makeAddr("b");
    address luar = makeAddr("luar");
    bytes32 constant GARAM = bytes32(uint256(42));

    function setUp() public {
        ps = new PemungutanSuara();
        address[] memory daftar = new address[](2);
        daftar[0] = a;
        daftar[1] = b;
        ps.mulai(3, daftar, 1 days, 1 days);
    }

    function _pilih(address siapa, uint8 kandidat) internal {
        bytes32 k = keccak256(abi.encode(kandidat, GARAM, siapa));
        vm.prank(siapa);
        ps.pilih(k);
    }

    function test_SuaraDihitungSetelahDibuka() public {
        _pilih(a, 2);
        _pilih(b, 2);
        assertEq(ps.perolehan(2), 0);
        vm.warp(block.timestamp + 1 days + 1);
        vm.prank(a);
        ps.buka(2, GARAM);
        vm.prank(b);
        ps.buka(2, GARAM);
        assertEq(ps.perolehan(2), 2);
    }

    function test_BukanPemilihDitolak() public {
        vm.prank(luar);
        vm.expectRevert(abi.encodeWithSelector(PemungutanSuara.BukanPemilih.selector, luar));
        ps.pilih(keccak256("x"));
    }

    function test_TidakBisaMemilihDuaKaliAtauMembukaDuaKali() public {
        _pilih(a, 1);
        vm.prank(a);
        vm.expectRevert(PemungutanSuara.SudahMemilih.selector);
        ps.pilih(keccak256("lagi"));
        vm.warp(block.timestamp + 1 days + 1);
        vm.startPrank(a);
        ps.buka(1, GARAM);
        vm.expectRevert(PemungutanSuara.KomitmenTidakCocok.selector);
        ps.buka(1, GARAM);
        vm.stopPrank();
    }

    function test_SuaraYangTidakDibukaTidakTerhitung() public {
        _pilih(a, 3);
        vm.warp(block.timestamp + 2 days + 1);
        vm.prank(a);
        vm.expectPartialRevert(PemungutanSuara.DiLuarJadwal.selector);
        ps.buka(3, GARAM);
        assertEq(ps.perolehan(3), 0);
    }
}
