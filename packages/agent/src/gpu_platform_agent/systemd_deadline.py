"""Absolute OS timer and cgroup deadline plan/readback, never a release fact.

Installation must use existing custody/intent/known-UID recovery; this module
does not start units, grant allocation, sign facts or update central accounting.
User-manager diagnostic plans cannot satisfy production deadline currentness.
"""

import hashlib
import os
import re
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import uuid

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.node_runtime import bounded_command
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.scoped_runc import file_bytes, opened, path_parts
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware
from gpu_platform_agent.strict_json import decode_json

DEST = "org.freedesktop.systemd1"
BASE = "/org/freedesktop/systemd1"
IFACE = DEST + "."
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def target_boot(target):
    return target.scope.boot_id


def sandbox_service(member, receipt_sha256, container_id, *, naming="receipt-v1"):
    """Allocate the original CPU unit name before OCI/policy hash exist.

    Full plan/custody still bind both hashes; never solve a hash fixed point or
    substitute a GPU allocation. This is naming only, not a deadline grant.
    """
    check(naming in {"receipt-v1", "original-cid-v1"})
    if naming == "original-cid-v1":
        from gpu_platform_evidence.node_observation import sha

        from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

        check(type(member) is SandboxMemberTarget)
        sha(container_id)
        # Store receipt includes the ORIGINAL OCI spec. It cannot be used in
        # that spec's unit name without requiring a cryptographic fixed point.
        # The full target/plan/journal STILL bind the final accepted receipt.
        return (
            "gp-sandbox-original-"
            + digest({"member": member.record(), "container_id": container_id, "naming": naming})
            + ".service"
        )
    return (
        "gp-sandbox-deadline-"
        + digest(
            {
                "member": member.record(),
                "receipt_sha256": receipt_sha256,
                "container_id": container_id,
            }
        )
        + ".service"
    )


class DeadlineError(ValueError):
    def __init__(self):
        super().__init__("SystemdDeadlineRejected")


def check(value):
    if not value:
        raise DeadlineError()


