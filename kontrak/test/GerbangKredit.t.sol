// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {GerbangKredit} from "../src/GerbangKredit.sol";

/// @notice Uji Bab 24.2: pesan kredit hanya diterima dengan cukup tanda tangan relayer, sekali saja, dan tanpa diubah.
contract GerbangKreditTest is Test {
    GerbangKredit tujuan;
    address constant ASAL = address(0xA5A1);
    uint256 constant CHAIN_ASAL = 31337;
    uint256[3] pk = [uint256(0xA1), 0xB2, 0xC3];
    address[3] rel;
    bytes32 constant MHS = keccak256("mahasiswa bergaram");

    function setUp() public {
        address[] memory daftar = new address[](3);
        for (uint256 i = 0; i < 3; i++) {
            rel[i] = vm.addr(pk[i]);
            daftar[i] = rel[i];
        }
        tujuan = new GerbangKredit(daftar, 2);
        tujuan.daftarMitra(CHAIN_ASAL, ASAL);
    }

    function _tanda(uint256 kunci, bytes32 id) internal pure returns (bytes memory) {
        bytes32 h = keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", id));
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(kunci, h);
        return abi.encodePacked(r, s, v);
    }

    /// tanda tangan dari dua relayer, diurutkan naik menurut alamat
    function _duaTanda(uint256 a, uint256 b, bytes32 id) internal pure returns (bytes[] memory t) {
        t = new bytes[](2);
        (uint256 k1, uint256 k2) = vm.addr(a) < vm.addr(b) ? (a, b) : (b, a);
        t[0] = _tanda(k1, id);
        t[1] = _tanda(k2, id);
    }

    function _p(uint256 chainAsal, uint256 nonce, uint8 sks) internal pure returns (GerbangKredit.Pesan memory) {
        return GerbangKredit.Pesan(chainAsal, ASAL, nonce, MHS, "IF201", sks, "A");
    }

    function _id(uint256 nonce, uint8 sks) internal view returns (bytes32) {
        return tujuan.idPesan(_p(CHAIN_ASAL, nonce, sks));
    }

    function test_DiterimaDenganDuaTandaTangan() public {
        tujuan.terimaKredit(_p(CHAIN_ASAL, 1, 3), _duaTanda(pk[0], pk[1], _id(1, 3)));
        assertEq(tujuan.totalSks(MHS), 3);
        assertEq(tujuan.kreditDiakui(MHS)[0].kodeMK, "IF201");
    }

    function test_KirimUlangDitolak() public {
        bytes[] memory t = _duaTanda(pk[0], pk[2], _id(1, 3));
        tujuan.terimaKredit(_p(CHAIN_ASAL, 1, 3), t);
        vm.expectRevert(abi.encodeWithSelector(GerbangKredit.SudahDiproses.selector, _id(1, 3)));
        tujuan.terimaKredit(_p(CHAIN_ASAL, 1, 3), t);
    }

    function test_SatuTandaTanganKurang() public {
        bytes[] memory t = new bytes[](1);
        t[0] = _tanda(pk[0], _id(1, 3));
        vm.expectRevert(abi.encodeWithSelector(GerbangKredit.TandaTanganKurang.selector, 1, 2));
        tujuan.terimaKredit(_p(CHAIN_ASAL, 1, 3), t);
    }

    function test_RelayerSamaDuaKaliDitolak() public {
        bytes[] memory t = new bytes[](2);
        t[0] = _tanda(pk[0], _id(1, 3));
        t[1] = t[0];
        vm.expectRevert(GerbangKredit.UrutanTandaTangan.selector);
        tujuan.terimaKredit(_p(CHAIN_ASAL, 1, 3), t);
    }

    function test_IsiDiubahSetelahDitandatangani() public {
        bytes[] memory t = _duaTanda(pk[0], pk[1], _id(1, 3));
        vm.expectRevert(); // tanda tangan dipulihkan menjadi alamat acak: BukanRelayer(...)
        tujuan.terimaKredit(_p(CHAIN_ASAL, 1, 6), t);
    }

    function test_BukanRelayerDitolak() public {
        bytes[] memory t = _duaTanda(pk[0], 0xD4, _id(1, 3));
        vm.expectRevert();
        tujuan.terimaKredit(_p(CHAIN_ASAL, 1, 3), t);
    }

    function test_GerbangAsalTidakDikenal() public {
        bytes[] memory t = _duaTanda(pk[0], pk[1], _id(1, 3));
        vm.expectRevert(abi.encodeWithSelector(GerbangKredit.MitraTidakDikenal.selector, 1, ASAL));
        tujuan.terimaKredit(_p(1, 1, 3), t);
    }

    function test_KirimKreditHanyaKampus() public {
        vm.prank(address(0xBEEF));
        vm.expectRevert(GerbangKredit.BukanKampus.selector);
        tujuan.kirimKredit(31338, MHS, "IF201", 3, "A");
    }
}
