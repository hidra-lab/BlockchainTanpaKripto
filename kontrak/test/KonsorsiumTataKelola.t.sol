// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {KonsorsiumTataKelola} from "../src/KonsorsiumTataKelola.sol";
import {RegistriPenerbit} from "../src/RegistriPenerbit.sol";

/// @notice Uji Bab 25.3: kuorum dua pertiga, masa tunda, kedaluwarsa, keanggotaan, dan pengendalian registri.
contract KonsorsiumTataKelolaTest is Test {
    KonsorsiumTataKelola k;
    RegistriPenerbit r;
    address kampusA = address(0xA);
    address kampusB = address(0xB);
    address kementerian = address(0xC);
    address industri = address(0xD);

    function setUp() public {
        address[] memory akun = new address[](3);
        string[] memory nama = new string[](3);
        (akun[0], akun[1], akun[2]) = (kampusA, kampusB, kementerian);
        (nama[0], nama[1], nama[2]) = ("Kampus A", "Kampus B", "Kementerian");
        k = new KonsorsiumTataKelola(akun, nama, keccak256("piagam v1"), 1 days, 7 days);
        r = new RegistriPenerbit(address(k));
    }

    function _usulTambahPenerbit(address oleh, address akun) internal returns (uint256) {
        vm.prank(oleh);
        return k.usulkan(address(r), abi.encodeCall(RegistriPenerbit.tambahPenerbit, (akun)), "tambah penerbit");
    }

    function test_KuorumDuaPertiga() public {
        assertEq(k.kuorum(), 2); // 3 anggota
        uint256 id = _usulTambahPenerbit(kampusA, kampusA);
        assertEq(uint256(k.status(id)), uint256(KonsorsiumTataKelola.Status.Terbuka));
        vm.prank(kampusB);
        k.pilih(id, true);
        assertEq(uint256(k.status(id)), uint256(KonsorsiumTataKelola.Status.Disetujui));
    }

    function test_MasaTundaSebelumDilaksanakan() public {
        uint256 id = _usulTambahPenerbit(kampusA, kampusA);
        vm.prank(kampusB);
        k.pilih(id, true);
        vm.prank(kampusA);
        vm.expectRevert(
            abi.encodeWithSelector(KonsorsiumTataKelola.BelumBolehDilaksanakan.selector, id, block.timestamp + 1 days)
        );
        k.laksanakan(id);
        vm.warp(block.timestamp + 1 days);
        vm.prank(kampusA);
        k.laksanakan(id);
        assertTrue(r.penerbit(kampusA));
    }

    function test_SatuAnggotaTidakBisaSendirian() public {
        uint256 id = _usulTambahPenerbit(kampusA, kampusA);
        vm.warp(block.timestamp + 1 days);
        vm.prank(kampusA);
        vm.expectRevert(
            abi.encodeWithSelector(
                KonsorsiumTataKelola.TidakTerbuka.selector, id, KonsorsiumTataKelola.Status.Terbuka
            )
        );
        k.laksanakan(id);
        vm.prank(kampusA);
        vm.expectRevert(RegistriPenerbit.BukanPengelola.selector);
        r.tambahPenerbit(kampusA);
    }

    function test_DuaPenolakanMenggagalkan() public {
        uint256 id = _usulTambahPenerbit(kampusA, kampusA);
        vm.prank(kampusB);
        k.pilih(id, false);
        vm.prank(kementerian);
        k.pilih(id, false);
        assertEq(uint256(k.status(id)), uint256(KonsorsiumTataKelola.Status.Ditolak));
    }

    function test_UsulanKedaluwarsa() public {
        uint256 id = _usulTambahPenerbit(kampusA, kampusA);
        vm.warp(block.timestamp + 7 days);
        assertEq(uint256(k.status(id)), uint256(KonsorsiumTataKelola.Status.Kedaluwarsa));
        vm.prank(kampusB);
        vm.expectRevert(
            abi.encodeWithSelector(
                KonsorsiumTataKelola.TidakTerbuka.selector, id, KonsorsiumTataKelola.Status.Kedaluwarsa
            )
        );
        k.pilih(id, true);
    }

    function test_AnggotaBaruMengubahKuorum() public {
        vm.prank(kampusA);
        uint256 id = k.usulkan(address(k), abi.encodeCall(KonsorsiumTataKelola.tambahAnggota, (industri, "Industri")), "");
        vm.prank(kementerian);
        k.pilih(id, true);
        vm.warp(block.timestamp + 1 days);
        vm.prank(kementerian);
        k.laksanakan(id);
        assertTrue(k.adalahAnggota(industri));
        assertEq(k.kuorum(), 3); // 4 anggota: dua pertiga dibulatkan ke atas
    }

    function test_FungsiKeanggotaanHanyaLewatUsulan() public {
        vm.prank(kampusA);
        vm.expectRevert(KonsorsiumTataKelola.HanyaLewatUsulan.selector);
        k.tambahAnggota(industri, "Industri");
    }

    function test_GantiPiagamDanMundur() public {
        vm.prank(kampusA);
        uint256 id = k.usulkan(address(k), abi.encodeCall(KonsorsiumTataKelola.gantiPiagam, (keccak256("v2"))), "");
        vm.prank(kampusB);
        k.pilih(id, true);
        vm.warp(block.timestamp + 1 days);
        vm.prank(kampusB);
        k.laksanakan(id);
        assertEq(k.versiPiagam(), 2);
        vm.prank(kementerian);
        k.mundur();
        assertEq(k.jumlahAnggota(), 2);
        assertFalse(k.adalahAnggota(kementerian));
    }

    function test_BukanAnggotaTidakBisaMengusulkan() public {
        vm.prank(industri);
        vm.expectRevert(abi.encodeWithSelector(KonsorsiumTataKelola.BukanAnggota.selector, industri));
        k.usulkan(address(r), "", "");
    }
}
