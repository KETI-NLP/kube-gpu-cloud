"""Restricted reader gateway: legacy loopback or the pinned pilot API TLS."""

import base64
import hashlib
import ssl
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from gpu_platform_contracts.access_gateway import gateway_origin

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.domain.models import Problem


@dataclass(frozen=True)
class GatewayTLS:
    origin: str
    ca_file: str
    cert_file: str
    key_file: str = field(repr=False)
    digests: tuple[str, ...] = field(repr=False)
    pilot_binding: tuple[str, str, str, int] | None = field(default=None, repr=False)

    @classmethod
    def load(cls, values, *, pilot_api_tls=None):
        if not isinstance(values, dict) or set(values) != {
            "origin",
            "ca_file",
            "cert_file",
            "key_file",
        }:
            raise ValueError("gateway_tls requires origin/ca_file/cert_file/key_file")
        origin = values["origin"]
        if not isinstance(origin, str):
            raise ValueError("Configured gateway origin required")
        url = urlsplit(origin)
        if pilot_api_tls is None and (
            url.scheme != "https"
            or url.hostname != "127.0.0.1"
            or not url.port
            or origin != f"https://127.0.0.1:{url.port}"
        ):
            raise ValueError("Development gateway requires a canonical loopback HTTPS origin")
        binding = None
        if pilot_api_tls is not None:
            gateway_origin(origin)
            if (
                not isinstance(pilot_api_tls, dict)
                or set(pilot_api_tls)
                != {"listen_host", "listen_port", "cert_file", "certificate_sha256", "key_file"}
                or type(pilot_api_tls["listen_port"]) is not int
                or url.port != pilot_api_tls["listen_port"]
                or values["cert_file"] != pilot_api_tls["cert_file"]
                or values["key_file"] != pilot_api_tls["key_file"]
            ):
                raise ValueError(
                    "Pilot gateway must use the pinned API listener certificate and key"
                )
            binding = (
                pilot_api_tls["cert_file"],
                pilot_api_tls["key_file"],
                pilot_api_tls["certificate_sha256"],
                pilot_api_tls["listen_port"],
            )
        paths = [values[k] for k in ("ca_file", "cert_file", "key_file")]
        raw = [
            private_read(p, 65536, private=i == 2, pinned_public=binding is not None and i != 2)
            for i, p in enumerate(paths)
        ]
        if binding is not None and hashlib.sha256(raw[1]).hexdigest() != binding[2]:
            raise ValueError("Pilot gateway API certificate changed")
        ssl.create_default_context(cadata=raw[0].decode("ascii"))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(paths[1], paths[2])
        return cls(
            origin,
            paths[0],
            paths[1],
            paths[2],
            tuple(hashlib.sha256(b).hexdigest() for b in raw),
            binding,
        )

    def current(self):
        try:
            api = None
            if self.pilot_binding is not None:
                certificate, key, digest, port = self.pilot_binding
                api = dict(
                    listen_host="0.0.0.0",
                    listen_port=port,
                    cert_file=certificate,
                    certificate_sha256=digest,
                    key_file=key,
                )
            other = self.load(
                {k: getattr(self, k) for k in ("origin", "ca_file", "cert_file", "key_file")},
                pilot_api_tls=api,
            )
            if other != self:
                raise ValueError("TLS material changed")
        except (OSError, ValueError):
            raise Problem(
                "GatewayTLSChanged", 503, "gateway TLS 구성을 다시 확인해야 합니다."
            ) from None

    def descriptor(self, lease_id, attempt_id, namespace):
        self.current()
        raw = private_read(
            self.ca_file, 65536, private=False, pinned_public=self.pilot_binding is not None
        )
        if hashlib.sha256(raw).hexdigest() != self.digests[0]:
            raise Problem("GatewayTLSChanged", 503, "gateway CA가 변경되었습니다.")
        return {
            "server": f"{self.origin}/kubernetes/{lease_id}/attempts/{attempt_id}",
            "certificate_authority_data": base64.b64encode(raw).decode("ascii"),
            "namespace": namespace,
            "lease_id": str(lease_id),
            "attempt_id": str(attempt_id),
        }