def usec(value):
    delta = aware(value) - EPOCH
    return (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds


def local_boot():
    fd = os.open("/proc/sys/kernel/random/boot_id", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        raw = os.read(fd, 65)
        check(len(raw) == 37 and raw.endswith(b"\n"))
        value = raw[:-1].decode("ascii")
        uuid(value)
        return value
    finally:
        os.close(fd)


@dataclass(frozen=True)
class DeadlinePlan:
    target: RuntimeTarget | SandboxExecutionTarget
    anchor_sha256: str
    anchor: str = "/usr/bin/sleep"
    diagnostic: bool = False
    gpu_managed: bool = False

    def __post_init__(self):
        check(
            type(self.target) in {RuntimeTarget, SandboxExecutionTarget}
            and type(self.diagnostic) is bool
        )
        check(type(self.target) is not SandboxExecutionTarget or not self.diagnostic)
        original = self.target
        detached: RuntimeTarget | SandboxExecutionTarget
        if isinstance(original, SandboxExecutionTarget):
            detached = original.detached()
        else:
            detached = replace(
                original,
                binding=WorkloadBinding.model_validate_json(original.binding.model_dump_json()),
            )
        object.__setattr__(self, "target", detached)
        check(type(self.anchor_sha256) is str and re.fullmatch("[a-f0-9]{64}", self.anchor_sha256))
        path_parts(self.anchor)
        check(self.diagnostic or self.anchor == "/usr/bin/sleep")
        check(type(self.gpu_managed) is bool)
        if self.gpu_managed:
            from gpu_platform_evidence.runtime_allocation import INTENT

            check(type(self.target) is RuntimeTarget and not self.diagnostic)
            assert isinstance(self.target, RuntimeTarget)
            check(self.target.allocation_binding_profile == INTENT)

    @property
    def sha256(self):
        return digest(
            {
                "target": self.target.sha256,
                "anchor": self.anchor,
                "anchor_sha256": self.anchor_sha256,
                "diagnostic": self.diagnostic,
                **({"gpu_managed": True} if self.gpu_managed else {}),
            }
        )

    @property
    def name(self):
        if type(self.target) is SandboxExecutionTarget:
            check(not self.diagnostic)
            return sandbox_service(
                self.target.member,
                self.target.receipt_sha256,
                self.target.container_id,
                naming=self.target.deadline_naming,
            ).removesuffix(".service")
        # The OCI spec contains this unit's cgroupsPath. Including spec_sha256
        # here would demand a cryptographic fixed point. The full plan/custody
        # still binds the spec; the resource name must be allocated first.
        resource = {
            name: aware(getattr(self.target, name)).isoformat()
            if name == "start_before"
            else getattr(self.target, name)
            for name in self.target.record()
            if name not in {"binding", "spec_sha256"}
        }
        resource["binding"] = self.target.binding.model_dump(mode="json")
        if self.gpu_managed:
            resource["gpu_managed"] = True
        return "gp-deadline-" + digest({"resource": resource, "diagnostic": self.diagnostic})

    @property
    def anchor_group(self):
        if self.gpu_managed:
            from gpu_platform_agent.runtime_gpu_slice import managed_parent

            return managed_parent(self.target.scope) + "/" + self.service
        return "/system.slice/" + self.service

    @property
    def parent_unit(self):
        check(self.gpu_managed and not self.diagnostic)
        return self.anchor_group.split("/")[-2]

    @property
    def service(self):
        return self.name + ".service"

    @property
    def stop_service(self):
        return self.name + "-stop.service"

    @property
    def timer(self):
        return self.name + "-stop.timer"

    @property
    def manager_flags(self):
        return ["--user"] if self.diagnostic else ["--system"]

    @property
    def address(self):
        return (
            "unix:path=/run/user/" + str(os.getuid()) + "/bus"
            if self.diagnostic
            else "unix:path=/run/dbus/system_bus_socket"
        )

    @property
    def calendar(self):
        return aware(self.target.binding.deadline).strftime("%Y-%m-%d %H:%M:%S.%f UTC")

    @property
    def anchor_command(self):
        return [
            "/usr/bin/env",
            "-i",
            "PATH=/usr/bin:/bin",
            "LANG=C",
            self.anchor,
            *(["infinity"] if self.anchor == "/usr/bin/sleep" else []),
        ]

    @property
    def stop_command(self):
        return [
            "/usr/bin/env",
            "-i",
            "PATH=/usr/bin:/bin",
            "LANG=C",
            *(
                [
                    f"XDG_RUNTIME_DIR=/run/user/{os.getuid()}",
                    f"DBUS_SESSION_BUS_ADDRESS={self.address}",
                ]
                if self.diagnostic
                else []
            ),
            "/usr/bin/systemctl",
            *self.manager_flags,
            "--no-ask-password",
            "--no-pager",
            "stop",
            self.service,
        ]

    def commands(self, now):
        """Fixed argv for an existing installer, not permission or a live grant."""
        check(self.target.binding.issued_at <= aware(now) < self.target.start_before)
        with opened(self.anchor, directory=False) as fd:
            check(
                hashlib.sha256(file_bytes(fd, 64 * 1024 * 1024, executable=True)).hexdigest()
                == self.anchor_sha256
            )
        remaining = usec(self.target.binding.deadline) - usec(now)
        check(0 < remaining < 2**63)
        common = ["/usr/bin/systemd-run", *self.manager_flags, "--quiet"]
        anchor = [
            *common,
            "--unit=" + self.service,
            "--property=Type=exec",
            "--property=KillMode=control-group",
            "--property=KillSignal=SIGKILL",
            "--property=SendSIGKILL=yes",
            "--property=TimeoutStopSec=1s",
            "--property=Restart=no",
            "--property=Delegate=yes",
            *(["--property=Slice=" + self.anchor_group.split("/")[-2]] if self.gpu_managed else []),
            "--property=StandardOutput=null",
            "--property=StandardError=null",
            f"--property=RuntimeMaxSec={remaining}us",
            "--",
            *self.anchor_command,
        ]
        timer = [
            *common,
            "--unit=" + self.stop_service,
            "--on-calendar=" + self.calendar,
            "--timer-property=AccuracySec=1us",
            "--timer-property=RandomizedDelaySec=0",
            "--timer-property=Persistent=yes",
            "--timer-property=RemainAfterElapse=yes",
            "--timer-property=WakeSystem=" + ("no" if self.diagnostic else "yes"),
            "--property=Type=oneshot",
            "--property=RemainAfterExit=yes",
            "--property=TimeoutStartSec=5s",
            "--property=StandardOutput=null",
            "--property=StandardError=null",
            "--",
            *self.stop_command,
        ]
        return anchor, timer


def typed(raw, signature):
    check(type(raw) is bytes and len(raw) <= 65536)
    try:
        value = decode_json(raw, "systemd deadline transport")
    except ProtocolError:
        raise DeadlineError() from None
    check(type(value) is dict and set(value) == {"type", "data"} and value["type"] == signature)
    data = value["data"]
    if signature == "s":
        check(type(data) is str and len(data) <= 4096)
    elif signature in {"t", "u", "i"}:
        lower, upper = {"t": (0, 2**64), "u": (0, 2**32), "i": (-(2**31), 2**31)}[signature]
        check(type(data) is int and lower <= data < upper)
    elif signature == "b":
        check(type(data) is bool)
    elif signature == "ay":
        check(
            type(data) is list
            and len(data) == 16
            and all(type(n) is int and 0 <= n <= 255 for n in data)
        )
    elif signature == "o":
        check(
            type(data) is list
            and len(data) == 1
            and type(data[0]) is str
            and re.fullmatch(r"/org/freedesktop/systemd1/unit/[a-zA-Z0-9_]+", data[0])
        )
    elif signature in {"a(sst)", "a(sasbttttuii)"}:
        check(type(data) is list and 0 < len(data) <= 4)
        for row in data:
            if signature == "a(sst)":
                check(
                    type(row) is list
                    and len(row) == 3
                    and all(type(v) is str and len(v) <= 4096 for v in row[:2])
                    and type(row[2]) is int
                    and 0 <= row[2] < 2**64
                )
            else:
                check(
                    type(row) is list
                    and len(row) == 10
                    and type(row[0]) is str
                    and len(row[0]) <= 4096
                    and type(row[1]) is list
                    and 0 < len(row[1]) <= 32
                    and all(type(v) is str and len(v) <= 4096 for v in row[1])
                    and type(row[2]) is bool
                    and all(type(v) is int and 0 <= v < 2**64 for v in row[3:7])
                    and type(row[7]) is int
                    and 0 <= row[7] < 2**32
                    and all(type(v) is int and -(2**31) <= v < 2**31 for v in row[8:])
                )
    else:
        check(False)
    return data


class SystemdDeadlineReader:
    def __init__(self, plan, *, run=bounded_command, boot=local_boot):
        check(type(plan) is DeadlinePlan)
        self.plan, self.run, self.boot = plan, run, boot
        self.args = ["/usr/bin/busctl", "--address=" + plan.address, "--json=short", "--timeout=5s"]

    def _path(self, name):
        return typed(
            self.run([*self.args, "call", DEST, BASE, IFACE + "Manager", "GetUnit", "s", name]), "o"
        )[0]

    def _get(self, path, interface, name, signature):
        return typed(
            self.run([*self.args, "get-property", DEST, path, IFACE + interface, name]), signature
        )

    def identity(self, name):
        names = {self.plan.service, self.plan.stop_service, self.plan.timer}
        if self.plan.gpu_managed:
            names.add(self.plan.parent_unit)
        check(name in names)
        try:
            path = self._path(name)
            check(self._get(path, "Unit", "Id", "s") == name)
            invocation = self._get(path, "Unit", "InvocationID", "ay")
            check(any(invocation))
            return bytes(invocation).hex()
        except Exception:
            raise DeadlineError() from None

    def gpu_parent_current(self, expected_invocation):
        """Exact managed parent metadata, never installation provenance/custody.

        A trusted caller may supply its retained original invocation. inspect()
        instead compares a sample across one readback; that cannot establish an
        original installation, creator placement, kernel enforcement or release.
        """
        try:
            plan = self.plan
            check(plan.gpu_managed and not plan.diagnostic)
            check(
                type(expected_invocation) is str
                and re.fullmatch("[a-f0-9]{32}", expected_invocation)
                and expected_invocation != "0" * 32
            )
            check(self.boot() == target_boot(plan.target))
            check(self.identity(plan.parent_unit) == expected_invocation)
            path = self._path(plan.parent_unit)
            group = plan.anchor_group.rsplit("/", 1)[0]
            for _ in range(2):
                check(self._get(path, "Unit", "ActiveState", "s") == "active")
                check(self._get(path, "Unit", "SubState", "s") == "active")
                check(self._get(path, "Slice", "ControlGroup", "s") == group)
            check(self.identity(plan.parent_unit) == expected_invocation)
            check(self.boot() == target_boot(plan.target))
            return {
                "contract": "gpu-platform-systemd-gpu-parent-readback/v1",
                "plan_sha256": plan.sha256,
                "target_sha256": plan.target.sha256,
                "boot_id": target_boot(plan.target),
                "unit": plan.parent_unit,
                "invocation": expected_invocation,
                "cgroup": group,
                "native_metadata_matches": True,
                "installation_provenance_verified": False,
                "creator_placement_verified": False,
                "allocation_authority_verified": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }
        except Exception:
            raise DeadlineError() from None

    def anchor_process(self, expected_service):
        """Exact CPU or explicitly managed GPU PID/group read, never a grant."""
        try:
            plan = self.plan
            check(
                (
                    type(plan.target) is SandboxExecutionTarget
                    or type(plan.target) is RuntimeTarget
                    and plan.gpu_managed
                )
                and not plan.diagnostic
            )
            check(self.boot() == target_boot(plan.target))
            check(self.identity(plan.service) == expected_service)
            path = self._path(plan.service)
            pid = self._get(path, "Service", "MainPID", "u")
            group = self._get(path, "Service", "ControlGroup", "s")
            check(type(pid) is int and 0 < pid < 2**31)
            check(group == plan.anchor_group)
            check(self._get(path, "Service", "MainPID", "u") == pid)
            check(self._get(path, "Service", "ControlGroup", "s") == group)
            check(self.identity(plan.service) == expected_service)
            check(self.boot() == target_boot(plan.target))
            return {"pid": pid, "cgroup": group, "boot_id": target_boot(plan.target)}
        except Exception:
            raise DeadlineError() from None

    def inspect(self, expected_service, expected_timer, *, now):
        """Read native metadata twice; do not infer return from absent units."""
        try:
            plan = self.plan
            check(self.boot() == target_boot(plan.target))
            with opened(plan.anchor, directory=False) as fd:
                check(
                    hashlib.sha256(file_bytes(fd, 64 * 1024 * 1024, executable=True)).hexdigest()
                    == plan.anchor_sha256
                )
            check(
                self.identity(plan.service) == expected_service
                and self.identity(plan.timer) == expected_timer
            )
            parent = None
            if plan.gpu_managed:
                parent = self.gpu_parent_current(self.identity(plan.parent_unit))
            root, timer, stop = (
                self._path(plan.service),
                self._path(plan.timer),
                self._path(plan.stop_service),
            )
            get = self._get
            check(get(root, "Unit", "ActiveState", "s") == "active")
            check(get(root, "Unit", "SubState", "s") == "running")
            check(get(root, "Service", "KillMode", "s") == "control-group")
            check(get(root, "Service", "KillSignal", "i") == 9)
            check(get(root, "Service", "SendSIGKILL", "b") is True)
            check(get(root, "Service", "Restart", "s") == "no")
            check(get(root, "Service", "Type", "s") == "exec")
            check(get(root, "Service", "Delegate", "b") is True)
            check(0 < get(root, "Service", "TimeoutStopUSec", "t") <= 1000000)
            check(
                0
                < get(root, "Service", "RuntimeMaxUSec", "t")
                <= usec(plan.target.binding.deadline) - usec(plan.target.binding.issued_at)
            )
            group = get(root, "Service", "ControlGroup", "s")
            check(
                type(group) is str and group.startswith("/") and group.endswith("/" + plan.service)
            )
            path_parts("/sys/fs/cgroup" + group)
            if type(plan.target) is SandboxExecutionTarget or plan.gpu_managed:
                check(group == plan.anchor_group)
            if plan.gpu_managed:
                check(get(root, "Service", "Slice", "s") == plan.parent_unit)
            check(get(root, "Service", "MainPID", "u") > 0)
            anchor = get(root, "Service", "ExecStart", "a(sasbttttuii)")
            check(
                len(anchor) == 1
                and len(anchor[0]) == 10
                and anchor[0][0] == "/usr/bin/env"
                and anchor[0][1] == plan.anchor_command
                and anchor[0][2] is False
            )
            check(get(timer, "Unit", "ActiveState", "s") == "active")
            check(get(timer, "Unit", "SubState", "s") == "waiting")
            check(get(timer, "Timer", "Unit", "s") == plan.stop_service)
            check(get(timer, "Timer", "AccuracyUSec", "t") == 1)
            check(get(timer, "Timer", "RandomizedDelayUSec", "t") == 0)
            check(get(timer, "Timer", "Persistent", "b") is True)
            wake = get(timer, "Timer", "WakeSystem", "b")
            check(wake is (not plan.diagnostic))
            deadline = usec(plan.target.binding.deadline)
            check(get(timer, "Timer", "NextElapseUSecRealtime", "t") == deadline)
            calendars = get(timer, "Timer", "TimersCalendar", "a(sst)")
            check(
                len(calendars) == 1
                and len(calendars[0]) == 3
                and calendars[0][0] == "OnCalendar"
                and type(calendars[0][1]) is str
                and type(calendars[0][2]) is int
                and calendars[0][2] == deadline
            )
            expression = calendars[0][1]
            check(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d{1,6})? UTC", expression))
            check(usec(datetime.fromisoformat(expression[:-4]).replace(tzinfo=UTC)) == deadline)
            command = get(stop, "Service", "ExecStart", "a(sasbttttuii)")
            check(
                len(command) == 1
                and len(command[0]) == 10
                and command[0][0] == "/usr/bin/env"
                and command[0][1] == plan.stop_command
                and command[0][2] is False
            )
            check(usec(plan.target.binding.issued_at) <= usec(now) < deadline)
            check(get(stop, "Service", "Type", "s") == "oneshot")
            check(get(stop, "Service", "Restart", "s") == "no")
            check(get(stop, "Service", "RemainAfterExit", "b") is True)
            check(0 < get(stop, "Service", "TimeoutStartUSec", "t") <= 5000000)
            check(
                self.identity(plan.service) == expected_service
                and self.identity(plan.timer) == expected_timer
            )
            check(self.boot() == target_boot(plan.target))
            if parent is not None:
                check(self.gpu_parent_current(parent["invocation"]) == parent)
            with opened(plan.anchor, directory=False) as fd:
                check(
                    hashlib.sha256(file_bytes(fd, 64 * 1024 * 1024, executable=True)).hexdigest()
                    == plan.anchor_sha256
                )
            return {
                "contract": "gpu-platform-systemd-deadline-readback/v1",
                "plan_sha256": plan.sha256,
                "target_sha256": plan.target.sha256,
                "deadline_us": deadline,
                "service_invocation": expected_service,
                "timer_invocation": expected_timer,
                "native_metadata_matches": True,
                "production_OS_timer_metadata_current": not plan.diagnostic and wake,
                "independent_deadline_verified": False,
                "allocation_authority_verified": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }
        except Exception:
            raise DeadlineError() from None
