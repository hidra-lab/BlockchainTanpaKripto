"""Bab 6 - Membuat Blok Pertama.

Satu blok berisi: index, timestamp, data (bebas: sertifikat, rekam data, dsb.),
previous_hash, nonce, dan hash dirinya sendiri.
"""
import hashlib
import json
import time


class Block:
    def __init__(self, index, data, previous_hash, timestamp=None, nonce=0):
        self.index = index
        self.timestamp = timestamp if timestamp is not None else time.time()
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = self.compute_hash()

    def compute_hash(self):
        """Hitung SHA-256 dari seluruh isi blok (kecuali hash itu sendiri).

        sort_keys=True penting agar urutan kunci selalu sama,
        sehingga data yang sama selalu menghasilkan hash yang sama.
        """
        isi = {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
        }
        teks = json.dumps(isi, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(teks.encode("utf-8")).hexdigest()

    def to_dict(self):
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, d):
        blok = cls(d["index"], d["data"], d["previous_hash"],
                   timestamp=d["timestamp"], nonce=d["nonce"])
        blok.hash = d["hash"]  # pakai hash tersimpan; validasi dilakukan terpisah
        return blok

    def __repr__(self):
        return f"Block(#{self.index}, hash={self.hash[:12]}...)"
