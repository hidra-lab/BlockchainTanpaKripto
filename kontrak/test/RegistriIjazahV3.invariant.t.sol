// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {RegistriIjazahV3} from "../src/RegistriIjazahV3.sol";

/// @notice Perantara (handler): Foundry memanggil fungsi-fungsi ini secara acak dan berurutan.
contract PerantaraRegistri is Test {
    RegistriIjazahV3 public registri;
    address[3] public kampus = [makeAddr("univA"), makeAddr("univB"), makeAddr("univC")];
    string[] public terbit; // nomor yang berhasil diterbitkan
    mapping(string => bytes32) public sidikJariAsli;
    mapping(string => bool) public sudahDicabut;
    uint256 public jumlahTerbit; // "ghost variable": hitungan versi uji

    constructor(RegistriIjazahV3 r) {
        registri = r;
    }

    function terbitkan(uint256 benihKampus, uint256 benihNomor) external {
        address k = kampus[benihKampus % 3];
        string memory nomor = string.concat("N-", vm.toString(benihNomor % 50));
        bytes32 sj = keccak256(abi.encode(nomor, k));
        vm.prank(k);
        try registri.terbitkan(nomor, sj) {
            terbit.push(nomor);
            sidikJariAsli[nomor] = sj;
            jumlahTerbit += 1;
        } catch {}
    }

    function cabut(uint256 benihKampus, uint256 indeks) external {
        if (terbit.length == 0) return;
        string memory nomor = terbit[indeks % terbit.length];
        vm.prank(kampus[benihKampus % 3]);
        try registri.cabut(nomor, "uji") {
            sudahDicabut[nomor] = true;
        } catch {}
    }

    function jumlahNomor() external view returns (uint256) {
        return terbit.length;
    }
}

/// @notice Uji invarian Bab 14.2: sifat yang harus selalu benar setelah urutan panggilan apa pun.
contract RegistriIjazahV3InvariantTest is Test {
    RegistriIjazahV3 registri;
    PerantaraRegistri perantara;

    function setUp() public {
        registri = new RegistriIjazahV3();
        perantara = new PerantaraRegistri(registri);
        for (uint256 i = 0; i < 3; ++i) {
            registri.aturPenerbit(perantara.kampus(i), true);
        }
        targetContract(address(perantara)); // hanya perantara yang dipanggil secara acak
    }

    function invariant_JumlahIjazahSesuaiHitungan() public view {
        assertEq(registri.jumlahIjazah(), perantara.jumlahTerbit());
    }

    function invariant_IjazahAktifSelaluTerverifikasi() public view {
        for (uint256 i = 0; i < perantara.jumlahNomor(); ++i) {
            string memory nomor = perantara.terbit(i);
            bool sah = registri.verifikasi(nomor, perantara.sidikJariAsli(nomor));
            assertEq(sah, !perantara.sudahDicabut(nomor));
        }
    }
}
