"""Serving evidence uses separate signature domains from batch recovery and from each other."""

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical


def domain(kind):
    if kind not in {"usage", "release"}:
        raise ValueError("Unsupported serving evidence kind")
    return ("gpu-platform:serving-" + kind + ":v1\x00").encode()


def sign(private_hex, kind, body):
    return (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(private_hex))
        .sign(domain(kind) + canonical(body))
        .hex()
    )


def verify(public_hex, kind, body, signature):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex)).verify(
            bytes.fromhex(signature), domain(kind) + canonical(body)
        )
    except (InvalidSignature, ValueError, TypeError) as error:
        raise ValueError("Invalid serving evidence signature") from error
