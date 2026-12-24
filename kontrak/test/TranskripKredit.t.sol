// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";
import {TranskripKredit} from "../src/TranskripKredit.sol";

/// @notice Uji Bab 18.4: transkrip Merkle 4 mata kuliah dan pengakuan kredit antarkampus.
contract TranskripKreditTest is Test {
    RegistriIjazahV3 registri;
    TranskripKredit kredit;
    address univA = makeAddr("univA"); // kampus asal
    address univB = makeAddr("univB"); // kampus tujuan
    bytes32 constant MHS = keccak256("mahasiswa-uji");
    uint16 constant PERIODE = 20251;

    TranskripKredit.MataKuliah[4] mk;
    bytes32[4] daun;
    bytes32 n01;
    bytes32 n23;
    bytes32 id;

    function _pasangan(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return a < b ? sha256(abi.encodePacked(a, b)) : sha256(abi.encodePacked(b, a));
    }

    function setUp() public {
        registri = new RegistriIjazahV3();
        registri.aturPenerbit(univA, true);
        registri.aturPenerbit(univB, true);
        kredit = new TranskripKredit(registri);

        mk[0] = TranskripKredit.MataKuliah(keccak256("g0"), "IF301", "Basis Data", 3, "A");
        mk[1] = TranskripKredit.MataKuliah(keccak256("g1"), "IF302", "Jaringan Komputer", 3, "AB");
        mk[2] = TranskripKredit.MataKuliah(keccak256("g2"), "IF303", "Rekayasa Perangkat Lunak", 3, "B");
        mk[3] = TranskripKredit.MataKuliah(keccak256("g3"), "IF305", "Keamanan Informasi", 2, "A");
        for (uint256 i = 0; i < 4; ++i) {
            daun[i] = kredit.daun(mk[i]);
        }
        n01 = _pasangan(daun[0], daun[1]);
        n23 = _pasangan(daun[2], daun[3]);

        bytes32 akar = _pasangan(n01, n23); // dihitung dulu: sha256 juga sebuah panggilan (precompile)
        vm.prank(univA);
        id = kredit.terbitkanTranskrip(MHS, PERIODE, akar, 11);
    }

    function _bukti(uint256 i) internal view returns (bytes32[] memory b) {
        b = new bytes32[](2);
        b[0] = daun[i ^ 1];
        b[1] = i < 2 ? n23 : n01;
    }

    function test_SemuaMataKuliahTerverifikasi() public view {
        for (uint256 i = 0; i < 4; ++i) {
            assertTrue(kredit.verifikasiMataKuliah(id, mk[i], _bukti(i)));
        }
    }

    function test_NilaiDiubahDitolak() public {
        TranskripKredit.MataKuliah memory palsu = mk[2];
        palsu.nilai = "A"; // nilai asli B
        assertFalse(kredit.verifikasiMataKuliah(id, palsu, _bukti(2)));
        vm.prank(univB);
        vm.expectRevert(abi.encodeWithSelector(TranskripKredit.BuktiTidakSah.selector, "IF303"));
        kredit.akuiKredit(id, palsu, _bukti(2), "TI2302");
    }

    function test_AkuiKredit() public {
        vm.expectEmit(true, true, false, true);
        emit TranskripKredit.KreditDiakui(id, univB, "IF301", 3, "TI2201");
        vm.prank(univB);
        kredit.akuiKredit(id, mk[0], _bukti(0), "TI2201");
        vm.prank(univB);
        kredit.akuiKredit(id, mk[3], _bukti(3), "TI3102");
        assertEq(kredit.sksDiakui(MHS, univB), 5);
    }

    function test_TidakBolehDiakuiDuaKali() public {
        vm.startPrank(univB);
        kredit.akuiKredit(id, mk[0], _bukti(0), "TI2201");
        vm.expectRevert(abi.encodeWithSelector(TranskripKredit.SudahDiakui.selector, "IF301"));
        kredit.akuiKredit(id, mk[0], _bukti(0), "TI2201");
        vm.stopPrank();
    }

    function test_KampusAsalTidakBolehMengakui() public {
        vm.prank(univA);
        vm.expectRevert(TranskripKredit.KampusAsalSendiri.selector);
        kredit.akuiKredit(id, mk[0], _bukti(0), "IF301");
    }

    function test_BukanKampusDitolak() public {
        address orang = makeAddr("orang");
        vm.startPrank(orang);
        vm.expectRevert(abi.encodeWithSelector(TranskripKredit.BukanKampus.selector, orang));
        kredit.terbitkanTranskrip(MHS, PERIODE, bytes32(uint256(1)), 3);
        vm.expectRevert(abi.encodeWithSelector(TranskripKredit.BukanKampus.selector, orang));
        kredit.akuiKredit(id, mk[0], _bukti(0), "TI2201");
        vm.stopPrank();
    }

    function test_TranskripGandaDitolak() public {
        vm.prank(univA);
        vm.expectRevert(abi.encodeWithSelector(TranskripKredit.TranskripSudahAda.selector, id));
        kredit.terbitkanTranskrip(MHS, PERIODE, bytes32(uint256(1)), 3);
    }

    function test_TranskripTidakAda() public {
        bytes32 lain = keccak256("tidak-ada");
        assertFalse(kredit.verifikasiMataKuliah(lain, mk[0], _bukti(0)));
        vm.prank(univB);
        vm.expectRevert(abi.encodeWithSelector(TranskripKredit.TranskripTidakAda.selector, lain));
        kredit.akuiKredit(lain, mk[0], _bukti(0), "TI2201");
    }

    function test_IdBerbedaPerKampus() public view {
        assertTrue(kredit.idTranskrip(univA, MHS, PERIODE) != kredit.idTranskrip(univB, MHS, PERIODE));
    }

    function testFuzz_BuktiAcakDitolak(bytes32 a, bytes32 b) public view {
        bytes32[] memory palsu = new bytes32[](2);
        palsu[0] = a;
        palsu[1] = b;
        vm.assume(a != daun[1] || b != n23);
        assertFalse(kredit.verifikasiMataKuliah(id, mk[0], palsu));
    }
}
