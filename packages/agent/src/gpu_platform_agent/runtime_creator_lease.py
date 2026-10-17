"""Original creator RPC serialization with cross-thread source callbacks.

Requires the independently installed v5 creator ingress. Kernel handles/this
coordinator are NOT member/native/OS/allocation/fence authority. No spawn,
discovery, credentials, journal, timeout, retry, native cancel or owned cleanup.
"""

import os
import threading
from contextlib import contextmanager
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_allocation as allocation
from gpu_platform_evidence.allocation_lifecycle import NodeScope

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget, SandboxSourceTarget
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware
from gpu_platform_agent.strict_json import decode_json

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle


class CreatorLeaseError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalCreatorLeaseRejected")


def check(value):
    if not value:
        raise CreatorLeaseError()


_MEMBER = object()  # Construction marker, NOT a credential or authority.


@dataclass(frozen=True, repr=False)
class _ApplicationPlan:
    """Private pre-CID metadata identity; never an allocation/source fact."""

    binding_json: bytes
    allocation_json: bytes
    start_before: object
    scope: NodeScope

    @property
    def sha256(self):
        return digest(
            {
                "profile": "gpu-platform-original-application-creation-plan/v1",
                "binding": decode_json(self.binding_json, "original binding"),
                "allocation_plan": decode_json(self.allocation_json, "original plan"),
                "start_before": aware(self.start_before).isoformat(),
            }
        )


