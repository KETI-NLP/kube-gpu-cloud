"""Node-side composition of existing custody, installed deadline and native OCI.

Trusted provisioning supplies the current provider and original pins. No request
booleans, default authority, new accounting, journal or automatic install/retry.
Launch needs retained production unit receipts, current allocation head and the
existing provider's separate allocation/fence/deadline enforcement authority.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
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
