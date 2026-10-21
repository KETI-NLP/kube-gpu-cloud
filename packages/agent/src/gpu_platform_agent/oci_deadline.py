"""OCI cgroup binding + pinned live process reads, never allocation authority.

The installed provider must separately approve the entire spec/image/hooks and
serialize ownership, source/head, fence and all generations. This narrow gate
cannot supply any of those facts or convert a missing PID/cgroup into release.
"""

import ctypes
import hashlib
import os
import re
import select
from dataclasses import dataclass, replace

from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.scoped_runc import file_bytes, path_parts
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import DeadlinePlan, local_boot, target_boot


class OCIError(ValueError):
    def __init__(self):
        super().__init__("OCIDeadlineRejected")


def check(value):
    if not value:
        raise OCIError()


@dataclass(frozen=True)
class OCIDeadline:
    plan: DeadlinePlan
    parent_group: str

    def __post_init__(self):
        check(type(self.plan) is DeadlinePlan)
        object.__setattr__(self, "plan", replace(self.plan))
        path_parts(self.parent_group)
        check(
            len(self.parent_group) <= 4096 and self.parent_group.endswith("/" + self.plan.service)
        )
        if type(self.plan.target) is SandboxExecutionTarget or self.plan.gpu_managed:
            check(self.parent_group == self.plan.anchor_group)

    @property
    def group(self):
        kind = "/pause-" if type(self.plan.target) is SandboxExecutionTarget else "/container-"
        return self.parent_group + kind + self.plan.target.container_id

    def spec(self, raw):
        try:
            check(type(raw) is bytes and 0 < len(raw) <= 1024 * 1024)
            check(hashlib.sha256(raw).hexdigest() == self.plan.target.spec_sha256)
            body = decode_json(raw, "OCI deadline spec")
            check(type(body) is dict and type(body.get("linux")) is dict)
            check(body["linux"].get("cgroupsPath") == self.group)
            return {
                "spec_sha256": self.plan.target.spec_sha256,
                "cgroup_binding_matches": True,
                "allocation_authority_verified": False,
                "independent_deadline_verified": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }
        except Exception:
            raise OCIError() from None


def bounded_read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        raw = bytearray()
        while len(raw) <= 65536:
            part = os.read(fd, min(4096, 65537 - len(raw)))
            if not part:
                break
            raw.extend(part)
        check(len(raw) <= 65536)
        return bytes(raw)
    finally:
        os.close(fd)


def pids(raw):
    check(type(raw) is bytes and len(raw) <= 65536 and (not raw or raw.endswith(b"\n")))
    rows = raw.splitlines()
    check(len(rows) <= 1024 and all(re.fullmatch(rb"[1-9][0-9]{0,9}", r) for r in rows))
    values = [int(r) for r in rows]
    check(all(0 < n < 2**31 for n in values))
    # Kernel enumeration can legitimately repeat a PID during migration.
    return sorted(set(values))


def members(scope, *, read=bounded_read):
    """A bounded snapshot, not an empty/all-generation physical return proof.

    Threaded leaf cgroup.procs is not readable. Enumerate its domain root and
    filter by each process' exact proc cgroup instead of interpreting EOPNOTSUPP
    as absence. Split/moving threads require the provider's additional gate.
    """
    try:
        check(type(scope) is OCIDeadline)
        parent, leaf = "/sys/fs/cgroup" + scope.parent_group, "/sys/fs/cgroup" + scope.group
        kind = read(leaf + "/cgroup.type")
        if kind == b"threaded\n":
            check(read(parent + "/cgroup.type") == b"domain threaded\n")
            candidates = pids(read(parent + "/cgroup.procs"))
        else:
            check(kind == b"domain\n")
            candidates = pids(read(leaf + "/cgroup.procs"))
        result = []
        expected = ("0::" + scope.group + "\n").encode()
        for pid in candidates:
            current = read(f"/proc/{pid}/cgroup")
            if kind == b"threaded\n" and current != expected:
                continue
            check(current == expected)
            result.append(pid)
        check(read(leaf + "/cgroup.type") == kind)
        return result
    except Exception:
        raise OCIError() from None


