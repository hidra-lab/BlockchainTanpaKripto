// Bab 15 - Uji menyeluruh DApp di peramban Chromium (Playwright) dengan dompet tiruan.
// Syarat: Anvil berjalan, kontrak sudah di-deploy, dapp/kontrak.json sudah dibuat,
// dan server statis berjalan:  python -m http.server 8000 --directory dapp
// Jalankan dari folder proyek: node dapp/uji/uji_dapp.js
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const URL = "http://127.0.0.1:8000/";
const DATA = path.resolve(__dirname, "../../data/ijazah");
const GAMBAR = path.resolve(__dirname, "gambar");
const PENERBIT = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"; // akun Anvil #1
const BUKAN_PENERBIT = "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"; // akun Anvil #2
const tiruan = fs.readFileSync(path.join(__dirname, "dompet_tiruan.js"), "utf8");
fs.mkdirSync(GAMBAR, { recursive: true });

let gagal = 0;
function periksa(nama, syarat, info = "") {
  console.log(`${syarat ? "LULUS" : "GAGAL"}  ${nama}${info ? "  | " + info : ""}`);
  if (!syarat) gagal += 1;
}

// Sidik jari dari Python (Bab 12) sebagai pembanding hasil peramban.
const python = Object.fromEntries(execFileSync("python3", [path.join(__dirname, "../sidik_jari_berkas.py"),
  ...["UNIV-2026-0001.json", "UNIV-2026-0002-diubah.json"].map((f) => path.join(DATA, f))])
  .toString().trim().split("\n").map((b) => b.split(/\s+/)).map(([n, sj, f]) => [path.basename(f), sj]));

async function bukaHalaman(browser, dompet) {
  const context = await browser.newContext({ viewport: { width: 1100, height: 1500 }, deviceScaleFactor: 2 });
  const page = await context.newPage();
  page.on("pageerror", (e) => console.log("GALAT HALAMAN:", e.message));
  if (dompet) await page.addInitScript(`window.__dompet = ${JSON.stringify(dompet)};\n${tiruan}`);
  await page.goto(URL);
  await page.waitForSelector("body[data-siap='ya']");
  return page;
}
// Memotret beberapa kartu sekaligus (gabungan kotak pembatasnya) untuk gambar buku.
async function potret(page, nama, ...selektor) {
  const kotak = await Promise.all(selektor.map((s) => page.locator(s).boundingBox()));
  const x = Math.min(...kotak.map((k) => k.x)) - 8, y = Math.min(...kotak.map((k) => k.y)) - 8;
  const x2 = Math.max(...kotak.map((k) => k.x + k.width)) + 8, y2 = Math.max(...kotak.map((k) => k.y + k.height)) + 8;
  await page.screenshot({ path: path.join(GAMBAR, nama), clip: { x, y, width: x2 - x, height: y2 - y } });
}
const teks = (page, id) => page.textContent("#" + id);
async function tungguPesan(page, id, jenis) {
  await page.waitForSelector(`#${id}.pesan.${jenis}`, { timeout: 15000 });
  return teks(page, id);
}
async function verifikasi(page, berkas) {
  await page.setInputFiles("#v-berkas", path.join(DATA, berkas));
  await page.evaluate(() => { document.getElementById("v-hasil").className = "pesan"; });
  await page.click("#v-kirim");
  await page.waitForSelector("#v-hasil.ok, #v-hasil.gagal");
  return teks(page, "v-hasil");
}
async function terbitkan(page, berkas, jenis) {
  await page.setInputFiles("#t-berkas", path.join(DATA, berkas));
  await page.evaluate(() => { document.getElementById("t-hasil").className = "pesan"; });
  await page.click("#t-kirim");
  return tungguPesan(page, "t-hasil", jenis);
}

