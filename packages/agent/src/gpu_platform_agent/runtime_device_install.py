"""Device-policy intent/identity/result in the EXISTING runtime signed journal.

This is device open/mknod enforcement, NOT an allocation producer, GPU context
revocation, physical-return witness or central accounting path. Native launch
must separately validate spec privileges, exclusive device custody and source.
"""

from dataclasses import asdict
from datetime import UTC, datetime

from gpu_platform_evidence import runtime_dispatch as contract

from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, DevicePolicy, ProgramPin
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current
from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader


class DeviceInstallError(ValueError):
    def __init__(self, code="RuntimeDeviceInstallRejected"):
        super().__init__(code)


def check(value):
    if not value:
        raise DeviceInstallError()


class RuntimeDeviceInstaller:
    def __init__(self, authority, reader, policy, *, kernel=None, clock=lambda: datetime.now(UTC)):
        try:
            check(
                type(authority) is RuntimeDispatchAuthority
                and type(reader) is SystemdDeadlineReader
            )
            check(type(policy) is DevicePolicy and bool(policy.rules) and callable(clock))
            check(
                not reader.plan.diagnostic
                and reader.plan.target.sha256 == authority.journal.binding["target_sha256"]
            )
            self.authority, self.reader, self.policy, self.clock = authority, reader, policy, clock
            self.kernel = BpfDeviceKernel() if kernel is None else kernel
            check(type(self.kernel) is BpfDeviceKernel)
            self.target, self.plan_sha256, self.policy_sha256 = (
                reader.plan.target,
                reader.plan.sha256,
                policy.sha256,
            )
            self.path = "/sys/fs/cgroup" + reader.plan.anchor_group
        except Exception:
            raise DeviceInstallError() from None

    def _current(self, lease, *, admission, lower=None):
        check(
            self.reader.plan.sha256 == self.plan_sha256 and self.policy.sha256 == self.policy_sha256
        )
        boot = self.reader.boot()
        current = lease.current()
        now = aware(self.clock())
        validate_current(current, self.target, launch=False, now=now)
        check(current.scope == self.target.scope and boot == self.target.boot_id)
        if admission:
            check(lower is None or now >= lower)
            check(
                self.target.binding.issued_at
                <= now
                < min(
                    self.target.start_before,
                    self.target.binding.expires_at,
                    self.target.binding.deadline,
                )
            )
        return now

    def _owned(self):
        owner = self.authority.journal.state()["operations"].get("deadline-anchor", {})
        check(owner.get("exit_code") == 0 and owner["plan_sha256"] == self.plan_sha256)
        check(self.reader.identity(self.reader.plan.service) == owner["invocations"]["anchor"])

    def _group(self, fd):
        return dict(zip(("device", "inode", "owner", "mode"), self.kernel.group(fd), strict=True))

    def _append(self, kind, operation, payload):
        journal = self.authority.journal
        return journal.append(kind, contract.operation_id(journal.binding, operation), payload)

    def install(self, *, deny=False, allocation_issuer=None):
        try:
            check(type(deny) is bool)
            if allocation_issuer is not None:
                from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer

                check(not deny and type(allocation_issuer) is OriginalGPUAllocationIssuer)
                check(
                    allocation_issuer.device is self
                    and self.authority.gpu_allocation_issuer is allocation_issuer
                )
            operation = "device-deny" if deny else "device-allow"
            policy = DevicePolicy(()) if deny else self.policy
            with self.authority.lease(self.target, operation) as lease:
                if not deny and (
                    self.reader.plan.gpu_managed
                    or self.authority.gpu_allocation_issuer is not None
                    or self.authority.journal.state().get("gpu_allocation_attempt") is not None
                    or self.authority.journal.state().get("gpu_operating_policy") is not None
                ):
                    check(allocation_issuer is not None)
                began = self._current(lease, admission=False)
                entries = self.authority.journal.state()["operations"]
                old = entries.get(operation)
                if old is not None:
                    check(
                        old["policy_sha256"] == policy.sha256
                        and old["plan_sha256"] == self.plan_sha256
                    )
                    if old["exit_code"] is None:
                        raise DeviceInstallError("RuntimeDeviceInstallUnresolved")
                    return self._result(operation, old, invoked=False)
                self._owned()
                with opened(self.path, directory=True) as fd:
                    group = self._group(fd)
                    if deny:
                        owner = entries.get("device-allow", {})
                        check(
                            owner.get("cgroup") == group
                            and owner.get("plan_sha256") == self.plan_sha256
                        )
                    now = self._current(lease, admission=not deny, lower=began)
                    self._append(
                        "Dispatch",
                        operation,
                        {
                            "operation": operation,
                            "target_sha256": self.target.sha256,
                            "plan_sha256": self.plan_sha256,
                            "policy_sha256": policy.sha256,
                            "cgroup": group,
                        },
                    )

                    def before_effect():
                        self._owned()
                        check(self._group(fd) == group)
                        with opened(self.path, directory=True) as present:
                            check(self._group(present) == group)
                        self._current(lease, admission=not deny, lower=now)

                    before_effect()
                    if allocation_issuer is not None:
                        allocation_issuer._before_effect()
                    with self.kernel.loaded(policy) as (program_fd, pin):

                        def allocation_before_effect():
                            before_effect()
                            if allocation_issuer is not None:
                                allocation_issuer._before_effect()
                                before_effect()  # permissions again after slow kernel/driver reads

                        self.kernel.attach(fd, program_fd, before_effect=allocation_before_effect)
                        self._append(
                            "DeviceProgram",
                            operation,
                            {"operation": operation, "program": asdict(pin)},
                        )
                        self.kernel.current(fd, pin)
                        self._owned()
                        check(self._group(fd) == group)
                        with opened(self.path, directory=True) as present:
                            check(self._group(present) == group)
                        self._current(lease, admission=not deny, lower=now)
                        self._append(
                            "Receipt",
                            operation,
                            {"operation": operation, "exit_code": 0, "program": asdict(pin)},
                        )
                        if allocation_issuer is not None:
                            allocation_issuer._commit_open()
                    return self._result(
                        operation,
                        self.authority.journal.state()["operations"][operation],
                        invoked=True,
                    )
        except DeviceInstallError:
            raise
        except Exception:
            raise DeviceInstallError() from None

    def _result(self, operation, entry, *, invoked):
        return {
            "operation": operation,
            "target_sha256": self.target.sha256,
            "plan_sha256": self.plan_sha256,
            "policy_sha256": entry["policy_sha256"],
            "program": entry["program"],
            "native_invoked": invoked,
            "allocation_authority_verified": False,
            "independent_deadline_verified": False,
            "execution_enabled": False,
            "accounting_eligible": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def inspect(self, target):
        """Fresh original-program check on each NEW launch; no positive grant."""
        try:
            check(target.sha256 == self.target.sha256)
            with self.authority.lease(target, "state") as lease:
                began = self._current(lease, admission=True)
                entries = self.authority.journal.state()["operations"]
                check("device-deny" not in entries)
                owner = entries.get("device-allow", {})
                check(
                    owner.get("exit_code") == 0
                    and owner["plan_sha256"] == self.plan_sha256
                    and owner["policy_sha256"] == self.policy_sha256
                )
                self._owned()
                with opened(self.path, directory=True) as fd:
                    check(self._group(fd) == owner["cgroup"])
                    self.kernel.current(fd, ProgramPin(**owner["program"]))
                    with opened(self.path, directory=True) as present:
                        check(self._group(present) == owner["cgroup"])
                self._owned()
                self._current(lease, admission=True, lower=began)
                return self._result("device-allow", owner, invoked=False)
        except Exception:
            raise DeviceInstallError() from None