class OriginalDaemonCreator:
    """One installed original creator/daemon, shared by its member leases.

    Keep this SAME object over metadata worker restarts. The separate RPC lock
    is held over daemon IO; the metadata lock is NOT. A daemon callback can thus
    enter its existing creation lease on another thread while RPC waits for it.
    The trusted original creator must route ALL admission RPCs through rpc().
    v5 ingress excludes foreign processes, not hostile Root/delegated sockets.
    """

    def __init__(self, creator, daemon_handle, scope):
        try:
            check(type(creator) is type(daemon_handle) is KernelProcessHandle)
            check(type(scope) is NodeScope)
            self.creator, self.daemon_handle, self.scope = creator, daemon_handle, scope
            self.pid = os.getpid()
            self.creator_identity, self.daemon_identity = creator.inspect(), daemon_handle.inspect()
            check(self.creator_identity.pid == self.pid)
            check(
                self.creator_identity.uid == os.getuid()
                and self.creator_identity.gid == os.getgid()
            )
            check(self.daemon_identity.parent_pid == self.pid)
            check(self.creator_identity.boot_id == self.daemon_identity.boot_id == scope.boot_id)
            check(self.creator_identity.namespaces == self.daemon_identity.namespaces)
            check(self.creator_identity.cgroup == self.daemon_identity.cgroup)
            check(
                (self.daemon_identity.uid, self.daemon_identity.gid) == (os.getuid(), os.getgid())
            )
            self.metadata = threading.RLock()
            self.operations = threading.Lock()
            self._closed = self._lost = False
            self.active_thread = self.active_member = None
            # Deny-only in-memory index under SAME metadata custody. Original
            # signed target journals remain allocation authority. Never free
            # on close, worker restart, clock/timeout or a missing observer.
            self.gpu_claims: dict[str, tuple] = {}
            self.gpu_claims_pin = self.gpu_claims
            # Same original creator owns the single node-root installer slot.
            # Never clear this deny-only reference on metadata restart/close.
            self.gpu_boundary_installer = None
            self.gpu_infrastructure = None
            self.gpu_driver_inventory = None
            self.gpu_driver_captures: dict[str, OriginalTargetDriverLifecycle] = {}
            self.gpu_driver_captures_pin = self.gpu_driver_captures
            self.gpu_release_sources = None
            self.gpu_host_admission = self.gpu_host_admission_pin = None
            self.policy = self._policy()
            self.current()
        except Exception:
            raise CreatorLeaseError() from None

    def __repr__(self):
        return "OriginalDaemonCreator()"

    def _policy(self):
        return (
            self.creator,
            self.daemon_handle,
            self.scope,
            self.creator_identity,
            self.daemon_identity,
            self.pid,
            self.metadata,
            self.operations,
        )

    def _current(self):
        check(os.getpid() == self.pid and not self._closed and not self._lost)
        check(self.gpu_claims is self.gpu_claims_pin)
        check(self.gpu_driver_captures is self.gpu_driver_captures_pin)
        check(self.policy == self._policy())
        check(self.creator.inspect() == self.creator_identity)
        check(self.daemon_handle.inspect() == self.daemon_identity)
        check(self.gpu_host_admission is self.gpu_host_admission_pin)
        if self.gpu_host_admission is not None:
            from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

            check(type(self.gpu_host_admission) is OriginalGPUHostAdmission)
            check(self.gpu_host_admission.owner is self)
            self.gpu_host_admission.current()

    def bind_host_admission(self, admission):
        """Trusted startup only; a deny check, never a positive native provider."""
        from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

        check(os.getpid() == self.pid)
        with self.metadata:
            self._current()
            check(type(admission) is OriginalGPUHostAdmission and admission.owner is self)
            check(self.gpu_host_admission is self.gpu_host_admission_pin is None)
            admission.current()
            self.gpu_host_admission = self.gpu_host_admission_pin = admission

    def current(self):
        try:
            check(os.getpid() == self.pid)
            with self.metadata:
                self._current()
        except Exception:
            raise CreatorLeaseError() from None

    def member(self, target):
        self.current()
        check(type(target) is SandboxMemberTarget and target.scope == self.scope)
        return OriginalSandboxCreationLease(self, target, _seal=_MEMBER)

    def application(self, target):
        """Bind an installation-supplied original GPU target, not a CRI request.

        The authenticated original store/enrollment must already have derived
        this target. This metadata lease is not allocation/current authority,
        a pre-CID plan, enrollment, a global hardware lock or recovery adoption.
        GPU and CPU RPCs share this SAME creator; no second daemon/lock is made.
        """
        self.current()
        check(type(target) is RuntimeTarget and target.scope == self.scope)
        return OriginalGPUCreationLease(self, target, _seal=_MEMBER)

    def application_plan(self, binding, allocation_plan, start_before):
        """Retain ONE pre-CID lease before authenticated original enrollment.

        No CID, allocation fact, positive current or extra daemon/lock. Callers
        route original creator IO through this same lease's rpc() and retain it
        across metadata-worker restarts; whole-owner recovery stays separate.
        """
        self.current()
        try:
            check(type(binding) is WorkloadBinding and binding.runtime_class is not None)
            check(len(binding.nodes) == 2 and binding.queue is not None)
            value = allocation.intent_plan(decode_json(canonical(allocation_plan), "plan"))
            check(value["attempt_id"] == str(binding.attempt_id))
            check(value["node_uid"] == str(binding.nodes[value["rank"]].uid))
            check(binding.issued_at <= aware(start_before) < binding.deadline)
            ref = _ApplicationPlan(
                canonical(binding.model_dump(mode="json")),
                canonical(value),
                aware(start_before),
                NodeScope(str(binding.cluster_uid), value["node_uid"], value["boot_id"]),
            )
            return OriginalGPUPlanCreationLease(self, ref, _seal=_MEMBER)
        except Exception:
            raise CreatorLeaseError() from None

    def close(self):
        """Close metadata admission only, even after lost current/authority.

        Do not wait for RPC (which may wait for a callback), close borrowed
        kernel handles or cancel accepted native work. Existing signed Owned
        cleanup/recovery is independent of this fresh-admission coordinator.
        """
        check(os.getpid() == self.pid)
        with self.metadata:
            self._closed = True


