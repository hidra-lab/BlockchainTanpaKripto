// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {LacakKopi} from "../src/LacakKopi.sol";

/// @notice Bab 19: memasang LacakKopi dan mendaftarkan empat aktor rantai pasok kopi.
/// Alamat aktor dibaca dari variabel lingkungan PETANI, PENGOLAH, DISTRIBUTOR, dan PENGECER.
contract DeployBab19 is Script {
    function run() external {
        vm.startBroadcast();
        LacakKopi kopi = new LacakKopi();
        kopi.daftarAktor(vm.envAddress("PETANI"), LacakKopi.Peran.Petani, "Koperasi Tani Gunung Contoh");
        kopi.daftarAktor(vm.envAddress("PENGOLAH"), LacakKopi.Peran.Pengolah, "Sangrai Kopi Contoh");
        kopi.daftarAktor(vm.envAddress("DISTRIBUTOR"), LacakKopi.Peran.Distributor, "Distribusi Nusantara Contoh");
        kopi.daftarAktor(vm.envAddress("PENGECER"), LacakKopi.Peran.Pengecer, "Kafe Contoh");
        vm.stopBroadcast();

        console.log("LacakKopi :", address(kopi));
    }
}
