"""Installed CPU native currentness, on existing creator/dispatch custody.

Explicit installation approval is mandatory. Kernel root/capabilities are only
technical access, not tenant admission, GPU allocation, fence or release. New
launch additionally needs the original source, central AND, authenticated PID1,
and the original independently running OS deadline and kernel custody. No
caller-selected positive reader, State recursion, new journal or key here.
"""

import os
import re
from dataclasses import asdict, dataclass
from threading import RLock

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.oci_deadline import bounded_read
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_sandbox_execution import (
    CurrentSandboxRuntime,
    SandboxExecutionTarget,
)
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    ScopedRunc,
    opened,
    path_parts,
    sealed_binary,
)
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_agent.systemd_private_manager import (
    PrivateManagerPolicy,
    PrivateSystemdManager,
    thread_namespaces,
)

PROFILE = "gpu-platform-sandbox-native-installation/v1"
# Linux rootful CPU namespace/chroot/device setup. No GPU/reset permission.
ADMISSION_CAPS = sum(1 << n for n in (0, 1, 3, 5, 6, 7, 8, 18, 21, 27))
OWNED_CAPS = (1 << 1) | (1 << 5)  # Read original root custody and signal it.


class SandboxCurrentError(ValueError):
    def __init__(self):
        super().__init__("InstalledSandboxCurrentRejected")


def check(value):
    if not value:
        raise SandboxCurrentError()


def capabilities():
    """Actual invoking thread, not a supplied PID/status/capability callback."""
    rows = bounded_read("/proc/thread-self/status").decode("ascii").splitlines()
    values = {}
    for row in rows:
        name, _, value = row.partition(":")
        if name in {"CapEff", "CapPrm", "CapBnd", "Uid", "Gid"}:
            check(name not in values)
            values[name] = value.strip()
    check(set(values) == {"CapEff", "CapPrm", "CapBnd", "Uid", "Gid"})
    check(all(values[n].split() == ["0"] * 4 for n in ("Uid", "Gid")))
    check(all(re.fullmatch(r"[0-9a-f]{16}", values[n]) for n in ("CapEff", "CapPrm", "CapBnd")))
    return tuple(int(values[n], 16) for n in ("CapEff", "CapPrm", "CapBnd"))


def root_directory(fd):
    info = os.fstat(fd)
    check(info.st_uid == info.st_gid == 0 and not info.st_mode & 0o022)


def incarnation(value):
    check(type(value) is dict and set(value) == set(ShimIdentity.__dataclass_fields__))
    data = value.copy()
    check(type(data["namespaces"]) is list)
    check(all(type(p) is list for p in data["namespaces"]))
    data["namespaces"] = tuple(tuple(p) for p in data["namespaces"])
    return ShimIdentity(**data)


def identity_record(value):
    result = asdict(value)
    result["namespaces"] = [list(p) for p in value.namespaces]
    return result


