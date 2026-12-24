// Bab 15 - Memastikan sidikjari.js (peramban) sama dengan sidik_jari() Python (Bab 12).
// Jalankan dari folder proyek: node dapp/uji/uji_sidikjari.mjs
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { sidikJari } from "../sidikjari.js";

const folder = "data/ijazah";
const berkas = readdirSync(folder).filter((f) => f.endsWith(".json")).map((f) => join(folder, f));

// Satu contoh tambahan dengan huruf non-ASCII dan urutan kunci acak.
const sementara = join(mkdtempSync(join(tmpdir(), "sj-")), "aksen.json");
writeFileSync(sementara, JSON.stringify({ predikat: "Cumlaude", nomor: "UNIV-2026-0099", nama: "Ni Luh Ayu Andéwi" }));
berkas.push(sementara);

const python = execFileSync("python3", ["dapp/sidik_jari_berkas.py", ...berkas]).toString().trim().split("\n");
let gagal = 0;
for (const [i, nama] of berkas.entries()) {
  const js = await sidikJari(JSON.parse(readFileSync(nama, "utf8")));
  const py = python[i].split(/\s+/)[1];
  const sama = js === py;
  if (!sama) gagal += 1;
  console.log(`${sama ? "SAMA " : "BEDA "} ${js.slice(0, 18)}…  ${nama.includes("aksen") ? "aksen.json (non-ASCII)" : nama}`);
}
console.log(gagal === 0 ? `Semua ${berkas.length} sidik jari sama.` : `${gagal} berbeda.`);
process.exit(gagal === 0 ? 0 : 1);
