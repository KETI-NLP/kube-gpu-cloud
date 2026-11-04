"""Decode existing source material keys without rewriting or exporting them."""

from gpu_platform_evidence.node_observation import public_key


def decode_private_key(raw):
    """Accept original 32-byte Ed25519 material or the legacy hex CLI input.

    Binary material is never stripped: whitespace and non-ASCII bytes are part
    of the key. Normalization is in memory only; the original file stays intact.
    """
    try:
        if type(raw) is not bytes or not 0 < len(raw) <= 128:
            raise ValueError
        if len(raw) == 32:
            key = raw.hex()
        else:
            text = raw.decode("ascii").strip()
            if len(text) != 64 or any(c not in "0123456789abcdefABCDEF" for c in text):
                raise ValueError
            key = bytes.fromhex(text).hex()
        public_key(key)
        return key
    except (ValueError, TypeError, UnicodeError):
        raise ValueError("IncidentSigningKeyInvalid") from None
