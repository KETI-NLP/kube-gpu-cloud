"""Serve one immutable artifact until one ACK over TLS and bearer authentication.

This local transfer boundary never mutates a cluster or node.  The caller must
separately authorize any receiver that imports the returned bytes.
"""

import argparse
import hashlib
import hmac
import ipaddress
import json
import os
import re
import ssl
import stat
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exact_artifact_files import (  # noqa: E402, I001
    MAX_ARTIFACT_BYTES,
    TOKEN,
    private_fd as _private_fd,
    read_private as _read_private,
)

MAX_TIMEOUT_SECONDS = 420
MAX_CONNECTION_IO_SECONDS = 10.0
ACCEPT_POLL_SECONDS = 0.25
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
RECEIPT_CONTRACT = "gpu-platform-exact-artifact-transfer/v1"
RECEIPT_FILES = ("01-prepared.json", "02-ready.json")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def _canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode()


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _receipt_output_available(path):
    try:
        path = Path(path)
    except TypeError:
        raise ValueError("ExactArtifactReceiptOutputInvalid") from None
    check(path.is_absolute() and ".." not in path.parts, "ExactArtifactReceiptOutputInvalid")
    try:
        parent = os.lstat(path.parent)
    except OSError as error:
        raise ValueError("ExactArtifactReceiptOutputInvalid") from error
    check(
        stat.S_ISDIR(parent.st_mode)
        and parent.st_uid == os.geteuid()
        and stat.S_IMODE(parent.st_mode) == 0o700,
        "ExactArtifactReceiptOutputInvalid",
    )
    try:
        os.lstat(path)
    except FileNotFoundError:
        return path
    raise ValueError("ExactArtifactReceiptOutputExists")


def _new_receipt_directory(path):
    path = _receipt_output_available(path)
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        raise ValueError("ExactArtifactReceiptOutputExists") from None
    except OSError as error:
        raise ValueError("ExactArtifactReceiptOutputInvalid") from error
    info = os.lstat(path)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "ExactArtifactReceiptOutputInvalid",
    )
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return path


