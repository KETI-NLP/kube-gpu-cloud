"""Fresh memory-only mTLS for the existing original loopback control.

Not an OIDC/source issuer, Kubernetes credential, observation or GPU grant.
No CLI, persistence, listener or transport. The SAME native frame stages the
material in its owned tmpfs and performs the existing mutual TLS preflight.
"""

import hashlib
import re
from datetime import UTC, datetime, timedelta

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from scripts.runtime_original_native_frame import OPERATING_TLS, observation_tls_inputs


def create(node, expires_at, *, current, clock=None):
    """Return private material + a public receipt; caller retains memory only.

    Never load/reuse an old key or TLS packet. Caller's current-authority check
    and clock run before and after generation; failure returns no material.
    Lifetime is explicit, at most four hours, and must fit the caller's current
    execution scope (which this function does not authenticate or renew).
    """
    if clock is None:

        def clock():
            return datetime.now(UTC)

    def check(value):
        if not value:
            raise ValueError("OriginalOperatingTLSRejected")

    check(type(node) is str and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", node))
    check(callable(current) and callable(clock))
    started = clock()
    check(type(started) is datetime and started.utcoffset() is not None)
    check(type(expires_at) is datetime and expires_at.utcoffset() is not None)
    check(started < expires_at <= started + timedelta(hours=4))

    def recheck():
        check(current() is None)
        now = clock()
        check(type(now) is datetime and now.utcoffset() is not None)
        check(started <= now < expires_at)

    recheck()
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "original-operating-loopback")])
    ca = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(started - timedelta(minutes=5))
        .not_valid_after(expires_at)
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .sign(ca_key, hashes.SHA256())
    )
    hostname = "original-operating-" + node + ".local"
    material = {}
    for role, purpose in (
        ("server", ExtendedKeyUsageOID.SERVER_AUTH),
        ("controller", ExtendedKeyUsageOID.CLIENT_AUTH),
    ):
        recheck()
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "operating-" + role)])
        builder = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(started - timedelta(minutes=5))
            .not_valid_after(expires_at)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.ExtendedKeyUsage([purpose]), critical=False)
        )
        if role == "server":
            builder = builder.add_extension(
                x509.SubjectAlternativeName([x509.DNSName(hostname)]), critical=False
            )
        cert = builder.sign(ca_key, hashes.SHA256())
        material[role + "_certificate_hex"] = cert.public_bytes(serialization.Encoding.PEM).hex()
        material[role + "_key_hex"] = key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ).hex()
        material["server_sha256" if role == "server" else "peer_sha256"] = hashlib.sha256(
            cert.public_bytes(serialization.Encoding.DER)
        ).hexdigest()
    value = observation_tls_inputs(
        dict(
            profile=OPERATING_TLS,
            ca_hex=ca.public_bytes(serialization.Encoding.PEM).hex(),
            hostname=hostname,
            workers=2,
            **material,
        ),
        operating=True,
    )
    recheck()
    # No private key, certificate bytes or credential packet in this receipt.
    public = dict(
        profile=OPERATING_TLS,
        hostname=hostname,
        expires_at=expires_at.isoformat(),
        server_sha256=value["server_sha256"],
        peer_sha256=value["peer_sha256"],
        loopback_only=True,
        source_or_execution_or_accounting_authority=False,
    )
    return value, public
