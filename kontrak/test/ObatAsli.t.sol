// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {ObatAsli} from "../src/ObatAsli.sol";

/// @notice Uji Bab 20.4: kemasan asli, kemasan kloning, kedaluwarsa, dan penarikan batch.
contract ObatAsliTest is Test {
    ObatAsli obat;
    address produsen = makeAddr("produsen");
    address apotek = makeAddr("apotek");
    bytes32 constant BATCH = keccak256("VKS-2026-07");
    bytes32[] seri;

    function setUp() public {
        obat = new ObatAsli();
        obat.aturPeran(produsen, ObatAsli.Peran.Produsen);
        obat.aturPeran(apotek, ObatAsli.Peran.Apotek);
        seri.push(keccak256("SERI-1"));
        seri.push(keccak256("SERI-2"));
        vm.prank(produsen);
        obat.daftarBatch(BATCH, "Vaksin Contoh", uint64(block.timestamp + 180 days), seri);
    }

    function _status(bytes32 s) internal view returns (ObatAsli.Status st) {
        (, st,,) = obat.kemasan(s);
    }

    function test_KemasanAsliDiserahkan() public {
        vm.prank(apotek);
        obat.serahkan(seri[0]);
        assertEq(uint8(_status(seri[0])), uint8(ObatAsli.Status.Diserahkan));
        assertEq(uint8(_status(seri[1])), uint8(ObatAsli.Status.Beredar));
    }

    function test_KemasanKloningTerdeteksi() public {
        vm.startPrank(apotek);
        obat.serahkan(seri[0]);
        vm.expectRevert(
            abi.encodeWithSelector(ObatAsli.SudahDiserahkan.selector, seri[0], apotek, uint64(block.timestamp))
        );
        obat.serahkan(seri[0]);
        vm.stopPrank();
    }

    function test_SeriKaranganDitolak() public {
        bytes32 palsu = keccak256("SERI-PALSU");
        vm.prank(apotek);
        vm.expectRevert(abi.encodeWithSelector(ObatAsli.SeriTidakTerdaftar.selector, palsu));
        obat.serahkan(palsu);
    }

    function test_KedaluwarsaDitolak() public {
        vm.warp(block.timestamp + 181 days);
        vm.prank(apotek);
        vm.expectPartialRevert(ObatAsli.Kedaluwarsa.selector);
        obat.serahkan(seri[0]);
    }

    function test_BatchDitarik() public {
        vm.prank(produsen);
        obat.tarikBatch(BATCH);
        vm.prank(apotek);
        vm.expectRevert(abi.encodeWithSelector(ObatAsli.BatchDitarikKembali.selector, BATCH));
        obat.serahkan(seri[1]);
    }

    function test_HanyaProdusenBatchYangMenarik() public {
        vm.prank(apotek);
        vm.expectRevert(ObatAsli.BukanProdusenBatch.selector);
        obat.tarikBatch(BATCH);
    }

    function test_HanyaApotekYangMenyerahkan() public {
        vm.prank(produsen);
        vm.expectRevert(abi.encodeWithSelector(ObatAsli.PeranSalah.selector, ObatAsli.Peran.Apotek));
        obat.serahkan(seri[0]);
    }

    function test_SeriTidakBolehDidaftarkanUlang() public {
        vm.prank(produsen);
        vm.expectRevert(abi.encodeWithSelector(ObatAsli.SeriSudahAda.selector, seri[0]));
        obat.daftarBatch(keccak256("BATCH-LAIN"), "Obat Lain", uint64(block.timestamp + 1 days), seri);
    }
}
