// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriIjazahV2} from "../src/RegistriIjazahV2.sol";

/// @notice Uji Bab 13.4: event, modifier, dan kontrol akses.
contract RegistriIjazahV2Test is Test {
    RegistriIjazahV2 registri;
    bytes32 constant ANDI = 0xa3fff6f490e6a0970697fe2f987c5f490d05e0f1fd37bde8f5fd3f23e0d81541;
    address univA = makeAddr("univA");
    address univB = makeAddr("univB");

    event PenerbitDiatur(address indexed akun, bool aktif);
    event IjazahDiterbitkan(string nomor, bytes32 indexed sidikJari, address indexed penerbit);
    event IjazahDicabut(string nomor, address indexed oleh, string alasan);

    function setUp() public {
        registri = new RegistriIjazahV2();
        registri.aturPenerbit(univA, true);
        registri.aturPenerbit(univB, true);
    }

    function test_AturPenerbitHanyaPemilik() public {
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV2.BukanPemilik.selector, univA));
        registri.aturPenerbit(univA, false);
    }

    function test_AturPenerbitMemancarkanEvent() public {
        address univC = makeAddr("univC");
        vm.expectEmit(true, false, false, true);
        emit PenerbitDiatur(univC, true);
        registri.aturPenerbit(univC, true);
        assertTrue(registri.penerbit(univC));
    }

    function test_TerbitkanMemancarkanEvent() public {
        vm.expectEmit(true, true, false, true);
        emit IjazahDiterbitkan("UNIV-2026-0001", ANDI, univA);
        vm.prank(univA);
        registri.terbitkan("UNIV-2026-0001", ANDI);
        assertTrue(registri.verifikasi("UNIV-2026-0001", ANDI));
        assertEq(registri.lihat("UNIV-2026-0001").penerbit, univA);
    }

    function test_BukanPenerbitDitolak() public {
        address penyusup = makeAddr("penyusup");
        vm.prank(penyusup);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV2.BukanPenerbit.selector, penyusup));
        registri.terbitkan("UNIV-2026-0001", ANDI);
    }

    function test_PenerbitDinonaktifkanTidakBisaMenerbitkan() public {
        registri.aturPenerbit(univB, false);
        vm.prank(univB);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV2.BukanPenerbit.selector, univB));
        registri.terbitkan("UNIV-2026-0002", ANDI);
    }

    function test_NomorGandaDitolak() public {
        vm.startPrank(univA);
        registri.terbitkan("UNIV-2026-0001", ANDI);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV2.NomorSudahAda.selector, "UNIV-2026-0001"));
        registri.terbitkan("UNIV-2026-0001", ANDI);
        vm.stopPrank();
    }

    function test_HanyaPenerbitAsliBolehMencabut() public {
        vm.prank(univA);
        registri.terbitkan("UNIV-2026-0001", ANDI);

        vm.prank(univB);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV2.BukanPenerbitAsli.selector, "UNIV-2026-0001", univA));
        registri.cabut("UNIV-2026-0001", "salah input");

        vm.expectEmit(true, false, false, true);
        emit IjazahDicabut("UNIV-2026-0001", univA, "salah input");
        vm.prank(univA);
        registri.cabut("UNIV-2026-0001", "salah input");
        assertFalse(registri.verifikasi("UNIV-2026-0001", ANDI));
    }

    function test_CabutNomorTidakAda() public {
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV2.NomorTidakAda.selector, "UNIV-0000"));
        registri.cabut("UNIV-0000", "-");
    }
}
