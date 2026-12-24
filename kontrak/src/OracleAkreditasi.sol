// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Oracle status akreditasi program studi dengan kuorum (Bab 16.4)
/// @notice Siapa pun boleh meminta status akreditasi. Beberapa node oracle mengambil data dari luar
///         blockchain dan menjawab. Hasil ditetapkan setelah `kuorum` oracle memberi jawaban yang sama.
contract OracleAkreditasi {
    struct Permintaan {
        string prodi;
        bool selesai;
        string peringkat;
        uint64 berlakuSampai; // detik sejak 1 Januari 1970
    }

    uint8 public immutable kuorum;
    mapping(address => bool) public oracle;
    uint256 public jumlahPermintaan;
    mapping(uint256 => Permintaan) private permintaan;
    mapping(uint256 => mapping(address => bool)) public sudahMenjawab;
    mapping(uint256 => mapping(bytes32 => uint8)) public suara;

    event AkreditasiDiminta(uint256 indexed id, string prodi);
    event JawabanMasuk(uint256 indexed id, address indexed oleh, string peringkat, uint64 berlakuSampai);
    event AkreditasiDitetapkan(uint256 indexed id, string prodi, string peringkat, uint64 berlakuSampai);

    error BukanOracle(address pemanggil);
    error PermintaanTidakAda(uint256 id);
    error PermintaanSelesai(uint256 id);
    error SudahMenjawab(uint256 id, address oleh);
    error KuorumTidakSah(uint8 kuorum, uint256 jumlahOracle);

    constructor(address[] memory daftarOracle, uint8 kuorum_) {
        if (kuorum_ == 0 || kuorum_ > daftarOracle.length) revert KuorumTidakSah(kuorum_, daftarOracle.length);
        for (uint256 i = 0; i < daftarOracle.length; ++i) {
            oracle[daftarOracle[i]] = true;
        }
        kuorum = kuorum_;
    }

    function minta(string calldata prodi) external returns (uint256 id) {
        id = ++jumlahPermintaan; // nomor permintaan dimulai dari 1
        permintaan[id].prodi = prodi;
        emit AkreditasiDiminta(id, prodi);
    }

    function jawab(uint256 id, string calldata peringkat, uint64 berlakuSampai) external {
        if (!oracle[msg.sender]) revert BukanOracle(msg.sender);
        if (id == 0 || id > jumlahPermintaan) revert PermintaanTidakAda(id);
        Permintaan storage p = permintaan[id];
        if (p.selesai) revert PermintaanSelesai(id);
        if (sudahMenjawab[id][msg.sender]) revert SudahMenjawab(id, msg.sender);

        sudahMenjawab[id][msg.sender] = true;
        emit JawabanMasuk(id, msg.sender, peringkat, berlakuSampai);

        bytes32 kunci = keccak256(abi.encode(peringkat, berlakuSampai));
        suara[id][kunci] += 1;
        if (suara[id][kunci] >= kuorum) {
            p.selesai = true;
            p.peringkat = peringkat;
            p.berlakuSampai = berlakuSampai;
            emit AkreditasiDitetapkan(id, p.prodi, peringkat, berlakuSampai);
        }
    }

    function hasil(uint256 id) external view returns (Permintaan memory) {
        return permintaan[id];
    }
}
