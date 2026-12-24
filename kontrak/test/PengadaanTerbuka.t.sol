// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {PengadaanTerbuka} from "../src/PengadaanTerbuka.sol";

/// @notice Uji Bab 21.2: tender commit-reveal, pemenang terendah di bawah HPS, dan batas pembayaran.
contract PengadaanTerbukaTest is Test {
    PengadaanTerbuka pg;
    address pemeriksa = makeAddr("pemeriksa");
    address cvA = makeAddr("cvA");
    address cvB = makeAddr("cvB");
    address cvC = makeAddr("cvC");
    uint256 constant ID = 1;
    bytes32 constant BAST1 = keccak256("BAST termin 1");

    function setUp() public {
        pg = new PengadaanTerbuka(pemeriksa);
        pg.buatPaket(ID, "Rehabilitasi saluran irigasi", 500_000_000, 1 days, 1 days);
    }

    function _tawar(address siapa, uint256 harga) internal {
        bytes32 k = keccak256(abi.encode(ID, harga, bytes32(uint256(7)), siapa));
        vm.prank(siapa);
        pg.ajukanPenawaran(ID, k);
    }

    function _buka(address siapa, uint256 harga) internal {
        vm.prank(siapa);
        pg.bukaPenawaran(ID, harga, bytes32(uint256(7)));
    }

    function _tenderSelesai() internal {
        _tawar(cvA, 470_000_000);
        _tawar(cvB, 455_000_000);
        _tawar(cvC, 520_000_000);
        vm.warp(block.timestamp + 1 days + 1);
        _buka(cvA, 470_000_000);
        _buka(cvB, 455_000_000);
        _buka(cvC, 520_000_000);
        vm.warp(block.timestamp + 1 days);
        pg.tetapkanPemenang(ID);
    }

    function test_TerendahDiBawahHpsMenang() public {
        _tenderSelesai();
        (,,,, address pemenang, uint256 harga, bool ditetapkan,) = pg.paket(ID);
        assertEq(pemenang, cvB);
        assertEq(harga, 455_000_000);
        assertTrue(ditetapkan);
    }

    function test_TidakBisaMembukaSebelumBatas() public {
        _tawar(cvA, 470_000_000);
        vm.prank(cvA);
        vm.expectRevert(abi.encodeWithSelector(PengadaanTerbuka.DiLuarJadwal.selector, uint64(block.timestamp)));
        pg.bukaPenawaran(ID, 470_000_000, bytes32(uint256(7)));
    }

    function test_HargaYangDibukaHarusSamaDenganKomitmen() public {
        _tawar(cvA, 470_000_000);
        vm.warp(block.timestamp + 1 days + 1);
        vm.prank(cvA);
        vm.expectRevert(PengadaanTerbuka.KomitmenTidakCocok.selector);
        pg.bukaPenawaran(ID, 450_000_000, bytes32(uint256(7)));
    }

    function test_PenawaranTerlambatDitolak() public {
        vm.warp(block.timestamp + 1 days + 1);
        vm.prank(cvA);
        vm.expectPartialRevert(PengadaanTerbuka.DiLuarJadwal.selector);
        pg.ajukanPenawaran(ID, keccak256("x"));
    }

    function test_PembayaranButuhBastDanTidakMelebihiKontrak() public {
        _tenderSelesai();
        vm.expectRevert(abi.encodeWithSelector(PengadaanTerbuka.BastBelumDisetujui.selector, BAST1));
        pg.catatPembayaran(ID, 100_000_000, BAST1);
        vm.prank(pemeriksa);
        pg.setujuiBast(ID, BAST1);
        vm.expectRevert(
            abi.encodeWithSelector(PengadaanTerbuka.MelebihiNilaiKontrak.selector, 460_000_000, 455_000_000)
        );
        pg.catatPembayaran(ID, 460_000_000, BAST1);
        pg.catatPembayaran(ID, 136_500_000, BAST1);
        vm.expectRevert(abi.encodeWithSelector(PengadaanTerbuka.BastBelumDisetujui.selector, BAST1));
        pg.catatPembayaran(ID, 136_500_000, BAST1);
    }
}
