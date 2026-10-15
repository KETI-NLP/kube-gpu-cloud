"""TEST OS and bytecode fixtures, never GPU return/settlement authority."""

import os
import stat
import struct
import threading
from io import StringIO
from types import SimpleNamespace

import pytest
import test_runtime_uvm_lifecycle_probe as uvm_tests
from gpu_platform_agent import runtime_rm_root_lifecycle_probe as m


@pytest.fixture
def vm(monkeypatch):
    monkeypatch.setattr(uvm_tests.m, "_instructions", m._instructions)
    return uvm_tests.VM()


def create(vm):
    vm.event("create-entry", target=0x5000, output=m.OBJECT_BYTES)
    vm.event("create-return")


def test_unique_successful_root_block_freed_on_another_thread(vm):
    create(vm)
    assert vm.get(0x2000) == 0 and vm.get(0x2008) == 0x6000
    vm.event("destroy-entry", pid=99, tid=100)
    vm.event("destroy-return", pid=99, tid=100)
    assert vm.counts == [1, 1, 1, 1, 0, 99 << 32 | 100] and not vm.threads


@pytest.mark.parametrize("size", [0, 1, 623, 625, 4096, 2**32 - 1])
def test_other_size_allocations_are_not_root_candidates(vm, size):
    vm.event("create-entry", target=0x5000, output=size)
    vm.event("create-return")
    assert vm.counts == [0] * 6 and not vm.threads
    create(vm)
    assert vm.counts[:5] == [1, 1, 0, 0, 0]


@pytest.mark.parametrize("pid,tid", [(41, 42), (42, 41), (42, 42)])
def test_foreign_matching_size_alloc_cannot_select(vm, pid, tid):
    vm.event("create-entry", target=0x5000, output=624, pid=pid, tid=tid)
    vm.event("create-return", pid=pid, tid=tid)
    assert vm.counts == [0] * 6


def test_nested_foreign_size_return_cannot_consume_selected_outer(vm):
    vm.event("create-entry", target=0x5000, output=624)
    vm.event("create-entry", target=0x7000, output=4096)
    vm.event("create-return", status=17, output=0x7000)
    assert vm.counts[:5] == [1, 0, 0, 0, 0]
    vm.event("create-return")
    assert vm.counts[:5] == [1, 1, 0, 0, 0] and not vm.threads


@pytest.mark.parametrize(
    "fault",
    ["full", "read_error", "status", "null-output", "null-block", "second", "nested", "overflow"],
)
def test_ambiguous_failed_or_missing_allocation_is_latched(vm, fault):
    if fault in {"full", "read_error"}:
        setattr(vm, fault, True)
    if fault == "null-block":
        vm.put(0x5000, 0)
    vm.event("create-entry", target=0 if fault == "null-output" else 0x5000, output=624)
    if fault == "nested":
        vm.event("create-entry", target=0x7000, output=624)
    if fault == "overflow":
        for _ in range(8):
            vm.event("create-entry", target=0x7000, output=4096)
    vm.event("create-return", status=1 if fault == "status" else 0)
    if fault == "second":
        create(vm)
    assert vm.counts[4] > 0


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_missing_hook_never_completes(vm, missing):
    for event in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if event != missing:
            vm.event(
                event,
                target=0x5000 if event == "create-entry" else 0x6000,
                output=624 if event == "create-entry" else 0x5000,
            )
    assert vm.counts[:5] != [1, 1, 1, 1, 0]


def test_nested_free_and_pointer_reuse_are_not_false_completion(vm):
    create(vm)
    vm.event("destroy-entry", tid=42)
    vm.event("destroy-entry", tid=42, target=0x7000)
    vm.event("destroy-return", tid=42)
    assert vm.counts[3] == 0
    vm.event("destroy-return", tid=42)
    assert vm.counts[:5] == [1, 1, 1, 1, 0]
    vm.event("destroy-entry", tid=42)
    assert vm.counts[4] > 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("pid", True),
        ("pid", 0),
        ("pid", 2**31),
        ("state_fd", -1),
        ("threads_fd", True),
        ("kind", "anything"),
    ],
)
def test_closed_bytecode_arguments(field, value):
    args = dict(state_fd=17, threads_fd=18, pid=41, kind="create-entry")
    args[field] = value
    with pytest.raises(ValueError):
        m._instructions(**args)