def _write_receipt_event(directory, name, event):
    raw = _canonical(event) + b"\n"
    try:
        descriptor = os.open(
            directory / name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except OSError as error:
        raise ValueError("ExactArtifactReceiptWriteFailed") from error
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "ExactArtifactReceiptWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return _digest(event)


class ExactArtifactTransferReceipt:
    """Append-only private evidence for one server instance and receiver ACK."""

    def __init__(self, directory, prepared):
        self.directory = _new_receipt_directory(directory)
        self.prepared = prepared
        self.head = _write_receipt_event(self.directory, RECEIPT_FILES[0], prepared)
        self.state = "Prepared"

    def record_ready(self, bind, port):
        check(self.state == "Prepared", "ExactArtifactReceiptStateInvalid")
        event = {
            "contract": RECEIPT_CONTRACT,
            "phase": "Ready",
            "previous_sha256": self.head,
            "bind": bind,
            "port": port,
            "server_ready": True,
            "cluster_mutation_performed": False,
            "node_import_performed": False,
        }
        self.head = _write_receipt_event(self.directory, RECEIPT_FILES[1], event)
        self.state = "Ready"

    def record_ack(self, client, downloads):
        check(self.state == "Ready", "ExactArtifactReceiptStateInvalid")
        event = {
            "contract": RECEIPT_CONTRACT,
            "phase": "AckCommitted",
            "previous_sha256": self.head,
            "artifact_bytes": self.prepared["artifact_bytes"],
            "artifact_sha256": self.prepared["artifact_sha256"],
            "client": client,
            "completed_downloads": downloads,
            "receiver_ack_durable": True,
            "client_received_ack_response_verified": False,
            "node_import_performed": False,
            "gpu_or_accounting_authority": False,
        }
        self.head = _write_receipt_event(self.directory, "03-ack.json", event)
        self.state = "AckCommitted"
        return self.summary()

    def record_failure(self):
        check(self.state == "Ready", "ExactArtifactReceiptStateInvalid")
        event = {
            "contract": RECEIPT_CONTRACT,
            "phase": "TransferIncomplete",
            "previous_sha256": self.head,
            "receiver_ack_durable": False,
            "node_import_performed": False,
            "gpu_or_accounting_authority": False,
        }
        self.head = _write_receipt_event(self.directory, "03-failure.json", event)
        self.state = "TransferIncomplete"
        return self.summary()

    def summary(self):
        return {
            "contract": RECEIPT_CONTRACT,
            "state": self.state,
            "event_head": self.head,
            "artifact_bytes": self.prepared["artifact_bytes"],
            "artifact_sha256": self.prepared["artifact_sha256"],
            "certificate_sha256": self.prepared["certificate_sha256"],
            "receiver_ack_durable": self.state == "AckCommitted",
            "client_received_ack_response_verified": False,
            "node_import_performed": False,
            "gpu_or_accounting_authority": False,
        }


def verify_transfer_receipt(directory):
    """Verify one receipt chain without treating ACK as import authority."""
    directory = Path(directory)
    try:
        info = os.lstat(directory)
        names = sorted(row.name for row in directory.iterdir())
    except OSError as error:
        raise ValueError("ExactArtifactReceiptInvalid") from error
    check(
        directory.is_absolute()
        and ".." not in directory.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700
        and names
        in (
            ["01-prepared.json"],
            ["01-prepared.json", "02-ready.json"],
            ["01-prepared.json", "02-ready.json", "03-ack.json"],
            ["01-prepared.json", "02-ready.json", "03-failure.json"],
        ),
        "ExactArtifactReceiptInvalid",
    )

    def read(name):
        try:
            return json.loads(_read_private(directory / name, maximum=65536))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError("ExactArtifactReceiptInvalid") from error

    prepared = read(names[0])
    check(
        type(prepared) is dict
        and set(prepared)
        == {
            "contract",
            "phase",
            "artifact_bytes",
            "artifact_sha256",
            "certificate_sha256",
            "certificate_pem_sha256",
            "bearer_sha256",
            "bind",
            "port",
            "allowed_client_cidrs",
            "maximum_downloads",
            "cluster_mutation_performed",
            "node_import_performed",
        }
        and prepared.get("contract") == RECEIPT_CONTRACT
        and prepared.get("phase") == "Prepared"
        and type(prepared.get("artifact_bytes")) is int
        and 0 < prepared["artifact_bytes"] <= MAX_ARTIFACT_BYTES
        and all(
            type(prepared.get(key)) is str and SHA256.fullmatch(prepared[key])
            for key in (
                "artifact_sha256",
                "certificate_sha256",
                "certificate_pem_sha256",
                "bearer_sha256",
            )
        )
        and _address(prepared.get("bind")) == prepared["bind"]
        and type(prepared.get("port")) is int
        and 0 <= prepared["port"] <= 65535
        and [str(value) for value in _networks(prepared.get("allowed_client_cidrs"))]
        == prepared["allowed_client_cidrs"]
        and prepared.get("maximum_downloads") == 3
        and prepared.get("cluster_mutation_performed") is False
        and prepared.get("node_import_performed") is False,
        "ExactArtifactReceiptInvalid",
    )
    head = _digest(prepared)
    state = "Prepared"
    if len(names) >= 2:
        ready = read(names[1])
        check(
            type(ready) is dict
            and set(ready)
            == {
                "contract",
                "phase",
                "previous_sha256",
                "bind",
                "port",
                "server_ready",
                "cluster_mutation_performed",
                "node_import_performed",
            }
            and ready.get("contract") == RECEIPT_CONTRACT
            and ready.get("phase") == "Ready"
            and ready.get("previous_sha256") == head
            and ready.get("bind") == prepared["bind"]
            and type(ready.get("port")) is int
            and 0 < ready["port"] <= 65535
            and (prepared["port"] == 0 or ready["port"] == prepared["port"])
            and ready.get("server_ready") is True
            and ready.get("cluster_mutation_performed") is False
            and ready.get("node_import_performed") is False,
            "ExactArtifactReceiptInvalid",
        )
        head = _digest(ready)
        state = "Ready"
    if len(names) == 3:
        terminal = read(names[2])
        common = (
            type(terminal) is dict
            and terminal.get("contract") == RECEIPT_CONTRACT
            and terminal.get("previous_sha256") == head
            and terminal.get("node_import_performed") is False
            and terminal.get("gpu_or_accounting_authority") is False
        )
        if names[2] == "03-ack.json":
            check(
                common
                and set(terminal)
                == {
                    "contract",
                    "phase",
                    "previous_sha256",
                    "artifact_bytes",
                    "artifact_sha256",
                    "client",
                    "completed_downloads",
                    "receiver_ack_durable",
                    "client_received_ack_response_verified",
                    "node_import_performed",
                    "gpu_or_accounting_authority",
                }
                and terminal.get("phase") == "AckCommitted"
                and terminal.get("artifact_bytes") == prepared["artifact_bytes"]
                and terminal.get("artifact_sha256") == prepared["artifact_sha256"]
                and type(terminal.get("client")) is str
                and any(
                    ipaddress.ip_address(terminal["client"]) in network
                    for network in _networks(prepared["allowed_client_cidrs"])
                )
                and type(terminal.get("completed_downloads")) is int
                and 1 <= terminal["completed_downloads"] <= 3
                and terminal.get("receiver_ack_durable") is True
                and terminal.get("client_received_ack_response_verified") is False,
                "ExactArtifactReceiptInvalid",
            )
            state = "AckCommitted"
        else:
            check(
                common
                and set(terminal)
                == {
                    "contract",
                    "phase",
                    "previous_sha256",
                    "receiver_ack_durable",
                    "node_import_performed",
                    "gpu_or_accounting_authority",
                }
                and terminal.get("phase") == "TransferIncomplete"
                and terminal.get("receiver_ack_durable") is False,
                "ExactArtifactReceiptInvalid",
            )
            state = "TransferIncomplete"
        head = _digest(terminal)
    return {
        "contract": RECEIPT_CONTRACT,
        "state": state,
        "event_head": head,
        "artifact_bytes": prepared["artifact_bytes"],
        "artifact_sha256": prepared["artifact_sha256"],
        "certificate_sha256": prepared["certificate_sha256"],
        "receiver_ack_durable": state == "AckCommitted",
        "client_received_ack_response_verified": False,
        "node_import_performed": False,
        "gpu_or_accounting_authority": False,
    }


def _snapshot_artifact(path, *, expected_bytes, expected_sha256):
    check(
        type(expected_bytes) is int
        and 0 < expected_bytes <= MAX_ARTIFACT_BYTES
        and type(expected_sha256) is str
        and SHA256.fullmatch(expected_sha256) is not None,
        "ExactArtifactExpectationInvalid",
    )
    source, opened = _private_fd(path, maximum=MAX_ARTIFACT_BYTES)
    try:
        check(opened.st_size == expected_bytes, "ExactArtifactSizeMismatch")
        head = hashlib.sha256()
        total = 0
        chunks = []
        while chunk := os.read(source, 1024 * 1024):
            head.update(chunk)
            total += len(chunk)
            chunks.append(chunk)
        after = os.fstat(source)
        check(
            total == expected_bytes
            and head.hexdigest() == expected_sha256
            and (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            == (
                opened.st_dev,
                opened.st_ino,
                opened.st_size,
                opened.st_mtime_ns,
                opened.st_ctime_ns,
            ),
            "ExactArtifactDigestMismatch",
        )
        snapshot = b"".join(chunks)
        check(len(snapshot) == expected_bytes, "ExactArtifactSnapshotFailed")
        return snapshot
    finally:
        os.close(source)


def _address(value):
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        raise ValueError("ExactArtifactBindInvalid") from None
    check(
        address.version == 4 and not address.is_unspecified and not address.is_multicast,
        "ExactArtifactBindInvalid",
    )
    return str(address)


def _networks(values):
    check(type(values) is list and 0 < len(values) <= 8, "ExactArtifactClientCIDRInvalid")
    result = []
    for value in values:
        try:
            network = ipaddress.ip_network(value, strict=True)
        except ValueError:
            raise ValueError("ExactArtifactClientCIDRInvalid") from None
        check(
            network.version == 4
            and network.prefixlen > 0
            and (network.is_private or network.is_loopback),
            "ExactArtifactClientCIDRInvalid",
        )
        result.append(network)
    check(len(set(result)) == len(result), "ExactArtifactClientCIDRInvalid")
    return tuple(result)


class _Handler(BaseHTTPRequestHandler):
    server: "ExactArtifactServer"
    server_version = "gpu-platform-exact-artifact/1"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, _format, *_args):
        return

    def _absent(self):
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    def _authorized(self, expected_path):
        try:
            client = ipaddress.ip_address(self.client_address[0])
        except ValueError:
            return False
        authorizations = self.headers.get_all("Authorization", failobj=[])
        return (
            self.path == expected_path
            and any(client in network for network in self.server.allowed_clients)
            and len(authorizations) == 1
            and hmac.compare_digest(authorizations[0], "Bearer " + self.server.bearer)
            and self.headers.get("Transfer-Encoding") is None
        )

    def do_GET(self):
        server = self.server
        if (
            not self._authorized(server.artifact_path)
            or self.headers.get("Range") is not None
            or server.downloads >= server.max_downloads
        ):
            self._absent()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(server.artifact_bytes))
        self.send_header("X-Artifact-SHA256", server.artifact_sha256)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        sent = 0
        try:
            while sent < server.artifact_bytes:
                chunk = server.artifact[sent : min(sent + 1024 * 1024, server.artifact_bytes)]
                check(chunk, "ExactArtifactSnapshotChanged")
                self.wfile.write(chunk)
                sent += len(chunk)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
            return
        check(sent == server.artifact_bytes, "ExactArtifactSnapshotChanged")
        server.downloads += 1
        self.close_connection = True

    def do_POST(self):
        server = self.server
        expected_body = ("sha256=" + server.artifact_sha256).encode()
        try:
            length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            length = -1
        if (
            not self._authorized(server.ack_path)
            or server.downloads == 0
            or server.acknowledgements != 0
            or length != len(expected_body)
            or self.rfile.read(length) != expected_body
        ):
            self._absent()
            return
        receipt = server.receipt.record_ack(self.client_address[0], server.downloads)
        server.acknowledgements = 1
        server.receipt_summary = receipt
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    do_HEAD = _absent
    do_PUT = _absent
    do_DELETE = _absent


