// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";

/// @notice Uji fuzz Bab 14.2: Foundry mengisi parameter dengan nilai acak.
contract RegistriIjazahV3FuzzTest is Test {
    RegistriIjazahV3 registri;
    address univA = makeAddr("univA");

    function setUp() public {
        registri = new RegistriIjazahV3();
        registri.aturPenerbit(univA, true);
    }

    /// Sifat: bila penerbitan massal berhasil, SEMUA nomor yang dikirim harus terverifikasi.
    function testFuzz_TerbitkanBanyakSemuaTerverifikasi(uint8 jumlahNomor, uint8 jumlahSidik) public {
        jumlahNomor = uint8(bound(jumlahNomor, 1, 20));
        jumlahSidik = uint8(bound(jumlahSidik, 1, 20));
        string[] memory nomor = new string[](jumlahNomor);
        bytes32[] memory sj = new bytes32[](jumlahSidik);
        for (uint256 i = 0; i < jumlahNomor; ++i) {
            nomor[i] = string.concat("N-", vm.toString(i));
        }
        for (uint256 i = 0; i < jumlahSidik; ++i) {
            sj[i] = keccak256(abi.encode(i));
        }

        vm.prank(univA);
        try registri.terbitkanBanyak(nomor, sj) {
            assertEq(jumlahNomor, jumlahSidik, "batch dengan panjang berbeda diterima");
            for (uint256 i = 0; i < jumlahNomor; ++i) {
                assertTrue(registri.verifikasi(nomor[i], sj[i]), "ada nomor yang tidak tercatat");
            }
            assertEq(registri.jumlahIjazah(), jumlahNomor);
        } catch {
            assertTrue(jumlahNomor != jumlahSidik, "batch yang benar ikut gagal");
        }
    }

    /// Sifat: alamat yang bukan penerbit selalu ditolak, siapa pun dia.
    function testFuzz_BukanPenerbitSelaluDitolak(address siapa, bytes32 sidikJari) public {
        vm.assume(siapa != univA);
        vm.prank(siapa);
        vm.expectRevert(abi.encodeWithSelector(RegistriIjazahV3.BukanPenerbit.selector, siapa));
        registri.terbitkan("UNIV-2026-0001", sidikJari);
    }

    /// Sifat: sidik jari yang berbeda dari aslinya tidak pernah lolos verifikasi.
    function testFuzz_SidikJariLainDitolak(bytes32 asli, bytes32 lain) public {
        vm.assume(asli != bytes32(0) && lain != asli);
        vm.prank(univA);
        registri.terbitkan("UNIV-2026-0001", asli);
        assertTrue(registri.verifikasi("UNIV-2026-0001", asli));
        assertFalse(registri.verifikasi("UNIV-2026-0001", lain));
    }
}
