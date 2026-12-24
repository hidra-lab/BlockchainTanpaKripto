// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";
import {TranskripKredit} from "../src/TranskripKredit.sol";

/// @notice Bab 18: registri ijazah dan transkrip kredit. PENERBIT = alamat kampus, dipisah koma.
contract DeployBab18 is Script {
    function run() external {
        address[] memory kampus = vm.envAddress("PENERBIT", ",");

        vm.startBroadcast();
        RegistriIjazahV3 registri = new RegistriIjazahV3();
        for (uint256 i = 0; i < kampus.length; ++i) {
            registri.aturPenerbit(kampus[i], true);
        }
        TranskripKredit kredit = new TranskripKredit(registri);
        vm.stopBroadcast();

        console.log("RegistriIjazahV3 :", address(registri));
        console.log("TranskripKredit  :", address(kredit));
        console.log("Kampus terdaftar :", kampus.length);
    }
}