class ExactArtifactServer(HTTPServer):
    allow_reuse_address = False

    def __init__(
        self,
        address,
        *,
        artifact,
        artifact_bytes,
        artifact_sha256,
        bearer,
        allowed_clients,
        certificate,
        private_key,
        receipt,
    ):
        self.artifact = artifact
        self.artifact_bytes = artifact_bytes
        self.artifact_sha256 = artifact_sha256
        self.artifact_path = "/artifact/" + artifact_sha256
        self.ack_path = "/ack/" + artifact_sha256
        self.bearer = bearer
        self.allowed_clients = allowed_clients
        self.max_downloads = 3
        self.downloads = 0
        self.acknowledgements = 0
        self.receipt = receipt
        self.receipt_summary = None
        super().__init__(address, _Handler, bind_and_activate=False)
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.minimum_version = ssl.TLSVersion.TLSv1_2
            context.load_cert_chain(certificate, private_key)
            self.tls_context = context
            self.request_timeout = 0.25
            self.server_bind()
            self.server_activate()
            self.timeout = 0.25
        except BaseException:
            self.server_close()
            raise

    def get_request(self):
        connection, address = super().get_request()
        try:
            connection.settimeout(self.request_timeout)
            secure = self.tls_context.wrap_socket(connection, server_side=True)
            secure.settimeout(self.request_timeout)
            return secure, address
        except BaseException as error:
            # TLS failures occur before HTTP logging is available.  Emit only
            # the peer IP and exception class/reason; never headers, bearer
            # values, certificate paths, or request bytes.
            reason = getattr(error, "reason", None)
            print(
                json.dumps(
                    {
                        "event": "tls-connection-rejected",
                        "peer": address[0],
                        "error_type": type(error).__name__,
                        "ssl_reason": reason if type(reason) is str else None,
                    },
                    sort_keys=True,
                ),
                file=sys.stderr,
                flush=True,
            )
            connection.close()
            raise

    def handle_error(self, _request, _client_address):
        return

    def serve_one(self, timeout_seconds):
        check(
            type(timeout_seconds) in (int, float) and 0 < timeout_seconds <= MAX_TIMEOUT_SECONDS,
            "ExactArtifactTimeoutInvalid",
        )
        deadline = time.monotonic() + timeout_seconds
        while self.acknowledgements == 0 and time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            # Poll for new connections frequently without imposing the same
            # 250 ms ceiling on TLS handshakes and socket I/O.  The latter was
            # too short across the pilot CNI path and caused the server to
            # reset otherwise valid clients before receiving HTTP headers.
            self.request_timeout = max(0.001, min(MAX_CONNECTION_IO_SECONDS, remaining))
            self.timeout = max(0.001, min(ACCEPT_POLL_SECONDS, remaining))
            self.handle_request()
        if self.acknowledgements != 1:
            if self.receipt.state == "Ready":
                self.receipt_summary = self.receipt.record_failure()
            raise ValueError("ExactArtifactTransferIncomplete")
        result = {
            "completed_downloads": self.downloads,
            "acknowledged": True,
            "bytes": self.artifact_bytes,
            "sha256": self.artifact_sha256,
            "tls": True,
            "bearer_authenticated": True,
            "immutable_memory_snapshot": True,
        }
        result["receipt"] = self.receipt_summary
        return result

    def server_close(self):
        try:
            super().server_close()
        finally:
            self.artifact = None
            self.bearer = None


