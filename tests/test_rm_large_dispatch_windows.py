"""Synthetic wide-lane contracts; actual CUDA/native evidence is separate."""

import struct
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import rm_allocation_descriptor_trace as allocation
from gpu_platform_agent import rm_dispatch_window_decode as decode
from gpu_platform_agent import rm_dispatch_windows as w
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_dispatch_completion import scope
from test_rm_dispatch_window_trace import loader
from test_rm_dispatch_windows import VM, pair


def wide(count=404):
    vm = VM(capacity=w.LARGE_LIMIT)
    for _ in range(count):
        pair(vm)
    vm.seal()
    return vm


def test_404_intervals_fit_explicit_lane_without_changing_legacy_lane():
    vm = wide()
    projection = vm.projection()
    before = deepcopy(projection)
    result = vm.batch()
    assert projection["mode"] == w.LARGE_MODE and len(projection["frames"][1]) == 131072
    assert len(result.calls) == 404
    assert [c.token[1] for c in result.calls] == list(range(1, 405))
    assert not result.complete_GPU_inventory and not result.physical_authority
    assert not result.accounting_eligible and not result.original_source_authenticated
    assert projection == before and w.LIMIT == 256
    # Not yet a port of signed S1/typed resources or an automatic factory choice.
    with pytest.raises(ValueError):
        wire.frame_sizes(w.LARGE_MODE)


def test_wide_lane_retains_unknown_commands_not_silent_filter_or_failed_API_inference():
    vm = VM(capacity=w.LARGE_LIMIT)
    for _ in range(300):
        pair(vm)
    pair(vm, bytes(56), bytes(56), command=0x4E)
    vm.seal()
    call = vm.batch().calls[-1]
    assert call.kind == 0 and not call.successful and call.after[7] == 0
    assert call.before[:6] == (0,) * 6 and call.before[6] == 0xFFFFFFFF
    assert call.token[1] == 301  # Opaque != native failure or missing record.


def test_exact_capacity_no_overwrite_then_overflow_remains_gap():
    vm = wide(w.LARGE_LIMIT)
    assert len(vm.batch().calls) == 1024
    # Fresh independent run; no seal reset or continuation of the first capture.
    other = VM(capacity=w.LARGE_LIMIT)
    for _ in range(w.LARGE_LIMIT):
        pair(other)
    first = other.records
    pair(other)
    other.seal()
    assert other.records == first and other.get(other.STATE + 48) != 0
    with pytest.raises(DiagnosticError, match="gap"):
        other.batch()


@pytest.mark.parametrize("mode", [w.MODE, "rm-dispatch-windows-4096", None, [], 1024, True])
def test_profile_and_frame_capacity_cannot_be_relabelled(mode):
    vm = wide(1)
    value = vm.projection()
    value["mode"] = mode
    with pytest.raises(DiagnosticError):
        decode.decode(value, vm.scope, current=lambda: vm.scope)


@pytest.mark.parametrize("capacity", [0, 255, 257, 512, 4096, True, None, "1024"])
def test_only_two_fixed_capacities_no_unbounded_caller_tuning(capacity):
    with pytest.raises(ValueError):
        w.instructions(17, 18, 19, scope(), "call-entry", capacity=capacity)
    with pytest.raises(ValueError):
        w.project(
            scope(), bytes(w.STATE_BYTES), bytes(128), bytes(w.STATE_BYTES), capacity=capacity
        )


@pytest.mark.parametrize("kind", ["call-entry", "call-exit"])
@pytest.mark.parametrize("typed", ["allocation", "tasks"])
def test_wide_native_does_not_implicitly_widen_unported_typed_lanes(kind, typed):
    kwargs = {"allocation_fd": 20} if typed == "allocation" else {"task_binding": (21, 22, 23)}
    with pytest.raises(ValueError):
        w.instructions(17, 18, 19, scope(), kind, capacity=w.LARGE_LIMIT, **kwargs)


