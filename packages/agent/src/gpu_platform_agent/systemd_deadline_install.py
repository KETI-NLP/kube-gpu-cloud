"""Owned OS unit dispatch in the existing native journal; no runtime/GPU grant.

Unit invocation observations are retained before success receipts so lost
results remain Unresolved yet known original units can be stopped. No rebase,
new journal engine, source registration or central accounting is performed.
"""

from datetime import UTC, datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as contract

from gpu_platform_agent.node_runtime import bounded_command
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_sandbox_execution import (
    SandboxExecutionTarget,
    validate_preparation_current,
)
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current
from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader, target_boot, usec


class DeadlineInstallError(ValueError):
    def __init__(self, code="DeadlineInstallRejected"):
        super().__init__(code)


def check(value):
    if not value:
        raise DeadlineInstallError()


class SystemdDeadlineInstaller:
    def __init__(
        self,
        authority,
        reader,
        *,
        run=bounded_command,
        clock=lambda: datetime.now(UTC),
        allow_diagnostic=False,
    ):
        try:
            check(type(authority) is RuntimeDispatchAuthority)
            check(type(reader) is SystemdDeadlineReader and callable(run) and callable(clock))
            check(
                type(allow_diagnostic) is bool and (allow_diagnostic or not reader.plan.diagnostic)
            )
            check(reader.plan.target.sha256 == authority.journal.binding["target_sha256"])
            self.authority, self.reader, self.run, self.clock = authority, reader, run, clock
            self.plan, self.plan_sha256 = reader.plan, reader.plan.sha256
        except Exception:
            raise DeadlineInstallError() from None

    def _current(self, lease, *, admission, lower=None):
        check(self.reader.plan.sha256 == self.plan_sha256)
        boot = self.reader.boot()
        if admission and type(self.plan.target) is SandboxExecutionTarget:
            check(not self.authority.sandbox_recovery_only)
            self.authority.sandbox_preparation._refresh()
        # Read permission/ownership AFTER potentially slow original-source IO.
        current = lease.current()
        now = aware(self.clock())
        validate_current(current, self.plan.target, launch=False, now=now)
        check(current.scope == self.plan.target.scope and boot == target_boot(self.plan.target))
        if admission:
            if type(self.plan.target) is SandboxExecutionTarget:
                validate_preparation_current(current, self.plan.target, now=now)
            check(lower is None or now >= lower)
            t = self.plan.target
            check(
                t.binding.issued_at
                <= now
                < min(t.start_before, t.binding.expires_at, t.binding.deadline)
            )
        return now

    def _entry(self, operation):
        entries = self.authority.journal.state()["operations"]
        for op, entry in entries.items():
            if op in contract.UNIT_OPERATIONS:
                check(entry["plan_sha256"] == self.plan_sha256)
        return entries.get(operation)

    def _append(self, kind, operation, payload):
        journal = self.authority.journal
        return journal.append(kind, contract.operation_id(journal.binding, operation), payload)

    def _dispatch(self, operation, command):
        kernel = {}
        if type(self.plan.target) is SandboxExecutionTarget and operation in contract.UNIT_CREATES:
            from gpu_platform_evidence.runtime_sandbox_kernel import ANCHOR_PROFILE

            kernel = {"kernel_identity_profile": ANCHOR_PROFILE}
        self._append(
            "Dispatch",
            operation,
            {
                "operation": operation,
                "target_sha256": self.plan.target.sha256,
                "plan_sha256": self.plan_sha256,
                "command_sha256": digest(command),
                **kernel,
            },
        )

    def _result(self, operation, entry, *, invoked):
        return {
            "operation": operation,
            "target_sha256": self.plan.target.sha256,
            "plan_sha256": self.plan_sha256,
            "native_invoked": invoked,
            "invocations": dict(entry["invocations"]),
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }

    def install(self, role):
        try:
            check(type(role) is str and role in {"anchor", "timer"})
            operation = "deadline-" + role
            with self.authority.lease(self.plan.target, operation) as lease:
                began = self._current(lease, admission=False)
                old = self._entry(operation)
                if old is not None:
                    if old["exit_code"] is None:
                        raise DeadlineInstallError("DeadlineInstallUnresolved")
                    return self._result(operation, old, invoked=False)
                now = self._current(lease, admission=True, lower=began)
                commands = self.plan.commands(now)
                command = commands[role == "timer"]
                # Timer must refer to this original observed anchor, not a name lookup.
                if role == "timer":
                    owner = self._entry("deadline-anchor")
                    check(owner is not None and owner["exit_code"] == 0)
                    check(self.reader.identity(self.plan.service) == owner["invocations"]["anchor"])
                    if type(self.plan.target) is SandboxExecutionTarget:
                        self._original_anchor().inspect(self.plan.target)
                self._dispatch(operation, command)
                ready = self._current(lease, admission=True, lower=now)
                raw = self.run(command)
                check(type(raw) is bytes and len(raw) <= 65536)
                name = self.plan.service if role == "anchor" else self.plan.timer
                pin = self.reader.identity(name)
                self._append(
                    "Observation", operation, {"operation": operation, "invocations": {role: pin}}
                )
                # Observation is durable even if permission/clock changes or Receipt is lost.
                final = self._current(lease, admission=True, lower=ready)
                if type(self.plan.target) is SandboxExecutionTarget:
                    if role == "anchor":
                        from gpu_platform_agent.runtime_sandbox_kernel import (
                            SandboxDeadlineAnchorCustody,
                        )

                        check(self.authority.sandbox_anchor_custody is None)
                        held = SandboxDeadlineAnchorCustody.capture(self.reader, pin)
                        self.authority.sandbox_anchor_custody = held
                        self._current(lease, admission=True, lower=final)
                        raw_kernel = held.original.record()
                        self.authority.journal.append(
                            "SandboxDeadlineAnchor",
                            contract.anchor_record_id(self.authority.journal.binding, raw_kernel),
                            raw_kernel,
                        )
                    else:
                        from gpu_platform_agent.runtime_sandbox_kernel import (
                            SandboxDeadlineKernelCustody,
                        )

                        held = self._original_anchor()
                        check(self.authority.sandbox_kernel_custody is None)
                        custody = SandboxDeadlineKernelCustody.from_anchor(held, pin)
                        self.authority.sandbox_kernel_custody = custody
                        self._current(lease, admission=True, lower=final)
                        self.reader.inspect(
                            owner["invocations"]["anchor"], pin, now=aware(self.clock())
                        )
                        raw_kernel = custody.original.record()
                        self.authority.journal.append(
                            "SandboxDeadlineKernel",
                            contract.kernel_record_id(self.authority.journal.binding, raw_kernel),
                            raw_kernel,
                        )
                    final = self._current(lease, admission=True, lower=final)
                check(self.reader.identity(name) == pin)
                final = self._current(lease, admission=True, lower=final)
                if role == "timer":
                    self.reader.inspect(
                        owner["invocations"]["anchor"], pin, now=aware(self.clock())
                    )
                    self._current(lease, admission=True, lower=final)
                if type(self.plan.target) is SandboxExecutionTarget:
                    retained = (
                        self.authority.sandbox_anchor_custody
                        if role == "anchor"
                        else self.authority.sandbox_kernel_custody
                    )
                    check(retained is not None)
                    retained.inspect(self.plan.target)
                    self._current(lease, admission=True, lower=final)
                self._append(
                    "Receipt",
                    operation,
                    {"operation": operation, "exit_code": 0, "invocations": {role: pin}},
                )
                return self._result(operation, self._entry(operation), invoked=True)
        except DeadlineInstallError:
            raise
        except Exception:
            raise DeadlineInstallError() from None

    def observe_helper(self):
        """Fresh read of this original timer's helper, never a physical return fact."""
        try:
            operation = "deadline-helper"
            with self.authority.lease(self.plan.target, operation) as lease:
                self._current(lease, admission=False)
                timer = self._entry("deadline-timer")
                check(timer is not None and "timer" in timer["invocations"])
                pin = timer["invocations"]["timer"]
                check(self.reader.identity(self.plan.timer) == pin)
                path = self.reader._path(self.plan.stop_service)
                helper = self.reader.identity(self.plan.stop_service)
                command = self.reader._get(path, "Service", "ExecStart", "a(sasbttttuii)")
                check(
                    len(command) == 1
                    and command[0][0] == "/usr/bin/env"
                    and command[0][1] == self.plan.stop_command
                    and command[0][2] is False
                )
                check(self.reader._get(path, "Service", "Result", "s") == "success")
                check(self.reader._get(path, "Service", "ExecMainStatus", "i") == 0)
                check(self.reader._get(path, "Unit", "ActiveState", "s") == "active")
                ended = self.reader._get(path, "Service", "ExecMainExitTimestamp", "t")
                now = self._current(lease, admission=False)
                check(usec(self.plan.target.binding.deadline) <= ended <= usec(now))
                check(
                    self.reader.identity(self.plan.timer) == pin
                    and self.reader.identity(self.plan.stop_service) == helper
                )
                self._current(lease, admission=False)
                old = self._entry(operation)
                if old is None:
                    self._append(
                        "DeadlineHelper",
                        operation,
                        {"plan_sha256": self.plan_sha256, "invocations": {"helper": helper}},
                    )
                else:
                    check(old["invocations"] == {"helper": helper})
                return self._result(operation, self._entry(operation), invoked=False)
        except DeadlineInstallError:
            raise
        except Exception:
            raise DeadlineInstallError() from None

    def _original_anchor(self):
        """Restore only the signed first observation, never capture/lookup on retry."""
        from gpu_platform_agent.runtime_sandbox_kernel import (
            SandboxAnchorSnapshot,
            SandboxDeadlineAnchorCustody,
        )

        state = self.authority.journal.state()
        check(type(self.plan.target) is SandboxExecutionTarget)
        raw = state.get("deadline_anchor")
        check(raw is not None)
        original = SandboxAnchorSnapshot.from_record(raw)
        held = self.authority.sandbox_anchor_custody
        if held is None:
            held = SandboxDeadlineAnchorCustody(self.reader, original)
            self.authority.sandbox_anchor_custody = held
        check(type(held) is SandboxDeadlineAnchorCustody and held.original == original)
        held.inspect(self.plan.target)
        return held

    def retain_kernel_custody(self, original):
        """One original CPU observation in the SAME journal, before native Create.

        Caller supplies the original installer snapshot, not one discovered from
        MainPID. Failed publication retains history; retry cannot change identity.
        A successful record is metadata/custody only, never a native current grant.
        """
        from gpu_platform_agent.runtime_sandbox_kernel import (
            SandboxDeadlineKernelCustody,
            SandboxKernelSnapshot,
        )

        custody = None
        try:
            check(type(self.plan.target) is SandboxExecutionTarget)
            check(type(original) is SandboxKernelSnapshot)
            with self.authority.lease(self.plan.target, "state") as lease:
                self._current(lease, admission=True)
                gate = self.launch_gate()
                check(original.plan_sha256 == gate.plan_sha256)
                check(original.service_invocation == gate.service_invocation)
                check(original.timer_invocation == gate.timer_invocation)
                state = self.authority.journal.state()
                raw = original.record()
                old = state.get("deadline_kernel")
                if old is not None:
                    check(old == raw)
                    gate.inspect(self.plan.target)
                    self._current(lease, admission=True)
                    return old
                check(
                    not state["operations"].keys()
                    & (contract.NATIVE_OPERATIONS | contract.UNIT_STOPS)
                )
                custody = SandboxDeadlineKernelCustody(self.reader, original)
                RuntimeDeadlineGate(
                    self.reader,
                    service_invocation=gate.service_invocation,
                    timer_invocation=gate.timer_invocation,
                    clock=self.clock,
                    kernel_custody=custody,
                ).inspect(self.plan.target)
                self._current(lease, admission=True)
                self.authority.journal.append(
                    "SandboxDeadlineKernel",
                    contract.kernel_record_id(self.authority.journal.binding, raw),
                    raw,
                )
                check(self.authority.journal.state()["deadline_kernel"] == raw)
                self.authority.sandbox_kernel_custody = custody
                custody = None  # Existing authority owns both held handles now.
                return raw
        except Exception:
            raise DeadlineInstallError() from None
        finally:
            if custody is not None:
                custody.close()

    def launch_gate(self):
        """Connect ONLY retained successful production unit receipts, no UID rebase."""
        try:
            with self.authority.lease(self.plan.target, "state") as lease:
                self._current(lease, admission=False)
                check(not self.plan.diagnostic)
                check(not self.authority.journal.state()["operations"].keys() & contract.UNIT_STOPS)
                anchor, timer = self._entry("deadline-anchor"), self._entry("deadline-timer")
                check(anchor is not None and timer is not None)
                check(anchor["exit_code"] == timer["exit_code"] == 0)
                raw = self.authority.journal.state().get("deadline_kernel")
                if anchor.get("kernel_identity_required") is True:
                    check(raw is not None and timer.get("kernel_identity_required") is True)
                custody = self.authority.sandbox_kernel_custody
                if raw is not None:
                    from gpu_platform_agent.runtime_sandbox_kernel import (
                        SandboxDeadlineKernelCustody,
                        SandboxKernelSnapshot,
                    )

                    check(type(self.plan.target) is SandboxExecutionTarget)
                    original = SandboxKernelSnapshot.from_record(raw)
                    if custody is None:
                        custody = SandboxDeadlineKernelCustody(self.reader, original)
                        self.authority.sandbox_kernel_custody = custody
                    check(
                        type(custody) is SandboxDeadlineKernelCustody
                        and custody.original == original
                    )
                    custody.inspect(self.plan.target)
                else:
                    check(custody is None)
                return RuntimeDeadlineGate(
                    self.reader,
                    service_invocation=anchor["invocations"]["anchor"],
                    timer_invocation=timer["invocations"]["timer"],
                    clock=self.clock,
                    kernel_custody=custody,
                )
        except DeadlineInstallError:
            raise
        except Exception:
            raise DeadlineInstallError() from None

    def stop(self, role):
        """Only a retained original invocation; no absent/name-only adoption."""
        try:
            check(type(role) is str and role in contract.UNIT_ROLES)
            operation = "deadline-stop-" + role
            with self.authority.lease(self.plan.target, operation) as lease:
                self._current(lease, admission=False)
                old = self._entry(operation)
                if old is not None:
                    if old["exit_code"] is None:
                        raise DeadlineInstallError("DeadlineInstallUnresolved")
                    return self._result(operation, old, invoked=False)
                owner = self._entry("deadline-" + role)
                check(owner is not None and role in owner["invocations"])
                pin = owner["invocations"][role]
                name = {
                    "anchor": self.plan.service,
                    "timer": self.plan.timer,
                    "helper": self.plan.stop_service,
                }[role]
                check(self.reader.identity(name) == pin)
                command = [
                    "/usr/bin/systemctl",
                    *self.plan.manager_flags,
                    "--no-ask-password",
                    "--no-pager",
                    "stop",
                    name,
                ]
                reset = [*command[:-2], "reset-failed", name]
                self._dispatch(
                    operation,
                    {
                        "stop": command,
                        "reset_failed_only_if_same_original_invocation_and_failed": reset,
                    },
                )
                self._current(lease, admission=False)
                check(self.reader.identity(name) == pin)
                self._current(lease, admission=False)
                raw = self.run(command)
                check(type(raw) is bytes and len(raw) <= 65536)
                self._current(lease, admission=False)
                # Missing/unreadable after Stop is NOT release or adoption proof.
                # It merely prohibits the optional reset; never reset by name alone.
                try:
                    current = self.reader.identity(name)
                except Exception:
                    current = None
                if current is not None:
                    check(current == pin)
                    path = self.reader._path(name)
                    if self.reader._get(path, "Unit", "ActiveState", "s") == "failed":
                        self._current(lease, admission=False)
                        check(self.reader.identity(name) == pin)
                        self._current(lease, admission=False)
                        raw = self.run(reset)
                        check(type(raw) is bytes and len(raw) <= 65536)
                        self._current(lease, admission=False)
                self._current(lease, admission=False)
                self._append(
                    "Receipt",
                    operation,
                    {"operation": operation, "exit_code": 0, "invocations": {role: pin}},
                )
                return self._result(operation, self._entry(operation), invoked=True)
        except DeadlineInstallError:
            raise
        except Exception:
            raise DeadlineInstallError() from None
