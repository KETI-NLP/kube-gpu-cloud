"""TEST bytecode/OS fixtures never prove physical GPU return or perf completeness."""

import ctypes as c
import os
import stat
import struct
import threading
from io import StringIO
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_cleanup_probe as base
from gpu_platform_agent import runtime_uvm_lifecycle_probe as m


class VM:
    def __init__(self):
        self.mem, self.threads = {}, {}
        self.full = self.read_error = self.missing = False
        for i in range(8):
            self.put(0x2000 + 8 * i, 0)
        self.put(0x5000, 0x6000)

    def put(self, address, value, size=8):
        for i in range(size):
            self.mem[address + i] = (value >> (i * 8)) & 255

    def get(self, address, size=8):
        return sum(self.mem[address + i] << (i * 8) for i in range(size))

    @property
    def counts(self):
        return [self.get(0x2000 + 8 * i) for i in range(2, 8)]

    def event(self, kind, *, pid=41, tid=41, target=0x6000, status=0, output=0x5000):
        self.put(0x4000, status if kind == "create-return" else target)
        self.put(0x4008, output)
        raw = m._instructions(17, 18, 41, kind)
        regs = [0] * 11
        regs[1], regs[10] = 0x4000, 0x1000
        pc, steps, mask = 0, 0, 2**64 - 1
        while pc < len(raw) // 8:
            steps += 1
            assert steps < 256
            op, bits, off, imm = struct.unpack_from("=BBhi", raw, pc * 8)
            dst, src = bits & 15, bits >> 4
            pc += 1
            if op == 0x18:
                _, _, _, high = struct.unpack_from("=BBhi", raw, pc * 8)
                regs[dst] = (high & 0xFFFFFFFF) << 32 | imm & 0xFFFFFFFF
                pc += 1
            elif op == 0xBF:
                regs[dst] = regs[src]
            elif op == 0xB7:
                regs[dst] = imm & mask
            elif op == 0x07:
                regs[dst] = (regs[dst] + imm) & mask
            elif op in {0x62, 0x7A}:
                self.put(regs[dst] + off, imm & mask, 4 if op == 0x62 else 8)
            elif op in {0x79, 0x61}:
                regs[dst] = self.get(regs[src] + off, 8 if op == 0x79 else 4)
            elif op == 0x7B:
                self.put(regs[dst] + off, regs[src])
            elif op == 0xDB:
                assert regs[dst] == 0x2000 and off in {16, 24, 32, 40, 48}
                self.put(regs[dst] + off, (self.get(regs[dst] + off) + regs[src]) & mask)
            elif op in {0x05, 0x15, 0x55, 0x5D, 0x35}:
                jump = (
                    op == 0x05
                    or (op == 0x15 and regs[dst] == imm)
                    or (op == 0x55 and regs[dst] != imm)
                    or (op == 0x5D and regs[dst] != regs[src])
                    or (op == 0x35 and regs[dst] >= imm)
                )
                if jump:
                    pc += off
            elif op == 0x85:
                assert imm in {1, 2, 3, 14, 113}
                result = 0
                if imm == 14:
                    result = pid << 32 | tid
                elif imm == 1:
                    if regs[1] == 17:
                        assert self.get(regs[2], 4) == 0
                        result = 0 if self.missing else 0x2000
                    else:
                        assert regs[1] == 18
                        result = self.threads.get(self.get(regs[2]), 0)
                elif imm == 2:
                    assert regs[1] == 18 and regs[4] == 1
                    key = self.get(regs[2])
                    if self.full or key in self.threads:
                        result = -12
                    else:
                        address = 0x8000 + 8 * len(self.threads)
                        self.put(address, self.get(regs[3]))
                        self.threads[key] = address
                elif imm == 3:
                    assert regs[1] == 18
                    del self.threads[self.get(regs[2])]
                else:
                    assert regs[2] == 8 and regs[3] == output
                    if self.read_error:
                        result = -14
                    else:
                        self.put(regs[1], self.get(regs[3]))
                regs[0] = result & mask
                regs[1:6] = [0] * 5  # Linux helper caller-saved registers
            elif op == 0x95:
                assert regs[0] == 0
                return
            else:
                raise AssertionError(f"unexpected opcode {op}")
        raise AssertionError("missing exit")

    def create(self):
        self.event("create-entry")
        self.event("create-return")


