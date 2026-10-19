"""Owned loader with explicit fake syscalls; NOT ARM/verifier/GPU evidence."""

import ctypes as c
import struct
import threading
from concurrent.futures import ThreadPoolExecutor
from io import StringIO

import pytest
from gpu_platform_agent import rm_dispatch_windows as native
from gpu_platform_agent import rm_gsp_call_copies as copies
from gpu_platform_agent import rm_gsp_call_decode as decoded
from gpu_platform_agent import rm_gsp_call_trace as m
from test_rm_dispatch_completion import scope
from test_rm_dispatch_window_trace import loader as native_loader
from test_rm_gsp_call_copies import TARGETS, observed


def loader(monkeypatch):
    monkeypatch.setattr(m, "_targets", lambda current: TARGETS)
    monkeypatch.setattr(native, "_WindowTrace", m._JointTrace)
    trace, state = native_loader(monkeypatch)
    bpf = trace._bpf
    shapes = {
        502: (1, 8, copies.PENDING_BYTES, copies.LIMIT, 0),
        503: (2, 4, copies.RECORD_BYTES, copies.LIMIT, 0),
    }
    state.update(
        copy_reads=[],
        copies=bytes(copies.LIMIT * copies.RECORD_BYTES),
        copy_identity=503,
        pending_identity=502,
        copy_read_failure=None,
    )

    def joint(command, raw):
        if command == 0:
            shape = struct.unpack("=5I", raw)
            for fd, expected in shapes.items():
                if shape == expected:
                    return fd
        if command == 15 and struct.unpack_from("=I", raw)[0] in shapes:
            fd, size, ptr = struct.unpack("=IIQ", raw)
            kind, key, value, limit, flags = shapes[fd]
            identity = state["copy_identity" if fd == 503 else "pending_identity"]
            data = struct.pack("=6I", kind, identity, key, value, limit, flags)
            c.memmove(ptr, data + bytes(size - len(data)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] == 503:
            fd, zero, key, ptr, flags = struct.unpack("=IIQQQ", raw)
            index = c.c_uint32.from_address(key).value
            assert fd == 503 and zero == flags == 0 and index < copies.LIMIT
            state["copy_reads"].append(index)
            if index == state["copy_read_failure"]:
                raise OSError("TEST uncertain copied raw")
            c.memmove(
                ptr,
                state["copies"][index * copies.RECORD_BYTES : (index + 1) * copies.RECORD_BYTES],
                copies.RECORD_BYTES,
            )
            return 0
        return bpf(command, raw)

    monkeypatch.setattr(trace, "_bpf", joint)
    return trace, state


def captured(trace, state):
    vm = observed()
    # The TEST VM has the same source labels but not an actual qualified source.
    assert vm.scope == trace.scope
    vm.put(vm.STATE + 8, 1)  # loader itself performs the one real-model seal below
    state.update(raw=vm.state, records=vm.records, copies=vm.copies)


def test_owned_four_fixed_hooks_five_maps_one_arm_seal_read_and_reverse_close(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 19 and len(trace.links) == 4
        assert [row for row in state["events"].values()] == [
            (b"os_mem_copy", True, 0),
            (b"os_mem_copy", False, 0),
            (b"nvidia_unlocked_ioctl", False, 1492),
            (b"nvidia_unlocked_ioctl", False, 1488),
        ]
        trace.arm()
        captured(trace, state)
        trace.seal()
        projection, rows = trace.sample()
        batch = decoded.decode(projection, scope(), current=scope)
        assert len(batch.calls) == len(batch.copies) == 1 and len(rows) == 4
        assert state["record_reads"] == state["copy_reads"] == [0]
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))
    trace.close()
    assert len(state["closed"]) == 19


@pytest.mark.parametrize(
    "field", ["active_identity", "record_identity", "copy_identity", "pending_identity"]
)
def test_fd_number_reuse_or_foreign_map_never_adopted(monkeypatch, field):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        captured(trace, state)
        trace.seal()
        state[field] += 1
        with pytest.raises(ValueError):
            trace.sample()
        assert trace.sample_attempted and not state["record_reads"] and not state["copy_reads"]
        state[field] -= 1
        with pytest.raises(ValueError):
            trace.sample()
    assert trace.close_result


