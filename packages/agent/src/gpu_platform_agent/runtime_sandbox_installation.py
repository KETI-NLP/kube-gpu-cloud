"""Pre-CID installer inputs, resolved only from the original source and shim.

No placeholder target, first-request adoption, positive callback, OS connection,
new journal, key or accounting. The original source publication owns unbound
resources; the existing native authority owns them after bind.
"""

import os
from dataclasses import dataclass, field

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri_origin import ShimOrigin
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_sandbox_current import (
    InstalledSandboxCurrent,
    SandboxNativeInstallation,
    check,
)
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxSourceTarget,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, path_parts
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy


@dataclass(frozen=True, repr=False)
class OriginalSandboxInstaller:
    """Explicit installation policy before the store CID/endpoint exist.

    This object is deliberately NOT callable as a current reader. Only the
    original launch assembly may resolve it using accepted source custody.
    """

    controller: ShimIdentity
    manager: PrivateManagerPolicy
    binary: str
    binary_sha256: str
    root: str
    root_pin: DirectoryPin
    _pid: int = field(init=False)
    _pin: tuple = field(init=False)

    def __post_init__(self):
        check(type(self.controller) is ShimIdentity and type(self.manager) is PrivateManagerPolicy)
        check(self.controller.pid == os.getpid() > 1)
        check(self.controller.uid == self.controller.gid == 0)
        check(self.controller.boot_id == self.manager.original.boot_id)
        check(self.controller.namespaces[1:] == self.manager.original.namespaces[1:])
        check(type(self.root_pin) is DirectoryPin)
        path_parts(self.binary)
        path_parts(self.root)
        sha(self.binary_sha256)
        object.__setattr__(self, "_pid", os.getpid())
        object.__setattr__(self, "_pin", self.identity())

    def identity(self):
        return (
            self.controller,
            self.manager,
            self.binary,
            self.binary_sha256,
            self.root,
            self.root_pin,
        )

    def current(self):
        check(self._pid == os.getpid())  # Before the original creator's mutex.
        check(self._pin == self.identity())

    def factory_current(self, factory):
        self.current()
        check(factory["current_reader"] is self)
        check(factory["binary"] == self.binary)
        check(factory["binary_sha256"] == self.binary_sha256)
        check(factory["runtime_root"] == self.root and factory["root_pin"] == self.root_pin)

    def resolve(self, target, preparation, original, spec_sha256):
        """Bind accepted store bytes and held post-Start Connect, NOT a caller."""
        self.current()
        check(type(target) is SandboxSourceTarget)
        check(type(preparation) is OriginalSandboxMemberPreparation)
        check(preparation.pid == self._pid and preparation.target == target.member)
        check(target.boot_id == self.controller.boot_id)
        check(type(original) is ShimOrigin)
        sha(spec_sha256)
        reader = None
        try:
            with preparation.creation_lease(target):
                preparation._refresh()
                receipt = decode_json(preparation.graph.receipt, "original sandbox installation")
                check(digest(receipt) == target.receipt_sha256)
                check(receipt["container_id"] == target.container_id)
                identity = original.current()
                endpoint = original.endpoint
                check(endpoint.container_id == target.container_id)
                installation = SandboxNativeInstallation(
                    self.controller,
                    self.manager,
                    target.member.sha256,
                    target.receipt_sha256,
                    target.container_id,
                    spec_sha256,
                    self.binary,
                    self.binary_sha256,
                    self.root,
                    self.root_pin,
                    endpoint.bundle,
                    endpoint.bundle_pin,
                )
                reader = InstalledSandboxCurrent(installation, preparation, original_shim=identity)
                check(original.current() == identity)
                preparation._refresh()
                self.current()
                return reader
        except BaseException:
            if reader is not None:
                reader.close_unbound()
            raise
