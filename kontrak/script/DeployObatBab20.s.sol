// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {ObatAsli} from "../src/ObatAsli.sol";

/// @notice Bab 20.4: memasang ObatAsli, lalu memberi peran kepada produsen dan apotek.
/// Alamat dibaca dari variabel lingkungan PRODUSEN dan APOTEK.
contract DeployObatBab20 is Script {
    function run() external {
        vm.startBroadcast();
        ObatAsli obat = new ObatAsli();
        obat.aturPeran(vm.envAddress("PRODUSEN"), ObatAsli.Peran.Produsen);
        obat.aturPeran(vm.envAddress("APOTEK"), ObatAsli.Peran.Apotek);
        vm.stopBroadcast();

        console.log("ObatAsli :", address(obat));
    }
}
