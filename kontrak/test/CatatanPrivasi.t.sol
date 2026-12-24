// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {CatatanNaif} from "../src/CatatanNaif.sol";
import {CatatanBergaram} from "../src/CatatanBergaram.sol";

/// @notice Uji Bab 23.1: hapus() hanya mengosongkan state terkini, sedangkan komitmen bergaram tidak membuka data.
contract CatatanPrivasiTest is Test {
    function test_HapusMengosongkanStateTerkini() public {
        CatatanNaif c = new CatatanNaif();
        c.catat("2026150042", "Ani Lestari", 342);
        (string memory nama, uint16 ipk) = c.mahasiswa("2026150042");
        assertEq(nama, "Ani Lestari");
        assertEq(ipk, 342);
        c.hapus("2026150042");
        (nama, ipk) = c.mahasiswa("2026150042");
        assertEq(bytes(nama).length, 0);
        assertEq(ipk, 0);
    }

    function test_HanyaKampusYangMencatat() public {
        CatatanNaif c = new CatatanNaif();
        vm.prank(address(0xBEEF));
        vm.expectRevert(CatatanNaif.BukanKampus.selector);
        c.catat("2026150042", "Ani Lestari", 342);
    }

    function test_KomitmenTidakBolehGanda() public {
        CatatanBergaram c = new CatatanBergaram();
        bytes32 k = sha256(abi.encodePacked("data bergaram"));
        c.catat(k);
        assertGt(c.waktuCatat(k), 0);
        vm.expectRevert(abi.encodeWithSelector(CatatanBergaram.SudahAda.selector, k));
        c.catat(k);
    }
}
