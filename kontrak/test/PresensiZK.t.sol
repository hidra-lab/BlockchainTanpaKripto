// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {PresensiZK} from "../src/PresensiZK.sol";

/// @notice Uji Bab 23.3: bukti Schnorr non-interaktif diterima, dan salinannya ditolak.
contract PresensiZKTest is Test {
    PresensiZK zk;
    uint256 P;
    uint256 Q;
    uint256 constant X = 123456789; // rahasia milik mahasiswa
    uint256 constant R = 987654321; // bilangan acak sekali pakai (nonce)
    uint256 y;
    address ani = makeAddr("ani");

    function setUp() public {
        zk = new PresensiZK();
        P = zk.P();
        Q = zk.Q();
        y = _modexp(4, X, P);
        zk.daftarKunci(y);
    }

    function _modexp(uint256 b, uint256 e, uint256 m) internal view returns (uint256) {
        (bool ok, bytes memory h) = address(5).staticcall(abi.encode(uint256(32), uint256(32), uint256(32), b, e, m));
        require(ok, "modexp");
        return abi.decode(h, (uint256));
    }

    /// @dev Membuat bukti (t, s) seperti yang dilakukan dompet mahasiswa di luar rantai.
    function _bukti(uint256 x, uint256 r, string memory sesi, address pengirim)
        internal
        view
        returns (uint256, uint256)
    {
        uint256 t = _modexp(4, r, P);
        uint256 c = zk.tantangan(y, t, sesi, pengirim);
        return (t, addmod(r, mulmod(c, x, Q), Q));
    }

    function test_BuktiSahDiterima() public {
        (uint256 t, uint256 s) = _bukti(X, R, "KULIAH-01", ani);
        vm.prank(ani);
        zk.hadir(y, t, s, "KULIAH-01");
        assertTrue(zk.sudahHadir(keccak256(abi.encode(y, "KULIAH-01"))));
    }

    function test_BuktiDisalinPengirimLainDitolak() public {
        (uint256 t, uint256 s) = _bukti(X, R, "KULIAH-01", ani);
        vm.prank(address(0xBEEF));
        vm.expectRevert(PresensiZK.BuktiTidakSah.selector);
        zk.hadir(y, t, s, "KULIAH-01");
    }

    function test_BuktiUntukSesiLainDitolak() public {
        (uint256 t, uint256 s) = _bukti(X, R, "KULIAH-01", ani);
        vm.prank(ani);
        vm.expectRevert(PresensiZK.BuktiTidakSah.selector);
        zk.hadir(y, t, s, "KULIAH-02");
    }

    function test_TanpaRahasiaDitolak() public {
        (uint256 t, uint256 s) = _bukti(X + 1, R, "KULIAH-01", ani);
        vm.prank(ani);
        vm.expectRevert(PresensiZK.BuktiTidakSah.selector);
        zk.hadir(y, t, s, "KULIAH-01");
    }

    function test_TidakBolehHadirDuaKali() public {
        (uint256 t, uint256 s) = _bukti(X, R, "KULIAH-01", ani);
        vm.startPrank(ani);
        zk.hadir(y, t, s, "KULIAH-01");
        vm.expectRevert(abi.encodeWithSelector(PresensiZK.SudahHadir.selector, y, "KULIAH-01"));
        zk.hadir(y, t, s, "KULIAH-01");
        vm.stopPrank();
    }

    function test_KunciDiLuarSubgrupDitolak() public {
        uint256 salah = P - 1; // berorde 2, bukan anggota subgrup berorde Q
        vm.expectRevert(abi.encodeWithSelector(PresensiZK.KunciTidakSah.selector, salah));
        zk.daftarKunci(salah);
    }

    function testFuzz_BuktiSahSelaluDiterima(uint256 r) public {
        r = bound(r, 1, Q - 1);
        (uint256 t, uint256 s) = _bukti(X, r, "KULIAH-01", ani);
        vm.prank(ani);
        zk.hadir(y, t, s, "KULIAH-01");
    }
}
