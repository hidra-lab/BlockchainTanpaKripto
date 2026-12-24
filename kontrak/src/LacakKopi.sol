// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Ketertelusuran kopi dari kebun sampai kafe (Bab 19)
/// @notice Setiap lot punya satu pemegang. Hanya pemegang yang boleh mencatat peristiwa,
///         serah terima butuh konfirmasi penerima, dan berat lot tidak boleh bertambah.
///         Data rinci setiap peristiwa disimpan di luar rantai; kontrak hanya menyimpan sidik jarinya.
contract LacakKopi {
    enum Peran {
        Tidak,
        Petani,
        Pengolah,
        Distributor,
        Pengecer
    }

    struct Aktor {
        Peran peran;
        string nama;
    }

    struct Lot {
        string induk; // kosong untuk lot hasil panen
        address pemegang; // pihak yang sedang memegang barang
        address calonPenerima; // diisi saat serah terima belum dikonfirmasi
        uint32 beratGram;
        uint32 sudahDikemasGram; // berat yang sudah dipecah menjadi lot anak
        bool ditandai; // pernah melewati batas suhu atau kelembapan
    }

    struct Peristiwa {
        address aktor;
        string jenis;
        bytes32 sidikData;
        uint64 waktu;
    }

    uint16 public constant BATAS_SUHU_X10 = 300; // 30,0 derajat Celsius, batas contoh konsorsium
    uint8 public constant BATAS_KELEMBAPAN = 70; // persen

    address public immutable pemilik;
    mapping(address => Aktor) public aktor;
    mapping(address => address) public pemilikAlat; // sensor IoT => aktor yang memasangnya
    mapping(string => Lot) public lot;
    mapping(string => Peristiwa[]) private riwayatLot;
    mapping(bytes32 => bool) public sensorTercatat; // mencegah ringkasan yang sama dikirim ulang

    event Dicatat(string id, address indexed aktor, string jenis, bytes32 sidikData);
    event PeringatanSensor(string id, uint16 maksSuhuX10, uint8 maksKelembapan);

    error BukanPemilik();
    error PeranSalah(Peran dibutuhkan);
    error LotSudahAda(string id);
    error LotTidakAda(string id);
    error BukanPemegang(string id, address pemegang);
    error BukanCalonPenerima(string id);
    error PenerimaTidakTerdaftar(address penerima);
    error BeratBertambah(uint32 lama, uint32 baru);
    error MelebihiBerat(uint32 sisaGram, uint32 dimintaGram);
    error TandaTanganTidakSah();
    error AlatBukanMilikPemegang(address alat);
    error SensorSudahDicatat();

    constructor() {
        pemilik = msg.sender;
    }

    modifier hanyaPemegang(string calldata id) {
        Lot storage l = lot[id];
        if (l.pemegang == address(0)) revert LotTidakAda(id);
        if (l.pemegang != msg.sender) revert BukanPemegang(id, l.pemegang);
        _;
    }

    function daftarAktor(address akun, Peran peran, string calldata nama) external {
        if (msg.sender != pemilik) revert BukanPemilik();
        aktor[akun] = Aktor({peran: peran, nama: nama});
    }

    /// @notice Aktor mendaftarkan sensor miliknya; alamat sensor berasal dari kunci di dalam perangkat.
    function daftarAlat(address alat) external {
        if (aktor[msg.sender].peran == Peran.Tidak) revert PenerimaTidakTerdaftar(msg.sender);
        pemilikAlat[alat] = msg.sender;
    }

    function panen(string calldata id, uint32 beratGram, bytes32 sidikData) external {
        if (aktor[msg.sender].peran != Peran.Petani) revert PeranSalah(Peran.Petani);
        if (lot[id].pemegang != address(0)) revert LotSudahAda(id);
        Lot storage l = lot[id];
        l.pemegang = msg.sender;
        l.beratGram = beratGram;
        _catat(id, "panen", sidikData);
    }

    /// @notice Pengolahan yang bisa mengubah berat, misalnya penjemuran atau penyangraian.
    function olah(string calldata id, string calldata jenis, uint32 beratBaruGram, bytes32 sidikData)
        external
        hanyaPemegang(id)
    {
        Lot storage l = lot[id];
        if (beratBaruGram > l.beratGram) revert BeratBertambah(l.beratGram, beratBaruGram);
        l.beratGram = beratBaruGram;
        _catat(id, jenis, sidikData);
    }

    /// @notice Memecah lot menjadi kemasan. Total berat kemasan tidak boleh melebihi sisa lot induk.
    function kemas(string calldata induk, string[] calldata idAnak, uint32 beratPerKemasan, bytes32 sidikData)
        external
        hanyaPemegang(induk)
    {
        if (aktor[msg.sender].peran != Peran.Pengolah) revert PeranSalah(Peran.Pengolah);
        Lot storage l = lot[induk];
        uint32 sisa = l.beratGram - l.sudahDikemasGram;
        uint32 diminta = beratPerKemasan * uint32(idAnak.length);
        if (diminta > sisa) revert MelebihiBerat(sisa, diminta);
        l.sudahDikemasGram += diminta;
        for (uint256 i = 0; i < idAnak.length; ++i) {
            if (lot[idAnak[i]].pemegang != address(0)) revert LotSudahAda(idAnak[i]);
            Lot storage a = lot[idAnak[i]];
            a.induk = induk;
            a.pemegang = msg.sender;
            a.beratGram = beratPerKemasan;
            _catat(idAnak[i], "kemas", sidikData);
        }
        _catat(induk, "dikemas sebagian", sidikData);
    }

    /// @notice Langkah pertama serah terima: pemegang menunjuk penerima.
    function serahkan(string[] calldata ids, address penerima, bytes32 sidikData) external {
        if (aktor[penerima].peran == Peran.Tidak) revert PenerimaTidakTerdaftar(penerima);
        for (uint256 i = 0; i < ids.length; ++i) {
            Lot storage l = lot[ids[i]];
            if (l.pemegang != msg.sender) revert BukanPemegang(ids[i], l.pemegang);
            l.calonPenerima = penerima;
            _catat(ids[i], "diserahkan", sidikData);
        }
    }

    /// @notice Langkah kedua serah terima: penerima mengonfirmasi barang sudah diterima.
    function terima(string[] calldata ids, bytes32 sidikData) external {
        for (uint256 i = 0; i < ids.length; ++i) {
            Lot storage l = lot[ids[i]];
            if (l.calonPenerima != msg.sender) revert BukanCalonPenerima(ids[i]);
            l.pemegang = msg.sender;
            l.calonPenerima = address(0);
            _catat(ids[i], "diterima", sidikData);
        }
    }

    function pesanSensor(string calldata id, bytes32 sidikBacaan, uint16 maksSuhuX10, uint8 maksKelembapan)
        public
        view
        returns (bytes32)
    {
        return keccak256(abi.encode(block.chainid, address(this), id, sidikBacaan, maksSuhuX10, maksKelembapan));
    }

    /// @notice Ringkasan bacaan sensor, ditandatangani oleh sensor milik pemegang lot.
    ///         Siapa pun boleh mengirimkannya (misalnya gateway), karena keasliannya dari tanda tangan.
    function catatSensor(
        string calldata id,
        bytes32 sidikBacaan,
        uint16 maksSuhuX10,
        uint8 maksKelembapan,
        bytes calldata tandaTangan
    ) external {
        Lot storage l = lot[id];
        if (l.pemegang == address(0)) revert LotTidakAda(id);
        bytes32 pesan = pesanSensor(id, sidikBacaan, maksSuhuX10, maksKelembapan);
        if (sensorTercatat[pesan]) revert SensorSudahDicatat();
        address alat = _pemulih(pesan, tandaTangan);
        if (pemilikAlat[alat] != l.pemegang) revert AlatBukanMilikPemegang(alat);
        sensorTercatat[pesan] = true;
        _catatOleh(id, alat, "sensor", sidikBacaan);
        if (maksSuhuX10 > BATAS_SUHU_X10 || maksKelembapan > BATAS_KELEMBAPAN) {
            l.ditandai = true;
            emit PeringatanSensor(id, maksSuhuX10, maksKelembapan);
        }
    }

    function jumlahPeristiwa(string calldata id) external view returns (uint256) {
        return riwayatLot[id].length;
    }

    function peristiwa(string calldata id, uint256 i) external view returns (Peristiwa memory) {
        return riwayatLot[id][i];
    }

    function _catat(string calldata id, string memory jenis, bytes32 sidikData) private {
        _catatOleh(id, msg.sender, jenis, sidikData);
    }

    function _catatOleh(string calldata id, address oleh, string memory jenis, bytes32 sidikData) private {
        riwayatLot[id].push(
            Peristiwa({aktor: oleh, jenis: jenis, sidikData: sidikData, waktu: uint64(block.timestamp)})
        );
        emit Dicatat(id, oleh, jenis, sidikData);
    }

    /// @dev Memulihkan alamat penanda tangan pesan EIP-191 ("\x19Ethereum Signed Message:\n32" + hash).
    function _pemulih(bytes32 hash, bytes calldata tt) private pure returns (address) {
        if (tt.length != 65) revert TandaTanganTidakSah();
        bytes32 r = bytes32(tt[0:32]);
        bytes32 s = bytes32(tt[32:64]);
        uint8 v = uint8(tt[64]);
        // s di paruh atas kurva ditolak agar satu pesan tidak punya dua tanda tangan sah
        if (uint256(s) > 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0) {
            revert TandaTanganTidakSah();
        }
        address a = ecrecover(keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", hash)), v, r, s);
        if (a == address(0)) revert TandaTanganTidakSah();
        return a;
    }
}
