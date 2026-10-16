"""TEST syscall/opaque argument fixtures. Never actual page/GPU return proof."""

import ctypes as c
import hashlib
import struct
from io import StringIO
from types import SimpleNamespace

import pytest
import test_runtime_rm_shared_probe as shared
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_system_pages_trace as m
from gpu_platform_agent import runtime_target_driver_trace as target


class VM(prior.VM):
    def __init__(self):
        super().__init__(rm=True)

    def instructions(self, kind):
        return target.instructions(17, 18, 19, 77, 4, kind, rm=True, rm_system_pages=True)

    def allocate(self, pointer=0x6000, *, tid=41, group=77, status=0):
        self.event("create-entry", tid=tid, group=group, output=0xDEAD, size=pointer)
        self.event("create-return", tid=tid, group=group, status=status)


@pytest.mark.parametrize("pointer", [1, 0x6000, 2**32 + 17, 0xFFFF000012345678])
def test_success_uses_original_second_argument_without_dereference(pointer):
    v = VM()
    v.allocate(pointer)
    assert set(v.objects) == {pointer} and v.counts[:5] == [1, 1, 0, 0, 0]
    v.event("destroy-entry", pid=99, tid=100, group=999, target=pointer)
    assert v.get(v.objects[pointer]) == 2
    v.event("destroy-return", pid=99, tid=100, group=999, status=0xDEAD)
    assert v.get(v.objects[pointer]) == 3 and v.counts[:5] == [1, 1, 1, 1, 0]


@pytest.mark.parametrize(
    "fault",
    [
        "null",
        "nonzero-status",
        "pointer-return",
        "nested",
        "duplicate",
        "reuse",
        "double-free",
        "limit",
        "thread-full",
        "object-full",
    ],
)
def test_failure_or_ambiguity_latches_error_without_retry(fault):
    v = VM()
    if fault == "thread-full":
        v.full = True
    if fault == "object-full":
        v.object_full = True
    if fault == "limit":
        v.put(0x2018, target.LIMIT)
    if fault == "nested":
        v.event("create-entry", size=0x6000)
    v.allocate(
        0 if fault == "null" else 0x6000,
        status=0x6000 if fault == "pointer-return" else 1 if fault == "nonzero-status" else 0,
    )
    if fault == "duplicate":
        v.allocate(tid=42)
    if fault == "reuse":
        v.free()
        v.allocate(tid=42)
    if fault == "double-free":
        v.event("destroy-entry", tid=100)
        v.event("destroy-entry", tid=101)
    assert v.counts[4] > 0


def test_interleaved_threads_and_foreign_creation_not_adopted():
    v = VM()
    v.allocate(0xFFFF, group=999)
    assert not v.objects
    v.event("create-entry", size=0x6001, tid=41)
    v.event("create-entry", size=0x6002, tid=42)
    v.event("create-return", tid=42)
    v.event("create-return", tid=41)
    v.free(0xFFFF)
    v.free(0x6001, tid=100)
    v.free(0x6002, tid=101)
    assert v.counts[:5] == [2, 2, 2, 2, 0]
    assert all(v.get(a) == 3 for a in v.objects.values())


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_missing_callback_cannot_produce_complete_positive_history(missing):
    v = VM()
    for kind in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if kind != missing:
            v.event(kind, size=0x6000)
    assert v.counts[:5] != [1, 1, 1, 1, 0]


@pytest.mark.parametrize(
    "extra",
    [
        dict(rm=False),
        dict(rm_system_pages=1),
        dict(all_rm_blocks=True),
        dict(rm_rwlock=True),
        dict(all_rm_blocks=True, rm_block_sizes=True),
        dict(all_rm_blocks=True, rm_block_sizes=True, rm_block_callers=True),
    ],
)
def test_new_mode_cannot_silently_change_other_contracts(extra):
    args = dict(rm=True, rm_system_pages=True)
    args.update(extra)
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", **args)


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_CFG_and_no_kernel_memory_read_helper(monkeypatch, kind):
    original = target.instructions
    raw = VM().instructions(kind)
    assert not any(op == 0x85 and imm == 113 for op, _, _, imm in struct.iter_unpack("=BBhi", raw))
    monkeypatch.setattr(
        prior.m, "instructions", lambda *a, **kw: original(*a, **kw, rm_system_pages=True)
    )
    prior.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def native(monkeypatch, **kw):
    trace, state = prior.native_backend(monkeypatch, True, **kw)
    monkeypatch.setattr(prior.original_tests.m, "CREATE", b"nv_alloc_system_pages\0")
    monkeypatch.setattr(prior.original_tests.m, "DESTROY", b"nv_free_system_pages\0")
    trace.__class__ = m.RMSystemPagesTrace
    trace.CREATE_FUNCTION, trace.DESTROY_FUNCTION = (
        b"nv_alloc_system_pages\0",
        b"nv_free_system_pages\0",
    )
    trace.scope_pin = trace._scope()

    class Path(prior.original_tests.m.Path):
        def open(self):
            return StringIO(
                ""
                if state["fault"] == "notrace"
                else "nv_alloc_system_pages [nvidia]\nnv_free_system_pages [nvidia]\n"
            )

    monkeypatch.setattr(prior.original_tests.m, "Path", Path)
    return trace, state


