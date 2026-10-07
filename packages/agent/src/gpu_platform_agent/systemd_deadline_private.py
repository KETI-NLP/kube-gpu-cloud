"""Closed GPU unit writes on the original PID1 stream, under the SAME journal.

No argv executor, new bus, discovery, current callback, accounting or authority.
Accepted jobs are not receipts: only their original JobRemoved/done completes IO.
Loss remains the existing Dispatch/Unknown; neither this port nor restart retries.
"""

import os
from typing import TYPE_CHECKING

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as contract

from gpu_platform_agent.systemd_deadline import BASE, IFACE, usec
from gpu_platform_agent.systemd_private_manager import (
    PrivateSystemdManager,
    _Bus,
    _job_path,
    check,
)

if TYPE_CHECKING:
    from gpu_platform_agent.systemd_host_jobs import HostJobWatch


def stop_command(plan, role, *, reset=False):
    check(role in contract.UNIT_ROLES)
    name = {"anchor": plan.service, "timer": plan.timer, "helper": plan.stop_service}[role]
    return [
        "/usr/bin/systemctl",
        *plan.manager_flags,
        "--no-ask-password",
        "--no-pager",
        "reset-failed" if reset else "stop",
        name,
    ]


def start_properties(plan, role, now):
    """Only immutable approved plan commands; no request-selected property/PID."""
    check(plan.gpu_managed and not plan.diagnostic and role in {"anchor", "timer"})
    if role == "anchor":
        remaining = usec(plan.target.binding.deadline) - usec(now)
        check(remaining > 0)
        return (
            plan.service,
            [
                ("Type", "s", "exec"),
                ("KillMode", "s", "control-group"),
                ("KillSignal", "i", 9),
                ("SendSIGKILL", "b", True),
                ("TimeoutStopUSec", "t", 1_000_000),
                ("Restart", "s", "no"),
                ("Delegate", "b", True),
                ("Slice", "s", plan.parent_unit),
                ("StandardOutput", "s", "null"),
                ("StandardError", "s", "null"),
                ("RuntimeMaxUSec", "t", remaining),
                ("ExecStart", "a(sasb)", [["/usr/bin/env", plan.anchor_command, False]]),
            ],
            [],
        )
    helper = [
        ("Type", "s", "oneshot"),
        ("RemainAfterExit", "b", True),
        ("TimeoutStartUSec", "t", 5_000_000),
        ("Restart", "s", "no"),
        ("StandardOutput", "s", "null"),
        ("StandardError", "s", "null"),
        ("ExecStart", "a(sasb)", [["/usr/bin/env", plan.stop_command, False]]),
    ]
    # Timer Unit is a readback property, not a transient setter. The SAME
    # literal basename supplies systemd's implicit original helper dependency.
    check(plan.timer.removesuffix(".timer") == plan.stop_service.removesuffix(".service"))
    return (
        plan.timer,
        [
            ("AccuracyUSec", "t", 1),
            ("RandomizedDelayUSec", "t", 0),
            ("Persistent", "b", True),
            ("RemainAfterElapse", "b", True),
            ("WakeSystem", "b", True),
            # Setter a(ss) is deliberately NOT the readback a(sst).
            ("TimersCalendar", "a(ss)", [["OnCalendar", plan.calendar]]),
        ],
        [[plan.stop_service, helper]],
    )


