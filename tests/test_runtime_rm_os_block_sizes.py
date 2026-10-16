"""Deterministic TEST BPF/map/syscall ports, never GPU resource attribution."""

import ctypes as c
import errno
import hashlib
import json
import struct
from types import SimpleNamespace

import pytest
import test_runtime_rm_os_block_trace as blocks
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_os_block_sizes as m
from gpu_platform_agent import runtime_target_driver_trace as target


class VM(blocks.VM):
    THREAD_BYTES = 24
    OBJECT_BYTES = 16

    def instructions(self, kind):
        return target.instructions(
            17, 18, 19, 77, 4, kind, rm=True, all_rm_blocks=True, rm_block_sizes=True
        )


@pytest.mark.parametrize("size", [0, 1, 24, 624, 16384, 2**32 - 1, 2**32, 2**64 - 1])
def test_public_u64_size_captured_at_entry_retained_until_exact_free_return(size):
    v = VM()
    v.put(0x5000, 0x6000)
    v.event("create-entry", size=size)
    v.event("create-return", size=999)  # return registers are NOT allocator arguments
    address = v.objects[0x6000]
    assert (v.get(address), v.get(address + 8)) == (1, size)
    v.event("destroy-entry", pid=99, tid=100, group=999)
    assert (v.get(address), v.get(address + 8)) == (2, size)
    v.event("destroy-return", pid=99, tid=100, group=999)
    assert not v.objects and not v.threads and v.counts[:5] == [1, 1, 1, 1, 0]


def test_interleaved_threads_keep_original_size_not_last_request():
    v = VM()
    for i in range(3):
        v.event("create-entry", size=i + 21, tid=41 + i, output=0x5100 + i * 8)
    for i in reversed(range(3)):
        v.put(0x5100 + i * 8, 0x6100 + i * 8)
        v.event("create-return", tid=41 + i, output=0x5100 + i * 8)
    assert sorted(v.get(a + 8) for a in v.objects.values()) == [21, 22, 23]
    for key in list(v.objects):
        v.free(key)
    assert v.counts[:5] == [3, 3, 3, 3, 0]


def test_foreign_cgroup_is_never_adopted():
    v = VM()
    v.allocate(0x6000, 24, group=78)
    v.free()
    assert not v.objects and v.counts[:5] == [0] * 5


@pytest.mark.parametrize(
    "fault", ["duplicate", "ABA", "nested", "status", "null", "lookup", "capacity", "delete"]
)
def test_size_mode_preserves_error_and_ABA_denial(fault):
    v = VM()
    if fault == "lookup":
        v.read_error = True
    if fault == "capacity":
        v.put(0x2018, target.LIMIT)
    v.put(0x5000, 0 if fault == "null" else 0x6000)
    v.event("create-entry", size=24)
    if fault == "nested":
        v.event("create-entry", size=624)
    v.event("create-return", status=1 if fault == "status" else 0)
    if fault in {"duplicate", "ABA"}:
        if fault == "ABA":
            v.event("destroy-entry", tid=100)
        v.allocate(0x6000, 624, tid=42)
    if fault == "delete":
        v.delete_error = True
        v.free()
    assert v.counts[4] > 0


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_missing_callback_never_claims_balanced_size_capture(missing):
    v = VM()
    v.put(0x5000, 0x6000)
    for event in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if event != missing:
            v.event(event, size=24)
    assert v.counts[:5] != [1, 1, 1, 1, 0]


@pytest.mark.parametrize("flag", [None, 0, 1, "size"])
def test_size_flag_is_explicit_bool(flag):
    with pytest.raises(ValueError):
        target.instructions(
            17, 18, 19, 77, 4, "create-entry", rm=True, all_rm_blocks=True, rm_block_sizes=flag
        )


@pytest.mark.parametrize("rm,all_blocks", [(False, False), (False, True), (True, False)])
def test_sizes_never_change_uvm_or_root_only_capture(rm, all_blocks):
    with pytest.raises(ValueError):
        target.instructions(
            17, 18, 19, 77, 4, "create-entry", rm=rm, all_rm_blocks=all_blocks, rm_block_sizes=True
        )


def test_previous_all_rm_four_bytecode_hashes_unchanged():
    assert [
        hashlib.sha256(blocks.VM().instructions(k)).hexdigest()
        for k in ("create-entry", "create-return", "destroy-entry", "destroy-return")
    ] == [
        "47ee6ca756000b15bc0153463eccafe1a81359f7b4273adfe6d175ef31c24cae",
        "a89db99ece902117cbe733d4166ab19354664f484a765dd43654bd501d56154d",
        "f2d44a98ce0f8f6d7383ebf82ff376f96148e339660ead7d49a83d454b899022",
        "a2245b3756548c0cdd74b1f9ce9f328f09298dca9f4953aaf249aee4bf0a7bc9",
    ]


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_size_mode_cfg_has_no_unreachable_instruction_or_tail_jump(monkeypatch, kind):
    original = target.instructions

    def sized(*a, **kw):
        return original(*a, **kw, all_rm_blocks=True, rm_block_sizes=True)

    monkeypatch.setattr(prior.m, "instructions", sized)
    prior.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def native(monkeypatch, **kw):
    trace, state = prior.native_backend(monkeypatch, True, **kw)
    trace.__class__ = m.RMOSBlockSizeTrace
    trace.scope_pin = trace._scope()
    return trace, state


