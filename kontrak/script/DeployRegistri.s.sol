// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";

/// @notice Bab 14.3: memasang RegistriIjazahV3 dan mendaftarkan kampus penerbit.
/// Daftar penerbit dibaca dari variabel lingkungan PENERBIT (alamat dipisah koma).
contract DeployRegistri is Script {
    function run() external returns (RegistriIjazahV3 registri) {
        address[] memory daftar = vm.envAddress("PENERBIT", ",");

        vm.startBroadcast(); // semua panggilan sesudah ini dikirim sebagai transaksi
        registri = new RegistriIjazahV3();
        for (uint256 i = 0; i < daftar.length; ++i) {
            registri.aturPenerbit(daftar[i], true);
        }
        vm.stopBroadcast();

        console.log("RegistriIjazahV3 :", address(registri));
        console.log("Pemilik          :", registri.pemilik());
        console.log("Jumlah penerbit  :", daftar.length);
    }
}
