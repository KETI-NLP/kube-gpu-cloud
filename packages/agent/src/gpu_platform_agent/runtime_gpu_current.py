"""Installed original GPU control/deadline; existing issuer alone owns allocation.

Explicit trusted installation BEFORE first node/bootstrap, not discovery from a
request, CPU authority, driver callback, State recursion or physical-return fact.
Same host/creator/lease survive metadata restarts. Whole-owner recovery is separate.
"""

import os
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from threading import RLock

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence.node_observation import ZERO
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent.runtime_creator_lease import (
    OriginalGPUCreationLease,
    OriginalGPUPlanCreationLease,
)
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_sandbox_current import (
    ADMISSION_CAPS,
    OWNED_CAPS,
    capabilities,
    identity_record,
    incarnation,
    root_directory,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, ScopedRunc, opened, sealed_binary
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime, RuntimeTarget
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_agent.systemd_private_manager import (
    PrivateManagerPolicy,
    PrivateSystemdManager,
    thread_namespaces,
)

PROFILE = "gpu-platform-gpu-native-installation/v1"
GPU_ADMISSION_CAPS = ADMISSION_CAPS | (1 << 19)  # Original host driver-FD read access.


class GPUCurrentError(ValueError):
    def __init__(self):
        super().__init__("InstalledGPUCurrentRejected")


def check(value):
    if not value:
        raise GPUCurrentError()


def target_from_record(value):
    fields = value.copy()
    fields["binding"] = WorkloadBinding.model_validate(fields["binding"])
    fields["start_before"] = datetime.fromisoformat(fields["start_before"])
    target = RuntimeTarget(**fields)
    check(target.record() == value)
    return target


@dataclass(frozen=True, repr=False)
class GPUNativeInstallation:
    controller: ShimIdentity
    manager: PrivateManagerPolicy
    target: RuntimeTarget
    binary: str
    binary_sha256: str
    root: str
    root_pin: DirectoryPin
    bundle: str
    bundle_pin: DirectoryPin

    def __post_init__(self):
        from gpu_platform_evidence.node_observation import sha

        from gpu_platform_agent.scoped_runc import path_parts

        check(type(self.controller) is ShimIdentity and type(self.manager) is PrivateManagerPolicy)
        check(
            type(self.target) is RuntimeTarget and self.target.allocation_binding_profile == INTENT
        )
        check(self.target.spec_sha256 != ZERO)
        check(self.controller.pid > 1 and self.controller.uid == self.controller.gid == 0)
        check(self.controller.boot_id == self.manager.original.boot_id == self.target.boot_id)
        check(self.controller.namespaces[1:] == self.manager.original.namespaces[1:])
        check(type(self.root_pin) is type(self.bundle_pin) is DirectoryPin)
        sha(self.binary_sha256)
        for name in ("binary", "root", "bundle"):
            path_parts(getattr(self, name))

    def record(self):
        return {
            "profile": PROFILE,
            "controller": identity_record(self.controller),
            "manager": {
                "original": identity_record(self.manager.original),
                **{
                    n: getattr(self.manager, n)
                    for n in ("manager_sha256", "library", "library_sha256")
                },
            },
            "target": self.target.record(),
            **{n: getattr(self, n) for n in ("binary", "binary_sha256", "root", "bundle")},
            "root_pin": asdict(self.root_pin),
            "bundle_pin": asdict(self.bundle_pin),
        }

    @classmethod
    def from_record(cls, value):
        try:
            check(type(value) is dict and set(value) == {"profile", *cls.__dataclass_fields__})
            check(value["profile"] == PROFILE)
            data = {n: value[n] for n in cls.__dataclass_fields__}
            manager = data["manager"]
            check(
                type(manager) is dict
                and set(manager) == set(PrivateManagerPolicy.__dataclass_fields__)
            )
            data["controller"] = incarnation(data["controller"])
            data["manager"] = PrivateManagerPolicy(
                **(manager | {"original": incarnation(manager["original"])})
            )
            data["target"] = target_from_record(data["target"])
            for n in ("root_pin", "bundle_pin"):
                check(
                    type(data[n]) is dict and set(data[n]) == set(DirectoryPin.__dataclass_fields__)
                )
                data[n] = DirectoryPin(**data[n])
            result = cls(**data)
            check(result.record() == value)
            return result
        except Exception:
            raise GPUCurrentError() from None

    def target_matches(self, target, *, metadata=False):
        check(type(target) is RuntimeTarget)
        expected = (
            replace(self.target, spec_sha256=ZERO)
            if metadata and target.spec_sha256 == ZERO
            else self.target
        )
        check(target.record() == expected.record())

    def native(self, native):
        from gpu_platform_agent.gpu_device_spec import GPUSpec
        from gpu_platform_agent.runtime_cri import CRINativeOptions

        check(type(native) is ScopedRunc and type(native.gpu_spec) is GPUSpec)
        check(type(native.cri) is CRINativeOptions and native.sandbox_spec is None)
        self.target_matches(native.target)
        check(
            all(
                getattr(native, n) == getattr(self, n)
                for n in ("binary", "binary_sha256", "root", "root_pin", "bundle", "bundle_pin")
            )
        )


class InstalledGPUCurrent:
    def __init__(self, installation, runtime, creation_lease, *, original_shim):
        self.controller = self.manager = self.reader = self.authority = self.native = None
        self.original_controller = self.original_manager = None
        self.owner_pid, self.closed, self.lock = os.getpid(), False, RLock()
        try:
            check(
                type(installation) is GPUNativeInstallation
                and type(runtime) is OriginalGPUHostRuntime
            )
            check(type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease})
            check(type(original_shim) is ShimIdentity)
            check(creation_lease.owner is runtime.owner and runtime.pid == self.owner_pid)
            check(installation.controller == runtime.owner.creator_identity)
            check(installation.controller.pid == self.owner_pid)
            check(installation.manager == runtime.host.manager.policy)
            check(installation.target.scope == runtime.host.plan.scope)
            check(original_shim.boot_id == installation.controller.boot_id)
            check(original_shim.uid == original_shim.gid == 0)
            check(original_shim.namespaces[1:] == installation.controller.namespaces[1:])
            self.installation, self.runtime, self.creation_lease = (
                installation,
                runtime,
                creation_lease,
            )
            self.original_shim = original_shim
            self.pin = self._policy()
            self.controller = KernelProcessHandle(installation.controller)
            self.original_controller = self.controller
            self._access(False)
        except Exception:
            self.close()
            raise GPUCurrentError() from None

    def _policy(self):
        return (
            digest(self.installation.record()),
            self.runtime,
            self.creation_lease,
            self.runtime.owner,
            id(self.runtime.owner),  # Value-equal owners are not the original owner.
            self.original_shim,
            self.owner_pid,
        )

    def _check(self):
        check(not self.closed and self.owner_pid == os.getpid())
        check(self.pin == self._policy())
        check(self.runtime.owner is self.creation_lease.owner)
        check(self.controller is self.original_controller and self.controller is not None)
        assert self.controller is not None
        check(self.controller.inspect() == self.installation.controller)
        check(
            ShimIdentity.inspect_kernel(os.getpid()).namespaces
            == self.installation.controller.namespaces
        )
        check(
            thread_namespaces()
            in {self.installation.controller.namespaces, self.original_shim.namespaces}
        )

    def _access(self, admission):
        self._check()
        mask = GPU_ADMISSION_CAPS if admission else OWNED_CAPS
        check(all(v & mask == mask for v in capabilities()))
        with sealed_binary(self.installation.binary, self.installation.binary_sha256):
            pass
        paths = [(self.installation.root, self.installation.root_pin)]
        if admission:
            paths.append((self.installation.bundle, self.installation.bundle_pin))
        for path, pin in paths:
            with opened(path, directory=True) as fd:
                root_directory(fd)
                pin.matches(fd)
        self._check()

    def original_view(self, original):
        check(self.owner_pid == os.getpid())
        self._check()
        check(type(original) is ShimIdentity and original == self.original_shim)

    def os_reader(self, plan):
        check(self.owner_pid == os.getpid())
        with self.creation_lease.owner.metadata, self.lock:
            self._check()
            check(type(plan) is DeadlinePlan and plan.gpu_managed and not plan.diagnostic)
            self.installation.target_matches(plan.target)
            if self.manager is None:
                self.manager = PrivateSystemdManager(
                    plan,
                    self.installation.manager,
                    controller=self.installation.controller,
                    worker=self.original_shim,
                )
                self.original_manager = self.manager
                self.reader = self.manager.reader()
                self.os_pin = self.manager, self.reader, self.reader.run, self.reader.boot
            check(
                type(self.manager) is PrivateSystemdManager
                and self.manager is self.original_manager
            )
            check(self.manager.plan.sha256 == plan.sha256)
            self.manager._current()
            assert self.reader is not None
            check(self.os_pin == (self.manager, self.reader, self.reader.run, self.reader.boot))
            check(self.reader.run is self.manager and self.reader.boot == self.manager._boot)
            return self.reader

    def descriptor(self, native, plan):
        self.installation.native(native)
        check(type(plan) is DeadlinePlan and plan.gpu_managed and not plan.diagnostic)
        check(plan.target.sha256 == native.target.sha256)
        return dict(
            installation=self.installation.record(),
            target_sha256=native.target.sha256,
            custody_sha256=native.custody_sha256,
            plan_sha256=plan.sha256,
            worker_sha256=self.original_shim.sha256,
        )

    def bind(self, authority, native, plan):
        check(self.owner_pid == os.getpid())
        with self.creation_lease.owner.metadata, self.lock, authority.lease(native.target, "state"):
            self._check()
            from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader

            reader = authority.current_reader
            if type(reader) is OriginalNativeCurrentReader:
                check(reader is authority.gpu_native_reader)
                check(reader.authority is authority and reader.native is native)
                reader._check()
                reader = reader.original_reader
            check(self.authority is None and reader is self)
            check(native.authority is authority)
            self.creation_lease._target(native.target)
            self.os_reader(plan)
            descriptor = self.descriptor(native, plan)
            authority.bind_gpu_host_admission(self.runtime.admission)
            self.authority, self.native, self.plan = authority, native, plan
            self.binding = authority, native, plan, digest(descriptor)
            self.head = authority.allocation_head_reader
            self.head_policy = (
                None
                if self.head is None
                else (self.head.registration_sha256, self.head.session_id, self.head.max_age)
            )
            check(
                authority.gpu_installation_reader is authority.gpu_installation_reader_pin is None
            )
            authority.gpu_installation_reader = authority.gpu_installation_reader_pin = self

    def check_binding(self):
        from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

        self._check()
        check(self.authority is not None and self.native is not None)
        assert self.authority is not None and self.native is not None
        check(
            self.authority.gpu_installation_reader
            is self.authority.gpu_installation_reader_pin
            is self
        )
        check(self.native.authority is self.authority)
        check(
            self.binding
            == (
                self.authority,
                self.native,
                self.plan,
                digest(self.descriptor(self.native, self.plan)),
            )
        )
        reader = self.authority.current_reader
        from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader

        native_reader = (
            reader.original_reader if type(reader) is CentralRuntimePermissions else reader
        )
        if type(native_reader) is OriginalNativeCurrentReader:
            check(native_reader is self.authority.gpu_native_reader)
            check(native_reader.original_reader is self)
            native_reader._check()
        else:
            check(native_reader is self)
        if type(reader) is CentralRuntimePermissions:
            reader.check_gpu_binding()
        check(self.authority.allocation_head_reader is self.head)
        check(
            self.head_policy
            == (
                None
                if self.head is None
                else (self.head.registration_sha256, self.head.session_id, self.head.max_age)
            )
        )

    def __call__(self, target, operation):
        check(self.owner_pid == os.getpid())
        try:
            with self.creation_lease.owner.metadata:
                if self.authority is None:
                    with self.creation_lease(target):
                        return self._read(target, operation)
                with self.authority.lease(target, operation):
                    return self._read(target, operation)
        except Exception:
            raise GPUCurrentError() from None

    def _read(self, target, operation):
        with self.lock:
            self._check()
            view = thread_namespaces()
            self.installation.target_matches(target, metadata=self.authority is None)
            check(operation in dispatch.OPERATIONS | {"state"})
            state = None
            if self.authority is not None:
                self.check_binding()
                state = self.authority.journal.state()
            entry = None if state is None else state["operations"].get(operation)
            admission = operation in {
                "create",
                "start",
                "deadline-anchor",
                "deadline-timer",
                "device-allow",
            } and (entry is None or entry["exit_code"] is None)
            self._access(admission)
            source = deadline = False
            if admission:
                self.creation_lease.current()
                self.creation_lease._target(target)
                self.runtime.current()
                check(ShimIdentity.inspect_kernel(self.original_shim.pid) == self.original_shim)
                if (
                    self.authority is not None
                    and self.authority.native_deadline_gate is not None
                    and operation in {"create", "start"}
                ):
                    from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
                    from gpu_platform_agent.runtime_gpu_deadline_kernel import (
                        GPUDeadlineKernelCustody,
                    )

                    gate = self.authority.native_deadline_gate
                    check(type(gate) is RuntimeDeadlineGate and gate.reader is self.reader)
                    check(type(gate.kernel_custody) is GPUDeadlineKernelCustody)
                    assert state is not None
                    check(gate.kernel_custody is self.authority.gpu_deadline_kernel_custody)
                    check(state["deadline_kernel"] == gate.kernel_custody.original.record())
                    for role, invocation in (
                        ("anchor", gate.service_invocation),
                        ("timer", gate.timer_invocation),
                    ):
                        installed = state["operations"]["deadline-" + role]
                        check(
                            installed["exit_code"] == 0
                            and installed["invocations"][role] == invocation
                        )
                    self.os_reader(self.plan)
                    group = gate.kernel_custody.original.anchor.cgroup
                    check(
                        all(
                            g != group and not g.startswith(group + "/")
                            for g in (
                                self.installation.controller.cgroup,
                                self.installation.manager.original.cgroup,
                            )
                        )
                    )
                    gate.inspect(target)
                    self.os_reader(self.plan)
                    check(
                        self.authority.native_deadline_gate is gate and gate.reader is self.reader
                    )
                    deadline = True  # Original independently armed GPU deadline ONLY.
                    rows = state.get("allocation_snapshots", [])
                    if rows:
                        check(self.head is not None)
                        self.head.inspect_retained(target, rows)
                        check(
                            self.authority.journal.state().get("allocation_snapshots", []) == rows
                        )
                        source = True
                self.creation_lease.current()
                self.runtime.current()
                check(ShimIdentity.inspect_kernel(self.original_shim.pid) == self.original_shim)
            self._access(admission)
            if self.authority is not None:
                self.check_binding()
            check(thread_namespaces() == view)
            fenced = state is not None and "device-deny" in state["operations"]
            return CurrentRuntime(
                target.sha256, target.scope, True, True, False, source, deadline, fenced
            )

    def close(self):
        check(self.owner_pid == os.getpid())
        with self.lock:
            for name in ("original_manager", "original_controller"):
                held = getattr(self, name)
                if held is not None:
                    held.close()
                    setattr(self, name, None)
            self.manager = self.controller = None
            self.closed = True
