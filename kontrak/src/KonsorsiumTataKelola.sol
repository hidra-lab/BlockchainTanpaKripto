// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Tata kelola konsorsium: keanggotaan, piagam, dan keputusan bersama (Bab 25.3)
/// @notice Setiap perubahan (anggota baru, mengeluarkan anggota, mengganti piagam, atau memanggil kontrak lain)
///         harus diusulkan, didukung paling sedikit dua pertiga anggota, lalu menunggu masa tunda sebelum dilaksanakan.
///         Usulan yang tidak dilaksanakan sebelum batas waktunya kedaluwarsa. Anggota boleh mundur kapan saja.
contract KonsorsiumTataKelola {
    enum Status {
        Terbuka,
        Disetujui,
        Ditolak,
        Dilaksanakan,
        Kedaluwarsa
    }

    struct Usulan {
        address pengusul;
        address sasaran;
        bytes data;
        string keterangan;
        uint64 dibuat;
        uint64 disetujuiPada;
        uint32 setuju;
        uint32 tolak;
        bool dilaksanakan;
    }

    uint64 public immutable masaTunda; // detik antara disetujui dan boleh dilaksanakan
    uint64 public immutable masaBerlaku; // detik sejak dibuat sampai usulan kedaluwarsa
    bytes32 public piagam; // hash dokumen piagam konsorsium yang berlaku
    uint256 public versiPiagam;
    address[] public anggota;
    mapping(address => string) public namaAnggota;
    Usulan[] private _usulan;
    mapping(uint256 => mapping(address => bool)) public sudahMemilih;

    event AnggotaMasuk(address indexed akun, string nama);
    event AnggotaKeluar(address indexed akun, string alasan);
    event PiagamDiganti(uint256 versi, bytes32 piagam);
    event UsulanDibuat(uint256 indexed id, address indexed pengusul, address sasaran, string keterangan);
    event Dipilih(uint256 indexed id, address indexed anggota, bool setuju);
    event UsulanDilaksanakan(uint256 indexed id);

    error BukanAnggota(address akun);
    error SudahAnggota(address akun);
    error HanyaLewatUsulan();
    error SudahMemilih(uint256 id, address akun);
    error TidakTerbuka(uint256 id, Status status);
    error BelumBolehDilaksanakan(uint256 id, uint64 bolehSejak);
    error GagalDilaksanakan(bytes alasan);
    error AnggotaTerakhir();

    modifier hanyaAnggota() {
        if (!adalahAnggota(msg.sender)) revert BukanAnggota(msg.sender);
        _;
    }

    modifier hanyaLewatUsulan() {
        if (msg.sender != address(this)) revert HanyaLewatUsulan();
        _;
    }

    constructor(address[] memory akun, string[] memory nama, bytes32 piagam_, uint64 masaTunda_, uint64 masaBerlaku_) {
        for (uint256 i = 0; i < akun.length; i++) {
            _tambah(akun[i], nama[i]);
        }
        piagam = piagam_;
        versiPiagam = 1;
        masaTunda = masaTunda_;
        masaBerlaku = masaBerlaku_;
        emit PiagamDiganti(1, piagam_);
    }

    // ---------- keputusan bersama ----------

    function kuorum() public view returns (uint256) {
        return (anggota.length * 2 + 2) / 3; // dua pertiga, dibulatkan ke atas
    }

    function usulkan(address sasaran, bytes calldata data, string calldata keterangan)
        external
        hanyaAnggota
        returns (uint256 id)
    {
        id = _usulan.length;
        _usulan.push(Usulan(msg.sender, sasaran, data, keterangan, uint64(block.timestamp), 0, 0, 0, false));
        emit UsulanDibuat(id, msg.sender, sasaran, keterangan);
        pilih(id, true); // pengusul otomatis mendukung
    }

    function pilih(uint256 id, bool setuju) public hanyaAnggota {
        Status s = status(id);
        if (s != Status.Terbuka) revert TidakTerbuka(id, s);
        if (sudahMemilih[id][msg.sender]) revert SudahMemilih(id, msg.sender);
        sudahMemilih[id][msg.sender] = true;
        Usulan storage u = _usulan[id];
        if (setuju) {
            u.setuju++;
            if (u.setuju >= kuorum()) u.disetujuiPada = uint64(block.timestamp);
        } else {
            u.tolak++;
        }
        emit Dipilih(id, msg.sender, setuju);
    }

    function laksanakan(uint256 id) external hanyaAnggota {
        Status s = status(id);
        if (s != Status.Disetujui) revert TidakTerbuka(id, s);
        Usulan storage u = _usulan[id];
        if (block.timestamp < u.disetujuiPada + masaTunda) {
            revert BelumBolehDilaksanakan(id, u.disetujuiPada + masaTunda);
        }
        u.dilaksanakan = true;
        (bool ok, bytes memory alasan) = u.sasaran.call(u.data);
        if (!ok) revert GagalDilaksanakan(alasan);
        emit UsulanDilaksanakan(id);
    }

    function status(uint256 id) public view returns (Status) {
        Usulan storage u = _usulan[id];
        if (u.dilaksanakan) return Status.Dilaksanakan;
        if (u.disetujuiPada != 0) return Status.Disetujui;
        if (block.timestamp >= u.dibuat + masaBerlaku) return Status.Kedaluwarsa;
        if (u.tolak > anggota.length - kuorum()) return Status.Ditolak; // kuorum tidak mungkin tercapai lagi
        return Status.Terbuka;
    }

    function usulan(uint256 id) external view returns (Usulan memory) {
        return _usulan[id];
    }

    function jumlahUsulan() external view returns (uint256) {
        return _usulan.length;
    }

    // ---------- hanya bisa dipanggil lewat usulan yang disetujui ----------

    function tambahAnggota(address akun, string calldata nama) external hanyaLewatUsulan {
        _tambah(akun, nama);
    }

    function keluarkanAnggota(address akun, string calldata alasan) external hanyaLewatUsulan {
        _keluarkan(akun, alasan);
    }

    function gantiPiagam(bytes32 piagamBaru) external hanyaLewatUsulan {
        piagam = piagamBaru;
        emit PiagamDiganti(++versiPiagam, piagamBaru);
    }

    // ---------- hak setiap anggota ----------

    function mundur() external hanyaAnggota {
        _keluarkan(msg.sender, "mundur atas kemauan sendiri");
    }

    function adalahAnggota(address akun) public view returns (bool) {
        return bytes(namaAnggota[akun]).length != 0;
    }

    function jumlahAnggota() external view returns (uint256) {
        return anggota.length;
    }

    function _tambah(address akun, string memory nama) private {
        if (adalahAnggota(akun)) revert SudahAnggota(akun);
        anggota.push(akun);
        namaAnggota[akun] = nama;
        emit AnggotaMasuk(akun, nama);
    }

    function _keluarkan(address akun, string memory alasan) private {
        if (!adalahAnggota(akun)) revert BukanAnggota(akun);
        if (anggota.length == 1) revert AnggotaTerakhir();
        for (uint256 i = 0; i < anggota.length; i++) {
            if (anggota[i] == akun) {
                anggota[i] = anggota[anggota.length - 1];
                anggota.pop();
                break;
            }
        }
        delete namaAnggota[akun];
        emit AnggotaKeluar(akun, alasan);
    }
}
