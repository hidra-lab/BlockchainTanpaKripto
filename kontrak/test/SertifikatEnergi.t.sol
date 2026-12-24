// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {SertifikatEnergi} from "../src/SertifikatEnergi.sol";

/// @notice Uji Bab 21.4: penerbitan per 1.000 kWh, laporan ganda, dan pencegahan klaim ganda.
contract SertifikatEnergiTest is Test {
    SertifikatEnergi se;
    address meter = makeAddr("meter");
    address koperasi = makeAddr("koperasi");
    address pabrik = makeAddr("pabrik");

    function setUp() public {
        se = new SertifikatEnergi();
        se.daftarPembangkit(meter, koperasi, "PLTS Atap Koperasi");
    }

    function test_SisaKwhDibawaKePeriodeBerikutnya() public {
        vm.startPrank(meter);
        se.laporProduksi(202609, 2600);
        assertEq(se.jumlahSertifikat(), 2);
        se.laporProduksi(202610, 1500);
        vm.stopPrank();
        assertEq(se.jumlahSertifikat(), 4);
    }

    function test_PeriodeTidakBolehDilaporkanUlang() public {
        vm.startPrank(meter);
        se.laporProduksi(202610, 1000);
        vm.expectRevert(abi.encodeWithSelector(SertifikatEnergi.PeriodeSudahDilaporkan.selector, 202610, 202610));
        se.laporProduksi(202610, 1000);
        vm.stopPrank();
    }

    function test_BukanMeterDitolak() public {
        vm.prank(koperasi);
        vm.expectRevert(abi.encodeWithSelector(SertifikatEnergi.BukanMeter.selector, koperasi));
        se.laporProduksi(202610, 5000);
    }

    function test_SertifikatTidakBisaDiklaimDuaKali() public {
        vm.prank(meter);
        se.laporProduksi(202610, 1000);
        vm.prank(koperasi);
        se.alihkan(0, pabrik);
        vm.startPrank(pabrik);
        se.pensiunkan(0, "PT Pabrik Contoh 2026");
        vm.expectRevert(abi.encodeWithSelector(SertifikatEnergi.SudahDipensiunkan.selector, 0, "PT Pabrik Contoh 2026"));
        se.alihkan(0, koperasi);
        vm.stopPrank();
    }
}
