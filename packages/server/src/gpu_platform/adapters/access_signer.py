"""Domain-separated local opaque MAC tokens; no client claims or algorithm selection."""

import hashlib
import hmac
import os
import re
import secrets
import stat
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

from gpu_platform.domain.models import Problem

AUDIENCE = "gpu-platform:access-probe:v1"


@dataclass(frozen=True)
class LocalAccessSigner:
    issuer_id: UUID
    epoch: UUID
    secret: bytes = field(repr=False)
    audience: str = AUDIENCE

    def __post_init__(self):
        if len(self.secret) != 32 or self.audience != AUDIENCE:
            raise ValueError("A 32-byte key and the local probe audience are required")

    @property
    def key_id(self):
        return hashlib.sha256(self.secret).hexdigest()

    def binding(self):
        return {
            "issuer_id": str(self.issuer_id),
            "epoch": str(self.epoch),
            "key_id": self.key_id,
            "audience": self.audience,
        }

    def mac(self, nonce):
        message = f"gpu-platform:opaque-access:v1\0{self.issuer_id}\0{self.epoch}\0{self.audience}\0{self.key_id}\0{nonce}".encode()
        return hmac.new(self.secret, message, hashlib.sha256).hexdigest()

    def issue(self):
        nonce = secrets.token_urlsafe(32)
        return f"gpa1.{self.key_id}.{nonce}.{self.mac(nonce)}"

    def verify(self, token):
        if not isinstance(token, str) or len(token) != 178:
            raise Problem("InvalidAccessCredential", 401, "유효한 접근 credential이 필요합니다.")
        parts = token.split(".")
        if (
            len(parts) != 4
            or parts[0] != "gpa1"
            or parts[1] != self.key_id
            or not re.fullmatch(r"[A-Za-z0-9_-]{43}", parts[2])
            or not re.fullmatch(r"[a-f0-9]{64}", parts[3])
            or not hmac.compare_digest(parts[3], self.mac(parts[2]))
        ):
            raise Problem("InvalidAccessCredential", 401, "유효한 접근 credential이 필요합니다.")
        return hashlib.sha256(token.encode()).hexdigest()

    @classmethod
    def load(cls, config):
        if set(config) != {"issuer_id", "epoch", "key_file"}:
            raise ValueError("Invalid local access issuer configuration")
        fd = os.open(Path(config["key_file"]), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ValueError("Issuer key must be an owner-private regular file")
            raw = os.read(fd, 33)
            return cls(UUID(config["issuer_id"]), UUID(config["epoch"]), raw)
        finally:
            os.close(fd)