def _start_ticks(raw, expected_pid):
    check(type(raw) is bytes and len(raw) <= 65536)
    prefix, separator, tail = raw.rpartition(b") ")
    check(separator and prefix.startswith(str(expected_pid).encode() + b" ("))
    fields = tail.split()
    check(len(fields) >= 20 and re.fullmatch(rb"[0-9]+", fields[19]))
    value = int(fields[19])
    check(0 <= value < 2**64)
    return value, fields


def start_ticks(raw, expected_pid):
    value, _ = _start_ticks(raw, expected_pid)
    # Original host PID1 can start in clock tick zero (observed on ARM pilot).
    # Preserve that exact value, never use zero as a missing-identity sentinel.
    check(0 <= value < 2**64 and (value > 0 or expected_pid == 1))
    return value


def host_start_ticks(raw, expected_pid):
    """Read-only host census, NOT a relaxation of runtime process custody.

    Early boot kernel threads can also have tick zero. Preserve that exact
    value only with the SAME kernel stat's PF_KTHREAD flag. A kernel name,
    supplied role, parent PID or missing value is never a substitute.
    Generic creator/runtime identity readers retain start_ticks' old policy.
    """
    value, fields = _start_ticks(raw, expected_pid)
    if value == 0 and expected_pid != 1:
        check(re.fullmatch(rb"[0-9]+", fields[6]))
        flags = int(fields[6])
        check(0 <= flags < 2**32 and flags & 0x00200000)  # Linux PF_KTHREAD.
    return value


class ProcessPin:
    """Original kernel PID handle + boot/start ticks/executable + exact cgroup.

    Exiting the handle is a fact about this original CPU process, not GPU return
    or a future-launch fence. No fallback to a reusable numeric PID on errors.
    """

    def __init__(
        self,
        scope,
        pid,
        executable_sha256,
        *,
        read=bounded_read,
        boot=local_boot,
        open_pid=None,
        executable=None,
    ):
        self.fd = None
        try:
            check(type(scope) is OCIDeadline and type(pid) is int and 0 < pid < 2**31)
            check(
                type(executable_sha256) is str and re.fullmatch("[a-f0-9]{64}", executable_sha256)
            )
            self.scope, self.pid, self.sha256 = scope, pid, executable_sha256
            self.read, self.boot = read, boot
            self.executable = executable or self._exe
            self.ticks = start_ticks(read(f"/proc/{pid}/stat"), pid)
            if open_pid is None:
                func = ctypes.CDLL(None, use_errno=True).pidfd_open
                func.argtypes, func.restype = [ctypes.c_int, ctypes.c_uint], ctypes.c_int

                def open_pid(n):
                    return func(n, 0)

            fd = open_pid(pid)
            check(type(fd) is int and fd >= 0)
            self.fd = fd
            self.inspect()
        except Exception:
            self.close()
            raise OCIError() from None

    def _exe(self):
        # proc exe is an intentional kernel magic-link read, never a user path.
        fd = os.open(f"/proc/{self.pid}/exe", os.O_RDONLY | os.O_CLOEXEC)
        try:
            return hashlib.sha256(file_bytes(fd, 64 * 1024 * 1024, executable=True)).hexdigest()
        finally:
            os.close(fd)

    def exited(self):
        fd = self.fd
        if fd is None:
            raise OCIError()
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        events = poll.poll(0)
        check(all(flags & select.POLLIN for _, flags in events))
        return bool(events)

    def inspect(self):
        try:
            check(self.boot() == target_boot(self.scope.plan.target) and not self.exited())
            before = start_ticks(self.read(f"/proc/{self.pid}/stat"), self.pid)
            check(before == self.ticks)
            expected = ("0::" + self.scope.group + "\n").encode()
            check(self.read(f"/proc/{self.pid}/cgroup") == expected)
            check(self.executable() == self.sha256)
            check(self.read(f"/proc/{self.pid}/cgroup") == expected)
            check(start_ticks(self.read(f"/proc/{self.pid}/stat"), self.pid) == before)
            check(self.boot() == target_boot(self.scope.plan.target) and not self.exited())
            return {
                "pid": self.pid,
                "start_ticks": self.ticks,
                "executable_sha256": self.sha256,
                "process_identity_matches": True,
                "allocation_authority_verified": False,
                "independent_deadline_verified": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }
        except Exception:
            raise OCIError() from None

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
