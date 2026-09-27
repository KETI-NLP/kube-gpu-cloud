"""The ACK-gated transfer serves only an immutable exact artifact over authenticated TLS."""

import hashlib
import http.client
import ipaddress
import json
import socket
import ssl
import stat
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from scripts import serve_exact_artifact as transfer


def private(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)
    return path


def tls_files(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")])
    now = datetime.now(UTC)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(minutes=10))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    cert = private(tmp_path / "server.crt", certificate.public_bytes(serialization.Encoding.PEM))
    key_file = private(
        tmp_path / "server.key",
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
    )
    return cert, key_file


def scenario(tmp_path, *, artifact_raw=b"exact image archive bytes"):
    artifact = private(tmp_path / "image.tar.gz", artifact_raw)
    token = private(tmp_path / "bearer", ("a" * 64 + "\n").encode())
    certificate, key = tls_files(tmp_path)
    digest = hashlib.sha256(artifact_raw).hexdigest()
    receipt_parent = tmp_path / "receipt-root"
    receipt_parent.mkdir(mode=0o700)
    options = {
        "artifact": artifact,
        "expected_bytes": len(artifact_raw),
        "expected_sha256": digest,
        "certificate": certificate,
        "private_key": key,
        "token_file": token,
        "bind": "127.0.0.1",
        "port": 0,
        "allowed_client_cidrs": ["127.0.0.1/32"],
        "receipt_directory": receipt_parent / "transfer-receipt",
    }
    return artifact_raw, token.read_text().strip(), certificate, options


def request(server, certificate, token, *, path=None):
    context = ssl.create_default_context(cafile=str(certificate))
    url = f"https://127.0.0.1:{server.server_address[1]}{path or server.artifact_path}"
    source = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    return urllib.request.urlopen(source, context=context, timeout=2)


def acknowledge(server, certificate, token):
    context = ssl.create_default_context(cafile=str(certificate))
    source = urllib.request.Request(
        f"https://127.0.0.1:{server.server_address[1]}{server.ack_path}",
        headers={"Authorization": "Bearer " + token},
        data=("sha256=" + server.artifact_sha256).encode(),
        method="POST",
    )
    return urllib.request.urlopen(source, context=context, timeout=2)


def test_tls_bearer_one_ack_uses_immutable_snapshot_and_hides_bad_requests(tmp_path):
    original, token, certificate, options = scenario(tmp_path, artifact_raw=b"x" * 1_100_000)
    server = transfer.prepare_server(**options)
    outcome = {}

    def serve():
        try:
            outcome["report"] = server.serve_one(5)
        except BaseException as error:
            outcome["error"] = error

    thread = threading.Thread(target=serve)
    thread.start()
    try:
        with pytest.raises(urllib.error.HTTPError) as wrong_path:
            request(server, certificate, token, path="/wrong")
        assert wrong_path.value.code == 404
        with pytest.raises(urllib.error.HTTPError) as wrong_token:
            request(server, certificate, "b" * 64)
        assert wrong_token.value.code == 404
        with pytest.raises(urllib.error.HTTPError) as premature_ack:
            acknowledge(server, certificate, token)
        assert premature_ack.value.code == 404

        # The server must retain the already hashed immutable bytes, not reopen this path.
        options["artifact"].write_bytes(b"y" * len(original))
        with request(server, certificate, token) as response:
            assert response.status == 200
            assert response.headers["X-Artifact-SHA256"] == hashlib.sha256(original).hexdigest()
            assert response.read() == original
        assert thread.is_alive()
        assert server.downloads == 1
        with acknowledge(server, certificate, token) as response:
            assert response.status == 204
        thread.join(5)
        assert not thread.is_alive()
        assert "error" not in outcome
        assert outcome["report"] == {
            "completed_downloads": 1,
            "acknowledged": True,
            "bytes": len(original),
            "sha256": hashlib.sha256(original).hexdigest(),
            "tls": True,
            "bearer_authenticated": True,
            "immutable_memory_snapshot": True,
            "receipt": transfer.verify_transfer_receipt(options["receipt_directory"]),
        }
    finally:
        server.server_close()
        thread.join(5)


def test_download_retries_are_bounded_until_one_ack(tmp_path):
    original, token, certificate, options = scenario(tmp_path)
    server = transfer.prepare_server(**options)
    outcome = {}

    def serve():
        outcome["report"] = server.serve_one(5)

    thread = threading.Thread(target=serve)
    thread.start()
    try:
        for _index in range(3):
            with request(server, certificate, token) as response:
                assert response.read() == original
        with pytest.raises(urllib.error.HTTPError) as exhausted:
            request(server, certificate, token)
        assert exhausted.value.code == 404
        with acknowledge(server, certificate, token) as response:
            assert response.status == 204
        thread.join(5)
        assert not thread.is_alive()
        assert outcome["report"]["completed_downloads"] == 3
        assert outcome["report"]["acknowledged"] is True
    finally:
        server.server_close()
        thread.join(5)


