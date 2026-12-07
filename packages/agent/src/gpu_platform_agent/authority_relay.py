"""Pinned private HTTP relay for durable allocation/release authority outboxes."""

import argparse
import hashlib
import json
import os
import re
import ssl
import stat
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from gpu_platform_evidence import canonical

from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import NoRedirect
from gpu_platform_agent.pinned_https import PinnedHTTPSHandler, literal_address
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_agent.strict_json import decode_json

MAX_RESPONSE = 1024 * 1024
MAX_INPUT = 1024 * 1024


def _read(path, maximum, private=False):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("AbsoluteInputPathRequired")
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    except OSError:
        raise ValueError("AuthorityInputUnavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_nlink != 1
            or not private
            and info.st_mode & 0o022
            or private
            and info.st_mode & 0o077
            or not 0 < info.st_size <= maximum
        ):
            raise ValueError("PrivateAuthorityInputRequired" if private else "PinnedInputRequired")
        value = os.read(descriptor, maximum + 1)
        if len(value) != info.st_size:
            raise ValueError("AuthorityInputChanged")
        return value
    finally:
        os.close(descriptor)


def read_registration(path):
    raw = _read(path, MAX_INPUT)
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("InvalidAuthorityRegistration") from None
    if canonical(value) != raw:
        raise ValueError("CanonicalAuthorityRegistrationRequired")
    return value


def read_token(path):
    try:
        token = _read(path, 16384, private=True).decode().strip()
    except UnicodeDecodeError:
        raise ValueError("InvalidAuthorityCredential") from None
    if not token or any(character.isspace() for character in token):
        raise ValueError("InvalidAuthorityCredential")
    return token