@dataclass(frozen=True, repr=False)
class SandboxNativeInstallation:
    """Installer-owned scope; NOT discovered from the first request or a UID.

    OCI hash is approved before image materialization. The existing image/spec
    pipeline still approves the full execution policy; bind cannot replace it.
    This credential-free description belongs in the SAME signed bootstrap.
    """

    controller: ShimIdentity
    manager: PrivateManagerPolicy
    member_sha256: str
    receipt_sha256: str
    container_id: str
    spec_sha256: str
    binary: str
    binary_sha256: str
    root: str
    root_pin: DirectoryPin
    bundle: str
    bundle_pin: DirectoryPin

    def __post_init__(self):
        check(type(self.controller) is ShimIdentity and type(self.manager) is PrivateManagerPolicy)
        check(self.controller.pid > 1 and self.controller.uid == self.controller.gid == 0)
        check(self.controller.boot_id == self.manager.original.boot_id)
        check(self.controller.namespaces[1:] == self.manager.original.namespaces[1:])
        check(type(self.root_pin) is type(self.bundle_pin) is DirectoryPin)
        for name in (
            "member_sha256",
            "receipt_sha256",
            "container_id",
            "spec_sha256",
            "binary_sha256",
        ):
            sha(getattr(self, name))
        for name in ("binary", "root", "bundle"):
            path_parts(getattr(self, name))

    def record(self):
        return {
            "profile": PROFILE,
            **{
                n: getattr(self, n)
                for n in self.__dataclass_fields__
                if n not in {"controller", "manager", "root_pin", "bundle_pin"}
            },
            "controller": identity_record(self.controller),
            "manager": {
                "original": identity_record(self.manager.original),
                **{
                    n: getattr(self.manager, n)
                    for n in ("manager_sha256", "library", "library_sha256")
                },
            },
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
            for n in ("root_pin", "bundle_pin"):
                check(
                    type(data[n]) is dict and set(data[n]) == set(DirectoryPin.__dataclass_fields__)
                )
                data[n] = DirectoryPin(**data[n])
            result = cls(**data)
            check(result.record() == value)
            return result
        except Exception:
            raise SandboxCurrentError() from None

    def target(self, target):
        check(type(target) is SandboxExecutionTarget)
        check(target.member.sha256 == self.member_sha256)
        check(target.scope.boot_id == self.controller.boot_id)
        check(
            all(
                getattr(target, n) == getattr(self, n)
                for n in ("receipt_sha256", "container_id", "spec_sha256")
            )
        )

    def native(self, native):
        check(type(native) is ScopedRunc and native.sandbox_spec is not None)
        self.target(native.target)
        check(
            all(
                getattr(native, n) == getattr(self, n)
                for n in ("binary", "binary_sha256", "root", "root_pin", "bundle", "bundle_pin")
            )
        )


class InstalledSandboxCurrent:
    """Concrete CPU reader. Central/State wrappers remain independently required.

    First/restore must explicitly bind this reader; callback substitution cannot
    recover its signed descriptor. Known/Owned need current installed control
    access and original ownership, not source, user PID or an armed timer.
    """

    def __init__(self, installation, preparation, *, original_shim=None, recovery_controller=None):
        self.controller = self.manager = self.reader = self.authority = self.native = None
        self.original_controller = self.original_manager = None
        self.owner_pid, self.closed, self.lock = os.getpid(), False, RLock()
        try:
            check(type(installation) is SandboxNativeInstallation)
            check(type(preparation) is OriginalSandboxMemberPreparation)
            check(preparation.pid == self.owner_pid)
            check(preparation.recovery_only is (recovery_controller is not None))
            active = installation.controller
            if recovery_controller is not None:
                check(type(recovery_controller) is ShimIdentity)
                check(recovery_controller.uid == recovery_controller.gid == 0)
                check(recovery_controller.boot_id == active.boot_id)
                check(recovery_controller.namespaces[1:] == active.namespaces[1:])
                check(recovery_controller.executable_sha256 == active.executable_sha256)
                active = (
                    recovery_controller  # Explicit installer approval, never request discovery.
                )
            check(active.pid == self.owner_pid)
            check(preparation.target.sha256 == installation.member_sha256)
            # Installer input, NEVER captured from the first incoming request.
            # The existing bootstrap already signs the full original shim.
            if original_shim is not None:
                check(type(original_shim) is ShimIdentity)
                check(original_shim.boot_id == installation.controller.boot_id)
                check(original_shim.namespaces[1:] == installation.controller.namespaces[1:])
            self.installation, self.preparation = installation, preparation
            self.original_shim = original_shim
            self.recovery_controller, self.active_controller = recovery_controller, active
            self.pin = (
                digest(installation.record()),
                preparation,
                preparation.policy,
                self.owner_pid,
                original_shim,
                recovery_controller,
                active,
            )
            self.controller = KernelProcessHandle(active)
            self.original_controller = self.controller
            self._access(False)
        except Exception:
            self.close()
            raise SandboxCurrentError() from None

    def _check(self):
        check(not self.closed and self.owner_pid == os.getpid())
        check(self.preparation.pid == self.owner_pid)
        check(self.preparation.policy == self.preparation._policy())
        check(self.preparation.recovery_only is (self.recovery_controller is not None))
        check(
            self.pin
            == (
                digest(self.installation.record()),
                self.preparation,
                self.preparation.policy,
                self.owner_pid,
                self.original_shim,
                self.recovery_controller,
                self.active_controller,
            )
        )
        check(
            self.controller is not None
            and self.controller is self.original_controller
            and self.controller.inspect() == self.active_controller
        )
        check(
            ShimIdentity.inspect_kernel(os.getpid()).namespaces == self.active_controller.namespaces
        )
        views = {self.active_controller.namespaces}
        if self.original_shim is not None and self.recovery_controller is None:
            views.add(self.original_shim.namespaces)
        check(thread_namespaces() in views)

    def original_view(self, original):
        """Compare preapproved input with authenticated/signed original custody.

        No setter, discovery, namespace entry or new live-shim requirement for
        Known/Owned. A legacy reader keeps its controller-only thread rule.
        """
        check(self.owner_pid == os.getpid())
        self._check()
        check(type(original) is ShimIdentity)
        check(self.original_shim is None or self.original_shim == original)

    def _access(self, admission):
        self._check()
        mask = ADMISSION_CAPS if admission else OWNED_CAPS
        check(all(value & mask == mask for value in capabilities()))
        with sealed_binary(self.installation.binary, self.installation.binary_sha256):
            pass
        for path, pin in (
            (self.installation.root, self.installation.root_pin),
            (self.installation.bundle, self.installation.bundle_pin),
        ):
            with opened(path, directory=True) as fd:
                root_directory(fd)
                pin.matches(fd)
        self._check()

    def os_reader(self, plan):
        check(self.owner_pid == os.getpid())  # Before any inherited lock.
        with self.lock:
            self._check()
            check(type(plan) is DeadlinePlan and not plan.diagnostic)
            self.installation.target(plan.target)
            if self.manager is None:
                self.manager = PrivateSystemdManager(
                    plan,
                    self.installation.manager,
                    controller=self.active_controller,
                    worker=self.original_shim if self.recovery_controller is None else None,
                )
                self.original_manager = self.manager
                self.reader = self.manager.reader()
                self.os_pin = self.manager, self.reader, self.reader.run, self.reader.boot
            check(
                type(self.manager) is PrivateSystemdManager
                and self.manager is self.original_manager
            )
            assert self.manager is not None
            check(self.manager.plan.sha256 == plan.sha256)
            self.manager._current()
            assert self.reader is not None
            check(self.os_pin == (self.manager, self.reader, self.reader.run, self.reader.boot))
            check(self.reader.run is self.manager and self.reader.boot == self.manager._boot)
            return self.reader

    def descriptor(self, native, plan):
        self.installation.native(native)
        check(type(plan) is DeadlinePlan and plan.target.sha256 == native.target.sha256)
        return {
            "installation": self.installation.record(),
            "target_sha256": native.target.sha256,
            "custody_sha256": native.custody_sha256,
            "plan_sha256": plan.sha256,
            **({} if self.original_shim is None else {"worker_sha256": self.original_shim.sha256}),
        }

    def bind(self, authority, native, plan):
        check(self.owner_pid == os.getpid())
        with self.lock:
            self._check()
            check(self.recovery_controller is None or authority.sandbox_recovery_only)
            check(self.authority is None and authority.current_reader is self)
            check(
                authority.sandbox_preparation is self.preparation and native.authority is authority
            )
            check(authority.sandbox_deadline_plan.sha256 == plan.sha256)
            self.os_reader(plan)
            descriptor = self.descriptor(native, plan)
            self.authority, self.native = authority, native
            self.binding = authority, native, digest(descriptor)
            authority.sandbox_installation_reader = self

    def check_binding(self):
        self._check()
        check(self.authority is not None and self.native is not None)
        assert self.authority is not None and self.native is not None
        check(
            self.authority.sandbox_installation_reader is self
            and self.native.authority is self.authority
        )
        check(
            self.binding
            == (
                self.authority,
                self.native,
                digest(self.descriptor(self.native, self.authority.sandbox_deadline_plan)),
            )
        )

    def __call__(self, target, operation):
        check(self.owner_pid == os.getpid())  # No child waiting on parent's mutex.
        try:
            # SAME writer/creator order even for a direct bound reader call.
            # Authority.lease checks binding, not current; this is not recursion.
            if self.authority is not None:
                with self.authority.lease(target, operation):
                    return self._read(target, operation)
            with self.preparation.creation_lease(self.preparation.target):
                return self._read(target, operation)
        except Exception:
            raise SandboxCurrentError() from None

    def _read(self, target, operation):
        with self.lock:
            self._check()
            view = thread_namespaces()
            self.installation.target(target)
            check(operation in dispatch.NATIVE_OPERATIONS | dispatch.UNIT_OPERATIONS | {"state"})
            state = None
            if self.authority is not None:
                self.check_binding()
                assert self.native is not None
                check(target.sha256 == self.native.target.sha256)
                state = self.authority.journal.state()
            entry = None if state is None else state["operations"].get(operation)
            admission = operation in {"create", "start", "deadline-anchor", "deadline-timer"} and (
                entry is None or entry["exit_code"] is None
            )
            check(not admission or self.recovery_controller is None)
            self._access(admission)
            # Immutable original receipt/policy is ownership, NOT fresh admission.
            check(
                self.preparation.composition == (self.preparation.prepared, self.preparation.graph)
            )
            receipt = decode_json(self.preparation.graph.receipt, "original sandbox owner")
            check(
                digest(receipt) == target.receipt_sha256
                and receipt["container_id"] == target.container_id
            )
            source = deadline = False
            if admission:
                check(not self.authority or not self.authority.sandbox_recovery_only)
                self.preparation._refresh()
                source = True
                if self.authority is not None and self.authority.native_deadline_gate is not None:
                    from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
                    from gpu_platform_agent.runtime_sandbox_kernel import (
                        SandboxDeadlineKernelCustody,
                    )

                    gate = self.authority.native_deadline_gate
                    check(type(gate) is RuntimeDeadlineGate and gate.reader is self.reader)
                    check(type(gate.kernel_custody) is SandboxDeadlineKernelCustody)
                    check(gate.kernel_custody is self.authority.sandbox_kernel_custody)
                    assert state is not None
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
                    self.os_reader(gate.reader.plan)  # Original authentic PID1, no fallback.
                    group = gate.kernel_custody.original.anchor.cgroup
                    controller_group = self.installation.controller.cgroup
                    manager_group = self.installation.manager.original.cgroup
                    check(
                        all(
                            g != group and not g.startswith(group + "/")
                            for g in (controller_group, manager_group)
                        )
                    )
                    gate.inspect(target)  # Exact armed OS semantics AND held original kernel.
                    assert self.manager is not None
                    self.os_reader(gate.reader.plan)
                    check(
                        self.authority.native_deadline_gate is gate and gate.reader is self.reader
                    )
                    self.preparation._refresh()
                    deadline = True  # CPU containment only; no allocation/fence/release.
            self._access(admission)  # Rights/path revocation after source/OS I/O.
            if self.authority is not None:
                self.check_binding()
            check(thread_namespaces() == view)  # No view switch across source/OS I/O.
            return CurrentSandboxRuntime(
                target.sha256, target.scope, True, True, source, deadline, False
            )

    def close_unbound(self):
        """Source cleanup cannot close custody already owned by native authority."""
        check(self.owner_pid == os.getpid())
        with self.lock:
            if self.authority is None:
                self.close()

    def close(self):
        # Own ONLY our acquired PID1/controller handles, never the source owner.
        check(self.owner_pid == os.getpid())
        with self.lock:
            for name in ("original_manager", "original_controller"):
                held = getattr(self, name)
                if held is not None:
                    held.close()
                    setattr(self, name, None)
            self.manager = self.controller = None
            self.closed = True
