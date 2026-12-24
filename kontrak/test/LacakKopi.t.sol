// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {LacakKopi} from "../src/LacakKopi.sol";

/// @notice Uji Bab 19: alur kopi dari panen sampai kafe, aturan berat, serah terima, dan sensor IoT.
contract LacakKopiTest is Test {
    LacakKopi kopi;
    address petani = makeAddr("petani");
    address pengolah = makeAddr("pengolah");
    address distributor = makeAddr("distributor");
    address pengecer = makeAddr("pengecer");
    uint256 constant KUNCI_SENSOR = 0xA11CE;
    bytes32 constant DATA = keccak256("dokumen");

    function setUp() public {
        kopi = new LacakKopi();
        kopi.daftarAktor(petani, LacakKopi.Peran.Petani, "Koperasi Tani");
        kopi.daftarAktor(pengolah, LacakKopi.Peran.Pengolah, "Sangrai");
        kopi.daftarAktor(distributor, LacakKopi.Peran.Distributor, "Distributor");
        kopi.daftarAktor(pengecer, LacakKopi.Peran.Pengecer, "Kafe");
        vm.prank(distributor);
        kopi.daftarAlat(vm.addr(KUNCI_SENSOR));
    }

    function _satu(string memory id) internal pure returns (string[] memory ids) {
        ids = new string[](1);
        ids[0] = id;
    }

    function _pindah(string memory id, address dari, address ke) internal {
        vm.prank(dari);
        kopi.serahkan(_satu(id), ke, DATA);
        vm.prank(ke);
        kopi.terima(_satu(id), DATA);
    }

    function _pemegang(string memory id) internal view returns (address p) {
        (, p,,,,) = kopi.lot(id);
    }

    function _ditandai(string memory id) internal view returns (bool d) {
        (,,,,, d) = kopi.lot(id);
    }

    function _tandaTangan(uint256 kunci, string memory id, uint16 suhu, uint8 lembap)
        internal
        view
        returns (bytes memory)
    {
        bytes32 pesan = kopi.pesanSensor(id, DATA, suhu, lembap);
        bytes32 h = keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", pesan));
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(kunci, h);
        return abi.encodePacked(r, s, v);
    }

    /// @dev Panen 600 kg, diolah menjadi 100 kg, diserahkan ke pengolah, disangrai menjadi 84 kg, lalu dikemas.
    function _sampaiDikemas() internal {
        vm.prank(petani);
        kopi.panen("LOT", 600_000, DATA);
        vm.prank(petani);
        kopi.olah("LOT", "olah basah dan jemur", 100_000, DATA);
        _pindah("LOT", petani, pengolah);
        vm.prank(pengolah);
        kopi.olah("LOT", "sangrai", 84_000, DATA);
        string[] memory anak = new string[](2);
        anak[0] = "K01";
        anak[1] = "K02";
        vm.prank(pengolah);
        kopi.kemas("LOT", anak, 250, DATA);
    }

    function test_AlurLengkap() public {
        _sampaiDikemas();
        _pindah("K01", pengolah, distributor);
        kopi.catatSensor("K01", DATA, 245, 62, _tandaTangan(KUNCI_SENSOR, "K01", 245, 62));
        _pindah("K01", distributor, pengecer);
        assertEq(_pemegang("K01"), pengecer);
        assertEq(kopi.jumlahPeristiwa("K01"), 6); // kemas, diserahkan, diterima, sensor, diserahkan, diterima
        assertEq(kopi.jumlahPeristiwa("LOT"), 6); // panen, olah, diserahkan, diterima, sangrai, dikemas sebagian
        assertFalse(_ditandai("K01"));
        (string memory induk,,,,,) = kopi.lot("K01");
        assertEq(induk, "LOT");
    }

    function test_BukanPetaniTidakBolehPanen() public {
        vm.prank(pengolah);
        vm.expectRevert(abi.encodeWithSelector(LacakKopi.PeranSalah.selector, LacakKopi.Peran.Petani));
        kopi.panen("LOT", 1000, DATA);
    }

    function test_BukanPemegangTidakBolehMencatat() public {
        vm.prank(petani);
        kopi.panen("LOT", 1000, DATA);
        vm.prank(pengolah);
        vm.expectRevert(abi.encodeWithSelector(LacakKopi.BukanPemegang.selector, "LOT", petani));
        kopi.olah("LOT", "sangrai", 900, DATA);
    }

    function test_BeratTidakBolehBertambah() public {
        vm.startPrank(petani);
        kopi.panen("LOT", 1000, DATA);
        vm.expectRevert(abi.encodeWithSelector(LacakKopi.BeratBertambah.selector, 1000, 1200));
        kopi.olah("LOT", "jemur", 1200, DATA);
        vm.stopPrank();
    }

    function test_KemasMelebihiBeratDitolak() public {
        _sampaiDikemas(); // 84.000 g, sudah 500 g dikemas
        string[] memory anak = new string[](1);
        anak[0] = "K99";
        vm.prank(pengolah);
        vm.expectRevert(abi.encodeWithSelector(LacakKopi.MelebihiBerat.selector, 83_500, 90_000));
        kopi.kemas("LOT", anak, 90_000, DATA);
    }

    function test_SerahTerimaPerluKonfirmasi() public {
        vm.prank(petani);
        kopi.panen("LOT", 1000, DATA);
        vm.prank(petani);
        kopi.serahkan(_satu("LOT"), pengolah, DATA);
        assertEq(_pemegang("LOT"), petani); // belum berpindah sebelum dikonfirmasi
        vm.prank(distributor);
        vm.expectRevert(abi.encodeWithSelector(LacakKopi.BukanCalonPenerima.selector, "LOT"));
        kopi.terima(_satu("LOT"), DATA);
        vm.prank(pengolah);
        kopi.terima(_satu("LOT"), DATA);
        assertEq(_pemegang("LOT"), pengolah);
    }

    function test_PenerimaHarusTerdaftar() public {
        vm.prank(petani);
        kopi.panen("LOT", 1000, DATA);
        address asing = makeAddr("asing");
        vm.prank(petani);
        vm.expectRevert(abi.encodeWithSelector(LacakKopi.PenerimaTidakTerdaftar.selector, asing));
        kopi.serahkan(_satu("LOT"), asing, DATA);
    }

    function test_SensorMelewatiBatasMenandaiLot() public {
        _sampaiDikemas();
        _pindah("K02", pengolah, distributor);
        bytes memory tt = _tandaTangan(KUNCI_SENSOR, "K02", 342, 66);
        vm.expectEmit(false, false, false, true);
        emit LacakKopi.PeringatanSensor("K02", 342, 66);
        kopi.catatSensor("K02", DATA, 342, 66, tt);
        assertTrue(_ditandai("K02"));
    }

    function test_SensorAsingDitolak() public {
        _sampaiDikemas();
        _pindah("K01", pengolah, distributor);
        address asing = vm.addr(0xBADBAD);
        bytes memory tt = _tandaTangan(0xBADBAD, "K01", 200, 50); // dibuat dulu: ia memanggil kontrak
        vm.expectRevert(abi.encodeWithSelector(LacakKopi.AlatBukanMilikPemegang.selector, asing));
        kopi.catatSensor("K01", DATA, 200, 50, tt);
    }

    function test_DataSensorDiubahDitolak() public {
        _sampaiDikemas();
        _pindah("K01", pengolah, distributor);
        bytes memory tt = _tandaTangan(KUNCI_SENSOR, "K01", 342, 66);
        // gateway mencoba melaporkan suhu lebih rendah daripada yang ditandatangani sensor:
        // tanda tangan dipulihkan menjadi alamat lain yang bukan sensor terdaftar
        vm.expectPartialRevert(LacakKopi.AlatBukanMilikPemegang.selector);
        kopi.catatSensor("K01", DATA, 250, 66, tt);
        assertFalse(_ditandai("K01"));
    }

    function test_SensorTidakBolehDiulang() public {
        _sampaiDikemas();
        _pindah("K01", pengolah, distributor);
        bytes memory tt = _tandaTangan(KUNCI_SENSOR, "K01", 245, 62);
        kopi.catatSensor("K01", DATA, 245, 62, tt);
        vm.expectRevert(LacakKopi.SensorSudahDicatat.selector);
        kopi.catatSensor("K01", DATA, 245, 62, tt);
    }

    function testFuzz_KemasTidakPernahMelebihiBerat(uint32 berat, uint8 jumlah) public {
        vm.assume(jumlah > 0 && berat > 0 && uint256(berat) * jumlah <= type(uint32).max);
        vm.prank(petani);
        kopi.panen("LOT", 600_000, DATA);
        _pindah("LOT", petani, pengolah);
        string[] memory anak = new string[](jumlah);
        for (uint256 i = 0; i < jumlah; ++i) {
            anak[i] = string.concat("K", vm.toString(i));
        }
        vm.prank(pengolah);
        if (uint256(berat) * jumlah > 600_000) {
            vm.expectRevert();
            kopi.kemas("LOT", anak, berat, DATA);
        } else {
            kopi.kemas("LOT", anak, berat, DATA);
            (,,,, uint32 dikemas,) = kopi.lot("LOT");
            assertLe(dikemas, 600_000);
        }
    }
}
