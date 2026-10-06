"""Pre-CID installer approval, bound ONLY to the accepted original store CID.

Deterministic original/expected bytes, not the incoming config or native rights.
This does not rewrite CRI OCI or accept unsupported upstream profiles.
The existing authenticated materializer still requires exact original bytes.
"""

import hashlib
import os
from dataclasses import dataclass, field

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI, validate_original_network
from gpu_platform_agent.runtime_sandbox_execution import (
    BASE_DEVICES,
    DEADLINE_NAMINGS,
    sandbox_program,
)
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxSourceTarget,
)
from gpu_platform_agent.runtime_sandbox_user import SandboxUserPolicy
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
    network_namespace: str | OriginalSandboxCNI
    cpu_milli: int
    memory_bytes: int
    deadline_parent: bool
    oci_version: str = "1.0.2"
    deadline_naming: str = "receipt-v1"
    image_approval: SandboxImageApproval | None = None
    user_policy: SandboxUserPolicy | None = None
    _pid: int = field(init=False)
    _pin: tuple = field(init=False)

    def __post_init__(self):
        try:
            sha(self.member_sha256)
            sandbox_program(self.image_config, self.user_policy)
            if self.user_policy is not None:
                check(type(self.user_policy) is SandboxUserPolicy)
                check(self.user_policy.member_sha256 == self.member_sha256)
                check(type(self.image_approval) is SandboxImageApproval)
            if self.image_approval is not None:
                check(type(self.image_approval) is SandboxImageApproval)
                self.image_approval.current()
                check(self.image_config == self.image_approval.config)
            if type(self.network_namespace) is OriginalSandboxCNI:
                check(self.network_namespace.member_sha256 == self.member_sha256)
                check(self.deadline_naming == "original-cid-v1")
                self.network_namespace.current()
            else:
                if not isinstance(self.network_namespace, str):
                    raise SandboxOCIApprovalError()
                path_parts(self.network_namespace)
                check(len(self.network_namespace.encode()) <= 4096)
            check(type(self.cpu_milli) is int and 1 <= self.cpu_milli <= 1000)
            check(
                type(self.memory_bytes) is int and 4 * 1024**2 <= self.memory_bytes <= 256 * 1024**2
            )
            check(type(self.deadline_parent) is bool)
            check(self.oci_version in {"1.0.2", "1.1.0"})
            check(self.deadline_naming in DEADLINE_NAMINGS)
            check(self.deadline_naming == "receipt-v1" or self.deadline_parent)
            object.__setattr__(self, "_pid", os.getpid())
            object.__setattr__(self, "_pin", self.identity())
        except Exception:
            raise SandboxOCIApprovalError() from None

    def identity(self):
        value: tuple = (
            self.member_sha256,
            self.image_config,
            self.network_namespace,
            self.cpu_milli,
            self.memory_bytes,
            self.deadline_parent,
            self.oci_version,
            self.deadline_naming,
        )
        if self.image_approval is not None:
            value += (self.image_approval.identity(),)
        return value if self.user_policy is None else value + (self.user_policy.record(),)

    def current(self):
        check(self._pid == os.getpid() and self._pin == self.identity())
        if type(self.network_namespace) is OriginalSandboxCNI:
            self.network_namespace.current()
        if self.image_approval is not None:
            self.image_approval.current()

    def bind_original_image(self, value):
        self.current()
        if self.image_approval is None:
            check(value is None)  # Never adopt incoming digest into a legacy declaration.
        else:
            self.image_approval.original(value)

    def bind_original_user(self, value):
        self.current()
        if self.user_policy is None:
            check(value is None)
        else:
            self.user_policy.original(value)

    def bind_original_network(self, preparation, container_id, original_network):
        self.current()
        if type(self.network_namespace) is OriginalSandboxCNI:
            check(original_network is not None)
            self.network_namespace.bind(preparation, container_id, original_network)
        elif original_network is not None:
            validate_original_network(preparation, container_id, original_network)
            check(original_network["network_namespace"] == self.network_namespace)

    def network_path(self, container_id):
        self.current()
        if type(self.network_namespace) is OriginalSandboxCNI:
            return self.network_namespace.bound_path(container_id)
        return self.network_namespace

    def declared(
        self,
        preparation,
        *,
        image_config,
        network_namespace,
        cpu_milli,
        memory_bytes,
        deadline_anchor_sha256,
        archive=None,
        reference=None,
    ):
        """Pre-CID equality only; does not read config/image/source or PID1."""
        self.current()
        if self.image_approval is not None:
            check(
                (archive, reference) == (self.image_approval.archive, self.image_approval.reference)
            )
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

    def _render(self, member, container_id, receipt_sha256):
        """ONE encoding for the original store and later exact-byte comparator."""
        self.current()
        sha(container_id)
        check(member.sha256 == self.member_sha256)
        architecture, args, env, cwd = sandbox_program(self.image_config, self.user_policy)
        check(architecture == member.binding.nodes[member.rank].architecture)
        parent = "/gpu-platform"
        if self.deadline_parent:
            from gpu_platform_agent.systemd_deadline import sandbox_service

            check(receipt_sha256 is not None or self.deadline_naming == "original-cid-v1")
            parent = "/system.slice/" + sandbox_service(
                member, receipt_sha256, container_id, naming=self.deadline_naming
            )
        value = {
            "ociVersion": self.oci_version,
            "root": {"path": "rootfs", "readonly": True},
            "process": {
                "terminal": False,
                "args": args,
                "env": env,
                "cwd": cwd,
                "user": {"uid": 0, "gid": 0}
                if self.user_policy is None
                else self.user_policy.process(),
                "noNewPrivileges": True,
                "capabilities": {
                    k: [] for k in ("bounding", "effective", "permitted", "inheritable", "ambient")
                },
            },
            "linux": {
                "cgroupsPath": parent + "/pause-" + container_id,
                "devices": [],
                "namespaces": [{"type": k} for k in ("mount", "pid", "ipc", "uts", "cgroup")]
                + [{"type": "network", "path": self.network_path(container_id)}],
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
        self.current()
        return result

    def original(self, preparation, container_id):
        """Create original OCI BEFORE store insertion/receipt, never rewrite it.

        The original creator supplies its freshly assigned CID and explicit CNI
        policy under its existing lease. This pure result grants no sole-creator,
        native, OS, allocation or fence authority and writes no file/store.
        Receipt-dependent legacy deadline naming cannot be used here.
        """
        try:
            check(type(preparation) is OriginalSandboxMemberPreparation)
            check(preparation.pid == os.getpid() and not preparation.recovery_only)
            check(preparation.target.sha256 == self.member_sha256)
            with preparation.creation_lease(preparation.target):
                preparation._refresh()
                check(not preparation.graph.attempted and preparation.graph.receipt is None)
                result = self._render(preparation.target, container_id, None)
                preparation._refresh()
                check(not preparation.graph.attempted and preparation.graph.receipt is None)
                self.current()
                return result
        except Exception:
            raise SandboxOCIApprovalError() from None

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
                result = self._render(target.member, target.container_id, target.receipt_sha256)
                preparation._refresh()
                check(preparation.graph.receipt == raw)
                self.current()
                return hashlib.sha256(result).hexdigest()
        except Exception:
            raise SandboxOCIApprovalError() from None