def test_ack_is_durable_before_204_and_receipt_is_offline_verifiable(tmp_path):
    original, token, certificate, options = scenario(tmp_path)
    receipt_directory = tmp_path / "transfer-receipt"
    options["receipt_directory"] = receipt_directory
    server = transfer.prepare_server(**options)
    ready = transfer.verify_transfer_receipt(receipt_directory)
    assert ready["state"] == "Ready"
    assert ready["receiver_ack_durable"] is False
    assert "bearer" not in str(ready)
    outcome = {}

    def serve():
        outcome["report"] = server.serve_one(5)

    thread = threading.Thread(target=serve)
    thread.start()
    try:
        with request(server, certificate, token) as response:
            assert response.read() == original
        with acknowledge(server, certificate, token) as response:
            assert response.status == 204
        thread.join(5)
        assert not thread.is_alive()
        verified = transfer.verify_transfer_receipt(receipt_directory)
        assert verified == outcome["report"]["receipt"]
        assert verified["state"] == "AckCommitted"
        assert verified["receiver_ack_durable"] is True
        assert verified["client_received_ack_response_verified"] is False
        assert verified["node_import_performed"] is False
        assert verified["gpu_or_accounting_authority"] is False
        assert "a" * 64 not in str(verified)
        assert stat.S_IMODE(receipt_directory.stat().st_mode) == 0o700
        assert all(
            stat.S_IMODE(path.stat().st_mode) == 0o600 for path in receipt_directory.iterdir()
        )
    finally:
        server.server_close()
        thread.join(5)


def test_timeout_is_durable_failure_and_directory_cannot_be_reused(tmp_path):
    _original, _token, _certificate, options = scenario(tmp_path)
    receipt_directory = tmp_path / "transfer-receipt"
    options["receipt_directory"] = receipt_directory
    server = transfer.prepare_server(**options)
    try:
        with pytest.raises(ValueError, match="ExactArtifactTransferIncomplete"):
            server.serve_one(0.05)
        failed = transfer.verify_transfer_receipt(receipt_directory)
        assert failed["state"] == "TransferIncomplete"
        assert failed["receiver_ack_durable"] is False
        with pytest.raises(ValueError, match="ReceiptOutputExists"):
            transfer.prepare_server(**options)
    finally:
        server.server_close()


def test_receipt_verify_cli_outputs_only_safe_summary(tmp_path, capsys):
    _original, token, _certificate, options = scenario(tmp_path)
    receipt_directory = tmp_path / "transfer-receipt"
    options["receipt_directory"] = receipt_directory
    server = transfer.prepare_server(**options)
    try:
        transfer.main(["verify-receipt", "--directory", str(receipt_directory)])
        summary = json.loads(capsys.readouterr().out)
        assert summary == transfer.verify_transfer_receipt(receipt_directory)
        assert summary["state"] == "Ready"
        assert token not in json.dumps(summary)
        assert hashlib.sha256(token.encode()).hexdigest() not in json.dumps(summary)
    finally:
        server.server_close()


def test_same_receipt_directory_competitors_have_one_server(tmp_path):
    _original, _token, _certificate, options = scenario(tmp_path)
    receipt_directory = tmp_path / "transfer-receipt"
    options["receipt_directory"] = receipt_directory
    barrier = threading.Barrier(2)
    results = []

    def prepare():
        barrier.wait()
        try:
            results.append(transfer.prepare_server(**options))
        except BaseException as error:
            results.append(error)

    competitors = [threading.Thread(target=prepare) for _index in range(2)]
    for competitor in competitors:
        competitor.start()
    for competitor in competitors:
        competitor.join(5)
    servers = [value for value in results if isinstance(value, transfer.ExactArtifactServer)]
    failures = [value for value in results if isinstance(value, ValueError)]
    try:
        assert len(servers) == 1
        assert len(failures) == 1
        assert str(failures[0]) == "ExactArtifactReceiptOutputExists"
        assert transfer.verify_transfer_receipt(receipt_directory)["state"] == "Ready"
    finally:
        for server in servers:
            server.server_close()


def test_receipt_tamper_or_extra_file_is_rejected(tmp_path):
    _original, _token, _certificate, options = scenario(tmp_path)
    receipt_directory = tmp_path / "transfer-receipt"
    options["receipt_directory"] = receipt_directory
    server = transfer.prepare_server(**options)
    try:
        ready = receipt_directory / "02-ready.json"
        ready.write_bytes(ready.read_bytes() + b"x")
        with pytest.raises(ValueError, match="ExactArtifactReceiptInvalid"):
            transfer.verify_transfer_receipt(receipt_directory)
        (receipt_directory / "unexpected").write_text("x")
        with pytest.raises(ValueError, match="ExactArtifactReceiptInvalid"):
            transfer.verify_transfer_receipt(receipt_directory)
    finally:
        server.server_close()


