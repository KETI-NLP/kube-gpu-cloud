"""Bounded RFC 9068 access-token verification against an operator-pinned JWKS URL."""

import hashlib
import hmac
import json
import threading
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx
import jwt

from gpu_platform.application.request_credential import request_credential
from gpu_platform.domain.models import Problem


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

    def __post_init__(self):
        https_url(self.issuer)
        https_url(self.jwks_url)
        if not isinstance(self.audience, str) or not self.audience or len(self.audience) > 256:
            raise ValueError("Explicit API audience required")
        if not 5 <= self.cache_seconds <= 300 or not 60 <= self.max_lifetime_seconds <= 86400:
            raise ValueError("Invalid OIDC cache/lifetime bounds")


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
            with (
                httpx.Client(
                    timeout=3, follow_redirects=False, trust_env=False, transport=self.transport
                ) as client,
                client.stream("GET", self.config.jwks_url) as response,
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
