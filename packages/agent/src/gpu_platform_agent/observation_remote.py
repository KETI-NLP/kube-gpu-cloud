"""Fixed-origin observation relay with optional pinned CA and loopback TLS tunnel.

The TLS hostname remains the configured origin even when a local port-forward
connects through loopback. This port only transports existing outbox envelopes;
it neither creates source registrations nor grants observation/accounting authority.
"""

import ipaddress
import ssl
import urllib.error
import urllib.parse
import urllib.request
from uuid import UUID

from gpu_platform_evidence import canonical

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import NoRedirect
from gpu_platform_agent.nri_s1_pilot_transport import _pinned_ca
from gpu_platform_agent.observation_outbox import decode_observation_response
from gpu_platform_agent.pinned_https import PinnedHTTPSConnection, PinnedHTTPSHandler

# Preserve the existing credential-check helper import; relay address validation
# remains loopback-only. These aliases supply no permission or endpoint policy.
_LoopbackHTTPSConnection = PinnedHTTPSConnection
_LoopbackHTTPSHandler = PinnedHTTPSHandler


class ObservationRemote:
    def __init__(
        self, server, token, *, ca_file=None, ca_sha256=None, connect_address=None, opener=None
    ):
        parsed = urllib.parse.urlsplit(server or "")
        try:
            port = parsed.port
        except ValueError:
            raise ValueError("FixedObservationOriginRequired") from None
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.scheme == "http"
            and parsed.hostname not in {"127.0.0.1", "::1", "localhost"}
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
            or port == 0
        ):
            raise ValueError("FixedObservationOriginRequired")
        if not token or any(character.isspace() for character in token):
            raise ValueError("InvalidObservationCredential")
        if (ca_file is None) != (ca_sha256 is None):
            raise ValueError("PinnedObservationCARequired")
        if parsed.scheme == "http" and (ca_file is not None or connect_address is not None):
            raise ValueError("UnexpectedObservationTLSOptions")
        context = ssl.create_default_context() if parsed.scheme == "https" else None
        if ca_file is not None:
            try:
                raw = _pinned_ca(ca_file, ca_sha256)
                context = ssl.create_default_context(cadata=raw.decode("ascii"))
            except (ProtocolError, UnicodeDecodeError, ssl.SSLError):
                raise ValueError("InvalidPinnedObservationCA") from None
        if connect_address is not None:
            if ca_file is None:
                raise ValueError("PinnedObservationCARequired")
            try:
                loopback = ipaddress.ip_address(connect_address)
            except ValueError:
                raise ValueError("ObservationLoopbackAddressRequired") from None
            if not loopback.is_loopback:
                raise ValueError("ObservationLoopbackAddressRequired")
        self.server = server.rstrip("/")
        self.token = token
        if opener is not None:
            self.http = opener
        else:
            handlers = [urllib.request.ProxyHandler({}), NoRedirect()]
            if context is not None:
                handlers.append(
                    PinnedHTTPSHandler(context, connect_address)
                    if connect_address is not None
                    else urllib.request.HTTPSHandler(context=context)
                )
            self.http = urllib.request.build_opener(*handlers)

    def request(self, path, body=None, *, missing=False):
        request = urllib.request.Request(
            self.server + path,
            data=canonical(body) if body is not None else None,
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
        )
        try:
            with self.http.open(request, timeout=10) as response:
                return decode_observation_response(response)
        except urllib.error.HTTPError as error:
            if body is None and missing and error.code == 404:
                return None
            raise RuntimeError(f"Observation HTTP {error.code}") from None

    @staticmethod
    def _session(sid):
        if type(sid) is not str or str(UUID(sid)) != sid:
            raise ValueError("InvalidObservationSession")
        return sid

    @staticmethod
    def _sequence(sequence):
        if type(sequence) is not int or not 1 <= sequence <= 10000:
            raise ValueError("InvalidObservationSequence")
        return sequence

    def archive_protocol(self):
        return self.request("/internal/v1/observation-archive-protocol")

    def get_archive(self, sid, seq):
        return self.request(
            f"/internal/v1/observation-sessions/{self._session(sid)}/archive/{self._sequence(seq)}",
            missing=True,
        )

    def list_sessions(self):
        return self.request("/internal/v1/observation-sessions")

    def get_session(self, sid):
        return self.request(f"/internal/v1/observation-sessions/{self._session(sid)}", missing=True)

    def get_receipt(self, sid, seq):
        return self.request(
            f"/internal/v1/observation-sessions/{self._session(sid)}/receipts/{self._sequence(seq)}",
            missing=True,
        )

    def append_batch(self, envelope):
        return self.request("/internal/v1/observation-batches", envelope)
