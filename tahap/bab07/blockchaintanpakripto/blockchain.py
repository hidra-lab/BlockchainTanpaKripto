"""Bab 7 - Merangkai blok menjadi rantai dan memvalidasinya."""
import copy

from .block import Block


class Blockchain:
    def __init__(self):
        self.pending = []                               # transaction pool
        self.chain = [self._create_genesis_block()]

    @staticmethod
    def _create_genesis_block():
        return Block(0, {"pesan": "Genesis Block BlockchainTanpaKripto"}, "0" * 64, timestamp=0)

    @property
    def last_block(self):
        return self.chain[-1]

    # ---------- 7.2 Menambahkan blok baru ----------
    def add_block(self, data, timestamp=None):
        data = copy.deepcopy(data)      # salinan sendiri: aman dari perubahan di luar rantai
        blok = Block(self.last_block.index + 1, data, self.last_block.hash, timestamp=timestamp)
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
    def is_chain_valid(chain):
        if not chain or chain[0].to_dict() != Blockchain._create_genesis_block().to_dict():
            return False, "Blok #0: genesis block tidak sesuai"
        for i in range(1, len(chain)):
            sekarang, sebelum = chain[i], chain[i - 1]
            if sekarang.hash != sekarang.compute_hash():
                return False, f"Blok #{sekarang.index}: isi blok telah diubah (hash tidak cocok)"
            if sekarang.previous_hash != sebelum.hash:
                return False, f"Blok #{sekarang.index}: tautan ke blok sebelumnya putus"
        return True, "Rantai valid"

    def validate(self):
        return self.is_chain_valid(self.chain)

    # ---------- 7.5 Menyimpan dan memuat rantai ----------
    def to_list(self):
        return [b.to_dict() for b in self.chain]

    @staticmethod
    def from_list(data):
        return [Block.from_dict(d) for d in data]
