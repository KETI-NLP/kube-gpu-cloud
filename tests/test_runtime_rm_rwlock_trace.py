"""TEST public pointer ABI/lifecycle and private-map comparison, NOT GPU return."""

import ctypes as c
import hashlib
import struct
from io import StringIO
from types import SimpleNamespace

import pytest
import test_runtime_rm_os_block_callers as callers
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_rwlock_trace as m
from gpu_platform_agent import runtime_target_driver_trace as target
from test_runtime_rm_shared_owner_probe import coverage


def test_previous_caller_four_bytecode_SHA_unchanged():
    assert [
        hashlib.sha256(callers.VM().instructions(k)).hexdigest()
        for k in ("create-entry", "create-return", "destroy-entry", "destroy-return")
    ] == [
        "aa7a9baf796742185d4850c41f0e1a16b02cc6dce4e7fcd53b4aa44386a5d0e8",
        "9566abc3232c22d36c41729cd73cf3b61685eae14ca71ac9a4b6604b28a6fbeb",
        "cb413f3142779bb6bce5582daf328edd1610e584568d1d4260c22a471a39204c",
        "a2245b3756548c0cdd74b1f9ce9f328f09298dca9f4953aaf249aee4bf0a7bc9",
    ]


class VM(prior.VM):
    def __init__(self):
        super().__init__(rm=True)

    def instructions(self, kind):
        return target.instructions(17, 18, 19, 77, 4, kind, rm=True, rm_rwlock=True)

    def allocate(self, pointer=0x6000, *, tid=41, group=77):
        self.event("create-entry", tid=tid, group=group, output=0, size=0)
        self.event("create-return", tid=tid, group=group, status=pointer)


@pytest.mark.parametrize("pointer", [1, 0x6000, 2**32 + 17, 0xFFFF000012345678])
def test_typed_u64_return_not_status_or_out_parameter(pointer):
    v = VM()
    v.allocate(pointer)
    assert set(v.objects) == {pointer} and v.counts[:5] == [1, 1, 0, 0, 0]
    v.event("destroy-entry", pid=99, tid=100, group=999, target=pointer)
    assert v.get(v.objects[pointer]) == 2 and v.counts[:5] == [1, 1, 1, 0, 0]
    v.event("destroy-return", pid=99, tid=100, group=999, status=0xDEAD)
    assert v.get(v.objects[pointer]) == 3 and v.counts[:5] == [1, 1, 1, 1, 0] and not v.threads


def test_null_typed_return_is_error_not_successful_zero_allocation():
    v = VM()
    v.allocate(0)
    assert v.counts[4] > 0 and not v.objects


def test_foreign_creation_or_free_cannot_be_adopted():
    v = VM()
    v.allocate(group=78)
    v.free()
    assert v.counts[:5] == [0] * 5 and not v.objects


def test_interleaved_original_threads_freed_elsewhere_keep_distinct_history():
    v = VM()
    v.event("create-entry", tid=41)
    v.event("create-entry", tid=42)
    v.event("create-return", tid=42, status=0x6002)
    v.event("create-return", tid=41, status=0x6001)
    v.free(0x6001, tid=100)
    v.free(0x6002, tid=101)
    assert v.counts[:5] == [2, 2, 2, 2, 0]
    assert all(v.get(a) == 3 for a in v.objects.values())


@pytest.mark.parametrize(
    "fault",
    ["nested", "duplicate", "double-free", "reuse-after-free", "map-full", "thread-full", "limit"],
)
def test_ambiguous_repeats_capacity_and_ABA_latch_error_without_retry(fault):
    v = VM()
    if fault == "map-full":
        v.object_full = True
    if fault == "thread-full":
        v.full = True
    if fault == "limit":
        v.put(0x2018, target.LIMIT)
    v.event("create-entry")
    if fault == "nested":
        v.event("create-entry")
    v.event("create-return", status=0x6000)
    if fault == "duplicate":
        v.allocate(0x6000, tid=42)
    if fault == "double-free":
        v.event("destroy-entry", tid=100)
        v.event("destroy-entry", tid=101)
    if fault == "reuse-after-free":
        v.free()
        v.allocate(0x6000, tid=42)
    assert v.counts[4] > 0


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_missing_callback_never_has_complete_typed_history(missing):
    v = VM()
    for event in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if event != missing:
            v.event(event, status=0x6000 if event == "create-return" else 0)
    assert v.counts[:5] != [1, 1, 1, 1, 0]


