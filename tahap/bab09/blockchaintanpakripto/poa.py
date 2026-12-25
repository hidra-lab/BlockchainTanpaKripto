"""Bab 9 - Proof of Authority: hanya validator terdaftar yang boleh membuat blok, bergiliran."""
import copy

from .block import Block
from .blockchain import Blockchain
from .crypto_utils import sign, verify


class PoABlockchain(Blockchain):
    def __init__(self, validators):
        """validators: daftar pasangan (nama, kunci_publik_pem), urutannya = urutan giliran."""
        super().__init__(difficulty=0)
        self.validators = list(validators)

    def giliran(self, index):
        """Validator yang berhak membuat blok ke-index (blok #1 = validator pertama)."""
        return self.validators[(index - 1) % len(self.validators)]

    @staticmethod
    def _isi_ditandatangani(index, timestamp, previous_hash, data):
        return {"index": index, "timestamp": timestamp, "previous_hash": previous_hash,
                "transaksi": data["transaksi"], "validator": data["validator"]}

    def add_block(self, data, private_key, nama, timestamp):
        index = self.last_block.index + 1
        nama_giliran, _ = self.giliran(index)
        if nama != nama_giliran:
            raise ValueError(f"Bukan giliran {nama}; blok #{index} giliran {nama_giliran}")
        data = copy.deepcopy(data)
        data["validator"] = nama
        isi = self._isi_ditandatangani(index, timestamp, self.last_block.hash, data)
        data["tanda_tangan"] = sign(private_key, isi)
        blok = Block(index, data, self.last_block.hash, timestamp=timestamp)
        self.chain.append(blok)
        return blok

    def mine_pending(self, private_key, nama, timestamp):
        if not self.pending:
            return None
        blok = self.add_block({"transaksi": self.pending}, private_key, nama, timestamp)
        self.pending = []
        return blok

    def validate(self):
        ok, pesan = self.is_chain_valid(self.chain)          # hash dan tautan, seperti Bab 7
        if not ok:
            return ok, pesan
        for blok in self.chain[1:]:
            nama, kunci_publik = self.giliran(blok.index)
            if blok.data.get("validator") != nama:
                return False, f"Blok #{blok.index}: dibuat oleh {blok.data.get('validator')}, seharusnya {nama}"
            isi = self._isi_ditandatangani(blok.index, blok.timestamp, blok.previous_hash, blok.data)
            if not verify(kunci_publik, isi, blok.data.get("tanda_tangan", "")):
                return False, f"Blok #{blok.index}: tanda tangan {nama} tidak sah"
        return True, "Rantai valid (PoA)"
