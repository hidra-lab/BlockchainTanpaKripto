// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";
import {ArsipIjazah} from "../src/ArsipIjazah.sol";
import {OracleAkreditasi} from "../src/OracleAkreditasi.sol";
import {PenyimpanData} from "../src/PenyimpanData.sol";

/// @notice Bab 16: memasang empat kontrak sekaligus.
/// PENERBIT = alamat kampus (dipisah koma), ORACLE = alamat node oracle (dipisah koma), KUORUM = angka.
contract DeployBab16 is Script {
    function run() external {
        address[] memory penerbit = vm.envAddress("PENERBIT", ",");
        address[] memory daftarOracle = vm.envAddress("ORACLE", ",");
        uint8 kuorum = uint8(vm.envUint("KUORUM"));

        vm.startBroadcast();
        RegistriIjazahV3 registri = new RegistriIjazahV3();
        for (uint256 i = 0; i < penerbit.length; ++i) {
            registri.aturPenerbit(penerbit[i], true);
        }
        ArsipIjazah arsip = new ArsipIjazah(registri);
        OracleAkreditasi oracle = new OracleAkreditasi(daftarOracle, kuorum);
        PenyimpanData penyimpan = new PenyimpanData();
        vm.stopBroadcast();

        console.log("RegistriIjazahV3 :", address(registri));
        console.log("ArsipIjazah      :", address(arsip));
        console.log("OracleAkreditasi :", address(oracle));
        console.log("PenyimpanData    :", address(penyimpan));
        console.log("Kuorum oracle    :", kuorum, "dari", daftarOracle.length);
    }
}