class _OriginalCreationLease:
    """Shared original RPC/callback machinery; not a public generic target."""

    def __init__(self, owner, target, *, _seal=None):
        check(_seal is _MEMBER and type(owner) is OriginalDaemonCreator)
        check(type(target) is self._kind() and target.scope == owner.scope)
        self.owner, self.target, self.sha256 = owner, target, target.sha256
        self._lost = False
        self.policy = owner, target, self.sha256, type(self)
        self.current()

    def __repr__(self):
        return type(self).__name__ + "()"

    def _kind(self):
        kinds = {
            OriginalSandboxCreationLease: SandboxMemberTarget,
            OriginalGPUCreationLease: RuntimeTarget,
            OriginalGPUPlanCreationLease: _ApplicationPlan,
        }
        check(type(self) in kinds)
        return kinds[type(self)]

    def _current(self):
        self.owner._current()
        check(not self._lost and self.policy == (self.owner, self.target, self.sha256, type(self)))
        check(type(self.target) is self._kind())
        check(self.target.sha256 == self.sha256 and self.target.scope == self.owner.scope)

    def current(self):
        try:
            check(os.getpid() == self.owner.pid)
            with self.owner.metadata:
                self._current()
        except Exception:
            raise CreatorLeaseError() from None

    def check_service(self, creator, daemon_handle, target):
        self.current()
        check(creator is self.owner.creator and daemon_handle is self.owner.daemon_handle)
        check(type(target) is self._kind() and target.sha256 == self.sha256)

    def _target(self, target):
        from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget

        if self._kind() is SandboxMemberTarget and type(target) in {
            SandboxSourceTarget,
            SandboxExecutionTarget,
        }:
            target = target.member
        check(type(target) is self._kind() and target.sha256 == self.sha256)

    @contextmanager
    def __call__(self, target):
        """Existing creation_lease callback, reentrant ONLY for metadata.

        Unlike rpc(), it does not acquire the RPC lock. Any callback failure
        consumes this member's preparation; no fresh member/worker recapture.
        """
        check(os.getpid() == self.owner.pid)
        self._target(target)
        with self.owner.metadata:
            try:
                self._current()
                yield
                self._target(target)
                self._current()
            except BaseException as error:
                self._lost = True
                if isinstance(error, Exception):
                    raise CreatorLeaseError() from None
                raise

    @contextmanager
    def rpc(self, target):
        """Serialize creator daemon IO without blocking its source callbacks.

        A raised/lost response leaves effects uncertain, consumes the original
        coordinator and prevents admission replay. No physical release follows.
        """
        check(os.getpid() == self.owner.pid)
        self._target(target)
        with self.owner.metadata:
            self.current()
            check(self.owner.active_thread != threading.get_ident())  # Reject nested RPC, not hang.
        with self.owner.operations:
            with self.owner.metadata:
                self.current()
                check(self.owner.active_thread is self.owner.active_member is None)
                self.owner.active_thread, self.owner.active_member = (
                    threading.get_ident(),
                    self.sha256,
                )
            try:
                yield
                with self.owner.metadata:
                    self._target(target)
                    self._current()
                    check(
                        self.owner.active_thread == threading.get_ident()
                        and self.owner.active_member == self.sha256
                    )
            except BaseException as error:
                with self.owner.metadata:
                    self._lost = self.owner._lost = True
                if isinstance(error, Exception):
                    raise CreatorLeaseError() from None
                raise
            finally:
                with self.owner.metadata:
                    self.owner.active_thread = self.owner.active_member = None


class OriginalSandboxCreationLease(_OriginalCreationLease):
    """Same original CPU member reference, including its source/execution wrappers."""


class OriginalGPUCreationLease(_OriginalCreationLease):
    """Exact original GPU RuntimeTarget only; no CPU fallback or current grant."""


