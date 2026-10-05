"""Node-side composition of existing custody, installed deadline and native OCI.

Trusted provisioning supplies the current provider and original pins. No request
booleans, default authority, new accounting, journal or automatic install/retry.
Launch needs retained production unit receipts, current allocation head and the
existing provider's separate allocation/fence/deadline enforcement authority.
"""

import os
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_cri_peer import ShimIdentity


class RuntimeHandlerError(ValueError):
    def __init__(self):
        super().__init__("RuntimeHandlerCompositionRejected")


def check(value):
    if not value:
        raise RuntimeHandlerError()


class RuntimeHandler:
    def __init__(self, authority, native, installer, *, clock=lambda: datetime.now(UTC)):
        try:
            check(type(authority) is RuntimeDispatchAuthority and type(native) is ScopedRunc)
            check(type(installer) is SystemdDeadlineInstaller and callable(clock))
            self.authority, self.native, self.installer, self.clock = (
                authority,
                native,
                installer,
                clock,
            )
            self.head_reader = authority.allocation_head_reader
            self.original_shim: ShimIdentity | None = None  # Retained identity, never currentness.
            self.head_policy = self._head_policy()
            self.target_sha256 = native.target.sha256
            self.custody_sha256 = native.custody_sha256
            self.plan_sha256 = installer.plan.sha256
            self._binding()
        except Exception:
            raise RuntimeHandlerError() from None

    def _head_policy(self):
        reader = self.head_reader
        return (
            None
            if reader is None
            else (reader.registration_sha256, reader.session_id, reader.max_age)
        )

    def _binding(self):
        check(
            self.native.authority is self.authority and self.installer.authority is self.authority
        )
        check(self.native.target.sha256 == self.target_sha256)
        self.authority.check_transport(self.custody_sha256)
        check(self.native.custody_sha256 == self.custody_sha256)
        check(self.installer.plan.sha256 == self.plan_sha256)
        check(self.installer.reader.plan.sha256 == self.plan_sha256)
        check(not self.installer.plan.diagnostic)
        check(self.installer.plan.target.sha256 == self.target_sha256)
        oci = self.native.oci_deadline
        check(type(oci) is OCIDeadline and oci.plan.sha256 == self.plan_sha256)
        check(oci.parent_group == "/system.slice/" + self.installer.plan.service)
        check(self.authority.allocation_head_reader is self.head_reader)
        check(self._head_policy() == self.head_policy)
        check(
            self.head_reader is None
            or (
                type(self.head_reader) is RuntimeAllocationHeadReader
                and self.head_reader.target_sha256 == self.target_sha256
            )
        )

    def install_deadline(self, role):
        """One explicit installation operation, original journal owns retries."""
        try:
            with self.authority.lease(self.native.target, "state"):
                self._binding()
                return self.installer.install(role)
        except Exception:
            raise RuntimeHandlerError() from None

    def invoke(self, operation):
        try:
            check(type(operation) is str and operation in guard.LAUNCH | guard.RECOVERY)
            with self.authority.lease(self.native.target, operation) as lease:
                self._binding()
                # Known and Unresolved use original outcomes, not launch provisioning.
                # No query of a vanished source or OS timer for owned recovery.
                if operation in guard.LAUNCH and lease.lookup() is None:
                    check(self.head_reader is not None)
                    if self.native.gpu_spec is not None:
                        if self.native.cri is not None:
                            from gpu_platform_contracts.serving_command import WATCHDOG_SHA256

                            check(self.native.gpu_spec.program.watchdog_sha256 == WATCHDOG_SHA256)
                        from gpu_platform_agent.runtime_device_install import RuntimeDeviceInstaller

                        device = self.authority.device_gate
                        check(
                            type(device) is RuntimeDeviceInstaller
                            and device.authority is self.authority
                            and device.policy_sha256 == self.native.gpu_spec.policy.sha256
                        )
                    self.authority.native_deadline_gate = self.installer.launch_gate()
                return self.native.invoke(operation, clock=self.clock)
        except Exception:
            raise RuntimeHandlerError() from None

    def observe_state(self, *, on_state=None):
        try:
            with self.authority.lease(self.native.target, "state"):
                self._binding()
                return self.native.observe_state(on_state=on_state, clock=self.clock)
        except Exception:
            raise RuntimeHandlerError() from None

    def observe_deadline_helper(self):
        try:
            with self.authority.lease(self.native.target, "state"):
                self._binding()
                return self.installer.observe_helper()
        except Exception:
            raise RuntimeHandlerError() from None

    def stop_deadline(self, role):
        try:
            with self.authority.lease(self.native.target, "state"):
                self._binding()
                return self.installer.stop(role)
        except Exception:
            raise RuntimeHandlerError() from None


