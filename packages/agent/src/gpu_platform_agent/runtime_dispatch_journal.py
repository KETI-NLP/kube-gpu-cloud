"""Existing signed journal custody for guarded native calls; no currentness source.

The injected privileged current_reader must obtain actual permission/ownership,
allocation/source head and independent OS deadline under this custody. A test
reader or journal key cannot supply real allocation/release/settlement authority.
"""

import os
import threading
from contextlib import ExitStack, contextmanager
from dataclasses import replace

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as contract
from gpu_platform_evidence.node_observation import sha
from gpu_platform_evidence.runtime_gpu_process_observation import intent_profile

from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.strict_json import decode_json


class RuntimeDispatchError(ValueError):
    def __init__(self):
        super().__init__("RuntimeDispatchCustodyRejected")


def check(value):
    if not value:
        raise RuntimeDispatchError()


def binding(target, custody_sha256):
    check(type(target) in {guard.RuntimeTarget, SandboxExecutionTarget})
    sha(custody_sha256)
    value = {
        "profile": contract.PROFILE,
        "target_sha256": target.sha256,
        "custody_sha256": custody_sha256,
        "cluster_uid": target.scope.cluster_uid,
        "node_uid": target.scope.node_uid,
        "boot_id": target.scope.boot_id,
    }
    contract.scope(value)
    return value


