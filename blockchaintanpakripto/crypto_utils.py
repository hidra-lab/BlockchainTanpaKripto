"""Bab 3 & 10 - Kunci publik/privat dan tanda tangan digital (ECDSA secp256k1)."""
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


def generate_keys():
    private_key = ec.generate_private_key(ec.SECP256K1())
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return private_key, public_pem


def _canonical(payload):
    return json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")


def sign(private_key, payload):
    return private_key.sign(_canonical(payload), ec.ECDSA(hashes.SHA256())).hex()


def verify(public_pem, payload, signature_hex):
    public_key = serialization.load_pem_public_key(public_pem.encode())
    try:
        public_key.verify(bytes.fromhex(signature_hex), _canonical(payload),
                          ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, ValueError):
        return False


def signed_transaction(private_key, public_pem, payload):
    """Transaksi = isi + kunci publik penerbit + tanda tangan."""
    return {"payload": payload, "issuer": public_pem,
            "signature": sign(private_key, payload)}


def verify_transaction(tx):
    return verify(tx["issuer"], tx["payload"], tx["signature"])