(async () => {
  const browser = await chromium.launch();

  console.log("== A. Pengunjung tanpa dompet ==");
  let page = await bukaHalaman(browser, null);
  periksa("status jaringan terbaca", (await teks(page, "st-jaringan")).startsWith("Chain ID 31337"), await teks(page, "st-jaringan"));
  periksa("jumlah ijazah awal 0", (await teks(page, "st-jumlah")) === "0");
  periksa("pesan tanpa dompet", (await teks(page, "d-pesan")).includes("Tidak ada dompet"));
  const awal = await verifikasi(page, "UNIV-2026-0001.json");
  periksa("ijazah belum terdaftar", awal.includes("belum pernah diterbitkan"), awal);
  await page.screenshot({ path: path.join(GAMBAR, "15-2-tanpa-dompet.png"), fullPage: true });
  await page.context().close();

  console.log("== B. Penerbit menghubungkan dompet (mulai di chain 1) ==");
  const dompet = { rpc: "http://127.0.0.1:8545", akun: [PENERBIT, BUKAN_PENERBIT], aktif: 0, chainId: "0x1", tolak: false };
  page = await bukaHalaman(browser, dompet);
  await page.click("#d-tombol");
  await tungguPesan(page, "d-pesan", "ok");
  periksa("akun terhubung", (await teks(page, "d-akun")) === PENERBIT, await teks(page, "d-akun"));
  periksa("peran penerbit", (await teks(page, "d-peran")) === "Penerbit (kampus)");
  periksa("dompet pindah ke Anvil", await page.evaluate(() => window.__dompet.chainId) === "0x7a69");

  console.log("== C. Menerbitkan dua ijazah ==");
  const h1 = await terbitkan(page, "UNIV-2026-0001.json", "ok");
  periksa("terbitkan UNIV-2026-0001", h1.startsWith("Ijazah UNIV-2026-0001 diterbitkan"), h1);
  const h2 = await terbitkan(page, "UNIV-2026-0002.json", "ok");
  periksa("terbitkan UNIV-2026-0002", h2.startsWith("Ijazah UNIV-2026-0002 diterbitkan"), h2);
  await page.waitForFunction(() => document.getElementById("st-jumlah").textContent === "2");
  periksa("jumlah ijazah jadi 2 lewat event", true);
  await potret(page, "15-3-terhubung-terbitkan.png", "#dompet", "#terbitkan");

  console.log("== D. Galat yang ditangani ==");
  const ganda = await terbitkan(page, "UNIV-2026-0001.json", "gagal");
  periksa("nomor ganda ditolak kontrak", ganda === "Nomor UNIV-2026-0001 sudah pernah diterbitkan.", ganda);
  await page.evaluate(() => { window.__dompet.tolak = true; });
  const tolak = await terbitkan(page, "LSP-2026-0107.json", "gagal");
  periksa("pengguna menolak di dompet", tolak === "Transaksi dibatalkan di dompet.", tolak);
  await page.evaluate(() => { window.__dompet.tolak = false; });

  console.log("== E. Verifikasi berkas asli dan berkas diubah ==");
  const sah = await verifikasi(page, "UNIV-2026-0001.json");
  periksa("berkas asli SAH", sah.startsWith("SAH"), sah);
  const detail = await teks(page, "v-detail");
  periksa("sidik jari peramban = Python", detail.includes(python["UNIV-2026-0001.json"]), python["UNIV-2026-0001.json"]);
  await potret(page, "15-4a-verifikasi-sah.png", "#verifikasi");
  const ubah = await verifikasi(page, "UNIV-2026-0002-diubah.json");
  periksa("berkas diubah TIDAK COCOK", ubah.startsWith("TIDAK COCOK"), ubah);
  periksa("sidik jari diubah = Python", (await teks(page, "v-detail")).includes(python["UNIV-2026-0002-diubah.json"]));
  await potret(page, "15-4b-verifikasi-diubah.png", "#verifikasi");

  console.log("== F. Mencabut ijazah ==");
  await page.fill("#c-nomor", "UNIV-2026-0002");
  await page.fill("#c-alasan", "<b>salah predikat</b>");
  await page.click("#c-kirim");
  const c = await tungguPesan(page, "c-hasil", "ok");
  periksa("cabut UNIV-2026-0002", c.startsWith("Ijazah UNIV-2026-0002 dicabut"), c);
  const dicabut = await verifikasi(page, "UNIV-2026-0002.json");
  periksa("verifikasi setelah dicabut", dicabut.includes("DICABUT"), dicabut);
  await page.waitForFunction(() => document.querySelectorAll("#r-isi tr").length === 3);
  const baris = await page.$$eval("#r-isi tr", (tr) => tr.map((r) => r.textContent));
  periksa("riwayat berisi 3 peristiwa", baris.length === 3);
  periksa("alasan tampil sebagai teks, bukan HTML", (await page.$$("#r-isi b")).length === 0 && baris[0].includes("<b>"));

  console.log("== G. Mengganti akun di dompet ==");
  await page.evaluate(() => window.__gantiAkun(1));
  await page.waitForFunction((a) => document.getElementById("d-akun").textContent === a, BUKAN_PENERBIT);
  periksa("peran berubah", (await teks(page, "d-peran")) === "Bukan penerbit");
  periksa("tombol terbitkan nonaktif", await page.isDisabled("#t-kirim"));
  // Tombol di halaman bisa diakali lewat DevTools; kontrak tetap menolak.
  await page.$eval("#t-kirim", (b) => { b.disabled = false; });
  const ditolak = await terbitkan(page, "LSP-2026-0107.json", "gagal");
  periksa("kontrak menolak bukan penerbit", ditolak.startsWith("Akun 0x3C44"), ditolak);
  await potret(page, "15-5-bukan-penerbit.png", "#dompet", "#terbitkan");
  await potret(page, "15-6-riwayat.png", "#riwayat");

  console.log("== H. Dompet pindah jaringan ==");
  await page.evaluate(() => window.ethereum.request({ method: "wallet_switchEthereumChain", params: [{ chainId: "0x1" }] }));
  const pindah = await tungguPesan(page, "d-pesan", "gagal");
  periksa("peringatan jaringan salah", pindah.startsWith("Dompet pindah ke chain 1"), pindah);

  await browser.close();
  console.log(gagal === 0 ? "\nSemua pemeriksaan lulus." : `\n${gagal} pemeriksaan gagal.`);
  process.exit(gagal === 0 ? 0 : 1);
})();
