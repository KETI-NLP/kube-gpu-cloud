"""CPU/GPU native State/current composition in the original dispatch custody.

Only the original successful Create captures a PID. Restore uses signed original
raw, not fresh State as a new genesis. Current permission/source/independent OS
enforcement STILL come from the mandatory original privileged reader. Neither
State, root UID, cgroup match nor signed history supplies those rights.
"""

import ctypes
import os
import select
import threading
from dataclasses import asdict, dataclass

from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_gpu_process as gpu_contract
from gpu_platform_evidence import runtime_sandbox_process as contract

from gpu_platform_agent.oci_deadline import bounded_read, start_ticks
from gpu_platform_agent.runtime_sandbox_execution import (
    CurrentSandboxRuntime,
    SandboxExecutionTarget,
)
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.scoped_runc import _CREATE_COMPLETION, ScopedRunc, opened
from gpu_platform_agent.scoped_runtime_guard import (
    CurrentRuntime,
    RuntimeState,
    RuntimeTarget,
    validate_current,
)


class SandboxProcessError(ValueError):
    def __init__(self):
        super().__init__("OriginalSandboxProcessRejected")


def check(value):
    if not value:
        raise SandboxProcessError()


def read_cgroup(fd):
    return CgroupIdentity.read(fd)


@dataclass(frozen=True)
class NativeProcessIdentity:
    """Kernel incarnation only; exec/reparent are NOT part of this authority-free pin.

    No executable hash is invented or adopted from State. Image/OCI approval is
    separate. This works with runc's anonymous executable and normal init exec.
    Namespace positions: mount, PID, user, network, IPC, UTS, cgroup.
    """

    pid: int
    start_ticks: int
    boot_id: str
    uid: int
    gid: int
    cgroup: str
    namespaces: tuple[tuple[int, int], ...]

    @classmethod
    def inspect_kernel(cls, pid):
        try:
            check(type(pid) is int and 1 < pid < 2**31)
            boot = bounded_read("/proc/sys/kernel/random/boot_id").decode("ascii").strip()
            before = bounded_read(f"/proc/{pid}/stat")
            ticks = start_ticks(before, pid)
            check(before.rpartition(b") ")[2].split()[0] not in {b"Z", b"X", b"x"})
            status = {}
            for line in bounded_read(f"/proc/{pid}/status").splitlines():
                key, _, raw = line.partition(b":")
                if key in {b"Uid", b"Gid", b"Tgid"}:
                    check(key not in status)
                    status[key] = tuple(int(v) for v in raw.split())
            check(status[b"Tgid"] == (pid,))
            check(all(len(status[n]) == 4 and len(set(status[n])) == 1 for n in (b"Uid", b"Gid")))
            group = bounded_read(f"/proc/{pid}/cgroup")
            check(group.startswith(b"0::/") and group.endswith(b"\n") and group.count(b"\n") == 1)
            namespaces = tuple(
                (s.st_dev, s.st_ino)
                for s in (
                    os.stat(f"/proc/{pid}/ns/{n}")
                    for n in ("mnt", "pid", "user", "net", "ipc", "uts", "cgroup")
                )
            )
            check(start_ticks(bounded_read(f"/proc/{pid}/stat"), pid) == ticks)
            check(bounded_read(f"/proc/{pid}/cgroup") == group)
            check(bounded_read("/proc/sys/kernel/random/boot_id").decode("ascii").strip() == boot)
            return cls(
                pid,
                ticks,
                boot,
                status[b"Uid"][0],
                status[b"Gid"][0],
                group[3:-1].decode("ascii"),
                namespaces,
            )
        except Exception:
            raise SandboxProcessError() from None


@dataclass(frozen=True, repr=False)
class SandboxProcessSnapshot:
    target_sha256: str
    custody_sha256: str
    process: NativeProcessIdentity
    cgroup: CgroupIdentity

    def __post_init__(self):
        check(type(self.process) is NativeProcessIdentity and type(self.cgroup) is CgroupIdentity)
        _snapshot_contract(type(self)).snapshot(self.record())

    def record(self):
        value = asdict(self)
        value["process"]["namespaces"] = [list(p) for p in self.process.namespaces]
        return {"profile": _snapshot_contract(type(self)).PROFILE, **value}

    @classmethod
    def from_record(cls, value):
        try:
            _snapshot_contract(cls).snapshot(value)
            process = dict(value["process"])
            process["namespaces"] = tuple(tuple(p) for p in process["namespaces"])
            return cls(
                value["target_sha256"],
                value["custody_sha256"],
                NativeProcessIdentity(**process),
                CgroupIdentity(**value["cgroup"]),
            )
        except Exception:
            raise SandboxProcessError() from None