class RuntimeDispatchAuthority:
    """Serializes effects, durable history and cooperating privileged readers.

    One owner process holds the existing flock for its lifetime; an RLock guards
    the same SQLite connection through native effect/result and current reads.
    Competing/fork-inherited owners cannot silently acquire another lease.
    current_reader must share this custody with fence/revocation writers.
    """

    def __init__(
        self,
        directory,
        target,
        custody_sha256,
        key,
        *,
        current_reader,
        allocation_head_reader=None,
        native_deadline_gate=None,
        sandbox_preparation=None,
        sandbox_recovery_only=False,
        sandbox_deadline_plan=None,
        gpu_recovery_only=False,
        create=False,
    ):
        check(callable(current_reader))
        check(type(sandbox_recovery_only) is bool)
        check(type(gpu_recovery_only) is bool)
        if gpu_recovery_only:
            from gpu_platform_agent.runtime_gpu_owned import OwnedGPUCurrent

            check(type(target) is guard.RuntimeTarget and type(current_reader) is OwnedGPUCurrent)
            check(not create and allocation_head_reader is None and native_deadline_gate is None)
        if type(target) is SandboxExecutionTarget:
            from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation

            check(type(sandbox_preparation) is OriginalSandboxMemberPreparation)
            check(not sandbox_preparation.recovery_only or (sandbox_recovery_only and not create))
            check(sandbox_preparation.pid == os.getpid())
            check(sandbox_preparation.target.sha256 == target.member.sha256)
            check(sandbox_preparation.graph.receipt is not None)
            receipt = decode_json(sandbox_preparation.graph.receipt, "original sandbox receipt")
            check(digest(receipt) == target.receipt_sha256)
            check(receipt["container_id"] == target.container_id)
            # CPU never inherits GPU allocation/device providers. A configured
            # CPU OS gate must match its retained ORIGINAL CPU plan. Metadata
            # still cannot grant the independent native deadline bit.
            check(allocation_head_reader is None)
            if sandbox_deadline_plan is not None:
                from gpu_platform_agent.systemd_deadline import DeadlinePlan

                check(
                    type(sandbox_deadline_plan) is DeadlinePlan
                    and not sandbox_deadline_plan.diagnostic
                )
                check(sandbox_deadline_plan.target.sha256 == target.sha256)
                check(
                    native_deadline_gate is None
                    or native_deadline_gate.plan_sha256 == sandbox_deadline_plan.sha256
                )
            else:
                check(native_deadline_gate is None)
        else:
            check(
                sandbox_preparation is None
                and not sandbox_recovery_only
                and sandbox_deadline_plan is None
            )
        check(not (create and sandbox_recovery_only))
        check(
            native_deadline_gate is None
            or (
                type(native_deadline_gate) is RuntimeDeadlineGate
                and native_deadline_gate.target_sha256 == target.sha256
            )
        )
        check(
            allocation_head_reader is None
            or (
                type(allocation_head_reader) is RuntimeAllocationHeadReader
                and allocation_head_reader.target_sha256 == target.sha256
            )
        )
        self.mutex, self.owner_pid = threading.RLock(), os.getpid()
        self.closed = False
        self.current_reader = current_reader
        self.allocation_head_reader = allocation_head_reader
        self.native_deadline_gate = native_deadline_gate
        self.sandbox_kernel_custody = None
        self.sandbox_anchor_custody = None
        self.gpu_deadline_anchor_custody = None
        self.gpu_deadline_kernel_custody = None
        self.gpu_deadline_reader = self.gpu_deadline_reader_pin = None
        self.gpu_deadline_writer = self.gpu_deadline_writer_pin = None
        self.gpu_installation_reader = self.gpu_installation_reader_pin = None
        self.gpu_recovery_only = self.gpu_mode_pin = gpu_recovery_only
        self.sandbox_native_reader = None
        self.gpu_native_reader = None
        self.sandbox_installation_reader = None
        self.sandbox_preparation = sandbox_preparation
        self.sandbox_recovery_only = sandbox_recovery_only
        self.sandbox_mode_pin = sandbox_recovery_only
        self.sandbox_deadline_plan = sandbox_deadline_plan
        self.sandbox_deadline_pin = (
            None if sandbox_deadline_plan is None else sandbox_deadline_plan.sha256
        )
        self.sandbox_pin = (
            None
            if sandbox_preparation is None
            else (
                sandbox_preparation,
                sandbox_preparation.creation_lease,
                sandbox_preparation.policy,
            )
        )
        self.device_gate = None
        self.gpu_allocation_issuer = None
        self.gpu_deadline_fact_issuer = None
        self.gpu_fence_fact_issuer = None
        self.gpu_physical_fact_issuer = None
        self.gpu_operational_fact_issuer = None
        self.gpu_host_admission = self.gpu_host_admission_pin = None
        self.journal = SignedDispatchJournal(
            directory,
            binding(target, custody_sha256),
            key,
            contract=contract,
            create=create,
            threadsafe=True,
        )

    def close(self):
        with self.mutex:
            if not self.closed:
                for name in ("gpu_deadline_kernel_custody", "gpu_deadline_anchor_custody"):
                    held = getattr(self, name)
                    if held is not None:
                        held.close()
                        setattr(self, name, None)
                if self.gpu_installation_reader_pin is not None:
                    self.gpu_installation_reader_pin.close()
                if self.sandbox_native_reader is not None:
                    self.sandbox_native_reader.close()
                if self.gpu_native_reader is not None:
                    self.gpu_native_reader.close()
                if self.sandbox_installation_reader is not None:
                    self.sandbox_installation_reader.close()
                if self.sandbox_kernel_custody is not None:
                    self.sandbox_kernel_custody.close()
                    self.sandbox_kernel_custody = None
                if self.sandbox_anchor_custody is not None:
                    self.sandbox_anchor_custody.close()
                    self.sandbox_anchor_custody = None
                self.journal.close()
                self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def check_transport(self, custody_sha256):
        with self.mutex:
            check(not self.closed and os.getpid() == self.owner_pid)
            check(self.sandbox_recovery_only is self.sandbox_mode_pin)
            check(custody_sha256 == self.journal.binding["custody_sha256"])
            check(self.gpu_deadline_reader is self.gpu_deadline_reader_pin)
            check(self.gpu_deadline_writer is self.gpu_deadline_writer_pin)
            check(self.gpu_installation_reader is self.gpu_installation_reader_pin)
            check(self.gpu_recovery_only is self.gpu_mode_pin)

    def bind_gpu_host_admission(self, admission):
        from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

        check(type(admission) is OriginalGPUHostAdmission and os.getpid() == self.owner_pid)
        with admission.owner.metadata, self.mutex:
            check(not self.closed and self.gpu_host_admission is self.gpu_host_admission_pin)
            check(self.gpu_host_admission in {None, admission})
            if self.gpu_allocation_issuer is not None:
                check(self.gpu_allocation_issuer.creation_lease.owner is admission.owner)
            admission.current()
            self.gpu_host_admission = self.gpu_host_admission_pin = admission

    def native_created(self, native):
        """Same fixed native transport's code-zero Create, before result receipt."""
        reader = self.sandbox_native_reader or self.gpu_native_reader
        if reader is not None:
            check(reader.native is native)
            reader.after_create()

    @contextmanager
    def lease(self, target, operation):
        # A GPU issuer uses SAME creator -> journal order through effects and
        # reads. Merely adding a reader under mutex would invert allocate's
        # order and deadlock a concurrent controller/central current call.
        check(os.getpid() == self.owner_pid)
        issuer = self.gpu_allocation_issuer
        host = self.gpu_host_admission
        check(host is self.gpu_host_admission_pin)
        if issuer is None and host is None:
            # Registration may finish between the optimistic read and mutex
            # acquisition. Hold the legacy branch through its entire lease,
            # or release mutex BEFORE acquiring the newly bound creator lock.
            with self.mutex:
                issuer = self.gpu_allocation_issuer
                host = self.gpu_host_admission
                check(host is self.gpu_host_admission_pin)
                if issuer is None and host is None:
                    with self._lease(target, operation) as lease:
                        yield lease
                    return
        from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer

        if issuer is not None:
            check(type(issuer) is OriginalGPUAllocationIssuer and issuer.authority is self)
        if host is not None:
            from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

            check(type(host) is OriginalGPUHostAdmission)
            check(issuer is None or issuer.creation_lease.owner is host.owner)
        if host is not None:
            owner = host.owner
        else:
            assert issuer is not None
            owner = issuer.creation_lease.owner
        with owner.metadata:
            check(
                self.gpu_allocation_issuer is issuer
                and self.gpu_host_admission is host is self.gpu_host_admission_pin
            )
            with self._lease(target, operation) as lease:
                yield lease

    @contextmanager
    def _lease(self, target, operation):
        with self.mutex:
            check(not self.closed and os.getpid() == self.owner_pid)
            check(self.gpu_deadline_reader is self.gpu_deadline_reader_pin)
            check(self.gpu_deadline_writer is self.gpu_deadline_writer_pin)
            installed_gpu = self.gpu_installation_reader
            check(installed_gpu is self.gpu_installation_reader_pin)
            check(self.gpu_recovery_only is self.gpu_mode_pin)
            if self.gpu_recovery_only:
                from gpu_platform_agent.runtime_gpu_owned import OWNED_OPERATIONS

                # This mode is independent of a current callback's answer and
                # applies before any dispatch, OS install or native admission.
                check(operation in OWNED_OPERATIONS)
            if installed_gpu is not None:
                from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
                from gpu_platform_agent.runtime_gpu_owned import OwnedGPUCurrent

                check(type(installed_gpu) in {InstalledGPUCurrent, OwnedGPUCurrent})
                check(self.gpu_recovery_only == (type(installed_gpu) is OwnedGPUCurrent))
                installed_gpu.check_binding()
            check(self.sandbox_recovery_only is self.sandbox_mode_pin)
            check(type(target) in {guard.RuntimeTarget, SandboxExecutionTarget})
            check(target.sha256 == self.journal.binding["target_sha256"])
            check(type(operation) is str and operation in contract.OPERATIONS | {"state"})
            if type(target) is SandboxExecutionTarget:
                plan = self.sandbox_deadline_plan
                check((None if plan is None else plan.sha256) == self.sandbox_deadline_pin)
                permitted = contract.NATIVE_OPERATIONS | {"state"}
                if plan is not None:
                    permitted |= contract.UNIT_OPERATIONS
                check(operation in permitted)
            state = self.journal.state()  # retained history checked even for a fresh State
            if (
                self.sandbox_native_reader is not None
                or self.gpu_native_reader is not None
                or state["operations"].get("create", {}).get("process_identity_required") is True
                and not (self.gpu_recovery_only and type(target) is guard.RuntimeTarget)
            ):
                from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
                from gpu_platform_agent.runtime_sandbox_process import SandboxNativeCurrentReader

                reader = (
                    self.sandbox_native_reader
                    if type(target) is SandboxExecutionTarget
                    else self.gpu_native_reader
                )
                check(type(reader) is SandboxNativeCurrentReader)
                assert reader is not None
                check(
                    self.current_reader is reader
                    or type(self.current_reader) is CentralRuntimePermissions
                    and self.current_reader.original_reader is reader
                )
                reader._check()
                if self.gpu_installation_reader is not None:
                    check(reader.original_reader is self.gpu_installation_reader)
                if self.sandbox_installation_reader is not None:
                    from gpu_platform_agent.runtime_sandbox_current import InstalledSandboxCurrent

                    installed = self.sandbox_installation_reader
                    check(
                        type(installed) is InstalledSandboxCurrent
                        and reader.original_reader is installed
                    )
                    installed.check_binding()
            with ExitStack() as stack:
                if type(target) is SandboxExecutionTarget:
                    # Original installer lease spans reads, intent, I/O and
                    # result. Owned cleanup never calls NewAdmission.
                    preparation = self.sandbox_preparation
                    check(
                        preparation.pid == os.getpid()
                        and preparation.policy == preparation._policy()
                    )
                    check(
                        self.sandbox_pin
                        == (preparation, preparation.creation_lease, preparation.policy)
                    )
                    check(preparation.target.sha256 == target.member.sha256)
                    if preparation.recovery_only:
                        # Signed retained owner, not a surviving first creator.
                        # SAME dispatch flock/mutex still spans all reads,
                        # intent/native/result; original installed and central
                        # readers supply current Owned rights. Never call or
                        # replace a dead creator's NewAdmission lease here.
                        check(self.sandbox_recovery_only)
                    else:
                        stack.enter_context(preparation.creation_lease(preparation.target))
                lease = _Lease(self, target, operation)
                try:
                    yield lease
                finally:
                    lease.active = False


