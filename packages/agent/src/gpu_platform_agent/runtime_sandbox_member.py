"""Independent pre-CID pause identity and current preparation; no GPU/native grant.

Installation must retain its original creator lease, store receipt and current
native rights. This class cannot create/run/delete a pause or release GPU holds.
There is deliberately no RuntimeTarget, allocation plan, fake CID or GPU0.
"""

import os
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import cast

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import sha, uuid
from gpu_platform_evidence.runtime_sandbox_preparation import TARGET_PROFILE

from gpu_platform_agent.scoped_runtime_guard import aware


class SandboxPreparationError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalSandboxUnavailable")


def check(value):
    if not value:
        raise SandboxPreparationError()


@dataclass(frozen=True, repr=False)
class SandboxMemberTarget:
    binding: WorkloadBinding
    group_id: str
    generation: int
    rank: int
    boot_id: str
    pod_uid: str
    start_before: datetime

    def __post_init__(self):
        try:
            check(type(self.binding) is WorkloadBinding and len(self.binding.nodes) == 2)
            check(self.binding.queue is not None and self.binding.runtime_class is not None)
            for value in (self.group_id, self.boot_id, self.pod_uid):
                uuid(value)
            check(type(self.generation) is int and 1 <= self.generation < 2**63)
            check(type(self.rank) is int and self.rank in {0, 1})
            check(self.binding.issued_at <= aware(self.start_before) < self.binding.deadline)
        except Exception:
            raise SandboxPreparationError() from None

    def __repr__(self):
        return "SandboxMemberTarget()"

    @property
    def scope(self):
        return NodeScope(
            str(self.binding.cluster_uid), str(self.binding.nodes[self.rank].uid), self.boot_id
        )

    def record(self):
        return {
            "profile": TARGET_PROFILE,
            "binding": self.binding.model_dump(mode="json"),
            "group_id": self.group_id,
            "generation": self.generation,
            "rank": self.rank,
            "boot_id": self.boot_id,
            "pod_uid": self.pod_uid,
            "start_before": aware(self.start_before).isoformat(),
        }

    @property
    def sha256(self):
        return digest(self.record())

    @classmethod
    def from_record(cls, value):
        try:
            check(type(value) is dict and set(value) == {"profile", *cls.__dataclass_fields__})
            check(value["profile"] == TARGET_PROFILE)
            data = {k: v for k, v in value.items() if k != "profile"}
            data["binding"] = WorkloadBinding.model_validate(data["binding"])
            data["start_before"] = datetime.fromisoformat(data["start_before"])
            result = cls(**data)
            check(result.record() == value)
            return result
        except Exception:
            raise SandboxPreparationError() from None


@dataclass(frozen=True, repr=False)
class SandboxSourceTarget:
    """Accepted ORIGINAL store CID; routing identity, NOT execution policy.

    No zero spec/policy digest or fake allocation. The member preparation must
    independently check the receipt whose digest is bound here before routing.
    """

    member: SandboxMemberTarget
    container_id: str
    receipt_sha256: str

    def __post_init__(self):
        check(type(self.member) is SandboxMemberTarget)
        sha(self.container_id)
        sha(self.receipt_sha256)

    def __repr__(self):
        return "SandboxSourceTarget()"

    @property
    def boot_id(self):
        return self.member.boot_id

    @property
    def binding(self):
        return self.member.binding

    @property
    def sha256(self):
        return digest(
            {
                "profile": "gpu-platform-runtime-sandbox-source/v1",
                "member": self.member.record(),
                "container_id": self.container_id,
                "receipt_sha256": self.receipt_sha256,
            }
        )


@dataclass(frozen=True, repr=False)
class _OwnedReceipt:
    receipt: bytes
    attempted: bool = True

    def current(self):
        raise SandboxPreparationError()

    def accept(self, _receipt):
        raise SandboxPreparationError()


