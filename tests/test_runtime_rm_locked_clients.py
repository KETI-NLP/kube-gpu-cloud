"""TEST native UAPI emulator and real fork/thread, NOT live GPU acceptance."""

import ctypes as c
import json
import os
import struct
import threading
from io import StringIO
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_locked_clients as module
from gpu_platform_agent import runtime_uvm_lifecycle_probe as native
from test_rm_locked_client_program import VM
from test_runtime_uvm_lifecycle_probe import native_backend


def backend(monkeypatch, **kwargs):
    monkeypatch.setattr(native, "_UVMTrace", module._LockedClientTrace)
    trace, state = native_backend(monkeypatch, **kwargs)
    inherited = trace._bpf
    maps = {}
    state["vm"] = VM()
    state["sampling"] = False

    def bpf(command, raw):
        if command == 0:
            shape = struct.unpack("=5I", raw)
            assert shape in {(2, 4, 64, 1, 0), (1, 16, 8, 4096, 0), (2, 4, 32, 8, 0)}
            fd = inherited(0, struct.pack("=5I", 2, 4, 64, 1, 0))
            maps[fd] = shape
            return fd
        if command == 1:
            fd, _, key, out, _ = struct.unpack("=IIQQQ", raw)
            shape = maps[fd]
            assert shape[0] == 2
            index = c.c_uint32.from_address(key).value
            size = shape[2]
            data = bytes(size)
            if state["sampling"]:
                v = state["vm"]
                start = 0x2000 if size == 64 else 0x3000 + index * 32
                data = bytes(v.mem[start + i] for i in range(size))
            # Count the actual test operation; inherited expects a 64-byte buffer.
            temporary = c.create_string_buffer(64)
            inherited(1, struct.pack("=IIQQQ", fd, 0, key, c.addressof(temporary), 0))
            c.memmove(out, data, size)
            if state.get("mutate_rows") and size == 32:
                state["vm"].put(0x2038, 99)
            return 0
        return inherited(command, raw)

    class Functions:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            return "config:0" if self.path.endswith("retprobe") else "8"

        def open(self):
            assert self.path == "/sys/kernel/tracing/available_filter_functions"
            lines = [s[:-1].decode() + " [nvidia]\n" for s in module.program.SYMBOLS.values()]
            if state["fault"] == "notrace":
                lines.pop()
            if state["fault"] == "foreign-module":
                lines[0] = lines[0].replace("[nvidia]", "[foreign]")
            if state["fault"] == "duplicate-symbol":
                lines.append(lines[0])
            return StringIO("".join(lines))

    def syscall(*args):
        state["ops"].append(("perf",))
        if len(state["ops"]) == kwargs.get("fail_at"):
            raise OSError("TEST perf failed")
        attr = c.string_at(args[1], 128)
        assert struct.unpack_from("=Q", attr, 40)[0] == 1  # Disabled/no inherit.
        assert args[2].value == threading.get_native_id() and args[3].value == -1
        assert struct.unpack_from("=Q", attr, 64)[0] == 0
        name = c.string_at(struct.unpack_from("=Q", attr, 56)[0])
        assert name in {s[:-1] for s in module.program.SYMBOLS.values()}
        state["calls"] += 1
        fd = 100 + state["calls"]
        state["events"][fd] = (name, bool(struct.unpack_from("=Q", attr, 8)[0]))
        return fd

    monkeypatch.setattr(native, "Path", Functions)
    monkeypatch.setattr(trace, "_bpf", bpf)
    monkeypatch.setattr(trace, "libc", SimpleNamespace(syscall=syscall))
    return trace, state


def test_original_owned_links_maps_single_sample_and_pointer_free_projection(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        state["vm"].complete(6)
        state["vm"].complete(7)
        state["sampling"] = True
        result = trace.sample()
        assert [s.client_count for s in result.sweeps] == [6, 7]
        with pytest.raises(ValueError):
            trace.sample()
        assert "ffff" not in repr(result).lower()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))
    assert len(trace.fds) == 18 and len(state["links"]) == len(state["events"]) == 5
    before = len(state["closed"])
    trace.close()
    assert len(state["closed"]) == before
    with pytest.raises(ValueError):
        trace.state()
    with pytest.raises(ValueError):
        trace.__enter__()  # No rearm or adoption of an old trace/map epoch.


