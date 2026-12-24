// Bab 15 - Logika utama DApp BlockchainTanpaKripto: membaca, memverifikasi, dan menulis ke RegistriIjazahV3.
import { Contract, JsonRpcProvider, getAddress } from "./lib/ethers.min.js";
import { bacaBerkasIjazah } from "./sidikjari.js";
import { hubungkan, pantauDompet, adaDompet } from "./dompet.js";

const $ = (id) => document.getElementById(id);
const pendek = (a) => a.slice(0, 6) + "…" + a.slice(-4);

// ---------- 15.2 Membaca tanpa dompet ----------
const cfg = await (await fetch("kontrak.json")).json();
cfg.alamat = getAddress(cfg.alamat); // tulis ulang dengan huruf besar-kecil checksum (EIP-55)
const penyediaBaca = new JsonRpcProvider(cfg.rpc, cfg.chainId, { staticNetwork: true, pollingInterval: 1000 });
const registriBaca = new Contract(cfg.alamat, cfg.abi, penyediaBaca);
let registriTulis = null; // diisi setelah dompet terhubung

async function muatStatus() {
  const [blok, jumlah, pemilik] = await Promise.all([
    penyediaBaca.getBlockNumber(), registriBaca.jumlahIjazah(), registriBaca.pemilik()]);
  $("st-jaringan").textContent = `Chain ID ${cfg.chainId}, blok terbaru ${blok}`;
  $("st-kontrak").textContent = cfg.alamat;
  $("st-jumlah").textContent = jumlah.toString();
  $("st-pemilik").textContent = pemilik;
}

// ---------- 15.2 Verifikasi ijazah (siapa saja, tanpa dompet) ----------
async function verifikasi() {
  const berkas = $("v-berkas").files[0];
  if (!berkas) return tulis("v-hasil", "Pilih berkas ijazah JSON terlebih dahulu.", "info");
  const { ijazah, sidikJari } = await bacaBerkasIjazah(berkas);
  const tercatat = await registriBaca.lihat(ijazah.nomor);
  let pesan, jenis;
  if (tercatat.waktuTerbit === 0n) {
    [pesan, jenis] = [`Nomor ${ijazah.nomor} belum pernah diterbitkan di blockchain.`, "gagal"];
  } else if (tercatat.dicabut) {
    [pesan, jenis] = [`Ijazah ${ijazah.nomor} sudah DICABUT oleh penerbitnya.`, "gagal"];
  } else if (tercatat.sidikJari !== sidikJari) {
    [pesan, jenis] = [`TIDAK COCOK: isi berkas berbeda dengan ijazah ${ijazah.nomor} yang diterbitkan.`, "gagal"];
  } else {
    [pesan, jenis] = [`SAH: ijazah ${ijazah.nomor} atas nama ${ijazah.nama} cocok dengan catatan blockchain.`, "ok"];
  }
  tulis("v-hasil", pesan, jenis);
  $("v-detail").textContent = [
    `Sidik jari berkas   : ${sidikJari}`,
    `Sidik jari tercatat : ${tercatat.waktuTerbit === 0n ? "-" : tercatat.sidikJari}`,
    `Penerbit            : ${tercatat.waktuTerbit === 0n ? "-" : tercatat.penerbit}`,
    `Waktu terbit        : ${tercatat.waktuTerbit === 0n ? "-" : waktu(tercatat.waktuTerbit)}`,
  ].join("\n");
}

// ---------- 15.3 Menghubungkan dompet ----------
async function hubungkanDompet() {
  try {
    const { akun, signer } = await hubungkan(cfg);
    registriTulis = registriBaca.connect(signer);
    const [pemilik, bolehTerbit] = await Promise.all([registriBaca.pemilik(), registriBaca.penerbit(akun)]);
    const peran = akun.toLowerCase() === pemilik.toLowerCase() ? "Pemilik konsorsium"
      : bolehTerbit ? "Penerbit (kampus)" : "Bukan penerbit";
    $("d-akun").textContent = akun;
    $("d-peran").textContent = peran;
    $("d-tombol").textContent = "Terhubung";
    for (const id of ["t-kirim", "c-kirim"]) $(id).disabled = !bolehTerbit;
    tulis("d-pesan", bolehTerbit ? "Akun ini boleh menerbitkan dan mencabut ijazah."
      : "Akun ini hanya bisa memverifikasi. Minta pemilik mendaftarkannya sebagai penerbit.", bolehTerbit ? "ok" : "info");
  } catch (e) {
    tulis("d-pesan", pesanGalat(e), "gagal");
  }
}

// Bila pengguna pindah ke jaringan lain di dompet, transaksi tidak boleh dikirim ke sana.
function jaringanBerubah(chainId) {
  if (Number(chainId) === cfg.chainId) return;
  registriTulis = null;
  for (const id of ["t-kirim", "c-kirim"]) $(id).disabled = true;
  $("d-tombol").textContent = "Hubungkan Dompet";
  tulis("d-pesan", `Dompet pindah ke chain ${Number(chainId)}. Klik Hubungkan Dompet untuk kembali ke chain ${cfg.chainId}.`, "gagal");
}

