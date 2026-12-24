// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {BuktiKarya} from "../src/BuktiKarya.sol";

/// @notice Uji Bab 21.3: pencatatan pertama menang dan lisensi berbatas waktu.
contract BuktiKaryaTest is Test {
    BuktiKarya bk;
    address dewi = makeAddr("dewi");
    address eko = makeAddr("eko");
    bytes32 constant LAGU = keccak256("berkas lagu");

    function setUp() public {
        bk = new BuktiKarya();
        vm.prank(dewi);
        bk.catat(LAGU, "Senja di Pelabuhan");
    }

    function test_PencatatanKeduaDitolak() public {
        vm.prank(eko);
        vm.expectRevert(abi.encodeWithSelector(BuktiKarya.SudahDicatat.selector, LAGU, dewi, uint64(block.timestamp)));
        bk.catat(LAGU, "Lagu Saya");
    }

    function test_LisensiBerakhir() public {
        vm.prank(dewi);
        bk.beriLisensi(LAGU, eko, uint64(block.timestamp + 30 days));
        assertTrue(bk.punyaLisensi(LAGU, eko));
        vm.warp(block.timestamp + 31 days);
        assertFalse(bk.punyaLisensi(LAGU, eko));
        assertTrue(bk.punyaLisensi(LAGU, dewi));
    }

    function test_HanyaPencatatYangMemberiLisensi() public {
        vm.prank(eko);
        vm.expectRevert(abi.encodeWithSelector(BuktiKarya.BukanPencatat.selector, LAGU));
        bk.beriLisensi(LAGU, eko, uint64(block.timestamp + 30 days));
    }
}