def native_backend(monkeypatch, **kwargs):
    monkeypatch.setattr(uvm_tests.m, "_UVMTrace", m._RootTrace)
    monkeypatch.setattr(uvm_tests.m, "CREATE", m._RootTrace.CREATE_FUNCTION)
    monkeypatch.setattr(uvm_tests.m, "DESTROY", m._RootTrace.DESTROY_FUNCTION)
    trace, state = uvm_tests.native_backend(monkeypatch, **kwargs)

    class Path(uvm_tests.m.Path):
        def open(self):
            return StringIO(
                ""
                if state["fault"] == "notrace"
                else "os_alloc_mem [nvidia]\nos_free_mem [nvidia]\n"
            )

    monkeypatch.setattr(uvm_tests.m, "Path", Path)
    return trace, state


def test_native_root_link_scope_and_single_use_restart_refusal(monkeypatch):
    trace, state = native_backend(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert len(trace.fds) == 14 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()
    assert len(state["closed"]) == 14


@pytest.mark.parametrize("fail_at", range(1, 28))
def test_root_partial_hook_setup_closes_only_owned_FDs(monkeypatch, fail_at):
    trace, state = native_backend(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["probe-miss", "recursion", "cookie", "foreign-prog", "notrace"])
def test_root_wrong_link_or_missed_callback_fails_closed(monkeypatch, fault):
    trace, state = native_backend(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.fixture
def profile(monkeypatch):
    state = dict(closed=[], fault=None, reads=0)
    content = b"TEST exact module bytes"
    import hashlib

    monkeypatch.setattr(m, "MODULE_SHA256", hashlib.sha256(content).hexdigest())

    def info():
        state["reads"] += 1
        return SimpleNamespace(
            st_mode=stat.S_IFREG | (0o666 if state["fault"] == "mode" else 0o644),
            st_uid=1 if state["fault"] == "uid" else 0,
            st_size=0 if state["fault"] == "size" else len(content),
            st_dev=1,
            st_ino=state["reads"] if state["fault"] == "inode" else 2,
            st_mtime_ns=3,
        )

    def pread(fd, size, offset):
        assert fd == 123
        if state["fault"] == "read":
            raise OSError("TEST read failed")
        return (
            b""
            if state["fault"] == "short"
            else (b"bad" if state["fault"] == "sha" else content[offset : offset + min(5, size)])
        )

    def opening(path, flags):
        assert path == "/lib/modules/" + m.KERNEL + "/kernel/nvidia-580-open/nvidia.ko"
        assert flags == os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
        return 123

    monkeypatch.setattr(
        m,
        "os",
        SimpleNamespace(
            uname=lambda: SimpleNamespace(release=m.KERNEL),
            O_RDONLY=os.O_RDONLY,
            O_NOFOLLOW=os.O_NOFOLLOW,
            O_CLOEXEC=os.O_CLOEXEC,
            open=opening,
            fstat=lambda _: info(),
            pread=pread,
            close=state["closed"].append,
        ),
    )

    class Path:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            return "bad" if state["fault"] == "srcversion" else m.SRCVERSION

        def read_bytes(self):
            return (
                b"bad"
                if state["fault"] == "build-id"
                else struct.pack("=III", 4, 20, 3) + b"GNU\0" + bytes.fromhex(m.BUILD_ID)
            )

    monkeypatch.setattr(m, "Path", Path)
    return state


def test_exact_compiled_and_loaded_profile(profile):
    value = m._compiled_profile(lambda: None)
    assert value["object_bytes"] == 624 and profile["closed"] == [123]


@pytest.mark.parametrize(
    "fault", ["mode", "uid", "size", "inode", "read", "short", "sha", "srcversion", "build-id"]
)
def test_profile_drift_and_partial_read_always_close(profile, fault):
    profile["fault"] = fault
    with pytest.raises((ValueError, OSError)):
        m._compiled_profile(lambda: None)
    assert profile["closed"] == [123]


@pytest.fixture
def backend(monkeypatch):
    state = dict(closed=0, opened=0, allocated=0, trace_closed=0, fault=None, current=0, states=0)
    creator = threading.get_native_id()

    def current():
        state["current"] += 1
        if state["fault"] == "permission" and state["allocated"]:
            raise ValueError("TEST authority revoked")

    monkeypatch.setattr(m, "_context", lambda *_, **__: (current, os.getpid(), creator))
    monkeypatch.setattr(m, "_compiled_profile", lambda _: {"TEST": True})
    monkeypatch.setattr(m, "_loaded_profile", lambda cb: cb())

    def opening(path, flags):
        assert path == "/dev/nvidiactl" and flags == os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC
        state["opened"] += 1
        return 123

    def closing(fd):
        assert fd == 123
        state["closed"] += 1
        if state["fault"] == "close":
            raise OSError("TEST close uncertain")

    def affinity(*_):
        if state["fault"] == "affinity":
            raise OSError("TEST affinity failed")

    monkeypatch.setattr(
        m,
        "os",
        SimpleNamespace(
            O_RDWR=os.O_RDWR,
            O_NOFOLLOW=os.O_NOFOLLOW,
            O_CLOEXEC=os.O_CLOEXEC,
            open=opening,
            close=closing,
            fstat=lambda _: SimpleNamespace(
                st_uid=0,
                st_mode=stat.S_IFCHR,
                st_rdev=os.makedev(195, 0 if state["fault"] == "device" else 255),
            ),
            major=os.major,
            minor=os.minor,
            sched_setaffinity=affinity,
            sched_getaffinity=lambda _: {19},
        ),
    )

    class Session:
        def __init__(self, fd, cb):
            assert fd == 123

        def alloc(self, parent, handle, cls, payload):
            assert (parent, handle, cls) == (0, 0, 0x41) and isinstance(payload, m.Root)
            state["allocated"] += 1
            self.root = 12
            if state["fault"] == "allocate":
                raise ValueError("TEST alloc failed")

    monkeypatch.setattr(m, "_Session", Session)

    class Trace:
        def __init__(self, cb):
            self.cpus, self.closed, self.baseline_coverage = (0, 19), False, []

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.closed = True
            state["trace_closed"] += 1

        def coverage(self):
            return ["TEST gap"] if state["fault"] == "coverage" else []

        def state(self):
            state["states"] += 1
            done = (
                state["closed"]
                and state["fault"] != "timeout"
                and (state["fault"] != "delayed" or state["states"] >= 4)
            )
            return dict(
                created_entries=2 if state["fault"] == "ambiguous" else 1,
                created_returns=1,
                destroy_entries=int(done),
                destroy_returns=int(done),
                errors=int(state["fault"] == "counter"),
                selected_object_captured=True,
                destroy_on_other_thread=bool(done),
            )

    monkeypatch.setattr(m, "_RootTrace", Trace)
    ticks = iter(range(1000))
    monkeypatch.setattr(
        m, "time", SimpleNamespace(monotonic=lambda: next(ticks), sleep=lambda _: None)
    )
    return state


@pytest.mark.parametrize("delayed", [False, True])
def test_positive_free_not_close_is_required_and_no_authority(backend, delayed):
    if delayed:
        backend["fault"] = "delayed"
    result = m.probe(boot_id="TEST", current=lambda: None)
    assert (
        backend["allocated"]
        == backend["opened"]
        == backend["closed"]
        == backend["trace_closed"]
        == 1
    )
    assert result["root_class_block_free_observed"] and result["own_trace_fds_closed"]
    assert all(
        result[key] is False
        for key in (
            "all_target_RM_clients_enumerated",
            "actual_kernel_deferred_branch_exercised",
            "GPU_registered_or_program_executed",
            "original_user_allocation_or_S1_or_central_acceptance",
            "physical_or_release_or_settlement_authority",
        )
    )
    from gpu_platform_evidence.runtime_gpu_driver import inventory

    with pytest.raises(ValueError):
        inventory(result)


@pytest.mark.parametrize(
    "fault",
    [
        "device",
        "allocate",
        "permission",
        "close",
        "affinity",
        "coverage",
        "counter",
        "ambiguous",
        "timeout",
    ],
)
def test_failure_or_missing_free_never_retries_owned_close(backend, fault):
    backend["fault"] = fault
    with pytest.raises((ValueError, OSError)):
        m.probe(boot_id="TEST", current=lambda: None)
    assert backend["closed"] == backend["opened"] == 1


@pytest.mark.parametrize("mode", ["before", "after", "late", "timeout"])
def test_start_interruption_late_worker_and_wait_timeout_single_consume(monkeypatch, backend, mode):
    late = []

    class Thread:
        def __init__(self, *, target, name):
            self.target = target

        def start(self):
            if mode in {"after", "timeout"}:
                self.target()
            if mode == "late":
                late.append(self.target)
            if mode != "timeout":
                raise RuntimeError("TEST start interrupted")

        def join(self, _):
            pass

        def is_alive(self):
            return True

    monkeypatch.setattr(m.threading, "Thread", Thread)
    with pytest.raises((ValueError, RuntimeError)):
        m.probe(boot_id="TEST", current=lambda: None)
    for cb in late:
        cb()
    assert backend["opened"] == backend["closed"] == 1
