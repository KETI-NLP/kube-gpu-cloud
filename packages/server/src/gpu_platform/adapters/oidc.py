"""Bounded RFC 9068 access-token verification against an operator-pinned JWKS URL."""

import hashlib
import hmac
import json
import os
import re
import ssl
import stat
import threading
import time
from dataclasses import dataclass
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import jwt

from gpu_platform.application.request_credential import request_credential
from gpu_platform.domain.models import Problem

SHA256 = re.compile(r"[0-9a-f]{64}")
MAX_CA_BYTES = 1024 * 1024


def _pinned_ca_context(path: str, expected_sha256: str) -> ssl.SSLContext:
    if (
        not isinstance(path, str)
        or not Path(path).is_absolute()
        or not isinstance(expected_sha256, str)
        or SHA256.fullmatch(expected_sha256) is None
    ):
        raise ValueError("OIDC CA requires an absolute path and lowercase SHA-256")
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError:
        raise ValueError("OIDC CA bundle is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or not 0 < info.st_size <= MAX_CA_BYTES
        ):
            raise ValueError("OIDC CA must be a pinned non-writable regular file")
        value = os.read(descriptor, MAX_CA_BYTES + 1)
        if len(value) != info.st_size or hashlib.sha256(value).hexdigest() != expected_sha256:
            raise ValueError("OIDC CA bundle hash changed")
    finally:
        os.close(descriptor)
    try:
        return ssl.create_default_context(cadata=value.decode("ascii"))
    except (UnicodeDecodeError, ssl.SSLError):
        raise ValueError("OIDC CA bundle is invalid") from None


def https_url(value: str) -> str:
    if not isinstance(value, str) or len(value) > 2048 or any(c.isspace() for c in value):
        raise ValueError("Invalid OIDC URL")
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or url.query
        or url.fragment
        or url.port == 0
    ):
        raise ValueError("OIDC requires explicit HTTPS issuer/JWKS URLs without credentials")
    return value


@dataclass(frozen=True)
class OidcConfig:
    issuer: str
    audience: str
    jwks_url: str
    cache_seconds: int = 60
    max_lifetime_seconds: int = 3600
    ca_file: str | None = None
    ca_sha256: str | None = None
    connect_address: str | None = None

    def __post_init__(self):
        https_url(self.issuer)
        https_url(self.jwks_url)
        if not isinstance(self.audience, str) or not self.audience or len(self.audience) > 256:
            raise ValueError("Explicit API audience required")
        if not 5 <= self.cache_seconds <= 300 or not 60 <= self.max_lifetime_seconds <= 86400:
            raise ValueError("Invalid OIDC cache/lifetime bounds")
        if (self.ca_file is None) != (self.ca_sha256 is None):
            raise ValueError("OIDC CA file and SHA-256 must be configured together")
        if self.ca_file is not None:
            ca_sha256 = self.ca_sha256
            if ca_sha256 is None:
                raise ValueError("OIDC CA file and SHA-256 must be configured together")
            _pinned_ca_context(self.ca_file, ca_sha256)
        if self.connect_address is not None:
            if not isinstance(self.connect_address, str) or self.ca_file is None:
                raise ValueError("fixed OIDC address requires a pinned CA")
            address = ip_address(self.connect_address)
            if (
                str(address) != self.connect_address
                or address.is_unspecified
                or address.is_multicast
                or address.is_loopback
                or address.is_link_local
            ):
                raise ValueError("explicit unicast OIDC connect address required")


def unavailable():
    return Problem("IdentityProviderUnavailable", 503, "인증 서명 키를 확인할 수 없습니다.", True)


def denied():
    return Problem("Unauthenticated", 401, "유효한 API access token이 필요합니다.")


