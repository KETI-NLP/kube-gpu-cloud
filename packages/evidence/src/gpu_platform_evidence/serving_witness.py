"""Domain-separated verification of independent, challenge-bound runtime measurements."""

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from gpu_platform_evidence import canonical

DOMAIN = b"gpu-platform:serving-live-witness:v1\x00"


def verify(public_hex, body, signature):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex)).verify(
            bytes.fromhex(signature), DOMAIN + canonical(body)
        )
    except (InvalidSignature, ValueError, TypeError) as error:
        raise ValueError("Invalid serving witness signature") from error