@dataclass(frozen=True, repr=False)
class GPUProcessSnapshot(SandboxProcessSnapshot):
    """Same kernel identity fields, separately typed signed GPU record."""


def _snapshot_contract(kind):
    check(kind in {SandboxProcessSnapshot, GPUProcessSnapshot})
    return gpu_contract if kind is GPUProcessSnapshot else contract


def _process_policy(native):
    """Closed native target selection, never a caller-supplied PID/provider."""
    check(type(native) is ScopedRunc)
    if type(native.target) is SandboxExecutionTarget:
        return (
            SandboxProcessSnapshot,
            CurrentSandboxRuntime,
            "sandbox_native_reader",
            "sandbox_process",
            "SandboxProcess",
        )
    check(type(native.target) is RuntimeTarget and native.sandbox_spec is None)
    return GPUProcessSnapshot, CurrentRuntime, "gpu_native_reader", "gpu_process", "GPUProcess"


def _process_group(native):
    if type(native.target) is SandboxExecutionTarget:
        parent = native.sandbox_spec.deadline_parent_group or "/gpu-platform"
        return parent + "/pause-" + native.target.container_id
    from gpu_platform_agent.oci_deadline import OCIDeadline

    check(type(native.target) is RuntimeTarget and type(native.oci_deadline) is OCIDeadline)
    check(native.oci_deadline.plan.target.sha256 == native.target.sha256)
    return native.oci_deadline.group


