// Bab 15 - Dompet tiruan untuk uji otomatis. BUKAN untuk dipakai pengguna.
// Meniru antarmuka EIP-1193 (window.ethereum) seperti MetaMask, tetapi meneruskan
// permintaan ke Anvil, yang menandatangani transaksi dengan akun ujinya sendiri.
// Pengaturan dibaca dari window.__dompet = { rpc, akun: [...], aktif, chainId, tolak }.
(() => {
  const s = window.__dompet;
  const pendengar = { accountsChanged: [], chainChanged: [] };
  const kabari = (jenis, nilai) => pendengar[jenis].forEach((f) => f(nilai));
  const galat = (code, message, data) => Object.assign(new Error(message), { code, data });
  const jaringanDikenal = new Set([s.chainId]); // seperti dompet baru: hanya mengenal jaringan awalnya

  async function keAnvil(method, params) {
    const jawab = await (await fetch(s.rpc, {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: Date.now(), method, params: params ?? [] }),
    })).json();
    if (jawab.error) throw galat(jawab.error.code, jawab.error.message, jawab.error.data);
    return jawab.result;
  }

  window.ethereum = {
    isDompetTiruan: true,
    on: (jenis, f) => pendengar[jenis]?.push(f),
    removeListener: (jenis, f) => { pendengar[jenis] = (pendengar[jenis] ?? []).filter((g) => g !== f); },
    async request({ method, params }) {
      const akun = s.akun.at(s.aktif);
      switch (method) {
        case "eth_requestAccounts":
        case "eth_accounts": return [akun];
        case "eth_chainId": return s.chainId;
        case "wallet_switchEthereumChain":
          if (!jaringanDikenal.has(params[0].chainId)) throw galat(4902, "Unrecognized chain ID");
          s.chainId = params[0].chainId; kabari("chainChanged", s.chainId); return null;
        case "wallet_addEthereumChain":
          jaringanDikenal.add(params[0].chainId);
          s.chainId = params[0].chainId; kabari("chainChanged", s.chainId); return null;
        case "eth_sendTransaction":
          if (s.tolak) throw galat(4001, "User rejected the request.");
          return keAnvil(method, [{ ...params[0], from: akun }]);
        default: return keAnvil(method, params);
      }
    },
  };
  // Dipanggil dari skrip uji untuk meniru pengguna mengganti akun di dompet.
  window.__gantiAkun = (i) => { s.aktif = i; kabari("accountsChanged", [s.akun.at(i)]); };
})();
