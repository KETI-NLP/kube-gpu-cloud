"""Separate local cluster-reader credential domain; no Kubernetes bearer reuse."""

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass, field
from uuid import UUID

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.domain.models import Problem
from gpu_platform.modules.identity.cluster_ports import CLUSTER_AUDIENCE as AUDIENCE


@dataclass(frozen=True)
class LocalClusterSigner:
    issuer_id: UUID
    epoch: UUID
    secret: bytes = field(repr=False)
    key_file: str | None = field(default=None, repr=False)
    audience: str = AUDIENCE

    def __post_init__(self):
        if len(self.secret) != 32 or self.audience != AUDIENCE:
            raise ValueError("A separate 32-byte cluster reader key is required")

    @property
    def key_id(self):
        return hashlib.sha256(self.secret).hexdigest()

    def current(self):
        if self.key_file is not None:
            try:
                if private_read(self.key_file, 32) != self.secret:
                    raise ValueError("changed key")
            except (OSError, ValueError):
                raise Problem(
                    "ClusterIssuerChanged", 503, "현재 cluster issuer 구성이 필요합니다."
                ) from None

    def binding(self):
        self.current()
        return {
            "issuer_id": str(self.issuer_id),
            "epoch": str(self.epoch),
            "key_id": self.key_id,
            "audience": self.audience,
        }

    def mac(self, nonce):
        message = f"gpu-platform:cluster-reader-token:v1\0{self.issuer_id}\0{self.epoch}\0{self.audience}\0{self.key_id}\0{nonce}".encode()
        return hmac.new(self.secret, message, hashlib.sha256).hexdigest()

    def issue(self):
        self.current()
        nonce = secrets.token_urlsafe(32)
        return f"gpc1.{self.key_id}.{nonce}.{self.mac(nonce)}"

    def verify(self, token):
        self.current()
        if isinstance(token, str) and len(token) == 178:
            parts = token.split(".")
            if (
                len(parts) == 4
                and parts[0] == "gpc1"
                and parts[1] == self.key_id
                and re.fullmatch(r"[A-Za-z0-9_-]{43}", parts[2])
                and re.fullmatch(r"[a-f0-9]{64}", parts[3])
                and hmac.compare_digest(parts[3], self.mac(parts[2]))
            ):
                return hashlib.sha256(token.encode()).hexdigest()
        raise Problem("InvalidClusterCredential", 401, "유효한 cluster credential이 필요합니다.")

    @classmethod
    def load(cls, config):
        if set(config) != {"issuer_id", "epoch", "key_file"}:
            raise ValueError("Invalid cluster issuer configuration")
        return cls(
            UUID(config["issuer_id"]),
            UUID(config["epoch"]),
            private_read(config["key_file"], 32),
            config["key_file"],
        )
