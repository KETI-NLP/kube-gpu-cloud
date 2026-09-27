"""Generate one restart-verifiable private TLS/bearer set for an NRI S1 transfer."""

import argparse
import hashlib
import ipaddress
import json
import os
import re
import secrets
import stat
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import TOKEN, read_private  # noqa: E402

CONTRACT = "gpu-platform-nri-s1-transfer-credential/v1"
SUMMARY_CONTRACT = "gpu-platform-nri-s1-transfer-credential-summary/v1"
FILES = ("server.crt", "server.key", "bearer", "receipt.json")
MINIMUM_REMAINING_SECONDS = 420
MIN_VALIDITY_SECONDS = 480
MAX_VALIDITY_SECONDS = 3540
DEFAULT_VALIDITY_SECONDS = 900
MAX_CERTIFICATE_BYTES = 16 * 1024
MAX_PRIVATE_KEY_BYTES = 16 * 1024
MAX_RECEIPT_BYTES = 64 * 1024
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
RFC1918 = tuple(
    ipaddress.ip_network(value) for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


def check(condition, code):
    if not condition:
        raise ValueError(code)


def _endpoint(value):
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        raise ValueError("TransferCredentialEndpointInvalid") from None
    check(
        address.version == 4
        and any(address in network for network in RFC1918)
        and not address.is_loopback
        and not address.is_unspecified
        and not address.is_multicast,
        "TransferCredentialEndpointInvalid",
    )
    return str(address)


def _instant(value):
    check(
        type(value) is datetime and value.tzinfo is not None,
        "TransferCredentialTimeInvalid",
    )
    return value.astimezone(UTC).replace(microsecond=0)


def _timestamp(value):
    return _instant(value).isoformat().replace("+00:00", "Z")


def _parse_timestamp(value):
    check(type(value) is str and value.endswith("Z"), "TransferCredentialReceiptInvalid")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise ValueError("TransferCredentialReceiptInvalid") from error
    return _instant(parsed)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _new_directory(path):
    path = Path(path)
    check(
        path.is_absolute() and ".." not in path.parts,
        "TransferCredentialOutputInvalid",
    )
    try:
        os.lstat(path)
    except FileNotFoundError:
        pass
    else:
        raise ValueError("TransferCredentialOutputExists")
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        raise ValueError("TransferCredentialOutputExists") from None
    except OSError as error:
        raise ValueError("TransferCredentialOutputInvalid") from error
    opened = os.lstat(path)
    check(
        stat.S_ISDIR(opened.st_mode)
        and opened.st_uid == os.geteuid()
        and stat.S_IMODE(opened.st_mode) == 0o700,
        "TransferCredentialOutputInvalid",
    )
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return path


def _write_new(path, raw):
    try:
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except OSError as error:
        raise ValueError("TransferCredentialWriteFailed") from error
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "TransferCredentialWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _file_entry(name, raw, *, secret):
    return {
        "file": name,
        "bytes": len(raw),
        "sha256": _sha(raw),
        "contains_secret": secret,
    }


def _summary(receipt):
    return {
        "contract": SUMMARY_CONTRACT,
        "endpoint_ip": receipt["endpoint_ip"],
        "certificate_sha256": receipt["certificate_sha256"],
        "certificate_not_after": receipt["certificate_not_after"],
        "receipt_sha256": digest(receipt),
        "minimum_remaining_seconds": MINIMUM_REMAINING_SECONDS,
        "secret_values_exposed": False,
        "cluster_mutation_performed": False,
    }


def generate(directory, endpoint_ip, *, valid_for_seconds=DEFAULT_VALIDITY_SECONDS, now=None):
    """Create a new private credential directory; an existing or partial path is never reused."""
    endpoint_ip = _endpoint(endpoint_ip)
    check(
        type(valid_for_seconds) is int
        and MIN_VALIDITY_SECONDS <= valid_for_seconds <= MAX_VALIDITY_SECONDS,
        "TransferCredentialValidityInvalid",
    )
    current = _instant(now or datetime.now(UTC))
    not_before = current - timedelta(seconds=60)
    not_after = current + timedelta(seconds=valid_for_seconds)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, endpoint_ip)])
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(endpoint_ip))]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    certificate_raw = certificate.public_bytes(serialization.Encoding.PEM)
    key_raw = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    bearer_raw = (secrets.token_hex(32) + "\n").encode("ascii")
    output = _new_directory(directory)
    _write_new(output / FILES[0], certificate_raw)
    _write_new(output / FILES[1], key_raw)
    _write_new(output / FILES[2], bearer_raw)
    receipt = {
        "contract": CONTRACT,
        "endpoint_ip": endpoint_ip,
        "generated_at": _timestamp(current),
        "certificate_not_before": _timestamp(not_before),
        "certificate_not_after": _timestamp(not_after),
        "valid_for_seconds": valid_for_seconds,
        "certificate_sha256": certificate.fingerprint(hashes.SHA256()).hex(),
        "files": [
            _file_entry(FILES[0], certificate_raw, secret=False),
            _file_entry(FILES[1], key_raw, secret=True),
            _file_entry(FILES[2], bearer_raw, secret=True),
        ],
        "minimum_remaining_seconds": MINIMUM_REMAINING_SECONDS,
        "secret_values_exposed": False,
        "cluster_mutation_performed": False,
    }
    _write_new(output / FILES[3], canonical(receipt) + b"\n")
    descriptor = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return verify_directory(output, endpoint_ip, now=current)


