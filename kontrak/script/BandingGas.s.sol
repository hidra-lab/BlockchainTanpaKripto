// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script} from "forge-std/Script.sol";
import {RegistriIjazahV2} from "../src/RegistriIjazahV2.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";

/// @notice Bab 14.4: menerbitkan 10 ijazah dengan dua cara, untuk dibandingkan biayanya.
contract BandingGas is Script {
    uint256 constant N = 10;

    function run() external {
        string[] memory nomor = new string[](N);
        bytes32[] memory sj = new bytes32[](N);
        for (uint256 i = 0; i < N; ++i) {
            nomor[i] = string.concat("UNIV-2026-", vm.toString(1001 + i));
            sj[i] = keccak256(abi.encode("ijazah", i));
        }

        vm.startBroadcast();
        (, address saya,) = vm.readCallers(); // akun yang sedang menyiarkan transaksi
        RegistriIjazahV2 v2 = new RegistriIjazahV2();
        RegistriIjazahV3 v3 = new RegistriIjazahV3();
        v2.aturPenerbit(saya, true);
        v3.aturPenerbit(saya, true);
        for (uint256 i = 0; i < N; ++i) {
            v2.terbitkan(nomor[i], sj[i]); // cara lama: 10 transaksi
        }
        v3.terbitkanBanyak(nomor, sj); // cara baru: 1 transaksi
        vm.stopBroadcast();
    }
}
