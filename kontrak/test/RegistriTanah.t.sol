// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriTanah} from "../src/RegistriTanah.sol";

/// @notice Uji Bab 21.1: pendaftaran bidang, peralihan tiga pihak, dan blokir sengketa.
contract RegistriTanahTest is Test {
    RegistriTanah reg;
    address budi = makeAddr("budi");
    address citra = makeAddr("citra");
    string constant NIB = "32.04.01.02.00123";
    bytes32 constant SERTIPIKAT = keccak256("sertipikat");
    bytes32 constant AKTA = keccak256("akta jual beli");

    function setUp() public {
        reg = new RegistriTanah();
        reg.daftarBidang(NIB, budi, 240, SERTIPIKAT);
    }

    function test_PeralihanTigaPihak() public {
        vm.prank(budi);
        reg.ajukanPeralihan(NIB, citra, AKTA);
        vm.prank(citra);
        reg.terimaPeralihan(NIB);
        reg.sahkanPeralihan(NIB);
        RegistriTanah.Bidang memory b = reg.bidang(NIB);
        assertEq(b.pemegang, citra);
        assertEq(b.sidikDokumen, AKTA);
    }

    function test_KantorTidakBisaMengesahkanTanpaPenerimaan() public {
        vm.prank(budi);
        reg.ajukanPeralihan(NIB, citra, AKTA);
        vm.expectRevert(abi.encodeWithSelector(RegistriTanah.BelumDiterima.selector, NIB));
        reg.sahkanPeralihan(NIB);
    }

    function test_HanyaPemegangYangBisaMengajukan() public {
        vm.prank(citra);
        vm.expectRevert(abi.encodeWithSelector(RegistriTanah.BukanPemegang.selector, NIB));
        reg.ajukanPeralihan(NIB, citra, AKTA);
    }

    function test_PembeliTidakBisaMengesahkanSendiri() public {
        vm.prank(budi);
        reg.ajukanPeralihan(NIB, citra, AKTA);
        vm.startPrank(citra);
        reg.terimaPeralihan(NIB);
        vm.expectRevert(RegistriTanah.BukanKantor.selector);
        reg.sahkanPeralihan(NIB);
        vm.stopPrank();
    }

    function test_BidangDiblokirTidakBisaBeralih() public {
        vm.prank(budi);
        reg.ajukanPeralihan(NIB, citra, AKTA);
        vm.prank(citra);
        reg.terimaPeralihan(NIB);
        reg.blokir(NIB, keccak256("gugatan"));
        vm.expectRevert(abi.encodeWithSelector(RegistriTanah.SedangDiblokir.selector, NIB));
        reg.sahkanPeralihan(NIB);
        reg.bukaBlokir(NIB);
        reg.sahkanPeralihan(NIB);
        assertEq(reg.bidang(NIB).pemegang, citra);
    }

    function test_NibTidakBolehGanda() public {
        vm.expectRevert(abi.encodeWithSelector(RegistriTanah.BidangSudahAda.selector, NIB));
        reg.daftarBidang(NIB, citra, 100, SERTIPIKAT);
    }
}