@pytest.mark.parametrize("flag", [None, 0, 1, "typed"])
def test_flag_explicit_bool(flag):
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", rm=True, rm_rwlock=flag)


@pytest.mark.parametrize(
    "extra",
    [
        dict(rm=False),
        dict(all_rm_blocks=True),
        dict(all_rm_blocks=True, rm_block_sizes=True),
        dict(all_rm_blocks=True, rm_block_sizes=True, rm_block_callers=True),
    ],
)
def test_typed_mode_cannot_silently_change_other_profiles(extra):
    args = dict(rm=True, rm_rwlock=True)
    args.update(extra)
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", **args)


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_cfg_all_reachable_no_ldimm_tail_jumps(monkeypatch, kind):
    original = target.instructions
    monkeypatch.setattr(
        prior.m, "instructions", lambda *a, **kw: original(*a, **kw, rm_rwlock=True)
    )
    prior.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def native(monkeypatch, **kw):
    trace, state = prior.native_backend(monkeypatch, True, **kw)
    monkeypatch.setattr(prior.original_tests.m, "CREATE", b"os_alloc_rwlock\0")
    monkeypatch.setattr(prior.original_tests.m, "DESTROY", b"os_free_rwlock\0")
    trace.__class__ = m.RMRWLockTrace
    trace.CREATE_FUNCTION, trace.DESTROY_FUNCTION = b"os_alloc_rwlock\0", b"os_free_rwlock\0"
    trace.scope_pin = trace._scope()

    class Path(prior.original_tests.m.Path):
        def open(self):
            return StringIO("os_alloc_rwlock [nvidia]\nos_free_rwlock [nvidia]\n")

    monkeypatch.setattr(prior.original_tests.m, "Path", Path)
    return trace, state