def _directory(path):
    path = Path(path)
    try:
        opened = os.lstat(path)
        names = sorted(row.name for row in path.iterdir())
    except OSError as error:
        raise ValueError("TransferCredentialDirectoryInvalid") from error
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(opened.st_mode)
        and opened.st_uid == os.geteuid()
        and stat.S_IMODE(opened.st_mode) == 0o700
        and names == sorted(FILES),
        "TransferCredentialDirectoryInvalid",
    )
    return path


def verify_directory(directory, endpoint_ip, *, now=None):
    """Strictly verify key/certificate/token/receipt and current minimum lifetime."""
    endpoint_ip = _endpoint(endpoint_ip)
    current = _instant(now or datetime.now(UTC))
    directory = _directory(directory)
    try:
        certificate_raw = read_private(directory / FILES[0], maximum=MAX_CERTIFICATE_BYTES)
        key_raw = read_private(directory / FILES[1], maximum=MAX_PRIVATE_KEY_BYTES)
        bearer_raw = read_private(directory / FILES[2], maximum=65)
        receipt_raw = read_private(directory / FILES[3], maximum=MAX_RECEIPT_BYTES)
        receipt = json.loads(receipt_raw)
        certificate = x509.load_pem_x509_certificate(certificate_raw)
        key = serialization.load_pem_private_key(key_raw, password=None)
        alternative_names_extension = certificate.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        )
        basic_extension = certificate.extensions.get_extension_for_class(x509.BasicConstraints)
        alternative_names = alternative_names_extension.value
        basic = basic_extension.value
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError, x509.ExtensionNotFound) as error:
        raise ValueError("TransferCredentialMaterialInvalid") from error
    public = certificate.public_key()
    if not isinstance(key, rsa.RSAPrivateKey) or not isinstance(public, rsa.RSAPublicKey):
        raise ValueError("TransferCredentialMaterialInvalid")
    signature_hash_algorithm = certificate.signature_hash_algorithm
    if signature_hash_algorithm is None:
        raise ValueError("TransferCredentialMaterialInvalid")
    try:
        public.verify(
            certificate.signature,
            certificate.tbs_certificate_bytes,
            padding.PKCS1v15(),
            signature_hash_algorithm,
        )
    except (InvalidSignature, TypeError, ValueError) as error:
        raise ValueError("TransferCredentialMaterialInvalid") from error
    generated = _parse_timestamp(receipt.get("generated_at"))
    not_before = certificate.not_valid_before_utc.replace(microsecond=0)
    not_after = certificate.not_valid_after_utc.replace(microsecond=0)
    expected_subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, endpoint_ip)])
    entries = receipt.get("files")
    expected_entries = [
        _file_entry(FILES[0], certificate_raw, secret=False),
        _file_entry(FILES[1], key_raw, secret=True),
        _file_entry(FILES[2], bearer_raw, secret=True),
    ]
    check(
        type(receipt) is dict
        and set(receipt)
        == {
            "contract",
            "endpoint_ip",
            "generated_at",
            "certificate_not_before",
            "certificate_not_after",
            "valid_for_seconds",
            "certificate_sha256",
            "files",
            "minimum_remaining_seconds",
            "secret_values_exposed",
            "cluster_mutation_performed",
        }
        and receipt.get("contract") == CONTRACT
        and receipt_raw == canonical(receipt) + b"\n"
        and receipt.get("endpoint_ip") == endpoint_ip
        and receipt.get("certificate_not_before") == _timestamp(not_before)
        and receipt.get("certificate_not_after") == _timestamp(not_after)
        and type(receipt.get("valid_for_seconds")) is int
        and receipt["valid_for_seconds"] == int((not_after - generated).total_seconds())
        and MIN_VALIDITY_SECONDS <= receipt["valid_for_seconds"] <= MAX_VALIDITY_SECONDS
        and receipt.get("certificate_sha256") == certificate.fingerprint(hashes.SHA256()).hex()
        and type(receipt.get("certificate_sha256")) is str
        and SHA256.fullmatch(receipt["certificate_sha256"])
        and entries == expected_entries
        and receipt.get("minimum_remaining_seconds") == MINIMUM_REMAINING_SECONDS
        and receipt.get("secret_values_exposed") is False
        and receipt.get("cluster_mutation_performed") is False
        and len(bearer_raw) == 65
        and bearer_raw.endswith(b"\n")
        and TOKEN.fullmatch(bearer_raw) is not None
        and certificate.public_bytes(serialization.Encoding.PEM) == certificate_raw
        and key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
        == key_raw
        and key.key_size == 2048
        and key.public_key().public_numbers().e == 65537
        and key.public_key().public_numbers() == public.public_numbers()
        and isinstance(signature_hash_algorithm, hashes.SHA256)
        and certificate.subject == expected_subject
        and certificate.issuer == expected_subject
        and alternative_names_extension.critical is False
        and alternative_names.get_values_for_type(x509.IPAddress)
        == [ipaddress.ip_address(endpoint_ip)]
        and basic_extension.critical is True
        and basic.ca is True
        and basic.path_length is None
        and not_before == generated - timedelta(seconds=60)
        and not_after - not_before <= timedelta(hours=1)
        and generated <= current
        and not_before <= current
        and not_after >= current + timedelta(seconds=MINIMUM_REMAINING_SECONDS),
        "TransferCredentialReceiptInvalid",
    )
    return _summary(receipt)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    generate_parser = subparsers.add_parser("generate")
    generate_parser.add_argument("--directory", required=True)
    generate_parser.add_argument("--endpoint-ip", required=True)
    generate_parser.add_argument("--valid-for-seconds", type=int, default=DEFAULT_VALIDITY_SECONDS)
    verify_parser = subparsers.add_parser("verify")
    verify_parser.add_argument("--directory", required=True)
    verify_parser.add_argument("--endpoint-ip", required=True)
    args = parser.parse_args(argv)
    if args.action == "generate":
        result = generate(
            args.directory,
            args.endpoint_ip,
            valid_for_seconds=args.valid_for_seconds,
        )
    else:
        result = verify_directory(args.directory, args.endpoint_ip)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
