// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";
import {ArsipIjazah} from "../src/ArsipIjazah.sol";

/// @notice Uji Bab 16.3: arsip CID dan sidik jari berkas, terhubung ke RegistriIjazahV3.
contract ArsipIjazahTest is Test {
    RegistriIjazahV3 registri;
    ArsipIjazah arsip;
    address univA = makeAddr("univA");
    address univB = makeAddr("univB");
    bytes32 constant SJ_DATA = keccak256("data ijazah");
    bytes32 constant SJ_PDF = keccak256("berkas pdf");
    string constant CID = "bafkreigh2akiscaildcqabsyg3dfr6chu3fgpregiymsck7e7aqa4s52zy";

    function setUp() public {
        registri = new RegistriIjazahV3();
        registri.aturPenerbit(univA, true);
        registri.aturPenerbit(univB, true);
        arsip = new ArsipIjazah(registri);
        vm.prank(univA);
        registri.terbitkan("UNIV-2026-0001", SJ_DATA);
    }

    function test_ArsipkanOlehPenerbitAsli() public {
        vm.prank(univA);
        arsip.arsipkan("UNIV-2026-0001", SJ_PDF, CID);
        ArsipIjazah.Arsip memory a = arsip.lihatArsip("UNIV-2026-0001");
        assertEq(a.sidikJariBerkas, SJ_PDF);
        assertEq(a.cid, CID);
        assertGt(a.waktu, 0);
    }

    function test_PenerbitLainDitolak() public {
        vm.prank(univB);
        vm.expectRevert(abi.encodeWithSelector(ArsipIjazah.BukanPenerbitAsli.selector, "UNIV-2026-0001", univB));
        arsip.arsipkan("UNIV-2026-0001", SJ_PDF, CID);
    }

    function test_NomorBelumTerbitDitolak() public {
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(ArsipIjazah.BukanPenerbitAsli.selector, "UNIV-2026-9999", univA));
        arsip.arsipkan("UNIV-2026-9999", SJ_PDF, CID);
    }

    function test_CidKosongDitolak() public {
        vm.prank(univA);
        vm.expectRevert(ArsipIjazah.CidKosong.selector);
        arsip.arsipkan("UNIV-2026-0001", SJ_PDF, "");
    }

    function test_TidakBolehDiarsipkanDuaKali() public {
        vm.startPrank(univA);
        arsip.arsipkan("UNIV-2026-0001", SJ_PDF, CID);
        vm.expectRevert(abi.encodeWithSelector(ArsipIjazah.SudahDiarsipkan.selector, "UNIV-2026-0001"));
        arsip.arsipkan("UNIV-2026-0001", SJ_PDF, CID);
        vm.stopPrank();
    }
}
