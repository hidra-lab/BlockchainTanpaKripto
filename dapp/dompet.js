// Bab 15.3 - Integrasi dompet (MetaMask atau dompet lain yang mengikuti EIP-1193).
import { BrowserProvider } from "./lib/ethers.min.js";

export const adaDompet = () => typeof window.ethereum !== "undefined";

// Meminta izin akun, memastikan jaringan benar, lalu mengembalikan signer ethers.
export async function hubungkan(cfg) {
  if (!adaDompet()) throw new Error("Dompet tidak ditemukan. Pasang MetaMask, lalu muat ulang halaman.");
  const [akun] = await window.ethereum.request({ method: "eth_requestAccounts" });
  await pastikanJaringan(cfg);
  const signer = await new BrowserProvider(window.ethereum).getSigner(akun);
  return { akun, signer };
}

// Pindah ke jaringan kontrak; bila dompet belum mengenalnya (kode 4902), tambahkan dulu.
export async function pastikanJaringan(cfg) {
  const chainId = "0x" + cfg.chainId.toString(16);
  if ((await window.ethereum.request({ method: "eth_chainId" })) === chainId) return;
  try {
    await window.ethereum.request({ method: "wallet_switchEthereumChain", params: [{ chainId }] });
  } catch (e) {
    if (e.code !== 4902) throw e;
    await window.ethereum.request({
      method: "wallet_addEthereumChain",
      params: [{ chainId, chainName: "Anvil Lokal", rpcUrls: [cfg.rpc],
                 nativeCurrency: { name: "Ether", symbol: "ETH", decimals: 18 } }],
    });
  }
}

// Memanggil fungsi tertentu saat pengguna mengganti akun atau jaringan di dompet.
export function pantauDompet(saatAkunBerubah, saatJaringanBerubah) {
  window.ethereum.on("accountsChanged", saatAkunBerubah);
  window.ethereum.on("chainChanged", saatJaringanBerubah);
}