class OidcVerifier:
    def __init__(self, config: OidcConfig, *, transport=None, monotonic=time.monotonic):
        self.config = config
        self.transport = transport
        self.monotonic = monotonic
        self.lock = threading.Lock()
        self.keys: dict[str, jwt.PyJWK] = {}
        self.expires = 0.0
        self.refresh_after = 0.0

    def _fetch(self):
        try:
            verify: ssl.SSLContext | bool
            if self.config.ca_file is not None:
                ca_sha256 = self.config.ca_sha256
                if ca_sha256 is None:
                    raise ValueError("OIDC CA configuration is incomplete")
                verify = _pinned_ca_context(self.config.ca_file, ca_sha256)
            else:
                verify = True
            url = httpx.URL(self.config.jwks_url)
            headers = {}
            extensions = {}
            if self.config.connect_address is not None:
                headers["Host"] = url.netloc.decode("ascii")
                extensions["sni_hostname"] = url.host
                url = url.copy_with(host=self.config.connect_address)
            with (
                httpx.Client(
                    timeout=3,
                    follow_redirects=False,
                    trust_env=False,
                    transport=self.transport,
                    verify=verify,
                ) as client,
                client.stream("GET", url, headers=headers, extensions=extensions) as response,
            ):
                response.raise_for_status()
                body = bytearray()
                for chunk in response.iter_bytes(chunk_size=8192):
                    body.extend(chunk)
                    if len(body) > 65536:
                        raise ValueError("JWKS too large")
            document = json.loads(body)
            if not isinstance(document, dict) or not isinstance(document.get("keys"), list):
                raise ValueError("Invalid JWKS")
            if not 1 <= len(document["keys"]) <= 32:
                raise ValueError("Invalid key count")
            keys = {}
            for item in document["keys"]:
                if not isinstance(item, dict):
                    raise ValueError("Invalid JWK")
                if item.get("kty") != "RSA" or item.get("alg", "RS256") != "RS256":
                    continue
                if item.get("use", "sig") != "sig" or item.get("key_ops", ["verify"]) != ["verify"]:
                    continue
                kid = item.get("kid")
                if not isinstance(kid, str) or not 1 <= len(kid) <= 128 or kid in keys:
                    raise ValueError("Invalid/duplicate kid")
                if any(k in item for k in ("d", "p", "q", "dp", "dq", "qi", "oth")):
                    raise ValueError("Private key material forbidden")
                key = jwt.PyJWK.from_dict(item, algorithm="RS256")
                if key.key.key_size < 2048:
                    raise ValueError("RSA key too short")
                keys[kid] = key
            if not keys:
                raise ValueError("No supported signing keys")
            return keys
        except (httpx.HTTPError, ValueError, TypeError, KeyError, jwt.PyJWTError):
            raise unavailable() from None

    def _key(self, kid):
        with self.lock:
            now = self.monotonic()
            if now < self.expires and kid in self.keys:
                return self.keys[kid]
            if now >= self.refresh_after:
                self.refresh_after = now + 5
                keys = self._fetch()
                self.keys = keys
                self.expires = self.monotonic() + self.config.cache_seconds
            if self.monotonic() >= self.expires:
                raise unavailable()
            if kid not in self.keys:
                raise denied()
            return self.keys[kid]

    def verify(self, raw: str) -> tuple[str, str]:
        try:
            if not raw or len(raw) > 4089:
                raise denied()
            header = jwt.get_unverified_header(raw)
            kid = header.get("kid")
            if (
                header.get("alg") != "RS256"
                or header.get("typ") not in {"at+jwt", "application/at+jwt"}
                or header.get("crit")
                or not isinstance(kid, str)
                or not 1 <= len(kid) <= 128
            ):
                raise denied()
            claims = jwt.decode(
                raw,
                self._key(kid),
                algorithms=["RS256"],
                issuer=self.config.issuer,
                audience=self.config.audience,
                leeway=5,
                options={"require": ["iss", "sub", "aud", "exp", "iat", "jti", "client_id"]},
            )
            if any(
                not isinstance(claims[k], str) or not 1 <= len(claims[k]) <= 512
                for k in ("sub", "jti", "client_id")
            ) or any(type(claims[k]) is not int for k in ("iat", "exp")):
                raise denied()
            if "nbf" in claims and type(claims["nbf"]) is not int:
                raise denied()
            if not 0 < claims["exp"] - claims["iat"] <= self.config.max_lifetime_seconds:
                raise denied()
            return self.config.issuer, claims["sub"]
        except (jwt.PyJWTError, ValueError, TypeError, KeyError, OverflowError):
            raise denied() from None

    def resolve(self, token_hash: str) -> tuple[str, str]:
        raw = request_credential.get()
        if raw is None or not hmac.compare_digest(
            hashlib.sha256(raw.encode()).hexdigest(), token_hash
        ):
            raise denied()
        return self.verify(raw)