def test_exact_created_object_destroyed_by_different_worker_thread():
    vm = VM()
    vm.create()
    assert vm.get(0x2000) == 0 and vm.get(0x2008) == 0x6000
    vm.event("destroy-entry", pid=99, tid=100)
    assert vm.counts[:5] == [1, 1, 1, 0, 0]
    vm.event("destroy-return", pid=99, tid=100)
    assert vm.counts == [1, 1, 1, 1, 0, 99 << 32 | 100]
    assert not vm.threads


@pytest.mark.parametrize("pid,tid", [(41, 42), (42, 41), (42, 42)])
def test_foreign_creation_cannot_select_object(pid, tid):
    vm = VM()
    vm.event("create-entry", pid=pid, tid=tid)
    vm.event("create-return", pid=pid, tid=tid)
    assert vm.counts == [0] * 6 and vm.get(0x2008) == 0


def test_unrelated_object_or_other_threads_return_cannot_complete_selected():
    vm = VM()
    vm.create()
    vm.event("destroy-entry", tid=42, target=0x7000)
    vm.event("destroy-return", tid=42)
    assert vm.counts[:5] == [1, 1, 0, 0, 0]
    vm.event("destroy-entry", tid=42)
    vm.event("destroy-return", tid=43)
    assert vm.counts[:5] == [1, 1, 1, 0, 0]
    vm.event("destroy-return", tid=42)
    assert vm.counts[:5] == [1, 1, 1, 1, 0]


def test_nested_foreign_return_does_not_finish_selected_outer():
    vm = VM()
    vm.create()
    vm.event("destroy-entry", tid=42)
    vm.event("destroy-entry", tid=42, target=0x7000)
    vm.event("destroy-return", tid=42)
    assert vm.counts[3] == 0
    vm.event("destroy-return", tid=42)
    assert vm.counts[:5] == [1, 1, 1, 1, 0]


@pytest.mark.parametrize(
    "fault",
    [
        "full",
        "read_error",
        "duplicate-create",
        "bad-status",
        "null-output",
        "null-object",
        "duplicate-destroy",
        "recursive-destroy",
        "depth-overflow",
    ],
)
def test_errors_latched_not_partial_success(fault):
    vm = VM()
    if fault in {"full", "read_error"}:
        setattr(vm, fault, True)
    if fault == "null-object":
        vm.put(0x5000, 0)
    vm.event("create-entry", output=0 if fault == "null-output" else 0x5000)
    if fault == "duplicate-create":
        vm.event("create-entry")
    vm.event("create-return", status=1 if fault == "bad-status" else 0)
    if fault == "recursive-destroy":
        vm.event("destroy-entry", tid=42)
    if fault == "depth-overflow":
        vm.event("destroy-entry", tid=42)
        for _ in range(8):
            vm.event("destroy-entry", tid=42, target=0x7000)
    vm.event("destroy-entry", tid=42)
    vm.event("destroy-return", tid=42)
    if fault == "duplicate-destroy":
        vm.event("destroy-entry", tid=42)
    assert vm.counts[4] > 0


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_missing_selected_callback_is_not_complete(missing):
    vm = VM()
    for event in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if event != missing:
            vm.event(event)
    assert vm.counts[:5] != [1, 1, 1, 1, 0]


def test_previous_or_reused_pointer_not_adopted_as_new_generation():
    vm = VM()
    vm.event("destroy-entry")
    vm.event("destroy-return")
    assert vm.counts[:5] == [0] * 5
    vm.create()
    vm.event("destroy-entry")
    vm.event("destroy-return")
    vm.event("destroy-entry")
    assert vm.counts[4] == 1


@pytest.mark.parametrize("value", ["", "0,0", "2-1", "0-64", "0,2-4096", "１", "0,", "0,1-2,1"])
def test_invalid_or_unbounded_CPU_set_rejected(monkeypatch, value):
    monkeypatch.setattr(m.Path, "read_text", lambda _: value)
    with pytest.raises(ValueError):
        m._cpus()


