"""Bab 4.6 - Simulasi penyerang: menambang ulang blok dan peluang keberhasilannya."""
import math
import time


def broken_links(chain):
    """Nomor blok yang hash-nya tidak cocok dengan isinya, atau tautannya ke blok sebelumnya putus."""
    rusak = []
    for i in range(1, len(chain)):
        if chain[i].hash != chain[i].compute_hash() or chain[i].previous_hash != chain[i - 1].hash:
            rusak.append(i)
    return rusak


def remine_from(blockchain, start_index):
    t0 = time.perf_counter()
    percobaan = 0
    for i in range(start_index, len(blockchain.chain)):
        blok = blockchain.chain[i]
        blok.previous_hash = blockchain.chain[i - 1].hash
        blockchain.proof_of_work(blok)
        percobaan += blok.nonce + 1
    return len(blockchain.chain) - start_index, percobaan, time.perf_counter() - t0


def attacker_success_probability(q, z):
    """Rumus makalah Bitcoin (Nakamoto 2008, bagian 11): peluang penyerang dengan
    porsi daya komputasi q menyusul rantai jujur yang sudah unggul z blok."""
    p = 1.0 - q
    if q >= p:
        return 1.0
    lam = z * (q / p)
    total = 1.0
    for k in range(z + 1):
        poisson = math.exp(-lam)
        for i in range(1, k + 1):
            poisson *= lam / i
        total -= poisson * (1 - (q / p) ** (z - k))
    return total