class SandboxRuntimeHandler:
    """Original pause CRI handler on the SAME guarded native/journal path.

    The installer supplies an accepted sandbox, exact image/OCI/CRI custody,
    retained original shim and explicit CPU current reader. An optional SAME
    OS installer is bound to the original plan. No GPU allocation/device
    installer, default-positive reader, key or journal is made here.
    Independent native deadline/ownership remain mandatory on NewAdmission;
    Known/Unresolved and Owned calls keep the existing dispatch semantics.
    """

    def __init__(self, authority, native, original_shim, *, clock, installer=None):
        from gpu_platform_agent.runtime_cri import CRINativeOptions
        from gpu_platform_agent.runtime_cri_peer import ShimIdentity
        from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget

        try:
            check(type(authority) is RuntimeDispatchAuthority and type(native) is ScopedRunc)
            check(type(native.target) is SandboxExecutionTarget)
            check(type(native.cri) is CRINativeOptions and callable(clock))
            check(type(original_shim) is ShimIdentity)
            check(original_shim.boot_id == native.target.member.boot_id)
            self.authority, self.native, self.original_shim, self.clock = (
                authority,
                native,
                original_shim,
                clock,
            )
            self.owner_pid = os.getpid()
            check(installer is None or type(installer) is SystemdDeadlineInstaller)
            self.installer = installer
            self.plan_sha256 = None if installer is None else installer.plan.sha256
            self.target_sha256 = native.target.sha256
            self.custody_sha256 = native.custody_sha256
            self.policy = (
                authority,
                native,
                original_shim,
                clock,
                self.owner_pid,
                authority.current_reader,
                authority.sandbox_preparation,
                native.cri,
                native.sandbox_spec,
                self.target_sha256,
                self.custody_sha256,
                installer,
                self.plan_sha256,
            )
            self._binding()
        except Exception:
            raise RuntimeHandlerError() from None

    def _binding(self):
        # Reject fork inheritance before any original thread-owned lease lock.
        check(self.owner_pid == os.getpid())
        check(
            self.policy
            == (
                self.authority,
                self.native,
                self.original_shim,
                self.clock,
                self.owner_pid,
                self.authority.current_reader,
                self.authority.sandbox_preparation,
                self.native.cri,
                self.native.sandbox_spec,
                self.target_sha256,
                self.custody_sha256,
                self.installer,
                self.plan_sha256,
            )
        )
        check(self.native.authority is self.authority)
        check(self.native.target.sha256 == self.target_sha256)
        check(self.native.custody_sha256 == self.custody_sha256)
        self.authority.check_transport(self.custody_sha256)
        check(self.native.sandbox_spec.sha256 == self.native.target.policy_sha256)
        check(self.original_shim.boot_id == self.native.target.member.boot_id)
        check(self.authority.sandbox_preparation.target.sha256 == self.native.target.member.sha256)
        check(self.native.gpu_spec is None)
        check(self.authority.allocation_head_reader is self.authority.device_gate is None)
        if self.installer is None:
            check(self.authority.sandbox_deadline_plan is None)
            check(self.native.oci_deadline is self.authority.native_deadline_gate is None)
        else:
            check(self.authority.sandbox_deadline_plan.sha256 == self.plan_sha256)
            check(self.installer.authority is self.authority)
            check(not self.installer.plan.diagnostic)
            check(self.installer.plan.target.sha256 == self.target_sha256)
            check(
                self.installer.plan.sha256 == self.installer.reader.plan.sha256 == self.plan_sha256
            )
            check(type(self.native.oci_deadline) is OCIDeadline)
            check(self.native.oci_deadline.plan.sha256 == self.plan_sha256)
            check(
                self.native.sandbox_spec.deadline_parent_group
                == "/system.slice/" + self.installer.plan.service
            )
            check(
                self.native.oci_deadline.parent_group
                == self.native.sandbox_spec.deadline_parent_group
            )
            gate = self.authority.native_deadline_gate
            check(
                gate is None
                or (
                    type(gate) is RuntimeDeadlineGate
                    and gate.target_sha256 == self.target_sha256
                    and gate.plan_sha256 == self.plan_sha256
                )
            )

    # Same OS installer and guarded operations; no parallel unit accountant.
    install_deadline = RuntimeHandler.install_deadline
    observe_deadline_helper = RuntimeHandler.observe_deadline_helper
    stop_deadline = RuntimeHandler.stop_deadline

    def invoke(self, operation):
        try:
            check(self.owner_pid == os.getpid())
            check(type(operation) is str and operation in guard.LAUNCH | guard.RECOVERY)
            with self.authority.lease(self.native.target, operation) as lease:
                self._binding()
                if (
                    operation in guard.LAUNCH
                    and lease.lookup() is None
                    and self.installer is not None
                ):
                    self.authority.native_deadline_gate = self.installer.launch_gate()
                return self.native.invoke(operation, clock=self.clock)
        except Exception:
            raise RuntimeHandlerError() from None

    def observe_state(self, *, on_state=None):
        try:
            check(self.owner_pid == os.getpid())
            with self.authority.lease(self.native.target, "state"):
                self._binding()
                return self.native.observe_state(on_state=on_state, clock=self.clock)
        except Exception:
            raise RuntimeHandlerError() from None