class _Lease:
    def __init__(self, authority, target, operation):
        self.authority, self.target, self.operation = authority, target, operation
        self.active, self.thread = True, threading.get_ident()
        # Under SAME journal/creator locks, from verified signed history only.
        # A fresh effect must keep its deny check AFTER writing Dispatch. A
        # later lease reading retained Unresolved is not a fresh effect.
        self._new_admission = (
            authority.gpu_host_admission is not None
            and operation not in authority.journal.state()["operations"]
        )
        self._new_admission_pin = self._new_admission

    def check(self):
        check(self.active and threading.get_ident() == self.thread)
        check(not self.authority.closed and os.getpid() == self.authority.owner_pid)
        check(self.authority.gpu_deadline_reader is self.authority.gpu_deadline_reader_pin)
        check(self.authority.gpu_deadline_writer is self.authority.gpu_deadline_writer_pin)
        check(self.authority.gpu_installation_reader is self.authority.gpu_installation_reader_pin)
        check(self.authority.gpu_recovery_only is self.authority.gpu_mode_pin)
        check(self.authority.sandbox_recovery_only is self.authority.sandbox_mode_pin)
        check(self._new_admission is self._new_admission_pin)

    def current(self):
        self.check()
        host = self.authority.gpu_host_admission

        def admission():
            check(
                host is self.authority.gpu_host_admission is self.authority.gpu_host_admission_pin
            )
            if (
                host is not None
                and self.operation in guard.LAUNCH | contract.UNIT_CREATES | {"device-allow"}
                and self._new_admission
            ):
                from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

                check(type(host) is OriginalGPUHostAdmission)
                check(type(self.target) is guard.RuntimeTarget)
                host.current()  # Deny-only; never allocation/fence/Owned permission.

        admission()
        current = self.authority.current_reader(self.target, self.operation)
        admission()
        issuer = self.authority.gpu_allocation_issuer
        retained = self.authority.journal.state().get("gpu_allocation_attempt")
        if issuer is not None or retained is not None:
            from gpu_platform_agent.runtime_gpu_allocation import (
                GPUAllocationError,
                OriginalGPUAllocationIssuer,
            )

            check(
                type(self.target) is guard.RuntimeTarget and type(current) is guard.CurrentRuntime
            )
            if issuer is None:
                return replace(current, allocation_current=False)
            check(
                type(issuer) is OriginalGPUAllocationIssuer and issuer.authority is self.authority
            )
            check(issuer.target.sha256 == self.target.sha256)
            # Owned cleanup does not need a fresh GPU grant or live creator.
            allocated = False
            if self.operation in {"create", "start", "state"}:
                try:
                    allocated = issuer.current()
                except GPUAllocationError:
                    # No positive proof: NEW launch stays denied. Known/Owned
                    # lookup or State must not require a vanished GPU grant.
                    allocated = False
                # Refresh permissions even when the slow GPU proof failed.
                current = self.authority.current_reader(self.target, self.operation)
                check(type(current) is guard.CurrentRuntime)
            if allocated:
                # GPU proof includes slow driver/host FD IO. Re-read central
                # permissions AND the original provider after it, then check
                # original kernel/claim identities again under this lease.
                try:
                    issuer._binding()
                    issuer._claimed()
                    issuer.custody._original()
                    issuer._device_live()
                except Exception:
                    allocated = False
                    current = self.authority.current_reader(self.target, self.operation)
                    check(type(current) is guard.CurrentRuntime)
            admission()
            return replace(current, allocation_current=allocated)
        admission()
        return current

    def current_launch(self):
        self.check()
        check(not self.authority.gpu_recovery_only)
        if type(self.target) is SandboxExecutionTarget:
            check(not self.authority.sandbox_recovery_only)
            state = self.authority.journal.state()
            check(not state.get("allocation_snapshots", []))
            check(not state["operations"].keys() & contract.DEVICE_OPERATIONS)
            check(self.authority.allocation_head_reader is None)
            check(self.authority.device_gate is None)
            units = state["operations"].keys() & contract.UNIT_OPERATIONS
            plan = self.authority.sandbox_deadline_plan
            if plan is not None:
                check(units)
                gate = self.authority.native_deadline_gate
                check(type(gate) is RuntimeDeadlineGate and gate.plan_sha256 == plan.sha256)
                raw = state.get("deadline_kernel")
                if raw is not None:
                    custody = self.authority.sandbox_kernel_custody
                    check(custody is not None and gate.kernel_custody is custody)
                    check(custody.original.record() == raw)
                gate.inspect(self.target)
            else:
                check(not units and self.authority.native_deadline_gate is None)
            preparation = self.authority.sandbox_preparation
            try:
                preparation._refresh()  # already under the same creator lease
            except Exception:
                preparation.lost = True
                raise RuntimeDispatchError() from None
            return self.current()
        deadline = self.authority.native_deadline_gate
        if deadline is not None:
            deadline.inspect(self.target)
        if self.authority.journal.state()["operations"].keys() & contract.DEVICE_OPERATIONS:
            from gpu_platform_agent.runtime_device_install import RuntimeDeviceInstaller

            gate = self.authority.device_gate
            check(type(gate) is RuntimeDeviceInstaller and gate.authority is self.authority)
            gate.inspect(self.target)
        # Source age is evaluated AFTER native I/O as well, so its result is
        # not carried stale across a slow OS readback.
        reader = self.authority.allocation_head_reader
        rows = self.authority.journal.state().get("allocation_snapshots", [])
        check(not rows or reader is not None)
        if reader is not None:
            head = reader.inspect(self.target)
            check(reader.retained_matches(head, rows))
        # Permission/ownership/allocation/deadline/fence must be read AFTER
        # potentially slow native/central I/O, not carried as a stale result.
        current = self.current()
        # Source currentness is not actual allocation, OS deadline or a fence.
        return replace(current, source_current=True) if reader is not None else current

    def lookup(self):
        self.check()
        old = self.authority.journal.state()["operations"].get(self.operation)
        return (
            None
            if old is None
            else guard.PriorOutcome(
                "Unresolved" if old["exit_code"] is None else "Known", old["exit_code"]
            )
        )

    def intent(self):
        self.check()
        check(not self.authority.gpu_recovery_only or self.operation not in guard.LAUNCH)
        journal = self.authority.journal
        check(self.operation in contract.NATIVE_OPERATIONS and self.lookup() is None)
        operations = journal.state()["operations"]
        if self.operation == "terminate":
            check(not operations.keys() & {"kill", "delete"})
        if self.operation in guard.LAUNCH:
            # Local dispatch sequencing is not a physical fence/release fact.
            check(not (operations.keys() & guard.RECOVERY))
            if self.operation == "start":
                check(operations.get("create", {}).get("exit_code") == 0)
        journal.append(
            "Dispatch",
            contract.operation_id(journal.binding, self.operation),
            {
                "operation": self.operation,
                "target_sha256": self.target.sha256,
                **(
                    {
                        "process_identity_profile": (
                            "original-gpu-native-process/v1"
                            if self.authority.gpu_native_reader is not None
                            else "original-sandbox-native-process/v1"
                        )
                    }
                    if self.operation == "create"
                    and (
                        self.authority.sandbox_native_reader is not None
                        or self.authority.gpu_native_reader is not None
                    )
                    else {}
                ),
                **(
                    {
                        "process_observation_profile": intent_profile(
                            journal.state().get("gsp_diagnostics", {})
                        )
                    }
                    if self.operation == "create"
                    and self.authority.gpu_native_reader is not None
                    and journal.state().get("gpu_driver_capture_start") is not None
                    else {}
                ),
            },
        )

    def finish(self, code):
        self.check()
        journal = self.authority.journal
        check(self.operation in contract.NATIVE_OPERATIONS)
        check(type(code) is int and 0 <= code <= 255)
        old = self.lookup()
        check(old is not None)
        if old.state == "Known":
            check(old.exit_code == code)
            return
        journal.append(
            "Receipt",
            contract.operation_id(journal.binding, self.operation),
            {"operation": self.operation, "exit_code": code},
        )