@pytest.mark.parametrize("at", range(1, 28))
def test_every_partial_load_attach_or_baseline_failure_cleans_already_owned_fds(monkeypatch, at):
    trace, state = backend(monkeypatch, fail_at=at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert state["closed"] == list(reversed(trace.fds)) and trace.closed


@pytest.mark.parametrize(
    "fault",
    [
        "notrace",
        "foreign-module",
        "duplicate-symbol",
        "probe-miss",
        "recursion",
        "cookie",
        "foreign-prog",
    ],
)
def test_unsupported_symbol_missed_recursion_or_link_substitution_rejected(monkeypatch, fault):
    trace, state = backend(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["current", "rows-changing", "no-sweep", "miss-after-arm"])
def test_sample_loss_or_churn_never_rearms_and_still_closes(monkeypatch, fault):
    trace, state = backend(monkeypatch)
    with trace:
        if fault != "no-sweep":
            state["vm"].complete(4)
        state["sampling"] = True
        state["mutate_rows"] = fault == "rows-changing"
        if fault == "current":
            trace.current = lambda: True  # A cached boolean is not a current check.
        if fault == "miss-after-arm":
            state["fault"] = "probe-miss"
        with pytest.raises(ValueError):
            trace.sample()
        trace.current = lambda: None
        with pytest.raises(ValueError):
            trace.sample()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


def test_real_other_thread_cannot_read_adopted_parent_map(monkeypatch):
    trace, state = backend(monkeypatch)
    result = []
    with trace:

        def other():
            try:
                trace.state()
            except ValueError:
                result.append("rejected")

        worker = threading.Thread(target=other)
        worker.start()
        worker.join()
    assert result == ["rejected"] and trace.closed


def test_real_fork_cannot_read_parent_trace_and_parent_cleans(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        child = os.fork()
        if child == 0:
            try:
                trace.state()
            except ValueError:
                os._exit(0)
            os._exit(91)
        _, status = os.waitpid(child, 0)
        assert os.waitstatus_to_exitcode(status) == 0
        assert trace.state() == trace.initial_state()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


def test_wrapper_reuses_original_user_probe_two_sweeps_cleanup_and_false_authority(monkeypatch):
    trace, state = backend(monkeypatch)
    monkeypatch.setattr(module, "_LockedClientTrace", lambda current: trace)
    calls = []

    def original():
        calls.append("current")

    monkeypatch.setattr(module, "_context", lambda *a, **k: (original, 41, 41))

    def user(**kwargs):
        assert kwargs["driver_version"] == "580.178.04" and kwargs["current"] is original
        state["vm"].complete(5)
        state["vm"].complete(6)
        state["sampling"] = True
        return dict(
            user_clients=[dict(pid=41)],
            metadata_session_closed=True,
            physical_or_execution_or_accounting_authority=False,
        )

    monkeypatch.setattr(module.user_probe, "probe", user)
    result = module.probe(boot_id="TEST", gpu_uuid="TEST", current=original)
    assert result["owned_trace_fds_closed"] and trace.closed and calls
    assert not result["physical_or_execution_or_accounting_authority"]
    assert result["traversal"]["physical_authority"] is False
    assert "ffff" not in json.dumps(result).lower()


def test_user_probe_failure_cleans_trace_without_hidden_retry(monkeypatch):
    trace, state = backend(monkeypatch)
    monkeypatch.setattr(module, "_LockedClientTrace", lambda current: trace)
    monkeypatch.setattr(module, "_context", lambda *a, **k: (lambda: None, 41, 41))
    calls = []

    def user(**kwargs):
        calls.append("once")
        raise OSError("TEST original ioctl failed")

    monkeypatch.setattr(module.user_probe, "probe", user)
    with pytest.raises(OSError):
        module.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None)
    assert calls == ["once"] and trace.closed
