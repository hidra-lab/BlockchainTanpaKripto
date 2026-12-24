// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Catatan nilai yang hanya menyimpan komitmen bergaram (Bab 23.1)
/// @notice Data pribadi dan garamnya disimpan di luar rantai. Rantai hanya menyimpan SHA-256 dari data bergaram.
///         Bila data dan garam di luar rantai dimusnahkan, komitmen di rantai tidak lagi bisa dikaitkan
///         dengan siapa pun.
contract CatatanBergaram {
    address public immutable kampus;
    mapping(bytes32 => uint64) public waktuCatat; // komitmen => waktu blok

    event Dicatat(bytes32 indexed komitmen);

    error BukanKampus();
    error SudahAda(bytes32 komitmen);

    constructor() {
        kampus = msg.sender;
    }

    function catat(bytes32 komitmen) external {
        if (msg.sender != kampus) revert BukanKampus();
        if (waktuCatat[komitmen] != 0) revert SudahAda(komitmen);
        waktuCatat[komitmen] = uint64(block.timestamp);
        emit Dicatat(komitmen);
    }
}