class AuthorityRemote:
    def __init__(
        self,
        kind,
        server,
        token,
        *,
        ca_file=None,
        ca_sha256=None,
        connect_address=None,
        opener=None,
    ):
        if kind not in {"allocation", "release"}:
            raise ValueError("UnsupportedAuthorityKind")
        if not token or any(character.isspace() for character in token):
            raise ValueError("InvalidAuthorityCredential")
        parsed = urllib.parse.urlsplit(server)
        loopback = parsed.hostname in {"127.0.0.1", "::1", "localhost"}
        if (
            parsed.scheme not in {"http", "https"}
            or parsed.scheme == "http"
            and not loopback
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
        ):
            raise ValueError("FixedAuthorityOriginRequired")
        if connect_address is not None:
            if parsed.scheme != "https" or ca_file is None or ca_sha256 is None:
                raise ValueError("PinnedAuthorityTLSRequired")
            literal_address(connect_address)
        context = None
        if parsed.scheme == "https":
            if ca_file is None or ca_sha256 is None:
                raise ValueError("PinnedAuthorityCARequired")
            raw = _read(ca_file, MAX_INPUT)
            if hashlib.sha256(raw).hexdigest() != ca_sha256:
                raise ValueError("AuthorityCAMismatch")
            try:
                context = ssl.create_default_context(cadata=raw.decode("ascii"))
            except (UnicodeDecodeError, ssl.SSLError):
                raise ValueError("InvalidAuthorityCA") from None
        elif ca_file is not None or ca_sha256 is not None:
            raise ValueError("UnexpectedAuthorityCA")
        self.kind = kind
        self.server = server.rstrip("/")
        self.token = token
        self.connect_address = self._connect_address = connect_address
        if opener is not None:
            self.http = opener
        else:
            handlers = [urllib.request.ProxyHandler({}), NoRedirect()]
            if parsed.scheme == "https":
                assert context is not None
                handlers.append(
                    PinnedHTTPSHandler(context, connect_address)
                    if connect_address is not None
                    else urllib.request.HTTPSHandler(context=context)
                )
            self.http = urllib.request.build_opener(*handlers)

    def request(self, path, body=None, *, management=None, incident_management=None):
        if self.connect_address != self._connect_address:
            raise ValueError("AuthorityDestinationChanged")
        headers = {
            "Authorization": "Bearer " + self.token,
            "Content-Type": "application/json",
        }
        if management is not None or incident_management is not None:
            if management is not None and incident_management is not None:
                raise ValueError("AuthorityManagementRejected")
            selected = management if management is not None else incident_management
            assert selected is not None
            revision, key = selected
            incident_path = (
                None
                if type(path) is not str
                else re.fullmatch(
                    r"/api/v1/user-serving-deployments/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/incident/maintenance/reboot",
                    path,
                )
            )
            if (
                (management is not None and path != f"/api/v1/{self.kind}-authority-sources")
                or (
                    incident_management is not None
                    and (self.kind != "release" or incident_path is None)
                )
                or body is None
                or type(revision) is not int
                or not 0 <= revision < 10**18
                or type(key) is not str
                or not 1 <= len(key) <= 128
                or any(not (c.isascii() and (c.isalnum() or c in "-_.:")) for c in key)
            ):
                raise ValueError("AuthorityManagementRejected")
            headers.update({"If-Match": f'"{revision}"', "Idempotency-Key": key})
        request = urllib.request.Request(
            self.server + path,
            data=canonical(body) if body is not None else None,
            headers=headers,
        )
        try:
            with self.http.open(request, timeout=10) as response:
                raw = response.read(MAX_RESPONSE + 1)
        except urllib.error.HTTPError as error:
            if body is None and error.code == 404:
                return None
            raise RuntimeError(f"Authority HTTP {error.code}") from None
        if len(raw) > MAX_RESPONSE:
            raise RuntimeError("AuthorityResponseTooLarge")
        try:
            value = decode_json(raw, "authority response")
        except (ValueError, ProtocolError, RecursionError):
            raise RuntimeError("InvalidAuthorityResponse") from None
        if type(value) is not dict:
            raise RuntimeError("InvalidAuthorityResponse")
        return value

    def register_source(self, values, revision, key):
        return self.request(
            f"/api/v1/{self.kind}-authority-sources", values, management=(revision, key)
        )

    def list_sessions(self):
        return self.request(f"/internal/v1/{self.kind}-authority-sessions")

    def get_registration(self):
        return self.request(f"/internal/v1/{self.kind}-authority-registration")

    def get_session(self, session_id):
        return self.request(f"/internal/v1/{self.kind}-authority-sessions/{session_id}")

    def get_receipt(self, session_id, sequence):
        return self.request(
            f"/internal/v1/{self.kind}-authority-sessions/{session_id}/receipts/{sequence}"
        )

    def append_snapshot(self, envelope):
        if self.kind != "allocation":
            raise ValueError("AuthorityDomainMismatch")
        return self.request("/internal/v1/allocation-authority-snapshots", envelope)

    def append_fact(self, envelope):
        if self.kind != "release":
            raise ValueError("AuthorityDomainMismatch")
        return self.request("/internal/v1/release-authority-facts", envelope)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("status", "flush"))
    parser.add_argument("--kind", choices=("allocation", "release"), required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--server")
    parser.add_argument("--token-file", type=Path)
    parser.add_argument("--ca-file", type=Path)
    parser.add_argument("--ca-sha256")
    args = parser.parse_args()
    registered = read_registration(args.registration)
    box = (
        AllocationOutbox(args.directory, registered, create=False)
        if args.kind == "allocation"
        else ReleaseOutbox(args.directory, registered, create=False)
    )
    try:
        if args.action == "status":
            result = box.status()
        else:
            if args.server is None or args.token_file is None:
                raise ValueError("PrivateAuthorityTransportRequired")
            remote = AuthorityRemote(
                args.kind,
                args.server,
                read_token(args.token_file),
                ca_file=args.ca_file,
                ca_sha256=args.ca_sha256,
            )
            result = box.flush(remote)
        print(json.dumps(result, sort_keys=True))
    finally:
        box.close()


if __name__ == "__main__":
    main()