class OriginalGPUPlanCreationLease(_OriginalCreationLease):
    """Same retained pre-CID plan → exact original application lease.

    RPC key remains the immutable plan digest. Bind is metadata only, once,
    during original creator IO after the existing authenticated enrollment
    stores its original receipt. No first-client adoption or new grant.
    """

    def __init__(self, owner, target, *, _seal=None):
        self.gpu_host_member_builder = self.gpu_host_member_builder_pin = None
        self.gpu_host_member_service = self.gpu_host_member_service_pin = None
        self._bound = self._bound_pin = None
        self._execution = self._execution_pin = None
        self._start_rpc = None
        self._create_rpc = self._created = None
        self._created_pin = None
        super().__init__(owner, target, _seal=_seal)

    def _current(self):
        super()._current()
        check(self.gpu_host_member_service is self.gpu_host_member_service_pin)
        if self.gpu_host_member_service is not None:
            from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService

            check(type(self.gpu_host_member_service) is OriginalGPUHostService)
            check(self.gpu_host_member_service.lease is self)
            self.gpu_host_member_service._local()
        check(self.gpu_host_member_builder is self.gpu_host_member_builder_pin)
        if self.gpu_host_member_builder is not None:
            from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder

            check(type(self.gpu_host_member_builder) is OriginalGPUHostMemberBuilder)
            check(self.gpu_host_member_builder.lease is self)
            self.gpu_host_member_builder._local()  # No recursive current/host polling.
        if self._created is not None:
            from gpu_platform_evidence.runtime_cri_wire import create_response

            check(self._create_rpc is not None)
            check(self._created_pin == (self._create_rpc, self._created))
            check(create_response(self._created[0]) == self._created[1])
        else:
            check(self._created_pin is None)
        if self._bound is not None:
            check(type(self._bound) is RuntimeTarget)
            check(self._bound_pin == (self._bound, self._bound.sha256))
            check(self._bound.scope == self.owner.scope)
        else:
            check(self._bound_pin is None)
        if self._execution is not None:
            check(self._bound is not None and type(self._execution) is RuntimeTarget)
            check(self._execution_pin == (self._execution, self._execution.sha256))
            check(replace(self._execution, spec_sha256="0" * 64) == self._bound)
        else:
            check(self._execution_pin is None)

    def check_plan(self, binding, planned, start_before, creator, daemon_handle):
        self.current()
        check(creator is self.owner.creator and daemon_handle is self.owner.daemon_handle)
        check(canonical(binding.model_dump(mode="json")) == self.target.binding_json)
        check(canonical(planned) == self.target.allocation_json)
        check(aware(start_before) == self.target.start_before)

    def bind_host_member_builder(self, builder):
        """One deny-only composition reference in this SAME original lease."""
        from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder

        check(os.getpid() == self.owner.pid)
        with self.owner.metadata:
            self._current()
            check(type(builder) is OriginalGPUHostMemberBuilder and builder.lease is self)
            check(self.gpu_host_member_builder is self.gpu_host_member_builder_pin is None)
            if self.gpu_host_member_service is not None:
                check(self.gpu_host_member_service._install_thread == threading.get_ident())
            builder._local()
            self.gpu_host_member_builder = self.gpu_host_member_builder_pin = builder
            self._current()

    def bind_host_member_service(self, service):
        """Retain one original service before listeners; not a native grant."""
        from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService

        check(os.getpid() == self.owner.pid)
        with self.owner.metadata:
            self._current()
            check(type(service) is OriginalGPUHostService and service.lease is self)
            check(self.gpu_host_member_service is self.gpu_host_member_service_pin is None)
            check(self.gpu_host_member_builder is None)
            service._local()
            self.gpu_host_member_service = self.gpu_host_member_service_pin = service
            self._current()

    def retain_start_rpc(self, client):
        """One retained installation client, before IO; not a native intent.

        Different client objects cannot queue duplicate admission against the
        same plan. This metadata latch never grants current or frees effects.
        """
        from gpu_platform_agent.runtime_gpu_rpc import OriginalGPUStartRPC

        check(os.getpid() == self.owner.pid)
        with self.owner.metadata:
            self._current()
            check(type(client) is OriginalGPUStartRPC and client.lease is self)
            check(self._start_rpc is None)
            if self._create_rpc is not None:
                check(self._created is not None and client.creation is self._create_rpc)
                assert self._created is not None
                check(client.container_id == self._created[1])
            self._start_rpc = client

    def retain_create_rpc(self, client):
        """Same plan's single Create metadata attempt; never reset after IO."""
        from gpu_platform_agent.runtime_gpu_create_rpc import OriginalGPUCreateRPC

        check(os.getpid() == self.owner.pid)
        with self.owner.metadata:
            self._current()
            check(type(client) is OriginalGPUCreateRPC and client.lease is self)
            check(self._create_rpc is self._created is self._start_rpc is self._bound is None)
            self._create_rpc = client

    def retain_create_response(self, client, raw):
        """Original RPC response is routing metadata, not a store receipt/grant."""
        from gpu_platform_evidence.runtime_cri_wire import create_response

        check(os.getpid() == self.owner.pid)
        with self.owner.metadata:
            self._current()
            check(self._create_rpc is client and self._created is self._bound is None)
            check(self.owner.active_thread == threading.get_ident())
            check(self.owner.active_member == self.sha256)
            self._created = raw, create_response(raw)
            self._created_pin = self._create_rpc, self._created
            self._current()

    def bind_original(self, plan, target):
        """Called ONLY by the same original plan's existing first install path."""
        from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
        from gpu_platform_agent.runtime_member_graph import validate_store_receipt

        check(os.getpid() == self.owner.pid)
        with self.owner.metadata:
            try:
                self._current()
                check(type(plan) is OriginalDaemonMemberPlan and plan.creation_lease is self)
                plan.current()
                self.check_plan(
                    plan.binding,
                    decode_json(plan.allocation_json, "plan"),
                    plan.start_before,
                    plan.creator,
                    plan.daemon_handle,
                )
                check(plan.attempted and plan.target is target and type(plan.receipt) is bytes)
                check(
                    self.owner.active_member == self.sha256 and self.owner.active_thread is not None
                )
                receipt = decode_json(plan.receipt, "original store")
                if self._create_rpc is not None:
                    check(self._created is not None)
                    assert self._created is not None
                    client = self._create_rpc
                    client.current()
                    check(receipt["container_id"] == self._created[1])
                    check(receipt["sandbox_id"] == client.sandbox_id)
                    check(receipt["pod_name"] == client.pod_name)
                check(type(target) is RuntimeTarget)
                validate_store_receipt(target, receipt)
                intent = allocation.intent(
                    decode_json(self.target.allocation_json, "plan")
                    | {"container_id": receipt["container_id"]}
                )
                expected = RuntimeTarget(
                    WorkloadBinding.model_validate(
                        decode_json(self.target.binding_json, "binding")
                    ),
                    intent["group_id"],
                    intent["allocation_id"],
                    intent["generation"],
                    intent["rank"],
                    intent["boot_id"],
                    intent["pod_uid"],
                    intent["container_id"],
                    "0" * 64,
                    self.target.start_before,
                    allocation.intent_sha256(intent),
                    allocation.INTENT,
                )
                check(target == expected)
                check(self._bound is None or self._bound == target)
                if self._bound is None:
                    self._bound, self._bound_pin = target, (target, target.sha256)
                self._current()
            except Exception:
                self._lost = True  # Never fresh-bind after a rejected/uncertain callback.
                raise CreatorLeaseError() from None

    def bind_bundle(self, bundle):
        """Pin the existing validated initial OCI bundle, never caller spec alone.

        This is only a metadata transition within original creator IO. The
        existing bundle/current, native and central authorizers remain required.
        Keep the original pre-spec target valid for source/input rechecks.
        """
        from gpu_platform_agent.runtime_provision import InitialBundle

        check(os.getpid() == self.owner.pid)
        with self.owner.metadata:
            try:
                self._current()
                check(type(bundle) is InitialBundle and self._bound is not None)
                check(self.owner.active_member == self.sha256)
                check(self.owner.active_thread is not None)
                check(type(bundle.target) is RuntimeTarget)
                check(bundle.target.spec_sha256 != "0" * 64)
                check(replace(bundle.target, spec_sha256="0" * 64) == self._bound)
                check(bundle.current() is bundle)
                check(self._execution is None or self._execution == bundle.target)
                if self._execution is None:
                    self._execution = bundle.target
                    self._execution_pin = (bundle.target, bundle.target.sha256)
                self._current()
            except Exception:
                self._lost = True
                raise CreatorLeaseError() from None

    def _target(self, target):
        # Plan reference is accepted for original pre-CID RPC serialization,
        # but never as a native RuntimeTarget or permission/current result.
        if type(target) is _ApplicationPlan:
            return super()._target(target)
        check(type(target) is RuntimeTarget and self._bound is not None)
        check(self._bound_pin is not None)
        assert self._bound_pin is not None
        if target == self._bound:
            check(target.sha256 == self._bound_pin[1])
        else:
            check(self._execution_pin is not None and target == self._execution)
            assert self._execution_pin is not None
            check(target.sha256 == self._execution_pin[1])

    def check_service(self, creator, daemon_handle, target):
        self.current()
        check(creator is self.owner.creator and daemon_handle is self.owner.daemon_handle)
        check(type(target) is RuntimeTarget)
        self._target(target)

    def rpc(self, target=None):
        return super().rpc(self.target if target is None else target)
