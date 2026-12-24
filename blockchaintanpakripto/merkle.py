"""Bab 3.4 - Merkle tree, Merkle root, dan Merkle proof.

Daun pohon adalah SHA-256 dari setiap item. Hash digabung berpasangan dari kiri;
bila jumlahnya ganjil, hash terakhir dipasangkan dengan dirinya sendiri.
"""
import hashlib


def sha256(teks):
    return hashlib.sha256(str(teks).encode("utf-8")).hexdigest()


def _levels(items):
    """Semua tingkat pohon, dari daun sampai akar. Tingkat ganjil digenapkan."""
    if not items:
        raise ValueError("Merkle tree butuh minimal satu item")
    level = [sha256(str(x)) for x in items]
    levels = []
    while True:
        if len(level) > 1 and len(level) % 2 == 1:
            level = level + [level[-1]]
        levels.append(level)
        if len(level) == 1:
            return levels
        level = [sha256(level[i] + level[i + 1]) for i in range(0, len(level), 2)]


def merkle_root(items):
    return _levels(items)[-1][0]


def merkle_proof(items, index):
    proof = []
    for level in _levels(items)[:-1]:
        saudara = index ^ 1                 # pasangan: 0<->1, 2<->3, ...
        posisi = "kiri" if saudara < index else "kanan"
        proof.append((level[saudara], posisi))
        index //= 2
    return proof


def verify_proof(item, proof, root):
    h = sha256(str(item))
    for saudara, posisi in proof:
        h = sha256(saudara + h) if posisi == "kiri" else sha256(h + saudara)
    return h == root
