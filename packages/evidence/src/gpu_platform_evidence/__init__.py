"""Versioned, domain-separated evidence signatures; no database or server dependency."""

import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

DOMAIN = b"gpu-platform:release-evidence:v1\x00"


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def generate():
    key = Ed25519PrivateKey.generate()
    return key.private_bytes_raw().hex(), key.public_key().public_bytes_raw().hex()


def sign(private_hex, body):
    return (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(private_hex))
        .sign(DOMAIN + canonical(body))
        .hex()
    )


def verify(public_hex, body, signature_hex):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex)).verify(
            bytes.fromhex(signature_hex), DOMAIN + canonical(body)
        )
    except (InvalidSignature, ValueError, TypeError) as error:
        raise ValueError("Invalid release evidence signature") from error