def test_partial_native_then_copy_failure_consumes_attempt_never_reread(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        captured(trace, state)
        trace.seal()
        state["copy_read_failure"] = 0
        with pytest.raises(OSError):
            trace.sample()
        state["copy_read_failure"] = None
        with pytest.raises(ValueError):
            trace.sample()
        assert state["record_reads"] == state["copy_reads"] == [0]
    assert trace.close_result


def test_copied_raw_survives_post_read_current_loss_for_original_owner(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        captured(trace, state)
        trace.seal()
        live = [True]

        def current():
            assert live[0]

        monkeypatch.setattr(trace, "current", current)
        state["after_map"] = lambda: live.__setitem__(0, False)
        projection, rows = trace.sample()
        assert not live[0] and projection["frames"][2] == state["copies"] and len(rows) == 4
    assert trace.close_result


def test_other_thread_cannot_read_or_poison_original_owner_close(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        captured(trace, state)
        trace.seal()
        owner = threading.get_native_id()

        def foreign():
            assert owner != threading.get_native_id()
            for action in (trace.sample, trace.close):
                with pytest.raises(ValueError):
                    action()

        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(foreign).result(timeout=5)
        assert not trace.sample_attempted and not trace.closed
        trace.sample()
    assert trace.close_result


@pytest.mark.parametrize(
    "fault", ["notrace", "offset", "cookie", "miss", "recursion", "foreign-program"]
)
def test_setup_or_coverage_failure_closes_only_owned_descriptors(monkeypatch, fault):
    trace, state = loader(monkeypatch)
    state["fault"] = fault
    with pytest.raises(ValueError):
        with trace:
            trace.arm()
    assert trace.closed and struct.unpack_from("<Q", state["raw"], 8)[0] == 0
    assert len(state["closed"]) == len(set(state["closed"])) == len(trace.fds)


@pytest.mark.parametrize("fail_at", [1, 5, 9, 13, 17, 21, 25, 29])
def test_partial_setup_io_failures_never_retry_or_leak(monkeypatch, fail_at):
    trace, state = loader(monkeypatch)
    state["fail_at"] = fail_at
    with pytest.raises((ValueError, OSError)):
        with trace:
            trace.arm()
    assert trace.closed and struct.unpack_from("<Q", state["raw"], 8)[0] == 0
    assert len(state["closed"]) == len(set(state["closed"])) == len(trace.fds)


@pytest.mark.parametrize(
    "fault", [None, "redacted", "duplicate", "foreign", "unaligned", "module", "missing"]
)
def test_private_target_resolver_exact_module_four_unique_public_symbols_before_effects(
    monkeypatch, fault
):
    symbols = ["GspMsgQueueSendCommand", "GspMsgQueueReceiveStatus", "portMemCopy", "os_mem_copy"]
    rows = [f"{2**32 + i * 4096:016x} T {name} [nvidia]\n" for i, name in enumerate(symbols)]
    if fault == "redacted":
        rows[0] = rows[0].replace("0000000100000000", "0000000000000000")
    elif fault == "duplicate":
        rows.append(rows[0])
    elif fault == "foreign":
        rows[0] = rows[0].replace("[nvidia]", "[TEST]")
    elif fault == "unaligned":
        rows[0] = rows[0].replace("0000000100000000", "0000000100000001")
    elif fault == "missing":
        rows.pop()

    class Path:
        def __init__(self, value):
            assert value == "/proc/kallsyms"

        def open(self):
            return StringIO("".join(rows))

    monkeypatch.setattr(m, "Path", Path)
    monkeypatch.setattr(
        m,
        "_compiled_profile",
        lambda current: {
            "module_sha256": "TEST" if fault == "module" else m.diagnostic.MODULE_SHA256
        },
    )
    calls = []

    def current():
        calls.append(1)

    if fault:
        with pytest.raises(ValueError):
            m._targets(current)
    else:
        assert m._targets(current) == (2**32, 2**32 + 4096) and len(calls) == 2


def test_changed_target_identity_does_not_allow_program_rebinding(monkeypatch):
    trace, state = loader(monkeypatch)
    trace.targets = tuple(value + 4 for value in trace.targets)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert not trace.fds and not state["ops"]