def prepare_server(
    *,
    artifact,
    expected_bytes,
    expected_sha256,
    certificate,
    private_key,
    token_file,
    bind,
    port,
    allowed_client_cidrs,
    receipt_directory,
):
    check(type(port) is int and 0 <= port <= 65535, "ExactArtifactPortInvalid")
    _receipt_output_available(receipt_directory)
    token = _read_private(token_file, maximum=65)
    check(TOKEN.fullmatch(token) is not None, "ExactArtifactTokenInvalid")
    # Validate privacy before SSL reads these paths by name.
    certificate_fd, _ = _private_fd(certificate, maximum=1024 * 1024)
    private_key_fd, _ = _private_fd(private_key, maximum=1024 * 1024)
    os.close(certificate_fd)
    os.close(private_key_fd)
    certificate_raw = _read_private(certificate, maximum=1024 * 1024)
    try:
        certificate_value = x509.load_pem_x509_certificate(certificate_raw)
    except ValueError:
        raise ValueError("ExactArtifactCertificateInvalid") from None
    check(
        certificate_value.public_bytes(serialization.Encoding.PEM) == certificate_raw,
        "ExactArtifactCertificateInvalid",
    )
    address = _address(bind)
    allowed_clients = _networks(allowed_client_cidrs)
    artifact_snapshot = _snapshot_artifact(
        artifact,
        expected_bytes=expected_bytes,
        expected_sha256=expected_sha256,
    )
    prepared = {
        "contract": RECEIPT_CONTRACT,
        "phase": "Prepared",
        "artifact_bytes": expected_bytes,
        "artifact_sha256": expected_sha256,
        "certificate_sha256": certificate_value.fingerprint(hashes.SHA256()).hex(),
        "certificate_pem_sha256": hashlib.sha256(certificate_raw).hexdigest(),
        "bearer_sha256": hashlib.sha256(token.strip()).hexdigest(),
        "bind": address,
        "port": port,
        "allowed_client_cidrs": [str(value) for value in allowed_clients],
        "maximum_downloads": 3,
        "cluster_mutation_performed": False,
        "node_import_performed": False,
    }
    receipt = ExactArtifactTransferReceipt(receipt_directory, prepared)
    server = ExactArtifactServer(
        (address, port),
        artifact=artifact_snapshot,
        artifact_bytes=expected_bytes,
        artifact_sha256=expected_sha256,
        bearer=token.strip().decode("ascii"),
        allowed_clients=allowed_clients,
        certificate=str(certificate),
        private_key=str(private_key),
        receipt=receipt,
    )
    try:
        receipt.record_ready(server.server_address[0], server.server_address[1])
        return server
    except BaseException:
        server.server_close()
        raise


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["verify-receipt"]:
        verifier = argparse.ArgumentParser(description="Verify one durable transfer receipt")
        verifier.add_argument("command", choices=["verify-receipt"])
        verifier.add_argument("--directory", required=True)
        options = verifier.parse_args(arguments)
        print(json.dumps(verify_transfer_receipt(options.directory), sort_keys=True))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--expected-bytes", required=True, type=int)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--certificate", required=True)
    parser.add_argument("--private-key", required=True)
    parser.add_argument("--token-file", required=True)
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--allowed-client-cidr", action="append", required=True)
    parser.add_argument("--timeout-seconds", type=float, default=420)
    parser.add_argument("--receipt-directory", required=True)
    args = parser.parse_args(arguments)
    check(args.port != 0, "ExactArtifactPortInvalid")
    server = prepare_server(
        artifact=args.artifact,
        expected_bytes=args.expected_bytes,
        expected_sha256=args.expected_sha256,
        certificate=args.certificate,
        private_key=args.private_key,
        token_file=args.token_file,
        bind=args.bind,
        port=args.port,
        allowed_client_cidrs=args.allowed_client_cidr,
        receipt_directory=args.receipt_directory,
    )
    try:
        print(
            json.dumps(
                {
                    "event": "ready",
                    "bind": server.server_address[0],
                    "port": server.server_address[1],
                    "path": server.artifact_path,
                    "ack_path": server.ack_path,
                    "timeout_seconds": args.timeout_seconds,
                    "tls": True,
                    "receipt": server.receipt.summary(),
                },
                sort_keys=True,
            ),
            flush=True,
        )
        print(json.dumps(server.serve_one(args.timeout_seconds), sort_keys=True), flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
