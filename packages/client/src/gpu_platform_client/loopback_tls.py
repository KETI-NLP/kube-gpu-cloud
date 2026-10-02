"""Fixed-origin TLS through an explicit local tunnel; no authority or automatic retry.

Only the TCP destination changes. HTTP Host, certificate validation and TLS SNI
remain the configured product origin, as in the existing observation relay.
"""

import hashlib
import ipaddress
import os
import re
import ssl
import stat
from urllib.parse import urlsplit

import httpx

MAX_CA_BYTES = 1024 * 1024


def pinned_context(path, expected_sha256):
    """Build trust from the exact bytes of one bounded, non-symlink CA descriptor."""
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("PinnedTLSCAInvalid")
    descriptor = None
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1
            or not 0 < before.st_size <= MAX_CA_BYTES
        ):
            raise ValueError("PinnedTLSCAInvalid")
        raw = os.read(descriptor, MAX_CA_BYTES + 1)
        after = os.fstat(descriptor)
        if (
            len(raw) != before.st_size
            or (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            != (after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            or hashlib.sha256(raw).hexdigest() != expected_sha256
        ):
            raise ValueError("PinnedTLSCAInvalid")
        return ssl.create_default_context(cadata=raw.decode("ascii"))
    except (OSError, UnicodeDecodeError, ssl.SSLError):
        raise ValueError("PinnedTLSCAInvalid") from None
    finally:
        if descriptor is not None:
            os.close(descriptor)


class LoopbackTLSTransport(httpx.BaseTransport):
    def __init__(self, origin, connect_address, context):
        try:
            parsed = urlsplit(origin)
            address = ipaddress.ip_address(connect_address)
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path not in {"", "/"}
                or parsed.query
                or parsed.fragment
                or parsed.port == 0
                or any(character.isspace() for character in origin)
                or not address.is_loopback
                or isinstance(address, ipaddress.IPv6Address)
                and address.ipv4_mapped is not None
            ):
                raise ValueError("FixedTLSOriginRequired")
            self.origin = httpx.URL(origin)
        except (ValueError, TypeError, httpx.InvalidURL):
            raise ValueError("FixedTLSOriginRequired") from None
        if (
            not isinstance(context, ssl.SSLContext)
            or not context.check_hostname
            or context.verify_mode != ssl.CERT_REQUIRED
        ):
            raise ValueError("VerifiedTLSContextRequired")
        self.connect_address = str(address)
        self.inner = httpx.HTTPTransport(verify=context, trust_env=False, retries=0)

    def handle_request(self, request):
        if (
            (request.url.scheme, request.url.raw_host, request.url.port)
            != (self.origin.scheme, self.origin.raw_host, self.origin.port)
            or request.url.userinfo
            or request.headers.get_list("Host") != [self.origin.netloc.decode("ascii")]
            or request.extensions.get("sni_hostname", self.origin.host) != self.origin.host
        ):
            raise ValueError("FixedTLSOriginRequired")
        routed = httpx.Request(
            request.method,
            request.url.copy_with(host=self.connect_address),
            headers=request.headers,
            stream=request.stream,
            extensions={**request.extensions, "sni_hostname": self.origin.host},
        )
        return self.inner.handle_request(routed)

    def close(self):
        self.inner.close()