class _InitHandle:
    """Same PID object through runc init exec/reparent, NOT executable approval.

    PID/start/boot/UID/GID/cgroup/namespaces remain exact. Exec and parent can
    legitimately change on Start; OCI/image approval remains the native guard's
    separate responsibility, not an authority inferred from this handle.
    """

    def __init__(self, original):
        self.fd = None
        try:
            check(type(original) is NativeProcessIdentity)
            self.original, self.owner_pid = original, os.getpid()
            self.pin = original, self.owner_pid
            func = ctypes.CDLL(None, use_errno=True).pidfd_open
            func.argtypes, func.restype = [ctypes.c_int, ctypes.c_uint], ctypes.c_int
            fd = func(original.pid, 0)
            check(fd >= 0)
            self.fd = fd
            os.set_inheritable(fd, False)
            s = os.fstat(fd)
            self.fd_identity = s.st_dev, s.st_ino, s.st_mode
            self.inspect()
        except Exception:
            self.close()
            raise SandboxProcessError() from None

    def inspect(self):
        try:
            check(self.fd is not None and self.owner_pid == os.getpid())
            check(self.pin == (self.original, self.owner_pid))
            assert self.fd is not None
            s = os.fstat(self.fd)
            check((s.st_dev, s.st_ino, s.st_mode) == self.fd_identity)
            poll = select.poll()
            poll.register(self.fd, select.POLLIN)
            check(not poll.poll(0))
            rows = bounded_read(f"/proc/self/fdinfo/{self.fd}").splitlines()
            pids = [row.split(b":", 1)[1].strip() for row in rows if row.startswith(b"Pid:")]
            check(pids == [str(self.original.pid).encode()])
            check(NativeProcessIdentity.inspect_kernel(self.original.pid) == self.original)
            check(not poll.poll(0))
            return self.original
        except Exception:
            raise SandboxProcessError() from None

    def observe_state(self):
        """Diagnostic Live/Exited from this ORIGINAL open pidfd only.

        Positive exit is not GPU release, fence, permission or native End.
        Inspection/404/permission errors NEVER become an Exited observation.
        Start and all existing authority consumers still require inspect().
        """
        try:
            check(self.fd is not None and self.owner_pid == os.getpid())
            check(self.pin == (self.original, self.owner_pid))
            assert self.fd is not None
            s = os.fstat(self.fd)
            check((s.st_dev, s.st_ino, s.st_mode) == self.fd_identity)
            poll = select.poll()
            poll.register(self.fd, select.POLLIN)
            events = poll.poll(0)
            if not events:
                self.inspect()
                return "Live"
            check(len(events) == 1 and events[0][0] == self.fd)
            flags = events[0][1]
            check(flags & select.POLLIN and not flags & ~(select.POLLIN | select.POLLHUP))
            rows = bounded_read(f"/proc/self/fdinfo/{self.fd}").splitlines()
            pids = [row.split(b":", 1)[1].strip() for row in rows if row.startswith(b"Pid:")]
            check(pids in ([str(self.original.pid).encode()], [b"-1"]))
            s = os.fstat(self.fd)
            check((s.st_dev, s.st_ino, s.st_mode) == self.fd_identity)
            check(poll.poll(0) == events)
            return "Exited"
        except Exception:
            raise SandboxProcessError() from None

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class SandboxProcessCustody:
    def __init__(self, original, native):
        self.process = self.group = None
        try:
            check(type(original) is _process_policy(native)[0])
            check(original.target_sha256 == native.target.sha256)
            check(original.custody_sha256 == native.custody_sha256)
            check(original.process.cgroup == _process_group(native))
            if type(native.target) is RuntimeTarget:
                check(
                    (original.process.uid, original.process.gid)
                    == (native.target.binding.run_as_user, native.target.binding.run_as_group)
                )
            check(original.process.boot_id == native.target.scope.boot_id)
            self.original, self.owner_pid = original, os.getpid()
            self.pin = original, self.owner_pid
            self.process = _InitHandle(original.process)
            self.group = CgroupHandle(original.process.cgroup, original.cgroup)
            self.handles_pin = self.process, self.group
            self.inspect()
        except Exception:
            self.close()
            raise SandboxProcessError() from None

    def inspect(self, state=None):
        check((self.original, self.owner_pid) == self.pin and self.owner_pid == os.getpid())
        check(self.process is not None and self.group is not None)
        assert self.process is not None and self.group is not None
        if state is not None:
            check(type(state) is RuntimeState and state.status in {"created", "running"})
            check(state.pid == self.original.process.pid)
        self.process.inspect()
        self.group.inspect()
        self.process.inspect()

    def observe_state(self):
        """Original pidfd state with the SAME still-held cgroup; diagnostic only.

        This does not restore custody, infer exit from failed live inspection,
        or permit Start. A deleted/replaced cgroup is not an Exited positive.
        """
        try:
            check((self.original, self.owner_pid) == self.pin and self.owner_pid == os.getpid())
            check(type(self.process) is _InitHandle and type(self.group) is CgroupHandle)
            check(self.process is self.handles_pin[0] and self.group is self.handles_pin[1])
            assert self.process is not None and self.group is not None
            check(self.process.original == self.original.process)
            check(self.group.original == self.original.cgroup)
            state = self.process.observe_state()
            check(state in {"Live", "Exited"})
            self.group.inspect()
            check(self.process.observe_state() == state)
            return state
        except Exception:
            raise SandboxProcessError() from None

    def close(self):
        for name in ("process", "group"):
            held = getattr(self, name)
            if held is not None:
                held.close()
                setattr(self, name, None)


