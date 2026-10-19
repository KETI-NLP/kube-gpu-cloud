"""Real owned loader, explicit fake syscalls; NOT ARM/verifier/GPU evidence."""

import ctypes as c
import struct
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import rm_dispatch_window_decode as decoded
from gpu_platform_agent import rm_dispatch_windows as w
from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared
from test_gsp_origin_trace import configure
from test_rm_dispatch_completion import alloc, scope
from test_rm_dispatch_windows import VM, pair


def loader(monkeypatch, *, trace_type=None, capacity=w.LIMIT):
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    trace = (trace_type or w._WindowTrace)(lambda: None, scope())
    state = configure(monkeypatch, trace)
    old_bpf, old_extra = trace._bpf, trace._extra_call
    state.update(
        records=bytes(capacity * w.RECORD_BYTES),
        active_identity=500,
        record_identity=501,
        record_reads=[],
        seal_runs=0,
        read_failure=None,
    )

    def bpf(command, raw):
        if command == 0:
            shape = struct.unpack("=5I", raw)
            if shape == (1, 8, w.ACTIVE_BYTES, capacity, 0):
                return 500
            if shape == (2, 4, w.RECORD_BYTES, capacity, 0):
                return 501
        if command == 15 and struct.unpack_from("=I", raw)[0] in {500, 501}:
            selected, size, ptr = struct.unpack("=IIQ", raw)
            data = struct.pack(
                "=6I",
                1 if selected == 500 else 2,
                state["active_identity" if selected == 500 else "record_identity"],
                8 if selected == 500 else 4,
                w.ACTIVE_BYTES if selected == 500 else w.RECORD_BYTES,
                capacity,
                0,
            )
            c.memmove(ptr, data + bytes(size - len(data)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] == trace.records_fd:
            selected, zero, key, ptr, flags = struct.unpack("=IIQQQ", raw)
            index = c.c_uint32.from_address(key).value
            assert selected == 501 and zero == flags == 0 and index < capacity
            state["record_reads"].append(index)
            if index == state["read_failure"]:
                raise OSError("TEST uncertain original record copy")
            c.memmove(
                ptr,
                state["records"][index * w.RECORD_BYTES : (index + 1) * w.RECORD_BYTES],
                w.RECORD_BYTES,
            )
            return 0
        return old_bpf(command, raw)

    def extra(command, raw):
        if command == 10 and struct.unpack_from("=I", raw)[0] == getattr(trace, "seal_fd", None):
            state["seal_runs"] += 1
            vm = VM(trace.scope, capacity=capacity)
            vm.write(vm.STATE, state["raw"])
            result = vm.seal()
            state["raw"] = vm.state
            answer = bytearray(raw)
            struct.pack_into("=I", answer, 4, result)
            return bytes(answer)
        return old_extra(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)
    monkeypatch.setattr(trace, "_extra_call", extra)
    return trace, state


def observed(trace, state):
    vm = VM(trace.scope)
    pair(vm, alloc(obj=0), alloc(obj=11))
    pair(vm, alloc(obj=0), alloc(obj=22))
    state.update(raw=vm.state, records=vm.records)


def test_same_owned_loader_disarmed_two_fixed_points_arm_seal_read_once_close_no_adoption(
    monkeypatch,
):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 11 and len(trace.links) == 2
        assert trace.active_pin == (500, 500) and trace.records_pin == (501, 501)
        assert [event[2] for event in state["events"].values()] == [1492, 1488]
        assert struct.unpack_from("<Q", state["raw"], 8)[0] == 0
        trace.arm()
        observed(trace, state)
        trace.seal()
        projection, rows = trace.sample()
        assert len(decoded.decode(projection, trace.scope, current=lambda: trace.scope).calls) == 2
        assert state["record_reads"] == [0, 1] and rows == trace.baseline_coverage
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
        assert state["record_reads"] == [0, 1] and state["seal_runs"] == 1
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))
    trace.close()
    assert len(state["closed"]) == len(trace.fds)