def test_owned_wrappers_single_use_and_fifteen_fds(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert trace.closed and len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_each_partial_setup_closes_only_owned_fds(monkeypatch, fail_at):
    trace, state = native(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.fixture
def reader(monkeypatch):
    trace = object.__new__(m.RMRWLockTrace)
    trace.map_fd = 17
    trace._fresh = lambda: None
    state = SimpleNamespace(reads=0, phases={0xFEED: 3, 0xFEED + 1: 3})
    monkeypatch.setattr(m, "_phases", lambda original: dict(state.phases))

    def bpf(command, raw):
        assert command == 1
        fd, _, key, value, _ = struct.unpack("=IIQQQ", raw)
        assert fd == 17
        state.reads += 1
        counts = [0, 2, 2, 2, 2, 2, 0, 0]
        if getattr(state, "mutation", False) and state.reads > 1:
            counts[2] = 3
        c.memmove(value, struct.pack("=8Q", *counts), 64)

    trace._bpf = bpf
    return trace, state


def test_positive_free_history_retained_without_pointer_output(reader):
    trace, state = reader
    result = trace.sample()
    assert result["positive_typed_free_returns"] == 2 and result["pending_blocks"] == 0
    assert (
        result["physical_release_verified"] is result["accounting_or_execution_authority"] is False
    )
    assert "phases" not in result and "pointer" not in result


@pytest.mark.parametrize("fault", ["missing", "phase", "not-freed", "mutation"])
def test_raced_or_missing_typed_history_denies(reader, fault):
    trace, state = reader
    if fault == "missing":
        del state.phases[0xFEED]
    elif fault == "phase":
        state.phases[0xFEED] = 4
    elif fault == "not-freed":
        state.phases[0xFEED] = 1
    else:
        state.mutation = True
    with pytest.raises(ValueError):
        trace.sample()


@pytest.mark.parametrize("matched", [True, False])
def test_joint_comparison_requires_exact_private_key_not_counts_or_size(monkeypatch, matched):
    os_counts = dict(
        pending_blocks=2, physical_release_verified=False, accounting_or_execution_authority=False
    )
    typed_counts = dict(
        positive_typed_free_returns=2,
        physical_release_verified=False,
        accounting_or_execution_authority=False,
    )
    phases = {0xFEED: 3, 0xFEED + 1: 3} if matched else {0xBEEF: 3, 0xBEEF + 1: 3}
    obj = object.__new__(m.RMOSRWLockComparison)
    obj.os_blocks = SimpleNamespace(sample=lambda: dict(os_counts))
    obj.locks = SimpleNamespace(
        _snapshot=lambda: (dict(typed_counts), phases),
        sample=lambda: dict(typed_counts),
        coverage=coverage,
    )
    monkeypatch.setattr(m, "_phases", lambda trace: {0xFEED: 1, 0xFEED + 1: 1})
    result = obj.sample()
    assert result["OS_pending_with_same_positive_typed_free"] == (2 if matched else 0)
    assert result["OS_pending_without_same_positive_typed_free"] == (0 if matched else 2)
    assert result["pending_blocks"] == 2  # Never rewrite old observation into a zero.
    assert result["comparison_is_whole_GPU_return_or_settlement_authority"] is False


@pytest.mark.parametrize("failure", [None, 1, 2])
def test_composite_partial_enter_closes_both_and_never_restarts(monkeypatch, failure):
    traces = []

    class Trace:
        def __init__(self, *a):
            self.index = len(traces) + 1
            self.closed = False
            traces.append(self)

        def __enter__(self):
            if self.index == failure:
                self.closed = True
                raise OSError("TEST-partial")
            return self

        def __exit__(self, *exc):
            self.closed = True

    monkeypatch.setattr(m, "RMOSBlockCallerTrace", Trace)
    monkeypatch.setattr(m, "RMRWLockTrace", Trace)
    obj = m.RMOSRWLockComparison(lambda: None, 77, 4)
    if failure:
        with pytest.raises(OSError):
            obj.__enter__()
        assert all(t.closed for t in traces[:failure])
    else:
        with obj:
            pass
        assert obj.closed
    with pytest.raises(ValueError):
        obj.__enter__()


@pytest.mark.parametrize("fault", [None, "cycle", "lookup", "revoked"])
def test_private_phase_reader_bounded_owned_map_and_current_checks(fault):
    checks = []

    def fresh():
        checks.append(1)
        if fault == "revoked":
            raise PermissionError

    def next_key(previous):
        fresh()
        return 0xFEED if previous is None or fault == "cycle" else None

    def bpf(cmd, raw):
        fd, _, key, value, _ = struct.unpack("=IIQQQ", raw)
        assert cmd == 1 and fd == 19 and c.c_uint64.from_address(key).value == 0xFEED
        if fault == "lookup":
            raise OSError
        c.memmove(value, struct.pack("=Q", 3), 8)

    trace = SimpleNamespace(
        _next_key=next_key, _fresh=fresh, _bpf=bpf, objects_fd=19, OBJECT_VALUE_BYTES=8
    )
    if fault is None:
        assert m._phases(trace) == {0xFEED: 3} and len(checks) >= 3
    else:
        with pytest.raises((ValueError, OSError)):
            m._phases(trace)


@pytest.mark.parametrize("fault", ["os-race", "typed-race", "phase", "missing", "missed"])
def test_comparison_incomplete_or_raced_never_changes_raw_counts(monkeypatch, fault):
    obj = object.__new__(m.RMOSRWLockComparison)
    reads = []

    def sample():
        reads.append(1)
        return dict(pending_blocks=3 if fault == "os-race" and len(reads) > 1 else 2)

    typed = dict(positive_typed_free_returns=2)
    rows = coverage()
    if fault == "missed":
        rows[0]["kernel_probe_missed"] = 1
    obj.os_blocks = SimpleNamespace(sample=sample)
    obj.locks = SimpleNamespace(
        _snapshot=lambda: (typed, {0xFEED: 3}),
        sample=lambda: dict(typed, extra=1) if fault == "typed-race" else typed,
        coverage=lambda: rows,
    )
    phases = (
        {0xFEED: 4, 0xFEED + 1: 1}
        if fault == "phase"
        else {0xFEED: 1}
        if fault == "missing"
        else {0xFEED: 1, 0xFEED + 1: 1}
    )
    monkeypatch.setattr(m, "_phases", lambda original: phases)
    with pytest.raises(ValueError):
        obj.sample()
