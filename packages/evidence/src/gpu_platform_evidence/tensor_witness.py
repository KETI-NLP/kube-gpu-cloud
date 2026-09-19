"""Tensor v2 evidence is not interchangeable with v1 witness or termination evidence."""

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical

DOMAIN = b"gpu-platform:serving-tensor-witness:v2\x00"


def sign(private_hex, body):
    return (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(private_hex))
        .sign(DOMAIN + canonical(body))
        .hex()
    )


def verify(public_hex, body, signature):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex)).verify(
            bytes.fromhex(signature), DOMAIN + canonical(body)
        )
    except (InvalidSignature, ValueError, TypeError) as error:
        raise ValueError("invalid tensor witness signature") from error