class OriginalNativeCurrentReader:
    """Fresh State inside the SAME lease, with nonrecursive State permissions.

    Installed before the existing central AND wrapper. Nested State reads use
    the original privileged reader; they do not recursively ask State for its
    own permission. Known/Owned cleanup never needs a live process/new source.
    """

    def __init__(self, authority, native, *, clock):
        from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority

        check(type(authority) is RuntimeDispatchAuthority and type(native) is ScopedRunc)
        check(native.authority is authority)
        policy = _process_policy(native)
        _process_group(native)
        check(callable(clock) and callable(authority.current_reader))
        check(type(authority.current_reader) is not OriginalNativeCurrentReader)
        check(authority.sandbox_native_reader is None and authority.gpu_native_reader is None)
        self.authority, self.native, self.clock = authority, native, clock
        self.original_reader = authority.current_reader
        self.owner_pid, self.closed = os.getpid(), False
        self.frame = threading.local()
        self.custody = None
        self.pin = (
            authority,
            native,
            clock,
            self.original_reader,
            self.owner_pid,
            native.custody_sha256,
        )
        setattr(authority, policy[2], self)
        authority.current_reader = self

    def _check(self):
        check(not self.closed and self.owner_pid == os.getpid())
        check(
            self.pin
            == (
                self.authority,
                self.native,
                self.clock,
                self.original_reader,
                self.owner_pid,
                self.native.custody_sha256,
            )
        )
        check(
            getattr(self.authority, _process_policy(self.native)[2]) is self
            and self.native.authority is self.authority
        )

    def _held(self, raw):
        if self.custody is None:
            self.custody = SandboxProcessCustody(
                _process_policy(self.native)[0].from_record(raw), self.native
            )
        check(self.custody.original.record() == raw)
        return self.custody

    def __call__(self, target, operation):
        with self.authority.lease(target, operation):
            return self._current(target, operation)

    def _base(self, target, operation):
        check(not getattr(self.frame, "base_active", False))
        self.frame.base_active = True
        try:
            current = self.original_reader(target, operation)
        finally:
            self.frame.base_active = False
        check(type(current) is _process_policy(self.native)[1])
        validate_current(current, target, launch=False, now=self.clock())
        return current

    def _observation_capture(self):
        from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
        from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle

        self._check()
        check(type(self.native.target) is RuntimeTarget)
        issuer = self.authority.gpu_allocation_issuer
        check(type(issuer) is OriginalGPUAllocationIssuer)
        capture = issuer.driver_lifecycle
        check(type(capture) is OriginalTargetDriverLifecycle)
        check(capture.authority is self.authority and capture.node.handler.native is self.native)
        return capture

    def _current(self, target, operation):
        self._check()
        check(target.sha256 == self.native.target.sha256)
        # An unrelated or malicious reader recursion is rejected. Only the
        # exact internal State frame may return original current permissions.
        active = getattr(self.frame, "active", False)
        check(not active or operation == "state")
        current = self._base(target, operation)
        if operation not in {"create", "start"}:
            return current
        state = self.authority.journal.state()
        entry = state["operations"].get(operation)
        if entry is not None and entry["exit_code"] is not None:
            return current  # Known does not need source or a surviving process.
        raw = state.get(_process_policy(self.native)[3])
        if operation == "start":
            check(raw is not None)
        if raw is not None:
            if "task_window" in state.get("gpu_driver_process", {}):
                capture = self._observation_capture()
                check(
                    capture.rm_history is not None and capture.rm_history is capture.rm_history_pin
                )
                capture.rm_history.check_user_holder(self)
            held = self._held(raw)
            self.frame.active = True
            try:
                self.native.observe_state(on_state=held.inspect, clock=self.clock)
            finally:
                self.frame.active = False
            held.inspect()
            bound = (
                state["operations"].get("create", {}).get("process_observation_required") is True
            )
            if bound:
                self._observation_capture().check_process(self)
            # State IO must not carry stale privileged source/fence/rights.
            final = self._base(target, operation)
            held.inspect()
            if bound:
                self._observation_capture().check_process(self)
            return final
        return current  # Before original first Create there is no process to adopt.

    def after_create(self):
        self._check()
        check(self.native._create_completion.get() is _CREATE_COMPLETION)
        journal = self.authority.journal
        snapshot, _, _, key, kind = _process_policy(self.native)
        entry = journal.state()["operations"].get("create", {})
        check(entry.get("process_identity_required") is True and entry["exit_code"] is None)
        check(journal.state().get(key) is None and self.custody is None)
        captured = []

        def capture(state):
            check(
                state.status == "created" and state.container_id == self.native.target.container_id
            )
            process = NativeProcessIdentity.inspect_kernel(state.pid)
            check(process.cgroup == _process_group(self.native))
            group_path = "/sys/fs/cgroup" + process.cgroup
            with opened(group_path, directory=True) as fd:
                group = read_cgroup(fd)
            original = snapshot(
                self.native.target.sha256, self.native.custody_sha256, process, group
            )
            held = SandboxProcessCustody(original, self.native)
            self.custody = held  # Own handles even if State postcheck/publication fails.
            held.inspect(state)
            captured.append(original)

        self.native.observe_state(on_state=capture, clock=self.clock)
        check(len(captured) == 1)
        self.__call__(self.native.target, "state")
        assert self.custody is not None
        self.custody.inspect()
        raw = captured[0].record()
        journal.append(kind, dispatch.process_record_id(journal.binding, raw), raw)
        check(journal.state().get(key) == raw)
        if entry.get("process_observation_required") is True:
            self._observation_capture().bind_process(self)

    def close(self):
        if self.custody is not None:
            self.custody.close()
            self.custody = None
        self.closed = True


# Existing CPU callers retain the same concrete implementation and record bytes.
SandboxNativeCurrentReader = OriginalNativeCurrentReader
