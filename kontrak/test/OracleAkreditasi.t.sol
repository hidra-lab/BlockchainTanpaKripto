// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {OracleAkreditasi} from "../src/OracleAkreditasi.sol";

/// @notice Uji Bab 16.4: tiga oracle, kuorum dua.
contract OracleAkreditasiTest is Test {
    OracleAkreditasi oracle;
    address o1 = makeAddr("oracle1");
    address o2 = makeAddr("oracle2");
    address o3 = makeAddr("oracle3");
    uint64 constant BERLAKU = 1_850_000_000; // sekitar Agustus 2028

    function setUp() public {
        address[] memory daftar = new address[](3);
        (daftar[0], daftar[1], daftar[2]) = (o1, o2, o3);
        oracle = new OracleAkreditasi(daftar, 2);
        oracle.minta("SI-UC"); // permintaan nomor 1
    }

    function test_KuorumTercapai() public {
        vm.prank(o1);
        oracle.jawab(1, "Unggul", BERLAKU);
        assertFalse(oracle.hasil(1).selesai); // baru satu jawaban
        vm.prank(o2);
        oracle.jawab(1, "Unggul", BERLAKU);
        OracleAkreditasi.Permintaan memory p = oracle.hasil(1);
        assertTrue(p.selesai);
        assertEq(p.peringkat, "Unggul");
        assertEq(p.berlakuSampai, BERLAKU);
    }

    function test_SatuOracleBohongTidakMenang() public {
        vm.prank(o1);
        oracle.jawab(1, "Unggul", BERLAKU); // bohong
        vm.prank(o2);
        oracle.jawab(1, "Baik Sekali", BERLAKU);
        assertFalse(oracle.hasil(1).selesai); // 1 lawan 1, belum ada kuorum
        vm.prank(o3);
        oracle.jawab(1, "Baik Sekali", BERLAKU);
        assertEq(oracle.hasil(1).peringkat, "Baik Sekali");
    }

    function test_BukanOracleDitolak() public {
        vm.expectRevert(abi.encodeWithSelector(OracleAkreditasi.BukanOracle.selector, address(this)));
        oracle.jawab(1, "Unggul", BERLAKU);
    }

    function test_TidakBolehMenjawabDuaKali() public {
        vm.startPrank(o1);
        oracle.jawab(1, "Unggul", BERLAKU);
        vm.expectRevert(abi.encodeWithSelector(OracleAkreditasi.SudahMenjawab.selector, 1, o1));
        oracle.jawab(1, "Unggul", BERLAKU);
        vm.stopPrank();
    }

    function test_JawabanSetelahSelesaiDitolak() public {
        vm.prank(o1);
        oracle.jawab(1, "Unggul", BERLAKU);
        vm.prank(o2);
        oracle.jawab(1, "Unggul", BERLAKU);
        vm.prank(o3);
        vm.expectRevert(abi.encodeWithSelector(OracleAkreditasi.PermintaanSelesai.selector, 1));
        oracle.jawab(1, "Unggul", BERLAKU);
    }

    function test_PermintaanTidakAda() public {
        vm.prank(o1);
        vm.expectRevert(abi.encodeWithSelector(OracleAkreditasi.PermintaanTidakAda.selector, 7));
        oracle.jawab(7, "Unggul", BERLAKU);
    }

    function test_KuorumTidakSah() public {
        address[] memory daftar = new address[](1);
        daftar[0] = o1;
        vm.expectRevert(abi.encodeWithSelector(OracleAkreditasi.KuorumTidakSah.selector, 2, 1));
        new OracleAkreditasi(daftar, 2);
    }
}
