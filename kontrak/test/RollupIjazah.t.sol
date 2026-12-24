// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RollupIjazah} from "../src/RollupIjazah.sol";

/// @notice Uji Bab 24.1: batch jujur menjadi final, batch curang dibatalkan lewat sanggahan.
contract RollupIjazahTest is Test {
    RollupIjazah r;
    bytes32[] daun;

    function setUp() public {
        r = new RollupIjazah(1 hours);
        for (uint256 i = 0; i < 5; i++) {
            daun.push(sha256(abi.encodePacked("ijazah", i)));
        }
    }

    function _pasangan(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return a < b ? sha256(abi.encodePacked(a, b)) : sha256(abi.encodePacked(b, a));
    }

    function test_BatchJujurFinalSetelahMasaSanggah() public {
        bytes32 akar = r.akarMerkle(daun);
        uint256 id = r.ajukan(akar, daun);
        // bukti untuk daun ke-0 pada pohon 5 daun: saudara di tingkat 0, simpul (2,3) di tingkat 1, daun ke-4 di tingkat 2
        bytes32[] memory bukti = new bytes32[](3);
        bukti[0] = daun[1];
        bukti[1] = _pasangan(daun[2], daun[3]);
        bukti[2] = daun[4];
        assertFalse(r.verifikasi(id, daun[0], bukti)); // belum final
        vm.warp(block.timestamp + 1 hours);
        assertTrue(r.sudahFinal(id));
        assertTrue(r.verifikasi(id, daun[0], bukti));
        assertFalse(r.verifikasi(id, sha256("ijazah palsu"), bukti));
    }

    function test_BatchCurangDibatalkan() public {
        uint256 id = r.ajukan(sha256("akar karangan operator"), daun);
        vm.prank(address(0xA11CE));
        r.sanggah(id, daun);
        (,,,, bool dibatalkan) = r.batch(id);
        assertTrue(dibatalkan);
        vm.warp(block.timestamp + 1 hours);
        assertFalse(r.sudahFinal(id));
    }

    function test_SanggahanTerhadapBatchJujurDitolak() public {
        uint256 id = r.ajukan(r.akarMerkle(daun), daun);
        vm.expectRevert(abi.encodeWithSelector(RollupIjazah.KlaimBenar.selector, id));
        r.sanggah(id, daun);
    }

    function test_SanggahanHarusMemakaiDataYangSama() public {
        uint256 id = r.ajukan(sha256("akar karangan operator"), daun);
        daun[0] = sha256("data lain");
        vm.expectRevert(RollupIjazah.DataTidakCocok.selector);
        r.sanggah(id, daun);
    }

    function test_SanggahanSetelahMasaSanggahDitolak() public {
        uint256 id = r.ajukan(sha256("akar karangan operator"), daun);
        vm.warp(block.timestamp + 1 hours);
        vm.expectRevert(abi.encodeWithSelector(RollupIjazah.MasaSanggahLewat.selector, id));
        r.sanggah(id, daun);
    }

    function test_HanyaOperatorYangMengajukan() public {
        vm.prank(address(0xBEEF));
        vm.expectRevert(RollupIjazah.BukanOperator.selector);
        r.ajukan(bytes32(0), daun);
    }
}