// ---------- 15.4 Menulis: terbitkan dan cabut ----------
async function terbitkan() {
  const berkas = $("t-berkas").files[0];
  if (!berkas) return tulis("t-hasil", "Pilih berkas ijazah JSON terlebih dahulu.", "info");
  const { ijazah, sidikJari } = await bacaBerkasIjazah(berkas);
  await kirim("t-hasil", () => registriTulis.terbitkan(ijazah.nomor, sidikJari), `Ijazah ${ijazah.nomor} diterbitkan`);
}

async function cabut() {
  const nomor = $("c-nomor").value.trim(), alasan = $("c-alasan").value.trim();
  if (!nomor || !alasan) return tulis("c-hasil", "Isi nomor dan alasan pencabutan.", "info");
  await kirim("c-hasil", () => registriTulis.cabut(nomor, alasan), `Ijazah ${nomor} dicabut`);
}

// Pola umum transaksi: minta tanda tangan, tunggu masuk blok, tampilkan hasil atau galat.
async function kirim(idHasil, buatTransaksi, judul) {
  try {
    tulis(idHasil, "Menunggu persetujuan di dompet…", "info");
    const tx = await buatTransaksi();
    tulis(idHasil, `Terkirim (${pendek(tx.hash)}), menunggu masuk blok…`, "info");
    const r = await tx.wait();
    tulis(idHasil, `${judul}. Blok ${r.blockNumber}, gas ${r.gasUsed}, hash ${pendek(r.hash)}.`, "ok");
  } catch (e) {
    tulis(idHasil, pesanGalat(e), "gagal");
  }
}

// Menerjemahkan galat dompet dan custom error kontrak menjadi pesan yang mudah dipahami.
function pesanGalat(e) {
  if (e.code === "ACTION_REJECTED" || e.code === 4001) return "Transaksi dibatalkan di dompet.";
  const r = e.revert ?? (e.data ? registriBaca.interface.parseError(e.data) : null);
  if (r) {
    const [a, b] = r.args;
    switch (r.name) {
      case "BukanPenerbit": return `Akun ${pendek(a)} belum terdaftar sebagai penerbit.`;
      case "BukanPemilik": return `Akun ${pendek(a)} bukan pemilik konsorsium.`;
      case "NomorSudahAda": return `Nomor ${a} sudah pernah diterbitkan.`;
      case "NomorTidakAda": return `Nomor ${a} tidak ditemukan.`;
      case "BukanPenerbitAsli": return `Ijazah ${a} hanya bisa dicabut oleh penerbitnya (${pendek(b)}).`;
      case "SidikJariKosong": return `Sidik jari ijazah ${a} kosong.`;
    }
    return `Kontrak menolak: ${r.name}`;
  }
  return e.shortMessage ?? e.message;
}

// ---------- 15.4 Riwayat dari event ----------
async function muatRiwayat() {
  const [terbit, cabutan] = await Promise.all([
    registriBaca.queryFilter(registriBaca.filters.IjazahDiterbitkan(), 0),
    registriBaca.queryFilter(registriBaca.filters.IjazahDicabut(), 0)]);
  const semua = [...terbit, ...cabutan].sort((x, y) => y.blockNumber - x.blockNumber || y.index - x.index);
  $("r-isi").replaceChildren(...semua.map((ev) => {
    const dicabut = ev.fragment.name === "IjazahDicabut";
    return barisTabel([ev.blockNumber, dicabut ? "Dicabut" : "Diterbitkan", ev.args.nomor,
      pendek(dicabut ? ev.args.oleh : ev.args.penerbit),
      dicabut ? `alasan: ${ev.args.alasan}` : `sidik jari ${pendek(ev.args.sidikJari)}`]);
  }));
  if (semua.length === 0) $("r-isi").replaceChildren(barisTabel(["-", "Belum ada peristiwa", "", "", ""]));
}

// Teks dari blockchain ditulis lewat textContent, bukan innerHTML: siapa pun bisa mengisi
// "alasan" dengan kode HTML, dan innerHTML akan menjalankannya di peramban pengunjung.
function barisTabel(isi) {
  const tr = document.createElement("tr");
  for (const teks of isi) tr.appendChild(document.createElement("td")).textContent = String(teks);
  return tr;
}

// ---------- Alat bantu tampilan ----------
function tulis(id, teks, jenis) {
  $(id).textContent = teks;
  $(id).className = "pesan " + jenis;
}
const waktu = (detik) => new Date(Number(detik) * 1000).toLocaleString("id-ID", { timeZone: "Asia/Jakarta" }) + " WIB";

// ---------- Menyambungkan tombol dan memulai ----------
$("v-kirim").onclick = verifikasi;
$("d-tombol").onclick = hubungkanDompet;
$("t-kirim").onclick = terbitkan;
$("c-kirim").onclick = cabut;
if (adaDompet()) pantauDompet(hubungkanDompet, jaringanBerubah);
else $("d-pesan").textContent = "Tidak ada dompet di peramban ini. Verifikasi tetap bisa dipakai.";

registriBaca.on("IjazahDiterbitkan", () => { muatStatus(); muatRiwayat(); });
registriBaca.on("IjazahDicabut", () => { muatStatus(); muatRiwayat(); });
await Promise.all([muatStatus(), muatRiwayat()]);
document.body.dataset.siap = "ya";