def test_CPU_set_is_exact_and_bounded(monkeypatch):
    monkeypatch.setattr(m.Path, "read_text", lambda _: "0-3,7,10-12\n")
    assert m._cpus() == (0, 1, 2, 3, 7, 10, 11, 12)


def native_backend(monkeypatch, *, fail_at=None, fault=None):
    state = dict(
        ops=[], closed=[], programs={}, links={}, events={}, fault=fault, cpu=(0, 19), calls=0
    )
    monkeypatch.setattr(m, "_cpus", lambda: state["cpu"])
    trace = m._UVMTrace(lambda: None)

    def operation(kind):
        state["ops"].append(kind)
        if len(state["ops"]) == fail_at:
            raise OSError("TEST syscall failed")

    def nextfd():
        state["calls"] += 1
        return 100 + state["calls"]

    class TestPath:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            return "config:0" if self.path.endswith("retprobe") else "8"

        def open(self):
            assert self.path == "/sys/kernel/tracing/available_filter_functions"
            return StringIO(
                "uvm_va_space_create [nvidia_uvm]\nuvm_va_space_destroy [nvidia_uvm]\n"
                if state["fault"] != "notrace"
                else ""
            )

    monkeypatch.setattr(m, "Path", TestPath)

    def bpf(command, raw):
        operation(("bpf", command))
        if command == 0:
            assert struct.unpack("=IIIII", raw) in {(2, 4, 64, 1, 0), (1, 8, 8, 64, 0)}
            return nextfd()
        if command == 5:
            assert struct.unpack_from("=I", raw)[0] == 2
            fd = nextfd()
            state["programs"][fd] = struct.pack("=Q", fd)
            return fd
        if command == 28:
            prog, event, attach, flags, cookie = struct.unpack("=IIIIQ", raw)
            assert (
                attach == 41
                and flags == 0
                and prog in state["programs"]
                and event in state["events"]
            )
            fd = nextfd()
            state["links"][fd] = (prog, state["events"][event], cookie)
            return fd
        if command == 1:
            _, _, _, ptr, _ = struct.unpack("=IIQQQ", raw)
            c.memmove(ptr, b"\0" * 64, 64)
            return 0
        assert command == 15
        fd, size, ptr = struct.unpack("=IIQ", raw)
        if fd in state["programs"]:
            assert size == 216
            data = bytearray(216)
            struct.pack_into("=II8s", data, 0, 2, fd, state["programs"][fd])
            struct.pack_into("=I", data, 48, os.getuid())
            struct.pack_into("=Q", data, 208, int(state["fault"] == "recursion"))
        else:
            assert size == 64
            nameptr = struct.unpack_from("=Q", c.string_at(ptr, 64), 24)[0]
            prog, (name, ret), cookie = state["links"][fd]
            c.memmove(nameptr, name + b"\0", len(name) + 1)
            data = bytearray(64)
            struct.pack_into("=III", data, 0, 7, fd, prog)
            struct.pack_into("=I", data, 16, 4 if ret else 3)
            struct.pack_into("=Q", data, 40, 0xFEEDEADBEEF)  # Must never escape coverage result.
            struct.pack_into("=Q", data, 48, int(state["fault"] == "probe-miss"))
            struct.pack_into("=Q", data, 56, cookie + int(state["fault"] == "cookie"))
            if state["fault"] == "foreign-prog":
                struct.pack_into("=I", data, 8, 999)
        c.memmove(ptr, bytes(data), size)
        return 0

    def syscall(*args):
        operation(("perf",))
        raw = c.string_at(args[1], 128)
        assert struct.unpack_from("=Q", raw, 40)[0] == 1
        name = c.string_at(struct.unpack_from("=Q", raw, 56)[0])
        ret = bool(struct.unpack_from("=Q", raw, 8)[0])
        if name == m.CREATE[:-1]:
            assert args[2].value == threading.get_native_id() and args[3].value == -1
        else:
            assert name == m.DESTROY[:-1] and args[2].value == -1 and args[3].value == 0
        fd = nextfd()
        state["events"][fd] = (name, ret)
        return fd

    def ioctl(fd, op, arg):
        assert fd in state["events"] and op in {0x2400, 0x2401}
        operation(("ioctl", fd, op))

    monkeypatch.setattr(trace, "_bpf", bpf)
    monkeypatch.setattr(trace, "libc", SimpleNamespace(syscall=syscall))
    monkeypatch.setattr(m.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(
        base, "os", SimpleNamespace(getpid=os.getpid, close=lambda fd: state["closed"].append(fd))
    )
    return trace, state


def test_one_global_event_per_hook_link_misses_and_owned_cleanup(monkeypatch):
    trace, state = native_backend(monkeypatch)
    with trace:
        coverage = trace.coverage()
        assert len(coverage) == 4 and "feed" not in repr(coverage).lower()
        assert all(
            row["kernel_probe_missed"] == row["BPF_recursion_missed"] == 0 for row in coverage
        )
    assert len(state["events"]) == 4 and len(trace.fds) == 14
    assert state["closed"] == list(reversed(trace.fds)) and trace.closed
    assert len(state["links"]) == 4


@pytest.mark.parametrize("fail_at", range(1, 28))
def test_partial_create_link_enable_and_info_failure_clean_all_owned_FDs(monkeypatch, fail_at):
    trace, state = native_backend(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert state["closed"] == list(reversed(trace.fds)) and trace.closed


@pytest.mark.parametrize("fault", ["probe-miss", "recursion", "cookie", "foreign-prog", "notrace"])
def test_gap_or_wrong_link_or_unsupported_function_never_becomes_coverage(monkeypatch, fault):
    trace, state = native_backend(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert state["closed"] == list(reversed(trace.fds)) and trace.closed


def test_CPU_drift_and_permission_loss_do_not_prevent_owned_cleanup(monkeypatch):
    trace, state = native_backend(monkeypatch)
    trace.__enter__()
    state["cpu"] = (0, 1, 19)
    with pytest.raises(ValueError):
        trace.state()
    trace.close()
    assert state["closed"] == list(reversed(trace.fds))


def test_extra_UVM_syscall_surface_closed_and_short_info_refused(monkeypatch):
    trace = m._UVMTrace.__new__(m._UVMTrace)
    trace.owner = (os.getpid(), threading.get_native_id())
    trace.closed = False
    trace.bpf_number = 321
    with pytest.raises(ValueError):
        trace._bpf(8, b"")

    def truncated(*args):
        c.memmove(args[2], struct.pack("=II", 123, 8), 8)
        return 0

    trace.libc = SimpleNamespace(syscall=truncated)
    with pytest.raises(ValueError):
        trace._bpf(15, struct.pack("=IIQ", 123, 64, 0))


@pytest.fixture
def probe_backend(monkeypatch):
    state = dict(
        opened=0,
        closed=0,
        initialized=0,
        trace_closed=0,
        fault=None,
        current=0,
        close_tids=[],
        coverage=0,
    )
    creator = threading.get_native_id()

    def original():
        state["current"] += 1
        if state["fault"] == "permission" and state["initialized"]:
            raise ValueError("TEST authority lost")

    monkeypatch.setattr(m, "_context", lambda *_, **__: (original, os.getpid(), creator))
    dev = SimpleNamespace(
        st_dev=1, st_ino=2, st_rdev=os.makedev(499, 0), st_mode=stat.S_IFCHR, st_uid=0
    )

    class TestPath:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            assert self.path == "/sys/module/nvidia_uvm/version"
            return "bad" if state["fault"] == "UVM-version" else "580.178.04"

        def open(self):
            assert self.path == "/proc/devices"
            return StringIO(
                "499 " + ("other" if state["fault"] == "driver-device" else "nvidia-uvm") + "\n"
            )

    monkeypatch.setattr(m, "Path", TestPath)

    def opening(path, flags):
        assert path == "/dev/nvidia-uvm" and flags == os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW
        state["opened"] += 1
        return 123

    def closing(fd):
        assert fd == 123
        state["closed"] += 1
        state["close_tids"].append(threading.get_native_id())
        if state["fault"] == "close":
            raise OSError("TEST close uncertain")

    def affinity(*_):
        if state["fault"] == "affinity":
            raise OSError("TEST affinity failed")

    monkeypatch.setattr(
        m,
        "os",
        SimpleNamespace(
            stat=lambda *_, **__: dev,
            getpid=os.getpid,
            stat_result=os.stat_result,
            fstat=lambda _: (
                dev
                if state["fault"] != "inode"
                else SimpleNamespace(st_dev=1, st_ino=3, st_rdev=dev.st_rdev)
            ),
            major=os.major,
            minor=os.minor,
            O_RDWR=os.O_RDWR,
            O_CLOEXEC=os.O_CLOEXEC,
            O_NOFOLLOW=os.O_NOFOLLOW,
            open=opening,
            close=closing,
            sched_setaffinity=affinity,
            sched_getaffinity=lambda _: {19},
        ),
    )

    def ioctl(fd, command, payload, mutate):
        assert fd == 123 and command == 0x30000001 and mutate is True
        assert struct.unpack("=QII", payload) == (0, 0xFFFFFFFF, 0)
        state["initialized"] += 1
        payload[:] = struct.pack("=QII", 0, int(state["fault"] == "ioctl-status"), 0)

    monkeypatch.setattr(m.fcntl, "ioctl", ioctl)

    class Trace:
        def __init__(self, current):
            self.current = current
            self.cpus = (0, 19)
            self.closed = False
            self.baseline_coverage = []

        def __enter__(self):
            self.current()
            return self

        def __exit__(self, *_):
            self.closed = True
            state["trace_closed"] += 1

        def coverage(self):
            state["coverage"] += 1
            if state["fault"] == "miss":
                raise ValueError("TEST missed callback")
            return []

        def state(self):
            self.current()
            return dict(
                created_entries=1,
                created_returns=1,
                destroy_entries=state["closed"],
                destroy_returns=state["closed"],
                errors=int(state["fault"] == "counter"),
                selected_object_captured=True,
                destroy_on_other_thread=bool(state["closed"])
                and state["close_tids"][-1] != creator,
            )

    monkeypatch.setattr(m, "_UVMTrace", Trace)
    return state


def test_real_local_close_thread_but_TEST_OS_never_physical_or_RM(probe_backend):
    state = probe_backend
    result = m.probe(boot_id="TEST", current=lambda: None)
    assert state["opened"] == state["closed"] == state["initialized"] == state["trace_closed"] == 1
    assert result["destroy_on_other_thread"] and result["own_trace_fds_closed"]
    assert result["probe_miss_accounting_complete"]
    assert result["physical_or_release_or_settlement_authority"] is False
    assert (
        result["RM_clients_covered"] is False
        and result["actual_kernel_deferred_path_exercised"] is False
    )
    from gpu_platform_evidence.runtime_gpu_driver import inventory

    with pytest.raises(ValueError):
        inventory(result)


@pytest.mark.parametrize(
    "fault",
    [
        "UVM-version",
        "driver-device",
        "inode",
        "ioctl-status",
        "permission",
        "close",
        "affinity",
        "miss",
        "counter",
    ],
)
def test_all_failure_paths_close_exact_owned_FD_once_and_no_false_success(probe_backend, fault):
    state = probe_backend
    state["fault"] = fault
    with pytest.raises((ValueError, OSError)):
        m.probe(boot_id="TEST", current=lambda: None)
    assert state["closed"] == state["opened"] and state["trace_closed"] == int(
        fault != "UVM-version"
    )


@pytest.mark.parametrize("mode", ["before-start", "after-start", "late-worker", "wait-timeout"])
def test_interrupted_start_and_late_worker_never_reclose_reused_FD(
    monkeypatch, probe_backend, mode
):
    state = probe_backend
    late = []

    class Thread:
        def __init__(self, *, target, name):
            self.target = target

        def start(self):
            if mode == "after-start":
                self.target()
            if mode == "late-worker":
                late.append(self.target)
            if mode != "wait-timeout":
                raise RuntimeError("TEST start interrupted")
            self.target()

        def join(self, _):
            pass

        def is_alive(self):
            return True

    monkeypatch.setattr(m.threading, "Thread", Thread)
    with pytest.raises((ValueError, RuntimeError)):
        m.probe(boot_id="TEST", current=lambda: None)
    for target in late:
        target()
    assert state["opened"] == state["closed"] == 1
