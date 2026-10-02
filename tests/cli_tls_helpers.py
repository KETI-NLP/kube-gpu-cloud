"""Local native TLS fixtures, not pilot trust/custody or cluster acceptance."""

from datetime import UTC, datetime, timedelta
from ipaddress import ip_address
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from scripts.release_pilot_kubernetes_bundle import _certificate


def tls_files(directory: Path, *, hostname="localhost", loopback_ip=True):
    directory.mkdir(mode=0o700)
    ca_key, ca = _certificate("cli-fixture-ca", ["ca.invalid"], ca=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    names = [x509.DNSName(hostname)]
    if loopback_ip:
        names.append(x509.IPAddress(ip_address("127.0.0.1")))
    certificate = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hostname)]))
        .issuer_name(ca.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(minutes=5))
        .not_valid_after(datetime.now(UTC) + timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName(names), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    material = {
        "ca_file": ca.public_bytes(serialization.Encoding.PEM),
        "cert_file": certificate.public_bytes(serialization.Encoding.PEM),
        "key_file": key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
    }
    paths = {}
    for name, raw in material.items():
        path = directory / (name + ".pem")
        path.write_bytes(raw)
        path.chmod(0o600)
        paths[name] = str(path)
    return paths