@pytest.mark.parametrize("offset", [16, 24, 32, 40, 48, 56])
def test_counter_gap_active_callback_or_bad_clock_not_hidden_by_larger_budget(offset):
    vm = wide(2)
    vm.put(vm.STATE + offset, vm.get(vm.STATE + offset) + 1)
    with pytest.raises(DiagnosticError):
        vm.batch()


def test_old_256_gap_is_not_repaired_by_new_mode_or_zero_padding():
    vm = VM()
    for _ in range(257):
        pair(vm)
    vm.seal()
    value = vm.projection()
    value["mode"] = w.LARGE_MODE
    value["frames"] = (value["frames"][0], value["frames"][1] + bytes(768 * 128))
    with pytest.raises(DiagnosticError, match="gap"):
        decode.decode(value, vm.scope, current=lambda: vm.scope)


def test_same_worker_overlap_after_256_still_rejected():
    vm = wide(300)
    value = vm.projection()
    raw = bytearray(value["frames"][1])
    struct.pack_into("<Q", raw, 299 * 128 + 16, 1)
    value["frames"] = value["frames"][0], bytes(raw)
    with pytest.raises(DiagnosticError):
        decode.decode(value, vm.scope, current=lambda: vm.scope)


def test_wide_loader_same_two_hooks_3_maps_one_sample_and_reverse_close(monkeypatch):
    trace, state = loader(monkeypatch, trace_type=w._LargeWindowTrace, capacity=1024)
    with trace:
        assert len(trace.links) == 2 and len(trace.fds) == 11
        assert trace._capacity() == 1024
        trace.arm()
        vm = wide(404)
        # The VM is sealed; the actual loader's original explicit seal is still single-use.
        state.update(raw=vm.state, records=vm.records)
        state["raw"] = state["raw"][:8] + struct.pack("<Q", 1) + state["raw"][16:]
        trace.seal()
        value, _ = trace.sample()
        assert value["mode"] == w.LARGE_MODE
        assert len(decode.decode(value, trace.scope, current=lambda: trace.scope).calls) == 404
        assert state["record_reads"] == list(range(404))
        for operation in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                operation()
    assert state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("field", ["active_identity", "record_identity", "read_failure"])
def test_same_original_map_identity_and_failed_read_not_retried(monkeypatch, field):
    trace, state = loader(monkeypatch, trace_type=w._LargeWindowTrace, capacity=1024)
    with trace:
        trace.arm()
        vm = wide(300)
        state.update(raw=vm.state, records=vm.records)
        if field == "read_failure":
            state[field] = 260
        else:
            state[field] += 1
        # Mark the original one-way seal without numeric FD retry/rearm.
        trace.seal_attempted = True
        with pytest.raises((ValueError, OSError)):
            trace.sample()
        before = list(state["record_reads"])
        with pytest.raises(ValueError):
            trace.sample()
        assert state["record_reads"] == before
        assert before == (list(range(261)) if field == "read_failure" else [])


def test_original_owner_thread_before_inherited_fd_access(monkeypatch):
    trace, state = loader(monkeypatch, trace_type=w._LargeWindowTrace, capacity=1024)
    with trace:
        trace.arm()

        def foreign():
            for operation in (trace._fresh, trace.sample, trace.close):
                with pytest.raises(ValueError):
                    operation()

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(foreign).result()
        assert not trace.sample_attempted and not state["record_reads"]


@pytest.mark.parametrize(
    "trace_type", [w._WindowTrace, w._LargeWindowTrace, allocation._AllocationTrace]
)
def test_capacity_drift_rejected_before_map_io(monkeypatch, trace_type):
    capacity = 1024 if trace_type is w._LargeWindowTrace else 256
    trace, state = loader(monkeypatch, trace_type=trace_type, capacity=capacity)
    trace.window_policy = type(trace), 4096
    reads = list(state["record_reads"])
    with pytest.raises(ValueError):
        trace._fresh()
    assert state["record_reads"] == reads
    trace.close()
