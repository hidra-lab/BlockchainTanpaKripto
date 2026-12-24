// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {IzinRekamMedis} from "../src/IzinRekamMedis.sol";

/// @notice Bab 20: memasang IzinRekamMedis dan mendaftarkan tiga fasilitas kesehatan.
/// Alamat faskes dibaca dari variabel lingkungan PUSKESMAS, RS, dan LAB. Hanya RS yang punya layanan darurat.
contract DeployBab20 is Script {
    function run() external {
        vm.startBroadcast();
        IzinRekamMedis rm = new IzinRekamMedis();
        rm.daftarFaskes(vm.envAddress("PUSKESMAS"), "Puskesmas Sehat Contoh", false);
        rm.daftarFaskes(vm.envAddress("RS"), "RSU Contoh", true);
        rm.daftarFaskes(vm.envAddress("LAB"), "Laboratorium Klinik Contoh", false);
        vm.stopBroadcast();

        console.log("IzinRekamMedis :", address(rm));
    }
}
