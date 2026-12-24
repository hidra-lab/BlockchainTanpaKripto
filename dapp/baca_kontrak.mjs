// Bab 15.2 - Mengenal ethers.js lewat terminal sebelum memakainya di peramban.
// Jalankan dari folder proyek (Anvil berjalan, kontrak sudah di-deploy): node dapp/baca_kontrak.mjs
import { readFileSync } from "node:fs";
import { Contract, JsonRpcProvider, formatEther, getAddress } from "./lib/ethers.min.js";

const cfg = JSON.parse(readFileSync(new URL("./kontrak.json", import.meta.url)));

// 1. Provider: jalur baca ke node blockchain lewat JSON-RPC
const provider = new JsonRpcProvider(cfg.rpc);
const jaringan = await provider.getNetwork();
console.log("Chain ID       :", jaringan.chainId);
console.log("Blok terbaru   :", await provider.getBlockNumber());

// 2. Contract: alamat + ABI + provider = objek JavaScript dengan fungsi kontrak
const registri = new Contract(getAddress(cfg.alamat), cfg.abi, provider); // getAddress: format checksum EIP-55
const pemilik = await registri.pemilik();
console.log("Kontrak        :", await registri.getAddress());
console.log("Pemilik        :", pemilik);
console.log("Saldo pemilik  :", formatEther(await provider.getBalance(pemilik)), "ETH");
console.log("Jumlah ijazah  :", await registri.jumlahIjazah());

// 3. Fungsi view dengan parameter
const kampus = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8";
console.log("Akun #1 penerbit?", await registri.penerbit(kampus));
console.log("Akun #2 penerbit?", await registri.penerbit("0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"));

// 4. Event lampau: siapa saja yang pernah didaftarkan sebagai penerbit
const peristiwa = await registri.queryFilter(registri.filters.PenerbitDiatur(), 0);
for (const ev of peristiwa) {
  console.log(`Blok ${ev.blockNumber}: PenerbitDiatur(${ev.args.akun}, ${ev.args.aktif})`);
}
