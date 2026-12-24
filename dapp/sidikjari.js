// Bab 15 - Sidik jari ijazah di peramban, sama dengan sidik_jari() di Python (Bab 12).
// Python: json.dumps(ijazah, sort_keys=True, separators=(",", ":")) lalu SHA-256.

// Menyusun JSON dengan kunci terurut dan tanpa spasi.
// Catatan: Python mengubah huruf non-ASCII menjadi \uXXXX; fungsi ini melakukan hal yang sama.
// Simpan semua nilai sebagai teks: angka pecahan seperti 3.0 ditulis berbeda oleh Python dan JavaScript.
export function jsonKanonik(nilai) {
  if (Array.isArray(nilai)) return "[" + nilai.map(jsonKanonik).join(",") + "]";
  if (nilai !== null && typeof nilai === "object") {
    return "{" + Object.keys(nilai).sort()
      .map((k) => asciiSaja(JSON.stringify(k)) + ":" + jsonKanonik(nilai[k])).join(",") + "}";
  }
  return asciiSaja(JSON.stringify(nilai));
}

function asciiSaja(teks) {
  return teks.replace(/[^\x00-\x7f]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
}

// SHA-256 memakai Web Crypto bawaan peramban. Hasilnya bytes32 berawalan 0x.
export async function sidikJari(ijazah) {
  const data = new TextEncoder().encode(jsonKanonik(ijazah));
  const hash = await crypto.subtle.digest("SHA-256", data);
  return "0x" + [...new Uint8Array(hash)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Membaca berkas JSON yang dipilih pengguna lewat <input type="file">.
export async function bacaBerkasIjazah(berkas) {
  const ijazah = JSON.parse(await berkas.text());
  if (typeof ijazah.nomor !== "string") throw new Error("Berkas tidak berisi kolom 'nomor'.");
  return { ijazah, sidikJari: await sidikJari(ijazah) };
}