class OriginalSandboxMemberPreparation:
    """Same installer lease + repeated central/TLS identity, not an executor.

    One original receipt is accepted once; exact replays recheck current only.
    Failure consumes that attempt;
    immutable old metadata stays retained, with no fresh identity/retry fallback.
    Every later admission preparation rechecks central state and original graph.
    Cleanup/recovery must use its own existing journal, not this NewAdmission gate.
    """

    def __init__(self, target, remote, upstream, *, creation_lease, current):
        from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
        from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote

        try:
            check(type(target) is SandboxMemberTarget and type(remote) is RuntimePermissionRemote)
            check(callable(creation_lease) and callable(current))
            self.target, self.remote = target, remote
            self.creation_lease, self.original_current = creation_lease, current
            self.pid = os.getpid()
            self.recovery_only = False
            self.mutex = threading.RLock()  # identity only, NOT a native/fence lease
            self.policy = self._policy()
            self.lost = False
            with creation_lease(target):
                self._original()
                self.prepared = remote.prepare_member(target, current=self._original)
                self.graph: OriginalMemberGraph | _OwnedReceipt = OriginalMemberGraph(
                    target, self.prepared, upstream
                )
                self._original()
            self.composition: tuple[object, OriginalMemberGraph | _OwnedReceipt] = (
                self.prepared,
                self.graph,
            )
        except Exception:
            raise SandboxPreparationError() from None

    def __repr__(self):
        return "OriginalSandboxMemberPreparation()"

    def _policy(self):
        check(type(self.recovery_only) is bool)
        return (
            self.target.sha256,
            self.remote,
            self.creation_lease,
            self.original_current,
            self.pid,
            self.recovery_only,
        )

    @classmethod
    def _from_signed_owner(cls, target, receipt, remote, creation_lease):
        """Bootstrap loader only: retained ownership, NEVER fresh preparation.

        Caller must verify the existing signed bootstrap/receipt binding first.
        Native/central permissions and original journal custody remain separate.
        No API, Pod lookup, source acceptance, allocator or positive callback.
        """
        from gpu_platform_agent.runtime_member_graph import validate_store_receipt
        from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote

        check(type(target) is SandboxMemberTarget and callable(creation_lease))
        check(remote is None or type(remote) is RuntimePermissionRemote)
        validate_store_receipt(target, receipt)
        obj = cls.__new__(cls)
        obj.target, obj.remote, obj.creation_lease = target, remote, creation_lease
        obj.pid, obj.recovery_only, obj.lost = os.getpid(), True, True
        obj.original_current = obj._deny_admission
        obj.mutex = threading.RLock()
        obj.prepared, obj.graph = None, _OwnedReceipt(canonical(receipt))
        obj.composition = obj.prepared, obj.graph
        obj.policy = obj._policy()
        return obj

    def _deny_admission(self):
        raise SandboxPreparationError()

    def _original(self):
        check(not self.recovery_only)
        check(os.getpid() == self.pid and self.policy == self._policy() and not self.lost)
        self.original_current()

    def _refresh(self):
        check(self.composition == (self.prepared, self.graph))
        self._original()
        self.graph.current()
        prepared = self.remote.prepare_member(self.target, current=self._original)
        check(prepared == self.prepared)
        self.graph.current()
        self._original()

    def accept(self, receipt):
        check(os.getpid() == self.pid)
        # First workers already hold the ORIGINAL lease. Metadata readers must
        # not hold our mutex while waiting for it and invert that lock order.
        try:
            with self.creation_lease(self.target), self.mutex:
                try:
                    self._original()
                    if self.graph.attempted:
                        check(canonical(receipt) == self.graph.receipt)
                    else:
                        self.graph.accept(receipt)
                    self._refresh()
                except Exception:
                    self.lost = True  # Before releasing either original lock.
                    raise
        except Exception:
            with self.mutex:
                self.lost = True
            raise SandboxPreparationError() from None

    def before_store(self, pod_name):
        """Reuse current central/actual Pod graph before original store effects.

        No placeholder CID/receipt, Ready requirement or new native authority.
        Failure consumes this preparation, not a reservation/Credit/native task.
        Owned restoration must use its existing path, not fresh preparation.
        """
        check(os.getpid() == self.pid)
        try:
            with self.creation_lease(self.target), self.mutex:
                try:
                    self._refresh()
                    from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph

                    graph = self.graph
                    if type(graph) is not OriginalMemberGraph:
                        raise SandboxPreparationError()
                    graph = cast(OriginalMemberGraph, graph)
                    pod = graph.before_store(pod_name)
                    self._refresh()
                    return pod  # Exact pre-store snapshot, not a synthesized receipt.
                except Exception:
                    self.lost = True
                    raise
        except Exception:
            with self.mutex:
                self.lost = True
            raise SandboxPreparationError() from None

    def current(self):
        check(os.getpid() == self.pid)
        try:
            with self.creation_lease(self.target), self.mutex:
                try:
                    check(self.graph.attempted and self.graph.receipt is not None)
                    self._refresh()
                except Exception:
                    self.lost = True
                    raise
        except Exception:
            with self.mutex:
                self.lost = True
            raise SandboxPreparationError() from None

    def observed_pod(self, pod_name):
        """Fresh SAME signed Run member, not pre-store re-admission or discovery."""
        from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
        from gpu_platform_agent.strict_json import decode_json

        check(os.getpid() == self.pid)
        try:
            with self.creation_lease(self.target), self.mutex:
                self._refresh()
                check(type(self.graph) is OriginalMemberGraph)
                graph = cast(OriginalMemberGraph, self.graph)
                check(graph.attempted and graph.receipt is not None)
                assert graph.receipt is not None
                receipt = decode_json(graph.receipt, "original sandbox member")
                check(receipt["pod_name"] == pod_name and receipt["pod_uid"] == self.target.pod_uid)
                pod = graph._member_graph(pod_name)
                self._refresh()
                graph.current()
                return canonical(pod)
        except Exception:
            with self.mutex:
                self.lost = True
            raise SandboxPreparationError() from None
