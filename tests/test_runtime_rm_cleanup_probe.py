"""Bytecode emulator/FD lifetime tests are NOT real kernel or GPU acceptance."""

import ctypes as c
import io
import os
import stat
import struct
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_cleanup_probe as m


def execute(raw, *, pid, tid, counters, present=True):
    regs = [0] * 11
    regs[10] = 1024
    pc, steps = 0, 0
    while pc < len(raw) // 8:
        steps += 1
        assert steps < 100
        op, bits, off, imm = struct.unpack_from("=BBhi", raw, pc * 8)
        dst, src = bits & 15, bits >> 4
        pc += 1
        if op == 0x18:
            _, _, _, high = struct.unpack_from("=BBhi", raw, pc * 8)
            regs[dst] = (high & 0xFFFFFFFF) << 32 | imm & 0xFFFFFFFF
            pc += 1
        elif op == 0x85:
            assert imm in {1, 14}  # In particular, no probe_read or write helper.
            if imm == 14:
                regs[0] = pid << 32 | tid
            else:
                assert regs[1] == 17 and regs[2] == 1020
                regs[0] = 2048 if present else 0
        elif op == 0x5D:
            if regs[dst] != regs[src]:
                pc += off
        elif op == 0x15:
            if regs[dst] == imm:
                pc += off
        elif op == 0x62:
            assert regs[dst] + off == 1020 and imm == 0
        elif op == 0xBF:
            regs[dst] = regs[src]
        elif op == 0x07:
            regs[dst] = (regs[dst] + imm) & (2**64 - 1)
        elif op == 0x79:
            assert regs[src] == 2048 and off in {0, 8, 16, 24}
            regs[dst] = counters[off // 8]
        elif op == 0x7B:
            assert regs[dst] == 2048 and off in {0, 8, 16, 24}
            counters[off // 8] = regs[src]
        elif op == 0xB7:
            regs[dst] = imm
        elif op == 0x95:
            assert regs[0] == 0
            return
        else:
            raise AssertionError(f"unexpected instruction {op}")
    raise AssertionError("missing exit")


@pytest.mark.parametrize("pid,tid", [(41, 41), (41, 42), (42, 41), (42, 42)])
def test_fixed_program_only_observes_original_main_thread(pid, tid):
    counts = [0] * 4
    for returning in (False, True):
        execute(m._instructions(17, 41, returning=returning), pid=pid, tid=tid, counters=counts)
    assert counts == ([1, 1, 0, 0] if pid == tid == 41 else [0] * 4)


@pytest.mark.parametrize(
    "events",
    [[], [False], [True], [False, False, True, True], [True, False], [False, True, False, True]],
)
def test_absent_lost_nested_reordered_or_repeated_callback_is_not_completion(events):
    counts = [0] * 4
    for event in events:
        execute(m._instructions(17, 41, returning=event), pid=41, tid=41, counters=counts)
    assert counts != [1, 1, 0, 0]


def test_array_missing_cannot_report_completion():
    counts = [0] * 4
    for event in (False, True):
        execute(
            m._instructions(17, 41, returning=event), pid=41, tid=41, counters=counts, present=False
        )
    assert counts == [0] * 4


@pytest.mark.parametrize(
    "map_fd,pid,ret",
    [
        (-1, 41, False),
        (True, 41, False),
        (2**31, 41, False),
        (17, 0, False),
        (17, True, False),
        (17, 2**31, False),
        (17, 41, 1),
    ],
)
def test_bytecode_inputs_closed(map_fd, pid, ret):
    with pytest.raises(ValueError, match="RMDestructorProbeRejected"):
        m._instructions(map_fd, pid, returning=ret)


def fake_trace(monkeypatch, *, fail_at=None, bad_baseline=False, current_fail=None):
    seen, next_fd, calls = [], 30, 0

    def current():
        nonlocal calls
        calls += 1
        if calls == current_fail:
            raise ValueError("current lost")

    trace = m._Trace(current)

    def bpf(command, raw):
        nonlocal next_fd
        seen.append(("bpf", command))
        if fail_at == len(seen):
            raise OSError("BPF denied")
        if command in {0, 5}:
            if command == 0:
                assert struct.unpack("=IIIII", raw) == (2, 4, 32, 1, 0)
            else:
                assert struct.unpack_from("=I", raw)[0] == 2
            next_fd += 1
            return next_fd
        assert command == 1
        _, _, _, ptr, _ = struct.unpack("=IIQQQ", raw)
        c.memmove(ptr, struct.pack("=QQQQ", int(bad_baseline), 0, 0, 0), 32)
        return 0

    def perf(*args):
        nonlocal next_fd
        seen.append(("perf",))
        if fail_at == len(seen):
            return -1
        attr = c.string_at(args[1], 128)
        assert struct.unpack_from("=II", attr) == (8, 128)
        assert struct.unpack_from("=Q", attr, 40)[0] == 1
        assert args[2].value == threading.get_native_id() and args[3].value == -1
        assert args[5].value == 8
        assert c.string_at(struct.unpack_from("=Q", attr, 56)[0]) == b"clientDestruct_IMPL"
        next_fd += 1
        return next_fd

    def ioctl(fd, op, arg):
        seen.append(("ioctl", fd, op, arg))
        if fail_at == len(seen):
            raise OSError("attach denied")

    monkeypatch.setattr(trace, "_bpf", bpf)
    monkeypatch.setattr(trace, "libc", SimpleNamespace(syscall=perf))
    monkeypatch.setattr(m.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(m.os, "close", lambda fd: seen.append(("close", fd)))
    monkeypatch.setattr(
        m.Path, "read_text", lambda path: "config:0\n" if path.name == "retprobe" else "8\n"
    )
    return trace, seen


def test_attach_return_first_close_entry_first_and_all_owned_fds(monkeypatch):
    trace, seen = fake_trace(monkeypatch)
    with trace:
        assert trace.counts() == (0, 0, 0, 0)
    enabled = [item[1] for item in seen if item[0] == "ioctl" and item[2] == 0x2400]
    disabled = [item[1] for item in seen if item[0] == "ioctl" and item[2] == 0x2401]
    assert disabled == list(reversed(enabled)) and len(enabled) == 2
    assert [item[1] for item in seen if item[0] == "close"] == list(reversed(trace.fds))
    assert len(trace.fds) == 5 and trace.closed
    before = len(seen)
    trace.close()
    assert len(seen) == before
    with pytest.raises(ValueError):
        trace.counts()


@pytest.mark.parametrize("fail_at", range(1, 11))
def test_partial_load_attach_failure_closes_every_already_owned_fd(monkeypatch, fail_at):
    trace, seen = fake_trace(monkeypatch, fail_at=fail_at)
    with pytest.raises((ValueError, OSError)):
        trace.__enter__()
    assert [item[1] for item in seen if item[0] == "close"] == list(reversed(trace.fds))
    assert trace.closed


@pytest.mark.parametrize("at", range(1, 7))
def test_current_loss_never_prevents_owned_cleanup(monkeypatch, at):
    trace, seen = fake_trace(monkeypatch, current_fail=at)
    with pytest.raises(ValueError, match="current lost"):
        trace.__enter__()
    assert [item[1] for item in seen if item[0] == "close"] == list(reversed(trace.fds))
    assert trace.closed


def test_nonzero_baseline_refuses_adoption(monkeypatch):
    trace, _ = fake_trace(monkeypatch, bad_baseline=True)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed


def test_close_attempts_every_fd_even_when_disable_and_close_fail(monkeypatch):
    trace, seen = fake_trace(monkeypatch)
    trace.__enter__()
    closed = []

    def fail_close(fd):
        closed.append(fd)
        raise OSError("closed uncertain")

    monkeypatch.setattr(m.os, "close", fail_close)
    monkeypatch.setattr(
        m.fcntl, "ioctl", lambda *_: (_ for _ in ()).throw(OSError("disable failed"))
    )
    with pytest.raises(ValueError):
        trace.close()
    assert closed == list(reversed(trace.fds)) and trace.closed


@pytest.mark.parametrize(
    "owner",
    [(os.getpid() + 1, threading.get_native_id()), (os.getpid(), threading.get_native_id() + 1)],
)
def test_fork_or_thread_adoption_rejected_before_close(monkeypatch, owner):
    trace, seen = fake_trace(monkeypatch)
    trace.owner = owner
    with pytest.raises(ValueError):
        trace.close()
    assert not seen


def test_no_arbitrary_BPF_command(monkeypatch):
    trace = m._Trace(lambda: None)
    with pytest.raises(ValueError):
        trace._bpf(8, b"")  # Existing device enforcement backend stays separate.


def test_unvalidated_profile_rejected_before_device_open(monkeypatch):
    monkeypatch.setattr(m.platform, "machine", lambda: "x86_64")
    with pytest.raises(ValueError):
        m.probe(boot_id="x" * 36, current=lambda: None)


@pytest.mark.parametrize("answer", [True, False, 0, {}, "current"])
def test_cached_current_result_refused_before_map_or_probe(monkeypatch, answer):
    trace, seen = fake_trace(monkeypatch)
    trace.current = lambda: answer
    with pytest.raises(ValueError):
        trace.__enter__()
    assert not seen and trace.closed


def test_reentry_does_not_adopt_or_close_live_trace(monkeypatch):
    trace, seen = fake_trace(monkeypatch)
    with trace:
        before = len(seen)
        with pytest.raises(ValueError):
            trace.__enter__()
        assert len(seen) == before and not trace.closed
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.fixture
def probe_backend(monkeypatch):
    state = dict(fault=None, opened=0, fd_closed=0, roots=0, freed=0, trace_closed=0, current=0)
    boot = "740756ad-e5bb-4547-8f43-85c3dba85604"
    monkeypatch.setattr(m.platform, "machine", lambda: "aarch64")
    monkeypatch.setattr(
        m, "capabilities", lambda **_: {"eligible_to_attempt": state["fault"] != "preflight"}
    )

    def opening(path, flags):
        assert path == "/dev/nvidiactl"
        assert flags == os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW
        state["opened"] += 1
        return 123

    def closing(fd):
        assert fd == 123
        state["fd_closed"] += 1

    def statfd(fd):
        assert fd == 123
        return SimpleNamespace(
            st_mode=stat.S_IFCHR,
            st_uid=1 if state["fault"] == "device_owner" else 0,
            st_rdev=os.makedev(195, 254 if state["fault"] == "device" else 255),
        )

    fake_os = SimpleNamespace(
        **{
            key: getattr(os, key)
            for key in ("getpid", "major", "minor", "O_RDWR", "O_CLOEXEC", "O_NOFOLLOW")
        },
        getuid=lambda: 1 if state["fault"] == "uid" else 0,
        geteuid=lambda: 0,
        getgid=lambda: 0,
        getegid=lambda: 0,
        stat=lambda path: SimpleNamespace(
            st_ino=1 if state["fault"] != "namespace" or path == "/proc/1/ns/pid" else 2
        ),
        fstat=statfd,
        open=opening,
        close=closing,
        getppid=os.getppid,
    )
    monkeypatch.setattr(m, "os", fake_os)

    class TestPath:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            if self.path.endswith("boot_id"):
                return "changed" if state["fault"] == "boot" else boot
            assert self.path == "/sys/module/nvidia/version"
            return "bad" if state["fault"] == "driver" else "580.178.04"

        def open(self):
            assert self.path == "/proc/kallsyms"
            fault = state["fault"]
            symbol = "123 t clientDestruct_IMPL [nvidia]\n"
            if fault == "duplicate_symbol":
                symbol *= 2
            elif fault == "foreign_module":
                symbol = symbol.replace("[nvidia]", "[foreign]")
            elif fault == "hidden_address":
                symbol = symbol.replace("123 ", "000 ")
            elif fault == "missing_symbol":
                symbol = "123 t unrelated\n"
            return io.StringIO(symbol)

    monkeypatch.setattr(m, "Path", TestPath)

    class TestSession:
        def __init__(self, fd, current):
            assert fd == 123
            self.current, self.root = current, 0

        def alloc(self, parent, new, kind, body):
            assert parent == new == 0 and kind == 0x41 and type(body) is m.Root
            self.current()
            self.root = 1234
            state["roots"] += 1

        def close(self):
            if self.root:
                state["freed"] += 1
                self.root = 0

    monkeypatch.setattr(m, "_Session", TestSession)

    class TestTrace:
        def __init__(self, current, *, control=False):
            self.current, self.closed = current, False
            self.libc = SimpleNamespace(
                syscall=lambda number: os.getppid() if number.value == 173 and control else -1
            )

        def __enter__(self):
            self.current()
            if state["fault"] == "attach":
                raise ValueError("TEST attach denied")
            return self

        def counts(self):
            self.current()
            return state.get("counts", (1, 1, 0, 0))

        def __exit__(self, *_):
            self.closed = True
            state["trace_closed"] += 1

    monkeypatch.setattr(m, "_Trace", TestTrace)

    def current():
        state["current"] += 1
        if state["fault"] == "current_after_alloc" and state["roots"]:
            raise ValueError("TEST current lost")

    return state, boot, current


def test_own_root_callback_diagnostic_never_becomes_physical_authority(probe_backend):
    state, boot, current = probe_backend
    result = m.probe(boot_id=boot, current=current)
    assert (
        state["opened"]
        == state["fd_closed"]
        == state["roots"]
        == state["freed"]
        == state["trace_closed"]
        == 1
    )
    assert result["entries"] == result["returns"] == 1
    assert result["metadata_root_freed"] and result["owned_trace_fds_closed"]
    assert result["physical_or_release_or_settlement_authority"] is False
    assert result["deferred_other_thread_coverage"] is False
    assert result["module_private_memory_read"] is False
    # Existing physical parser cannot consume this diagnostic shape.
    from gpu_platform_evidence.runtime_gpu_driver import inventory

    with pytest.raises(ValueError):
        inventory(result)


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "namespace",
        "boot",
        "driver",
        "duplicate_symbol",
        "foreign_module",
        "hidden_address",
        "missing_symbol",
    ],
)
def test_wrong_host_or_symbol_is_rejected_before_device_open(probe_backend, fault):
    state, boot, current = probe_backend
    state["fault"] = fault
    with pytest.raises(ValueError):
        m.probe(boot_id=boot, current=current)
    assert state["opened"] == state["roots"] == 0


@pytest.mark.parametrize("fault", ["device", "device_owner", "attach", "current_after_alloc"])
def test_original_root_and_fd_cleaned_after_late_failure(probe_backend, fault):
    state, boot, current = probe_backend
    state["fault"] = fault
    with pytest.raises(ValueError):
        m.probe(boot_id=boot, current=current)
    assert state["opened"] == state["fd_closed"] == 1
    assert state["roots"] == state["freed"]


@pytest.mark.parametrize("counts", [(0, 0, 0, 0), (1, 0, 1, 0), (2, 2, 0, 0), (1, 1, 0, 1)])
def test_missing_deferred_duplicate_or_invalid_callback_not_accepted(probe_backend, counts):
    state, boot, current = probe_backend
    state["counts"] = counts
    with pytest.raises(ValueError):
        m.probe(boot_id=boot, current=current)
    assert (
        state["opened"]
        == state["fd_closed"]
        == state["roots"]
        == state["freed"]
        == state["trace_closed"]
        == 1
    )


def test_next_probe_is_new_own_root_not_previous_allocation_adoption(probe_backend):
    state, boot, current = probe_backend
    m.probe(boot_id=boot, current=current)
    m.probe(boot_id=boot, current=current)
    assert (
        state["opened"]
        == state["fd_closed"]
        == state["roots"]
        == state["freed"]
        == state["trace_closed"]
        == 2
    )


def test_kernel_control_is_explicit_and_never_driver_callback(probe_backend):
    state, boot, current = probe_backend
    result = m.control_probe(boot_id=boot, current=current)
    assert result["entries"] == result["returns"] == 1
    assert result["NVIDIA_destructor_observed"] is False
    assert result["physical_or_release_or_settlement_authority"] is False
    assert state["opened"] == state["roots"] == 0 and state["trace_closed"] == 1


def test_kernel_control_success_never_fallback_for_driver_failure(probe_backend):
    state, boot, current = probe_backend
    m.control_probe(boot_id=boot, current=current)
    state["fault"] = "attach"
    with pytest.raises(ValueError):
        m.probe(boot_id=boot, current=current)
    assert state["roots"] == state["freed"] == 1


def test_notrace_preflight_denies_before_any_root_or_driver_open(probe_backend):
    state, boot, current = probe_backend
    state["fault"] = "preflight"
    with pytest.raises(ValueError, match="kernel_notrace_or_probe_policy"):
        m.probe(boot_id=boot, current=current)
    assert state["opened"] == state["roots"] == state["trace_closed"] == 0


@pytest.fixture
def eligibility_backend(monkeypatch):
    state = dict(
        dynamic=True,
        probes=True,
        events=True,
        allow_notrace=False,
        ftrace="",
        fault=None,
        current=0,
    )

    def current():
        state["current"] += 1
        if state["fault"] == "current":
            raise ValueError("current lost")

    monkeypatch.setattr(m, "_context", lambda *_, **__: (current, 41, 41))
    monkeypatch.setattr(
        m,
        "os",
        SimpleNamespace(
            uname=lambda: SimpleNamespace(release="TEST-kernel"),
            fstat=lambda _: SimpleNamespace(
                st_mode=stat.S_IFREG | (0o666 if state["fault"] == "writable" else 0o644),
                st_uid=1 if state["fault"] == "owner" else 0,
            ),
        ),
    )

    class Config(io.BytesIO):
        def fileno(self):
            return 91

    class TestPath:
        def __init__(self, path):
            self.path = path

        def open(self, mode="r"):
            if self.path == "/boot/config-TEST-kernel":
                assert mode == "rb"
                config = "\n".join(
                    key + "=y" if state[value] else "# " + key + " is not set"
                    for key, value in [
                        ("CONFIG_KPROBES", "probes"),
                        ("CONFIG_KPROBE_EVENTS", "events"),
                        ("CONFIG_DYNAMIC_FTRACE", "dynamic"),
                        ("CONFIG_KPROBE_EVENTS_ON_NOTRACE", "allow_notrace"),
                    ]
                )
                if state["fault"] == "duplicate_config":
                    config += "\nCONFIG_KPROBES=y"
                elif state["fault"] == "missing_config":
                    config = config.replace("CONFIG_KPROBES=y", "")
                elif state["fault"] == "oversize":
                    config += "\n# " + "x" * 1024 * 1024
                elif state["fault"] == "nul":
                    config += "\0"
                return Config(config.encode())
            assert self.path == "/sys/kernel/tracing/available_filter_functions" and mode == "r"
            if state["fault"] == "unreadable":
                raise PermissionError("TEST read denied")
            return io.StringIO(state["ftrace"])

    monkeypatch.setattr(m, "Path", TestPath)
    return state


@pytest.mark.parametrize(
    "key,value,eligible",
    [
        (None, None, False),
        ("ftrace", "clientDestruct_IMPL [nvidia]\n", True),
        ("allow_notrace", True, True),
        ("dynamic", False, True),
        ("probes", False, False),
        ("events", False, False),
    ],
)
def test_eligibility_is_explicit_notrace_policy_not_authority(
    eligibility_backend, key, value, eligible
):
    state = eligibility_backend
    if key:
        state[key] = value
    result = m.capabilities(boot_id="TEST", current=lambda: None)
    assert result["eligible_to_attempt"] is eligible
    assert result["driver_callback_or_physical_or_release_or_settlement_authority"] is False
    assert len(result["config_sha256"]) == 64 and state["current"] == 1


@pytest.mark.parametrize(
    "fault",
    [
        "writable",
        "owner",
        "duplicate_config",
        "missing_config",
        "oversize",
        "nul",
        "unreadable",
        "current",
    ],
)
def test_unreadable_changed_or_untrusted_eligibility_rejected(eligibility_backend, fault):
    eligibility_backend["fault"] = fault
    with pytest.raises((ValueError, PermissionError)):
        m.capabilities(boot_id="TEST", current=lambda: None)


@pytest.mark.parametrize(
    "text",
    ["clientDestruct_IMPL [other]\n", "clientDestruct_IMPL [nvidia]\n" * 2, "x" * 4096 + "\n"],
)
def test_ambiguous_module_or_oversize_ftrace_line_rejected(eligibility_backend, text):
    eligibility_backend["ftrace"] = text
    with pytest.raises(ValueError):
        m.capabilities(boot_id="TEST", current=lambda: None)