def test_ack_receipt_failure_never_returns_204(tmp_path, monkeypatch):
    original, token, certificate, options = scenario(tmp_path)
    receipt_directory = tmp_path / "transfer-receipt"
    options["receipt_directory"] = receipt_directory
    server = transfer.prepare_server(**options)

    def fail(*_args):
        raise ValueError("synthetic receipt failure")

    monkeypatch.setattr(server.receipt, "record_ack", fail)
    outcome = {}

    def serve():
        try:
            server.serve_one(0.3)
        except BaseException as error:
            outcome["error"] = error

    thread = threading.Thread(target=serve)
    thread.start()
    try:
        with request(server, certificate, token) as response:
            assert response.read() == original
        with pytest.raises((http.client.RemoteDisconnected, urllib.error.URLError)):
            acknowledge(server, certificate, token)
        thread.join(3)
        assert not thread.is_alive()
        assert isinstance(outcome["error"], ValueError)
        failed = transfer.verify_transfer_receipt(receipt_directory)
        assert failed["state"] == "TransferIncomplete"
        assert failed["receiver_ack_durable"] is False
        assert server.acknowledgements == 0
    finally:
        server.server_close()
        thread.join(3)


@pytest.mark.parametrize("changed", ["bytes", "digest"])
def test_expectation_mismatch_stops_before_bind(tmp_path, changed):
    _raw, _token, _certificate, options = scenario(tmp_path)
    if changed == "bytes":
        options["expected_bytes"] += 1
        message = "ExactArtifactSizeMismatch"
    else:
        options["expected_sha256"] = "f" * 64
        message = "ExactArtifactDigestMismatch"
    with pytest.raises(ValueError, match=message):
        transfer.prepare_server(**options)


@pytest.mark.parametrize("field", ["artifact", "certificate", "private_key", "token_file"])
def test_unprivate_or_linked_inputs_are_rejected(tmp_path, field):
    _raw, _token, _certificate, options = scenario(tmp_path)
    path = options[field]
    path.chmod(0o640)
    with pytest.raises(ValueError, match="ExactArtifactPrivateFileRequired"):
        transfer.prepare_server(**options)
    path.chmod(0o600)
    link = tmp_path / (field + "-link")
    link.symlink_to(path)
    options[field] = link
    with pytest.raises(ValueError, match="ExactArtifactPrivateFileRequired"):
        transfer.prepare_server(**options)


def test_unprivate_parent_is_rejected(tmp_path):
    _raw, _token, _certificate, options = scenario(tmp_path)
    tmp_path.chmod(0o750)
    try:
        with pytest.raises(ValueError, match="ExactArtifactPrivateFileRequired"):
            transfer.prepare_server(**options)
    finally:
        tmp_path.chmod(0o700)


@pytest.mark.parametrize(
    "field,value,message",
    [
        ("bind", "0.0.0.0", "ExactArtifactBindInvalid"),
        ("allowed_client_cidrs", ["0.0.0.0/0"], "ExactArtifactClientCIDRInvalid"),
        ("allowed_client_cidrs", ["8.8.8.0/24"], "ExactArtifactClientCIDRInvalid"),
        ("port", -1, "ExactArtifactPortInvalid"),
    ],
)
def test_network_scope_must_be_explicit_and_private(tmp_path, field, value, message):
    _raw, _token, _certificate, options = scenario(tmp_path)
    options[field] = value
    with pytest.raises(ValueError, match=message):
        transfer.prepare_server(**options)


def test_invalid_token_and_timeout_fail_closed(tmp_path):
    _raw, _token, _certificate, options = scenario(tmp_path)
    options["token_file"].write_text("not-a-token")
    with pytest.raises(ValueError, match="ExactArtifactTokenInvalid"):
        transfer.prepare_server(**options)

    options["token_file"].write_text("a" * 64)
    server = transfer.prepare_server(**options)
    try:
        with pytest.raises(ValueError, match="ExactArtifactTransferIncomplete"):
            server.serve_one(0.05)
        assert server.downloads == 0
        assert server.acknowledgements == 0
    finally:
        server.server_close()


def test_stalled_tls_handshake_cannot_outlive_transfer_deadline(tmp_path):
    _raw, _token, _certificate, options = scenario(tmp_path)
    server = transfer.prepare_server(**options)
    outcome = {}

    def serve():
        try:
            server.serve_one(0.2)
        except BaseException as error:
            outcome["error"] = error

    thread = threading.Thread(target=serve)
    thread.start()
    stalled = socket.create_connection(server.server_address, timeout=1)
    try:
        thread.join(2)
        assert not thread.is_alive()
        assert isinstance(outcome["error"], ValueError)
        assert str(outcome["error"]) == "ExactArtifactTransferIncomplete"
        assert server.downloads == 0
        assert server.acknowledgements == 0
    finally:
        stalled.close()
        server.server_close()
        thread.join(2)


def test_accept_poll_timeout_is_separate_from_connection_io_timeout(tmp_path):
    _raw, _token, _certificate, options = scenario(tmp_path)
    server = transfer.prepare_server(**options)
    captured = {}

    def handle_once():
        captured["accept"] = server.timeout
        captured["connection"] = server.request_timeout
        server.acknowledgements = 1

    server.handle_request = handle_once
    try:
        server.serve_one(1)
        assert 0 < captured["accept"] <= transfer.ACCEPT_POLL_SECONDS
        assert captured["connection"] > captured["accept"]
        assert captured["connection"] <= transfer.MAX_CONNECTION_IO_SECONDS
    finally:
        server.server_close()