def test_size_maps_own_same_fifteen_fds_and_never_restart(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert trace.closed and len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("field", ["THREAD_VALUE_BYTES", "OBJECT_VALUE_BYTES"])
def test_changed_diagnostic_map_shape_denied_before_reuse(monkeypatch, field):
    trace, state = native(monkeypatch)
    with trace:
        setattr(trace, field, 8)
        with pytest.raises(ValueError):
            trace._fresh()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_each_partial_setup_failure_consumes_only_owned_fds(monkeypatch, fail_at):
    trace, state = native(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.fixture
def reader(monkeypatch):
    trace = object.__new__(m.RMOSBlockSizeTrace)
    trace.map_fd, trace.objects_fd = 17, 19
    state = SimpleNamespace(rows={0xFEED0001: (1, 24), 0xFEED0002: (2, 624)}, checks=0, reads=0)

    def fresh():
        state.checks += 1
        if getattr(state, "revoke", False):
            raise PermissionError("TEST-current-revoked")

    trace._fresh = fresh

    def next_key(previous):
        fresh()
        if getattr(state, "cycle", False) and previous is not None:
            return previous
        keys = list(state.rows)
        i = -1 if previous is None else keys.index(previous)
        return keys[i + 1] if i + 1 < len(keys) else None

    trace._next_key = next_key

    def bpf(command, raw):
        assert command == 1
        fd, _, key, value, _ = struct.unpack("=IIQQQ", raw)
        if fd == 17:
            state.reads += 1
            counts = [0, 2, 2, 2, 1, 0, 0, 0]
            counts = getattr(state, "counts", counts).copy()
            if state.reads == 2 and getattr(state, "mutation", False):
                counts[1:6] = [3, 3, 3, 1, 0]
            if getattr(state, "error", False):
                counts[6] = 1
            c.memmove(value, struct.pack("=QQQQQQQQ", *counts), 64)
        else:
            assert fd == 19
            if getattr(state, "lookup_error", False):
                raise OSError("TEST-map-changed")
            c.memmove(
                value, struct.pack("=QQ", *state.rows[c.c_uint64.from_address(key).value]), 16
            )

    trace._bpf = bpf
    return trace, state


def test_size_summary_contains_no_map_key_or_pointer_and_no_authority(reader):
    trace, state = reader
    result = trace.sample()
    assert result["pending_requests"] == [
        dict(requested_bytes=24, phase="allocated", blocks=1),
        dict(requested_bytes=624, phase="free-entered", blocks=1),
    ]
    assert (
        not result["physical_release_verified"] and not result["accounting_or_execution_authority"]
    )
    assert not result["requested_size_is_physical_size_or_resource_identity"]
    assert all(str(k) not in json.dumps(result) for k in state.rows)
    assert state.reads == 2 and state.checks >= 9


def test_equal_requested_sizes_aggregate_without_allocated_object_identity(reader):
    trace, state = reader
    state.rows[0xFEED0002] = (1, 24)
    state.counts = [0, 2, 2, 2, 0, 0, 0, 0]
    assert trace.sample()["pending_requests"] == [
        dict(requested_bytes=24, phase="allocated", blocks=2)
    ]


def test_zero_pending_returns_empty_histogram_but_no_return_authority(reader):
    trace, state = reader
    state.rows = {}
    state.counts = [0, 2, 2, 2, 2, 2, 0, 0]
    result = trace.sample()
    assert result["pending_requests"] == [] and result["pending_blocks"] == 0
    assert (
        not result["physical_release_verified"] and not result["accounting_or_execution_authority"]
    )


def test_unbounded_iteration_or_replaced_map_is_denied(reader):
    trace, state = reader
    state.rows = {0xFEED0000 + n: (1, 24) for n in range(target.LIMIT + 1)}
    with pytest.raises(ValueError):
        trace.sample()
    assert state.reads == 1


def test_inflight_creation_is_not_a_quiescent_size_snapshot(reader):
    trace, state = reader
    state.counts = [0, 2, 3, 2, 1, 0, 0, 0]
    with pytest.raises(ValueError):
        trace.sample()
    assert state.reads == 1


@pytest.mark.parametrize(
    "fault",
    [
        "cycle",
        "mutation",
        "lookup_error",
        "error",
        "revoke",
        "bad-phase",
        "count-mismatch",
        "free-mismatch",
    ],
)
def test_enumeration_race_error_missing_or_revocation_denies_without_retry(reader, fault):
    trace, state = reader
    if fault == "bad-phase":
        state.rows[0xFEED0001] = (3, 24)
    elif fault == "count-mismatch":
        del state.rows[0xFEED0001]
    elif fault == "free-mismatch":
        state.rows[0xFEED0002] = (1, 624)
    else:
        setattr(state, fault, True)
    with pytest.raises((ValueError, OSError)):
        trace.sample()
    assert state.reads <= 2


@pytest.mark.parametrize("result,error", [(0, 0), (-1, errno.ENOENT), (-1, errno.EPERM), (1, 0)])
def test_next_key_uapi_read_only_original_map_and_enoent_only(result, error):
    trace = object.__new__(m.RMOSBlockSizeTrace)
    trace.objects_fd, trace.bpf_number, trace._fresh = 19, 280, lambda: None
    calls = []

    def syscall(number, command, data, length):
        raw = c.string_at(data, length.value)
        fd, pad, key, following, flags = struct.unpack("=IIQQQ", raw)
        assert number.value == 280 and command.value == 4
        assert (fd, pad, flags) == (19, 0, 0)
        assert key == 0 if not calls else c.c_uint64.from_address(key).value == 0xFEED0001
        c.c_uint64.from_address(following).value = 0xFEED0001
        c.set_errno(error)
        calls.append(1)
        return result

    trace.libc = SimpleNamespace(syscall=syscall)
    if result == 0:
        assert trace._next_key(None) == trace._next_key(0xFEED0001) == 0xFEED0001
    elif error == errno.ENOENT:
        assert trace._next_key(None) is None
    else:
        with pytest.raises(ValueError):
            trace._next_key(None)