class PrivateDeadlineUnits:
    def __init__(self, installer):
        from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller

        check(type(installer) is SystemdDeadlineInstaller)
        check(installer._kernel_types() is not None and installer.plan.gpu_managed)
        manager = installer.reader.run
        check(type(manager) is PrivateSystemdManager and installer.run is manager)
        manager._current()
        check(not manager.host and type(manager.bus) is _Bus)
        check(manager.bus is manager.original_bus)
        self.installer, self.manager, self.bus = installer, manager, manager.bus
        self.plan, self.reader, self.authority = (
            installer.plan,
            installer.reader,
            installer.authority,
        )
        self.pin = (self.plan.sha256, manager.policy, manager.controller, manager.worker)
        self.dispatched, self.stopped = set(), set()
        self.watch: HostJobWatch | None = None

    def _check(self, lease):
        from gpu_platform_agent.runtime_dispatch_journal import _Lease

        check(type(lease) is _Lease and lease.authority is self.authority)
        lease.check()
        check(lease.target.sha256 == self.plan.target.sha256)
        check(self.authority.gpu_deadline_writer is self.authority.gpu_deadline_writer_pin is self)
        check(self.installer.private_units is self.installer.private_units_pin is self)
        check(self.installer.authority is self.authority and self.installer.reader is self.reader)
        check(self.installer.plan is self.plan and self.reader.plan is self.plan)
        check(self.reader.run is self.installer.run is self.manager)
        check(self.manager.plan is self.plan)
        check(
            self.pin
            == (self.plan.sha256, self.manager.policy, self.manager.controller, self.manager.worker)
        )
        check(self.bus is self.manager.bus is self.manager.original_bus)
        if self.watch is not None:
            check(self.bus.job_watch is self.watch and self.watch.bus is self.bus)
            check(not self.watch.closed)
        check(self.manager.owner_pid == os.getpid())
        self.manager._current()

    def dispatch(self, lease, role, command, *, commands_at=None, reset=False):
        """Only a live original Dispatch winner; repeated lease current/identity.

        Caller supplies no callback/job/unit/properties. Stop/reset are limited
        to the retained ORIGINAL invocation, even with a different cleanup actor.
        """
        from gpu_platform_agent.systemd_host_jobs import HostJobWatch, value

        check(type(reset) is bool and role in contract.UNIT_ROLES)
        admission = commands_at is not None
        operation = "deadline-" + (role if admission else "stop-" + role)
        step = operation + (":reset" if reset else "")
        check(lease.operation == operation and (not admission or role != "helper" and not reset))
        check(self.manager.owner_pid == os.getpid())  # Never wait on an inherited manager lock.
        with self.manager.lock:
            self._check(lease)
            policy = self.authority.current_reader

            def current():
                self._check(lease)
                check(self.authority.current_reader is policy)
                now = self.installer._current(lease, admission=admission, lower=commands_at)
                self._check(lease)
                check(self.authority.current_reader is policy)
                return now

            now = current()
            entry = self.installer._entry(operation)
            check(entry is not None and entry["exit_code"] is None and step not in self.dispatched)
            if admission:
                expected = self.plan.commands(commands_at)[role == "timer"]
                check(command == expected and entry["command_sha256"] == digest(expected))
                check(not self.authority.gpu_recovery_only)
                name, _, _ = start_properties(self.plan, role, now)
                pin = None
            else:
                expected = {
                    "stop": stop_command(self.plan, role),
                    "reset_failed_only_if_same_original_invocation_and_failed": stop_command(
                        self.plan, role, reset=True
                    ),
                }
                check(entry["command_sha256"] == digest(expected))
                check(command == stop_command(self.plan, role, reset=reset))
                owner = self.installer._entry("deadline-" + role)
                check(owner is not None and role in owner["invocations"])
                name, pin = command[-1], owner["invocations"][role]
                check(self.reader.identity(name) == pin)
                current()

            if reset:
                check(operation in self.stopped)
                path = self.reader._path(name)
                check(self.reader._get(path, "Unit", "ActiveState", "s") == "failed")
                current()
                check(self.reader.identity(name) == pin)
                current()
                self.dispatched.add(step)
                raw = self.bus.call(
                    BASE, IFACE + "Manager", "ResetFailedUnit", [name], "", variant=False
                )
                current()
                return raw

            check(getattr(self.bus, "job_watch", None) is None)
            watch = HostJobWatch(self.bus, name)  # Match + Subscribe BEFORE the effect.
            self.bus.job_watch = self.watch = watch
            try:
                now = current()  # Subscribe may have been slow or revoked authority.
                check(self.bus.job_watch is watch and watch.bus is self.bus and watch.unit == name)
                if admission:
                    arguments = list(start_properties(self.plan, role, now))
                    method = "StartTransientUnit"
                else:
                    check(self.reader.identity(name) == pin)
                    current()
                    arguments, method = [name, "fail"], "StopUnit"
                self.dispatched.add(step)  # Deny-only after any ambiguous RPC result.
                raw = self.bus.call(BASE, IFACE + "Manager", method, arguments, "o", variant=False)
                job = _job_path(raw)
                current()
                result = watch.result(job, timeout=5, current=current)
                value(name, result)
                check(result["job"] == job and result["result"] == "done")
                current()
                if not admission:
                    self.stopped.add(operation)
                return canonical(result)  # IO only; existing installer owns receipt/Unknown.
            finally:
                watch.close()
                if self.bus.job_watch is watch:
                    self.bus.job_watch = None
                self.watch = None
