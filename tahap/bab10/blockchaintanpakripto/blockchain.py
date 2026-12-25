"""Bab 7, 8, dan 9 - Merangkai rantai, membaca isinya, dan konsensus Proof of Work."""
import copy

from .block import Block


class Blockchain:
    def __init__(self, difficulty=0):
        # difficulty = jumlah angka nol di awal hash (Proof of Work, Bab 9).
        # 0 berarti tanpa Proof of Work, sama seperti Bab 7 dan 8.
        self.difficulty = difficulty
        self.pending = []                               # transaction pool
        self.chain = [self._create_genesis_block()]

    @staticmethod
    def _create_genesis_block():
        return Block(0, {"pesan": "Genesis Block BlockchainTanpaKripto"}, "0" * 64, timestamp=0)

    @property
    def last_block(self):
        return self.chain[-1]

    # ---------- 9.1 Proof of Work ----------
    def proof_of_work(self, block):
        """Naikkan nonce sampai hash blok diawali sejumlah angka nol."""
        target = "0" * self.difficulty
        block.nonce = 0
        block.hash = block.compute_hash()
        while not block.hash.startswith(target):
            block.nonce += 1
            block.hash = block.compute_hash()
        return block

    # ---------- 7.2 Menambahkan blok baru ----------
    def add_block(self, data, timestamp=None):
        data = copy.deepcopy(data)      # salinan sendiri: aman dari perubahan di luar rantai
        blok = Block(self.last_block.index + 1, data, self.last_block.hash, timestamp=timestamp)
        self.proof_of_work(blok)                                    # Bab 9
        self.chain.append(blok)
        return blok

    def add_transaction(self, tx):
        self.pending.append(copy.deepcopy(tx))

    def mine_pending(self, timestamp=None):
        """Bungkus semua transaksi di pool menjadi satu blok."""
        if not self.pending:
            return None
        blok = self.add_block({"transaksi": self.pending}, timestamp=timestamp)
        self.pending = []
        return blok

    # ---------- 7.3 Validasi integritas rantai ----------
    @staticmethod
    def is_chain_valid(chain, difficulty=0):
        if not chain or chain[0].to_dict() != Blockchain._create_genesis_block().to_dict():
            return False, "Blok #0: genesis block tidak sesuai"
        for i in range(1, len(chain)):
            sekarang, sebelum = chain[i], chain[i - 1]
            if sekarang.hash != sekarang.compute_hash():
                return False, f"Blok #{sekarang.index}: isi blok telah diubah (hash tidak cocok)"
            if sekarang.previous_hash != sebelum.hash:
                return False, f"Blok #{sekarang.index}: tautan ke blok sebelumnya putus"
            if not sekarang.hash.startswith("0" * difficulty):         # Bab 9
                return False, f"Blok #{sekarang.index}: tidak memenuhi Proof of Work"
        return True, "Rantai valid"

    def validate(self):
        return self.is_chain_valid(self.chain, self.difficulty)

    # ---------- Bab 8: membaca dan menelusuri ----------
    def get_block_by_index(self, index):
        return self.chain[index] if 0 <= index < len(self.chain) else None

    def get_block_by_hash(self, h):
        """Cari blok dengan hash lengkap, atau awalan hash minimal 6 karakter."""
        h = h.lower()
        if len(h) < 6:
            return None
        return next((b for b in self.chain if b.hash.startswith(h)), None)

    def search(self, key, value, partial=False):
        """Cari semua catatan yang memuat key=value, langsung di data blok
        atau di dalam daftar 'transaksi'. partial=True: cocok sebagian, abaikan huruf besar-kecil."""
        hasil = []
        for b in self.chain:
            kandidat = b.data.get("transaksi", [b.data]) if isinstance(b.data, dict) else []
            for item in kandidat:
                if not isinstance(item, dict) or key not in item:
                    continue
                isi = str(item[key])
                cocok = value.lower() in isi.lower() if partial else isi == value
                if cocok:
                    hasil.append((b, item))
        return hasil

    def history(self, key, value):
        """Audit trail: semua catatan key=value, urut dari blok terlama.
        Hanya dijalankan bila rantai valid, karena riwayat dari rantai rusak tidak bisa dipercaya."""
        ok, pesan = self.validate()
        if not ok:
            raise ValueError(f"Rantai tidak valid, riwayat tidak bisa dipercaya: {pesan}")
        return self.search(key, value)

    # ---------- 7.5 Menyimpan dan memuat rantai ----------
    def to_list(self):
        return [b.to_dict() for b in self.chain]

    @staticmethod
    def from_list(data):
        return [Block.from_dict(d) for d in data]