def test_owned_normal_wrappers_single_use_and_fifteen_FDs(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert trace.closed and len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_partial_setup_closes_only_owned_FDs(monkeypatch, fail_at):
    trace, state = native(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["probe-miss", "recursion", "cookie", "foreign-prog", "notrace"])
def test_missing_or_wrong_native_coverage_rejects_and_cleans(monkeypatch, fault):
    trace, state = native(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize(
    "field,value",
    [
        ("group_id", 78),
        ("level", 3),
        ("rm", False),
        ("CREATE_FUNCTION", b"other\0"),
        ("DESTROY_FUNCTION", b"nv_free_pages\0"),
    ],
)
def test_original_scope_never_rebased_and_cleanup_remains_available(monkeypatch, field, value):
    trace, state = native(monkeypatch)
    trace.__enter__()
    setattr(trace, field, value)
    with pytest.raises(ValueError):
        trace.sample()
    trace.close()
    assert state["closed"] == list(reversed(trace.fds))


@pytest.fixture
def reader(monkeypatch):
    trace = object.__new__(m.RMSystemPagesTrace)
    trace.map_fd = 17
    trace._fresh = lambda: None
    state = SimpleNamespace(phases={0xFEED: 3}, reads=0, raw=[0, 1, 1, 1, 1, 1, 0, 0])
    monkeypatch.setattr(m, "_phases", lambda _: dict(state.phases))

    def bpf(command, raw):
        assert command == 1
        fd, _, _, value, _ = struct.unpack("=IIQQQ", raw)
        assert fd == 17
        state.reads += 1
        if getattr(state, "race", False) and state.reads > 1:
            state.raw[2] += 1
        c.memmove(value, struct.pack("=8Q", *state.raw), 64)

    trace._bpf = bpf
    return trace, state


def test_positive_page_wrapper_history_not_bytes_DMA_or_return_authority(reader):
    trace, _ = reader
    report = trace.sample()
    assert report["positive_system_page_free_returns"] == 1 and report["pending_blocks"] == 0
    assert not any(
        report[n]
        for n in (
            "page_count_or_bytes_verified",
            "DMA_or_whole_GPU_return_verified",
            "physical_release_verified",
            "accounting_or_execution_authority",
        )
    )
    assert "pointer" not in report and "phases" not in report


@pytest.mark.parametrize(
    "fault", ["missing", "invalid-phase", "wrong-phase", "error", "race", "inflight-create"]
)
def test_reader_missing_raced_or_inconsistent_history_rejected(reader, fault):
    trace, state = reader
    if fault == "missing":
        state.phases.clear()
    elif fault == "invalid-phase":
        state.phases[0xFEED] = 4
    elif fault == "wrong-phase":
        state.phases[0xFEED] = 1
    elif fault == "error":
        state.raw[6] = 1
    elif fault == "race":
        state.race = True
    else:
        state.raw[2] = 2
    with pytest.raises(ValueError):
        trace.sample()


def test_original_page_trace_setup_failure_cleans_existing_roots_and_traces(monkeypatch):
    shared.test_whole_own_probe_partial_failure_closes_each_root_and_fd_once(
        monkeypatch, "trace-enter3", True
    )


@pytest.mark.parametrize("value", [None, 0, 1, "yes", {}])
def test_opt_in_must_be_explicit_bool_before_any_IO(monkeypatch, value):
    monkeypatch.setattr(shared.m, "_context", lambda *a, **kw: pytest.fail("no context IO"))
    with pytest.raises(ValueError):
        shared.m.probe(
            boot_id="TEST", gpu_uuid="TEST", current=lambda: None, observe_system_pages=value
        )


def test_previous_twenty_four_instruction_hashes_unchanged():
    # Frozen preceding source, not a second implementation of this generator.
    import json
    from pathlib import Path

    proof = json.loads(
        (
            Path(__file__).resolve().parents[1]
            / "docs/evidence/rm-rwlock-positive-destruction-v0663-2026-10-16.json"
        ).read_text()
    )
    for name, rm, all_rm, sizes, callers in [
        ("RM624", True, False, False, False),
        ("UVM", False, False, False, False),
        ("all-RM", True, True, False, False),
        ("sizes", True, True, True, False),
        ("callers", True, True, True, True),
    ]:
        hashes = [
            hashlib.sha256(
                target.instructions(
                    17,
                    18,
                    19,
                    77,
                    4,
                    k,
                    rm=rm,
                    all_rm_blocks=all_rm,
                    rm_block_sizes=sizes,
                    rm_block_callers=callers,
                )
            ).hexdigest()
            for k in ("create-entry", "create-return", "destroy-entry", "destroy-return")
        ]
        assert hashes == proof["implementation"]["legacy_twenty_bytecode_SHA"][name]
    assert [
        hashlib.sha256(
            target.instructions(17, 18, 19, 77, 4, k, rm=True, rm_rwlock=True)
        ).hexdigest()
        for k in ("create-entry", "create-return", "destroy-entry", "destroy-return")
    ] == [
        "2737493c4ddd6b3c8487c96f830927acf10e0800a1b9b4eacadce4e10df1507b",
        "91b23c87528301019d178f7e93d5aa3a51c5df5c8d0e0f81502d145ec8000652",
        "f2d44a98ce0f8f6d7383ebf82ff376f96148e339660ead7d49a83d454b899022",
        "85a048d560ea44f10d807dc23b80dcabf1d31ab116593b16863d1916f7a7564d",
    ]