@pytest.mark.parametrize("which", ["active_identity", "record_identity"])
def test_changed_map_identity_cannot_sample_or_rebind_even_when_numeric_fd_same(monkeypatch, which):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        trace.seal()
        state[which] += 1
        with pytest.raises(ValueError):
            trace.sample()
        assert trace.sample_attempted and not state["record_reads"]
        state[which] -= 1
        with pytest.raises(ValueError):
            trace.sample()
    assert trace.close_result


def test_partial_map_read_failure_is_consumed_never_another_native_sample(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        observed(trace, state)
        trace.seal()
        state["read_failure"] = 1
        with pytest.raises(OSError):
            trace.sample()
        before = list(state["record_reads"])
        state["read_failure"] = None
        with pytest.raises(ValueError):
            trace.sample()
        assert state["record_reads"] == before == [0, 1]
    assert trace.close_result


def test_post_read_current_loss_cannot_discard_copied_raw_before_owner_commit(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        observed(trace, state)
        trace.seal()
        live = [True]
        checks = []

        def current():
            checks.append(1)
            assert live[0]

        monkeypatch.setattr(trace, "current", current)
        state["after_map"] = lambda: live.__setitem__(0, False)
        projection, rows = trace.sample()
        assert projection["frames"][1] == state["records"] and len(rows) == 2
        assert not live[0] and checks
        # This scalar copy is not admission: ORIGINAL S1 owner must commit it
        # and record current loss BEFORE a semantic consumer could act on it.
    assert trace.close_result


def test_foreign_thread_cannot_consume_sample_or_poison_owner_close(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        observed(trace, state)
        trace.seal()
        owner = threading.get_native_id()

        def other():
            assert threading.get_native_id() != owner
            for action in (trace.sample, trace.close):
                with pytest.raises(ValueError):
                    action()

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(other).result(timeout=3)
        assert not trace.sample_attempted and not state["closed"]
        trace.sample()
    assert trace.close_result


@pytest.mark.parametrize(
    "stage",
    ["active-create", "active-info", "records-create", "records-info", "seal-load", "second-probe"],
)
def test_partial_start_failure_closes_only_original_FDs_no_reattach(monkeypatch, stage):
    trace, state = loader(monkeypatch)
    original = trace._bpf
    loads = []

    def fail(command, raw):
        selected = struct.unpack_from("=I", raw)[0]
        if command == 5:
            loads.append(selected)
        matched = (
            stage == "active-create"
            and command == 0
            and selected == 1
            or stage == "active-info"
            and command == 15
            and selected == 500
            or stage == "records-create"
            and command == 0
            and struct.unpack("=5I", raw) == (2, 4, w.RECORD_BYTES, w.LIMIT, 0)
            or stage == "records-info"
            and command == 15
            and selected == 501
            or stage == "seal-load"
            and command == 5
            and loads == [1, 1]
            or stage == "second-probe"
            and command == 5
            and loads.count(2) == 2
        )
        if matched:
            raise OSError("TEST fixed partial window install")
        return original(command, raw)

    monkeypatch.setattr(trace, "_bpf", fail)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and trace.close_result
    assert state["closed"] == list(reversed(trace.fds))
    before = list(state["closed"])
    with pytest.raises(ValueError):
        trace.__enter__()
    trace.close()
    assert state["closed"] == before


def test_uncertain_seal_consumed_once_without_rearm_reset_or_second_RUN(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        calls = []

        def lost(*_):
            calls.append(1)
            raise OSError("TEST uncertain one-way seal")

        monkeypatch.setattr(trace, "_extra_call", lost)
        with pytest.raises(OSError):
            trace.seal()
        with pytest.raises(ValueError):
            trace.seal()
        assert calls == [1] and trace.seal_attempted
    assert trace.close_result
