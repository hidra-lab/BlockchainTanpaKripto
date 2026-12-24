// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {MultisigInstitusi} from "../src/MultisigInstitusi.sol";
import {RegistriSertifikat} from "../src/RegistriSertifikat.sol";

/// @notice Uji Bab 22.3: multisig 2-dari-3, kunci bocor, dan rotasi penandatangan.
contract MultisigInstitusiTest is Test {
    MultisigInstitusi ms;
    RegistriSertifikat reg;
    address rektor = makeAddr("rektor");
    address wakil = makeAddr("wakil");
    address biro = makeAddr("biro");
    address biroBaru = makeAddr("biroBaru");
    bytes data;

    function setUp() public {
        address[] memory daftar = new address[](3);
        daftar[0] = rektor;
        daftar[1] = wakil;
        daftar[2] = biro;
        ms = new MultisigInstitusi(daftar, 2);
        reg = new RegistriSertifikat(address(ms));
        data = abi.encodeCall(RegistriSertifikat.terbitkan, ("SERT-001", keccak256("isi")));
    }

    function test_SatuKunciTidakCukup() public {
        vm.startPrank(biro);
        uint256 id = ms.ajukan(address(reg), data, "terbitkan SERT-001");
        vm.expectRevert(abi.encodeWithSelector(MultisigInstitusi.BelumCukup.selector, 1, 2));
        ms.jalankan(id);
        vm.stopPrank();
    }

    function test_DuaDariTigaMenerbitkan() public {
        vm.prank(rektor);
        uint256 id = ms.ajukan(address(reg), data, "terbitkan SERT-001");
        vm.prank(wakil);
        ms.setujui(id);
        vm.prank(wakil);
        ms.jalankan(id);
        assertEq(reg.sertifikat("SERT-001"), keccak256("isi"));
        vm.prank(rektor);
        vm.expectRevert(abi.encodeWithSelector(MultisigInstitusi.SudahDijalankan.selector, id));
        ms.jalankan(id);
    }

    function test_LangsungKeRegistriDitolak() public {
        vm.prank(rektor);
        vm.expectRevert(abi.encodeWithSelector(RegistriSertifikat.BukanPemilik.selector, rektor));
        reg.terbitkan("SERT-002", keccak256("x"));
    }

    function test_RotasiKunciLewatUsulan() public {
        vm.prank(rektor);
        vm.expectRevert(MultisigInstitusi.HanyaLewatMultisig.selector);
        ms.gantiPenandatangan(biro, biroBaru);

        bytes memory ganti = abi.encodeCall(MultisigInstitusi.gantiPenandatangan, (biro, biroBaru));
        vm.prank(rektor);
        uint256 id = ms.ajukan(address(ms), ganti, "ganti kunci biro yang bocor");
        vm.prank(wakil);
        ms.setujui(id);
        vm.prank(wakil);
        ms.jalankan(id);
        assertFalse(ms.adalahPenandatangan(biro));
        assertTrue(ms.adalahPenandatangan(biroBaru));

        vm.prank(biro);
        vm.expectRevert(abi.encodeWithSelector(MultisigInstitusi.BukanPenandatangan.selector, biro));
        ms.ajukan(address(reg), data, "dari kunci lama");
    }

    function test_AmbangTidakSah() public {
        address[] memory daftar = new address[](2);
        daftar[0] = rektor;
        daftar[1] = wakil;
        vm.expectRevert(abi.encodeWithSelector(MultisigInstitusi.AmbangTidakSah.selector, 3, 2));
        new MultisigInstitusi(daftar, 3);
    }

    function test_TidakBolehMenyetujuiDuaKali() public {
        vm.startPrank(rektor);
        uint256 id = ms.ajukan(address(reg), data, "terbitkan SERT-001");
        vm.expectRevert(abi.encodeWithSelector(MultisigInstitusi.SudahMenyetujui.selector, id, rektor));
        ms.setujui(id);
        vm.stopPrank();
    }
}
