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
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

MAX_ARTIFACT_BYTES = 128 * 1024 * 1024
MAX_TIMEOUT_SECONDS = 420
TOKEN = re.compile(rb"[a-f0-9]{64}\n?\Z")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def _private_fd(path, *, maximum, nonempty=True):
    path = Path(path)
    try:
        parent = os.lstat(path.parent)
        before = os.lstat(path)
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as error:
        raise ValueError("ExactArtifactPrivateFileRequired") from error
    try:
        opened = os.fstat(descriptor)
        check(
            path.is_absolute()
            and ".." not in path.parts
            and stat.S_ISDIR(parent.st_mode)
            and parent.st_uid == os.geteuid()
            and stat.S_IMODE(parent.st_mode) == 0o700
            and stat.S_ISREG(opened.st_mode)
            and (opened.st_dev, opened.st_ino) == (before.st_dev, before.st_ino)
            and opened.st_uid == os.geteuid()
            and opened.st_nlink == 1
            and opened.st_mode & 0o077 == 0
            and (not nonempty or opened.st_size > 0)
            and opened.st_size <= maximum,
            "ExactArtifactPrivateFileRequired",
        )
        return descriptor, opened
    except BaseException:
        os.close(descriptor)
        raise


def _read_private(path, *, maximum):
    descriptor, opened = _private_fd(path, maximum=maximum)
    try:
        chunks = []
        total = 0
        while chunk := os.read(descriptor, min(4096, maximum + 1 - total)):
            total += len(chunk)
            check(total <= maximum, "ExactArtifactFileChanged")
            chunks.append(chunk)
        raw = b"".join(chunks)
        check(len(raw) == opened.st_size, "ExactArtifactFileChanged")
        return raw
    finally:
        os.close(descriptor)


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
        server.acknowledgements = 1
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
        except BaseException:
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
            self.request_timeout = max(0.001, min(0.25, remaining))
            self.timeout = self.request_timeout
            self.handle_request()
        check(self.acknowledgements == 1, "ExactArtifactTransferIncomplete")
        return {
            "completed_downloads": self.downloads,
            "acknowledged": True,
            "bytes": self.artifact_bytes,
            "sha256": self.artifact_sha256,
            "tls": True,
            "bearer_authenticated": True,
            "immutable_memory_snapshot": True,
        }

    def server_close(self):
        try:
            super().server_close()
        finally:
            self.artifact = None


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
):
    check(type(port) is int and 0 <= port <= 65535, "ExactArtifactPortInvalid")
    token = _read_private(token_file, maximum=65)
    check(TOKEN.fullmatch(token) is not None, "ExactArtifactTokenInvalid")
    # Validate privacy before SSL reads these paths by name.
    certificate_fd, _ = _private_fd(certificate, maximum=1024 * 1024)
    private_key_fd, _ = _private_fd(private_key, maximum=1024 * 1024)
    os.close(certificate_fd)
    os.close(private_key_fd)
    address = _address(bind)
    allowed_clients = _networks(allowed_client_cidrs)
    artifact_snapshot = _snapshot_artifact(
        artifact,
        expected_bytes=expected_bytes,
        expected_sha256=expected_sha256,
    )
    return ExactArtifactServer(
        (address, port),
        artifact=artifact_snapshot,
        artifact_bytes=expected_bytes,
        artifact_sha256=expected_sha256,
        bearer=token.strip().decode("ascii"),
        allowed_clients=allowed_clients,
        certificate=str(certificate),
        private_key=str(private_key),
    )


def main(argv=None):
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
    args = parser.parse_args(argv)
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
