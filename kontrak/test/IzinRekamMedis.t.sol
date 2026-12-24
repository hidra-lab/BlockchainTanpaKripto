// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {IzinRekamMedis} from "../src/IzinRekamMedis.sol";

/// @notice Uji Bab 20.2: izin pasien, masa berlaku, kategori, pencabutan, dan akses darurat.
contract IzinRekamMedisTest is Test {
    IzinRekamMedis rm;
    address puskesmas = makeAddr("puskesmas");
    address rs = makeAddr("rs");
    address ani = makeAddr("ani");
    bytes32 constant SIDIK = keccak256("rekam");
    uint8 umum;
    uint8 lab;

    function setUp() public {
        rm = new IzinRekamMedis();
        rm.daftarFaskes(puskesmas, "Puskesmas", false);
        rm.daftarFaskes(rs, "RS", true);
        umum = rm.UMUM();
        lab = rm.LAB();
        vm.prank(ani);
        rm.beriIzin(puskesmas, umum | lab, uint64(block.timestamp + 30 days), true);
        vm.prank(puskesmas);
        rm.tambahRekam(ani, umum, SIDIK);
    }

    function test_PembuatDenganIzinBisaMembuka() public {
        vm.expectEmit(true, true, true, false);
        emit IzinRekamMedis.Diakses(0, ani, puskesmas);
        vm.prank(puskesmas);
        rm.bukaRekam(0);
    }

    function test_FaskesLainTanpaIzinDitolak() public {
        vm.prank(rs);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.TanpaIzin.selector, rs, umum));
        rm.bukaRekam(0);
    }

    function test_IzinHanyaUntukKategoriTertentu() public {
        vm.prank(ani);
        rm.beriIzin(rs, lab, uint64(block.timestamp + 1 days), false);
        assertTrue(rm.bolehAkses(ani, rs, lab));
        assertFalse(rm.bolehAkses(ani, rs, umum));
        vm.prank(rs);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.TanpaIzin.selector, rs, umum));
        rm.bukaRekam(0);
    }

    function test_IzinBacaSajaTidakBolehMenulis() public {
        vm.prank(ani);
        rm.beriIzin(rs, umum, uint64(block.timestamp + 1 days), false);
        vm.prank(rs);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.TanpaIzin.selector, rs, umum));
        rm.tambahRekam(ani, umum, SIDIK);
    }

    function test_IzinKedaluwarsa() public {
        vm.warp(block.timestamp + 31 days);
        assertFalse(rm.bolehAkses(ani, puskesmas, umum));
        vm.prank(puskesmas);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.TanpaIzin.selector, puskesmas, umum));
        rm.bukaRekam(0);
    }

    function test_IzinDicabut() public {
        vm.prank(ani);
        rm.cabutIzin(puskesmas);
        vm.prank(puskesmas);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.TanpaIzin.selector, puskesmas, umum));
        rm.bukaRekam(0);
    }

    function test_AksesDaruratTercatat() public {
        vm.expectEmit(true, true, true, true);
        emit IzinRekamMedis.AksesDarurat(0, ani, rs, "pasien tidak sadar");
        vm.prank(rs);
        rm.bukaDarurat(0, "pasien tidak sadar");
    }

    function test_AksesDaruratHanyaUntukLayananDarurat() public {
        vm.prank(puskesmas);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.BukanLayananDarurat.selector, puskesmas));
        rm.bukaDarurat(0, "darurat");
        vm.prank(rs);
        vm.expectRevert(IzinRekamMedis.AlasanKosong.selector);
        rm.bukaDarurat(0, "");
    }

    function test_BukanFaskesDitolak() public {
        vm.prank(ani);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.BukanFaskes.selector, ani));
        rm.bukaRekam(0);
        vm.prank(ani);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.BukanFaskes.selector, address(this)));
        rm.beriIzin(address(this), umum, uint64(block.timestamp + 1 days), false);
    }

    function test_KategoriTidakSah() public {
        vm.prank(ani);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.KategoriTidakSah.selector, 8));
        rm.beriIzin(rs, 8, uint64(block.timestamp + 1 days), false);
        vm.prank(puskesmas);
        vm.expectRevert(abi.encodeWithSelector(IzinRekamMedis.KategoriTidakSah.selector, 0));
        rm.tambahRekam(ani, 0, SIDIK);
    }

    function testFuzz_TanpaIzinTidakPernahBoleh(address siapa, uint8 kategori) public view {
        vm.assume(siapa != puskesmas);
        assertFalse(rm.bolehAkses(ani, siapa, kategori == 0 ? 1 : kategori));
    }
}
