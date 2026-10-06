"""Installer-owned approved OCI input, not a grant or a second image verifier."""

import hashlib
import os
from dataclasses import dataclass, field

from gpu_platform_agent.runtime_image import _archive_tree
from gpu_platform_agent.scoped_runc import file_identity, opened

PROFILE = "gpu-platform-original-sandbox-image/v1"
FIELDS = {"profile", "architecture", "target_digest", "config_digest"}


class SandboxImageError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalSandboxImageRejected")


def check(value):
    if not value:
        raise SandboxImageError()


@dataclass(frozen=True, repr=False)
class SandboxImageApproval:
    archive: str
    reference: str
    architecture: str
    config: bytes = field(init=False)
    manifest_sha256: str = field(init=False)
    config_sha256: str = field(init=False)
    tree_sha256: str = field(init=False)
    archive_pin: tuple = field(init=False)
    _pid: int = field(init=False)
    _pin: tuple = field(init=False)

    def __post_init__(self):
        # One full existing verification, not three repeated layer scans.
        # Hashes/config/pin are derived, never caller-supplied claims.
        try:
            with opened(self.archive, directory=False) as fd:
                pin = file_identity(os.fstat(fd))
            manifest, config_sha, tree, config = _archive_tree(
                self.archive, self.reference, self.architecture
            )
            check(type(config) is bytes)
            for name, value in (
                ("manifest_sha256", manifest),
                ("config_sha256", config_sha),
                ("tree_sha256", tree),
                ("config", config),
                ("archive_pin", pin),
            ):
                object.__setattr__(self, name, value)
            check(hashlib.sha256(self.config).hexdigest() == self.config_sha256)
            object.__setattr__(self, "_pid", os.getpid())
            object.__setattr__(self, "_pin", self.identity())
            self.current()
        except Exception:
            raise SandboxImageError() from None

    @classmethod
    def from_archive(cls, archive, reference, architecture):
        try:
            return cls(archive, reference, architecture)
        except Exception:
            raise SandboxImageError() from None

    def identity(self):
        return (
            self.archive,
            self.reference,
            self.architecture,
            self.config,
            self.manifest_sha256,
            self.config_sha256,
            self.tree_sha256,
            self.archive_pin,
        )

    def current(self):
        try:
            check(self._pid == os.getpid() and self._pin == self.identity())
            with opened(self.archive, directory=False) as fd:
                check(file_identity(os.fstat(fd)) == self.archive_pin)
        except Exception:
            raise SandboxImageError() from None

    def original(self, value):
        self.current()
        check(type(value) is dict and set(value) == FIELDS)
        check(
            value
            == {
                "profile": PROFILE,
                "architecture": self.architecture,
                "target_digest": self.reference.rsplit("@", 1)[1],
                "config_digest": "sha256:" + self.config_sha256,
            }
        )
