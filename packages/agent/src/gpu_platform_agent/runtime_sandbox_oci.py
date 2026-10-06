"""Pre-CID installer approval, bound ONLY to the accepted original store CID.

Deterministic expected bytes, not the incoming config, native authority or a
writer. This does not rewrite CRI OCI or accept unsupported upstream profiles.
The existing authenticated materializer still requires exact original bytes.
"""

import hashlib
import os
from dataclasses import dataclass, field

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_sandbox_execution import BASE_DEVICES, sandbox_program
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxSourceTarget,
)
from gpu_platform_agent.scoped_runc import path_parts
from gpu_platform_agent.strict_json import decode_json


class SandboxOCIApprovalError(ValueError):
    def __init__(self):
        super().__init__("RuntimeSandboxOCIApprovalRejected")


def check(value):
    if not value:
        raise SandboxOCIApprovalError()


@dataclass(frozen=True, repr=False)
class SandboxOCIApproval:
    """Explicit fixed image/CPU/network policy; no CID before original Begin.

    No callback/template expansion, discovery, placeholder CID or journal/key.
    The policy is fixed in its original installation process before publication.
    """

    member_sha256: str
    image_config: bytes
    network_namespace: str
    cpu_milli: int
    memory_bytes: int
    deadline_parent: bool
    oci_version: str = "1.0.2"
    _pid: int = field(init=False)
    _pin: tuple = field(init=False)

    def __post_init__(self):
        try:
            sha(self.member_sha256)
            sandbox_program(self.image_config)
            path_parts(self.network_namespace)
            check(len(self.network_namespace.encode()) <= 4096)
            check(type(self.cpu_milli) is int and 1 <= self.cpu_milli <= 1000)
            check(
                type(self.memory_bytes) is int and 4 * 1024**2 <= self.memory_bytes <= 256 * 1024**2
            )
            check(type(self.deadline_parent) is bool)
            check(self.oci_version in {"1.0.2", "1.1.0"})
            object.__setattr__(self, "_pid", os.getpid())
            object.__setattr__(self, "_pin", self.identity())
        except Exception:
            raise SandboxOCIApprovalError() from None

    def identity(self):
        return (
            self.member_sha256,
            self.image_config,
            self.network_namespace,
            self.cpu_milli,
            self.memory_bytes,
            self.deadline_parent,
            self.oci_version,
        )

    def current(self):
        check(self._pid == os.getpid() and self._pin == self.identity())

    def declared(
        self,
        preparation,
        *,
        image_config,
        network_namespace,
        cpu_milli,
        memory_bytes,
        deadline_anchor_sha256,
    ):
        """Pre-CID equality only; does not read config/image/source or PID1."""
        self.current()
        check(type(preparation) is OriginalSandboxMemberPreparation)
        check(preparation.pid == os.getpid() and not preparation.recovery_only)
        check(preparation.target.sha256 == self.member_sha256)
        check(
            (image_config, network_namespace, cpu_milli, memory_bytes)
            == (self.image_config, self.network_namespace, self.cpu_milli, self.memory_bytes)
        )
        check(self.deadline_parent == (deadline_anchor_sha256 is not None))
        if deadline_anchor_sha256 is not None:
            sha(deadline_anchor_sha256)

    def resolve(self, target, preparation):
        """Expected bytes from current original receipt only; no bundle read/write."""
        try:
            self.current()
            check(type(target) is SandboxSourceTarget)
            check(type(preparation) is OriginalSandboxMemberPreparation)
            check(preparation.pid == os.getpid() and not preparation.recovery_only)
            check(target.member.sha256 == preparation.target.sha256 == self.member_sha256)
            # Current central/graph and original lease, never an incoming worker
            # choosing its own spec hash. Missing/Unknown receipts stay closed.
            with preparation.creation_lease(preparation.target):
                preparation._refresh()
                raw = preparation.graph.receipt
                check(type(raw) is bytes)
                receipt = decode_json(raw, "original CPU OCI approval")
                check(digest(receipt) == target.receipt_sha256)
                check(receipt["container_id"] == target.container_id)
                architecture, args, env, cwd = sandbox_program(self.image_config)
                check(architecture == target.binding.nodes[target.member.rank].architecture)
                parent = "/gpu-platform"
                if self.deadline_parent:
                    from gpu_platform_agent.systemd_deadline import sandbox_service

                    parent = "/system.slice/" + sandbox_service(
                        target.member, target.receipt_sha256, target.container_id
                    )
                value = {
                    "ociVersion": self.oci_version,
                    "root": {"path": "rootfs", "readonly": True},
                    "process": {
                        "terminal": False,
                        "args": args,
                        "env": env,
                        "cwd": cwd,
                        "user": {"uid": 0, "gid": 0},
                        "noNewPrivileges": True,
                        "capabilities": {
                            k: []
                            for k in (
                                "bounding",
                                "effective",
                                "permitted",
                                "inheritable",
                                "ambient",
                            )
                        },
                    },
                    "linux": {
                        "cgroupsPath": parent + "/pause-" + target.container_id,
                        "devices": [],
                        "namespaces": [
                            {"type": k} for k in ("mount", "pid", "ipc", "uts", "cgroup")
                        ]
                        + [{"type": "network", "path": self.network_namespace}],
                        "resources": {
                            "cpu": {"period": 100000, "quota": self.cpu_milli * 100},
                            "memory": {"limit": self.memory_bytes},
                            "devices": [{"allow": False, "access": "rwm"}]
                            + [
                                {"allow": True, "type": "c", "major": a, "minor": b, "access": "rw"}
                                for a, b in sorted(BASE_DEVICES)
                            ],
                        },
                    },
                    "mounts": [],
                }
                result = canonical(value)
                check(len(result) <= 1048576)
                preparation._refresh()
                check(preparation.graph.receipt == raw)
                self.current()
                return hashlib.sha256(result).hexdigest()
        except Exception:
            raise SandboxOCIApprovalError() from None
