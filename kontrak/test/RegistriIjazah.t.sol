// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriIjazah} from "../src/RegistriIjazah.sol";

/// @notice Uji Bab 13.3 untuk RegistriIjazah. Jalankan: forge test
contract RegistriIjazahTest is Test {
    RegistriIjazah registri;
    // sidik jari ijazah Andi, sama dengan hasil evm_demo.py di Bab 12
    bytes32 constant ANDI = 0xa3fff6f490e6a0970697fe2f987c5f490d05e0f1fd37bde8f5fd3f23e0d81541;
    address orangLain = makeAddr("orangLain");

    function setUp() public {
        registri = new RegistriIjazah(); // kontrak uji ini menjadi pemilik
    }

    function test_TerbitkanLaluVerifikasi() public {
        registri.terbitkan("UNIV-2026-0001", ANDI);
        assertEq(registri.jumlahIjazah(), 1);
        assertTrue(registri.verifikasi("UNIV-2026-0001", ANDI));
        assertFalse(registri.verifikasi("UNIV-2026-0001", keccak256("ijazah palsu")));
        assertFalse(registri.verifikasi("UNIV-2026-9999", ANDI));
    }

    function test_HanyaPemilikBolehMenerbitkan() public {
        vm.prank(orangLain);
        vm.expectRevert(bytes("hanya pemilik"));
        registri.terbitkan("UNIV-2026-0001", ANDI);
    }

    function test_NomorTidakBolehGanda() public {
        registri.terbitkan("UNIV-2026-0001", ANDI);
        vm.expectRevert(bytes("nomor sudah dipakai"));
        registri.terbitkan("UNIV-2026-0001", keccak256("ijazah lain"));
    }

    function test_SidikJariKosongDitolak() public {
        vm.expectRevert(bytes("sidik jari kosong"));
        registri.terbitkan("UNIV-2026-0001", bytes32(0));
    }

    function test_CabutMembatalkanVerifikasi() public {
        registri.terbitkan("UNIV-2026-0001", ANDI);
        registri.cabut("UNIV-2026-0001");
        assertFalse(registri.verifikasi("UNIV-2026-0001", ANDI));
        assertTrue(registri.lihat("UNIV-2026-0001").dicabut);
    }
}
