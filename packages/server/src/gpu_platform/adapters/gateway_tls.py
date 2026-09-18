"""Explicit loopback TLS for the development Kubernetes reader gateway."""

import base64
import hashlib
import ssl
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.domain.models import Problem


@dataclass(frozen=True)
class GatewayTLS:
    origin: str
    ca_file: str
    cert_file: str
    key_file: str = field(repr=False)
    digests: tuple[str, ...] = field(repr=False)

    @classmethod
    def load(cls, values):
        if set(values) != {"origin", "ca_file", "cert_file", "key_file"}:
            raise ValueError("gateway_tls requires origin/ca_file/cert_file/key_file")
        origin = values["origin"]
        url = urlsplit(origin)
        if (
            url.scheme != "https"
            or url.hostname != "127.0.0.1"
            or not url.port
            or origin != f"https://127.0.0.1:{url.port}"
        ):
            raise ValueError("Development gateway requires a canonical loopback HTTPS origin")
        paths = [values[k] for k in ("ca_file", "cert_file", "key_file")]
        raw = [private_read(p, 65536, private=i == 2) for i, p in enumerate(paths)]
        ssl.create_default_context(cadata=raw[0].decode("ascii"))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(paths[1], paths[2])
        return cls(
            origin, paths[0], paths[1], paths[2], tuple(hashlib.sha256(b).hexdigest() for b in raw)
        )

    def current(self):
        try:
            other = self.load(
                {k: getattr(self, k) for k in ("origin", "ca_file", "cert_file", "key_file")}
            )
            if other != self:
                raise ValueError("TLS material changed")
        except (OSError, ValueError):
            raise Problem(
                "GatewayTLSChanged", 503, "gateway TLS 구성을 다시 확인해야 합니다."
            ) from None

    def descriptor(self, lease_id, attempt_id, namespace):
        self.current()
        raw = private_read(self.ca_file, 65536, private=False)
        if hashlib.sha256(raw).hexdigest() != self.digests[0]:
            raise Problem("GatewayTLSChanged", 503, "gateway CA가 변경되었습니다.")
        return {
            "server": f"{self.origin}/kubernetes/{lease_id}/attempts/{attempt_id}",
            "certificate_authority_data": base64.b64encode(raw).decode("ascii"),
            "namespace": namespace,
            "lease_id": str(lease_id),
            "attempt_id": str(attempt_id),
        }
