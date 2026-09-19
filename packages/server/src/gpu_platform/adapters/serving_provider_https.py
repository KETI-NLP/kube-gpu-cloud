"""Fixed-origin TLS, exact-byte pins, explicit routes and bounded asynchronous responses."""

import asyncio
import hashlib
import re
import ssl
from threading import Lock

import httpx

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.adapters.serving_catalog import object_json
from gpu_platform.domain.models import Problem


class PinnedWitnessHTTPS:
    def __init__(self, config, permit, max_bytes):
        self.config, self.permit, self.max_bytes = config, permit, max_bytes
        self.ca = private_read(config.ca_file, 65536, private=False)
        self.token = private_read(config.token_file, 16384)
        if (
            hashlib.sha256(self.ca).hexdigest() != config.ca_sha256
            or hashlib.sha256(self.token).hexdigest() != config.credential_sha256
            or not re.fullmatch(rb"[A-Za-z0-9._~\-]+", self.token.strip())
        ):
            raise ValueError("provider CA/credential pin mismatch")
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.context.load_verify_locations(cadata=self.ca.decode("ascii"))
        self._lock = Lock()
        self._invalidated = False

    def current(self):
        with self._lock:
            try:
                if (
                    self._invalidated
                    or private_read(self.config.ca_file, 65536, private=False) != self.ca
                    or private_read(self.config.token_file, 16384) != self.token
                ):
                    raise ValueError("provider files changed")
            except Exception:
                self._invalidated = True
                raise

    async def exchange(self, method, path, body=None):
        try:
            if not self.permit(method, path, body):
                raise ValueError("unsupported route or body")
            self.current()
            # A total asynchronous budget also bounds slow headers and trickling responses.
            async with asyncio.timeout(2):
                async with httpx.AsyncClient(
                    verify=self.context, trust_env=False, follow_redirects=False, timeout=2
                ) as client:
                    async with client.stream(
                        method,
                        self.config.server + path,
                        json=body,
                        headers={
                            "Authorization": "Bearer " + self.token.strip().decode("ascii"),
                            "Accept": "application/json",
                            "Accept-Encoding": "identity",
                        },
                    ) as response:
                        if (
                            response.status_code not in {200, 201}
                            or response.headers.get("Content-Type", "")
                            .split(";", 1)[0]
                            .strip()
                            .lower()
                            != "application/json"
                            or response.headers.get("Content-Encoding", "identity").lower()
                            != "identity"
                        ):
                            raise ValueError("unverified provider response")
                        length = response.headers.get("Content-Length")
                        if length is not None and (
                            not length.isdecimal() or int(length) > self.max_bytes
                        ):
                            raise ValueError("provider response too large")
                        raw = bytearray()
                        async for part in response.aiter_raw():
                            raw.extend(part)
                            if len(raw) > self.max_bytes:
                                raise ValueError("provider response too large")
                        result = object_json(raw)
                        if not isinstance(result, dict):
                            raise ValueError("provider object required")
            self.current()
            return result
        except Exception:
            raise Problem(
                "ServingProviderUnavailable", 503, "독립 provider 통신·응답을 확인할 수 없습니다."
            ) from None
