"""TEST public 6th output/void release ABI; seventh slot is deliberate poison."""

import ctypes as c
import hashlib
import json
import struct
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_rm_dma_map_trace as dma_tests
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_dmabuf_import as imp
from gpu_platform_agent import runtime_rm_dmabuf_import_trace as m
from gpu_platform_agent import runtime_target_driver_trace as target


class VM(prior.VM):
    THREAD_BYTES, OBJECT_BYTES = 32, 32

    def __init__(self):
        super().__init__(rm=True)

    def instructions(self, kind):
        return target.instructions(17, 18, 19, 77, 4, kind, rm=True, rm_dmabuf_import=True)

    def create_import(self, *, target=0x7000, fd=19, device=0x8000, status=0, group=77, tid=41):
        self.put(0x5000, 0)
        self.event(
            "create-entry",
            tid=tid,
            group=group,
            arguments=(device, fd, 0, 0x9000, 0x9010, 0x5000, 0xDEAD),
        )
        self.put(0x5000, target)
        self.event("create-return", tid=tid, group=group, status=status)

    def release(self, *, target=0x7000, tid=100):
        self.event("destroy-entry", pid=99, tid=tid, group=999, target=target)
        self.event(
            "destroy-return", pid=99, tid=tid, group=999, status=0xDEAD
        )  # void, not NV_STATUS.


@pytest.mark.parametrize("pointer", [1, 0x7000, 2**32 + 1, 0xFFFF000012340000])
def test_sixth_output_not_poisoned_seventh_and_same_void_release_keep_original_input(pointer):
    v = VM()
    v.create_import(target=pointer)
    row = v.objects[pointer]
    assert [v.get(row + i * 8) for i in range(4)] == [1, 0x8000, 19, 41 << 32 | 41]
    v.release(target=pointer)
    assert v.counts[:5] == [1, 1, 1, 1, 0] and v.get(row) == 3 and not v.threads


@pytest.mark.parametrize(
    "fault",
    [
        "status",
        "null",
        "device",
        "negative-fd",
        "read",
        "thread-full",
        "object-full",
        "limit",
        "nested",
        "duplicate",
        "ABA",
        "double-release",
        "delete",
    ],
)
def test_all_missing_ambiguous_duplicate_or_restarted_inputs_are_errors(fault):
    v = VM()
    if fault == "read":
        v.read_error = True
    if fault == "thread-full":
        v.full = True
    if fault == "object-full":
        v.object_full = True
    if fault == "limit":
        v.put(0x2018, target.LIMIT)
    if fault == "nested":
        v.event("create-entry", arguments=(0x8000, 19, 0, 0, 0, 0x5000, 0xDEAD))
    v.create_import(
        target=0 if fault == "null" else 0x7000,
        fd=-1 if fault == "negative-fd" else 19,
        device=0 if fault == "device" else 0x8000,
        status=1 if fault == "status" else 0,
    )
    if fault == "duplicate":
        v.create_import(tid=42)
    if fault == "delete":
        v.delete_error = True
    if fault == "double-release":
        v.event("destroy-entry", tid=100, target=0x7000)
        v.event("destroy-entry", tid=101, target=0x7000)
    else:
        v.release()
    if fault == "ABA":
        v.create_import(tid=42)
    assert v.counts[4] > 0


def test_foreign_scope_or_unseen_release_never_adopted():
    v = VM()
    v.create_import(group=78)
    v.release()
    assert not v.objects and v.counts[:5] == [0] * 5


def test_overlapping_original_FD_namespaces_retained_independently():
    v = VM()
    for tid, slot in [(41, 0x5000), (42, 0x5100)]:
        v.event("create-entry", tid=tid, arguments=(0x8000 + tid, 19 + tid, 0, 0, 0, slot, 0xDEAD))
    for tid, slot in [(42, 0x5100), (41, 0x5000)]:
        v.put(slot, 0x7000 + tid)
        v.event("create-return", tid=tid, output=slot)
        row = v.objects[0x7000 + tid]
        assert [v.get(row + i * 8) for i in range(4)] == [1, 0x8000 + tid, 19 + tid, 41 << 32 | tid]
        v.release(target=0x7000 + tid, tid=100 + tid)
    assert v.counts[:5] == [2, 2, 2, 2, 0]


@pytest.mark.parametrize(
    "extra",
    [
        dict(rm=False),
        dict(rm_dmabuf_import=1),
        dict(rm_dma=True),
        dict(rm_system_pages=True),
        dict(rm_rwlock=True),
        dict(all_rm_blocks=True),
        dict(all_rm_blocks=True, rm_block_sizes=True, rm_block_callers=True),
    ],
)
def test_mode_is_explicit_and_exclusive(extra):
    kw = dict(rm=True, rm_dmabuf_import=True)
    kw.update(extra)
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", **kw)


def test_all_prior_thirty_two_programs_unchanged():
    proof = json.loads(
        (
            Path(__file__).parents[1]
            / "docs/evidence/linux-dmabuf-export-lifetime-v0667-2026-10-16.json"
        ).read_bytes()
    )
    modes = [
        ("RM624", dict(rm=True)),
        ("UVM", dict(rm=False)),
        ("all-RM", dict(rm=True, all_rm_blocks=True)),
        ("sizes", dict(rm=True, all_rm_blocks=True, rm_block_sizes=True)),
        ("callers", dict(rm=True, all_rm_blocks=True, rm_block_sizes=True, rm_block_callers=True)),
        ("rwlock", dict(rm=True, rm_rwlock=True)),
        ("system-pages", dict(rm=True, rm_system_pages=True)),
        ("DMA", dict(rm=True, rm_dma=True)),
    ]
    for name, kw in modes:
        expected = (
            proof["implementation"]["DMA_four_bytecode_SHA"]
            if name == "DMA"
            else proof["implementation"]["legacy_twenty_eight_bytecode_SHA"][name]
        )
        assert [
            hashlib.sha256(target.instructions(17, 18, 19, 77, 4, k, **kw)).hexdigest()
            for k in ["create-entry", "create-return", "destroy-entry", "destroy-return"]
        ] == expected


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_new_CFG_has_no_unreachable_or_tail_jumps(monkeypatch, kind):
    original = target.instructions
    monkeypatch.setattr(
        prior.m, "instructions", lambda *a, **kw: original(*a, **kw, rm_dmabuf_import=True)
    )
    prior.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def native(monkeypatch, **kw):
    trace, state = dma_tests.native(monkeypatch, **kw)
    monkeypatch.setattr(prior.original_tests.m, "CREATE", b"nv_dma_import_from_fd\0")
    monkeypatch.setattr(prior.original_tests.m, "DESTROY", b"nv_dma_release_dma_buf\0")
    trace.__class__ = m.RMDMABufImportTrace
    trace.CREATE_FUNCTION, trace.DESTROY_FUNCTION = (
        b"nv_dma_import_from_fd\0",
        b"nv_dma_release_dma_buf\0",
    )
    trace.scope_pin = trace._scope()

    class P(prior.original_tests.m.Path):
        def open(self):
            return StringIO(
                ""
                if state["fault"] == "notrace"
                else "nv_dma_import_from_fd [nvidia]\nnv_dma_release_dma_buf [nvidia]\n"
            )

    monkeypatch.setattr(prior.original_tests.m, "Path", P)
    return trace, state


def test_original_three_maps_fifteen_FDs_closed(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert trace.closed and len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_each_partial_setup_closes_original_FDs(monkeypatch, fail_at):
    trace, state = native(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["probe-miss", "recursion", "cookie", "foreign-prog", "notrace"])
def test_coverage_miss_or_foreign_object_rejected(monkeypatch, fault):
    trace, state = native(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.fixture
def reader(monkeypatch):
    trace = object.__new__(m.RMDMABufImportTrace)
    trace.map_fd = 17
    trace.owner = (41, 41)
    trace.current = lambda: None
    trace._fresh = lambda: None
    imported = object.__new__(imp.OwnDMABufImport)
    imported.created = True
    imported.owner = trace.owner
    imported.current = trace.current
    imported.fd = 19
    imported._fresh = lambda: None
    state = SimpleNamespace(
        raw=[0, 1, 1, 1, 1, 1, 0, 0], rows={0x7000: (3, 0x8000, 19, 41 << 32 | 41)}, reads=0
    )

    def bpf(command, raw):
        assert command == 1
        fd, _, _, value, _ = struct.unpack("=IIQQQ", raw)
        assert fd == 17
        state.reads += 1
        if getattr(state, "race", False) and state.reads > 1:
            state.raw[2] += 1
        c.memmove(value, struct.pack("=8Q", *state.raw), 64)

    trace._bpf = bpf
    monkeypatch.setattr(m, "_rows", lambda _: dict(state.rows))
    return trace, imported, state


def test_positive_same_import_release_is_not_exporter_or_physical_return(reader):
    trace, imported, state = reader
    result = trace.sample_for_import(imported)
    assert (
        result["original_FD_and_creator_matches"]
        == result["positive_same_import_release_returns"]
        == 1
    )
    assert (
        not result["exporter_or_peer_or_whole_return_verified"]
        and not result["physical_release_verified"]
        and not result["accounting_or_execution_authority"]
    )
    assert "0x7000" not in str(result) and "fd" not in result and "pointer" not in result


@pytest.mark.parametrize(
    "fault",
    [
        "FD",
        "creator",
        "device",
        "phase",
        "missing",
        "error",
        "incomplete",
        "race",
        "owner",
        "current",
        "not-created",
        "type",
    ],
)
def test_other_FD_namespace_scope_or_incomplete_snapshot_not_promoted(reader, fault):
    trace, imported, state = reader
    if fault in {"FD", "creator", "device", "phase"}:
        row = list(state.rows[0x7000])
        row[{"phase": 0, "device": 1, "FD": 2, "creator": 3}[fault]] = (
            0 if fault == "device" else 4 if fault == "phase" else 99
        )
        state.rows[0x7000] = tuple(row)
    elif fault == "missing":
        state.rows.clear()
    elif fault == "error":
        state.raw[6] = 1
    elif fault == "incomplete":
        state.raw[2] = 2
    elif fault == "race":
        state.race = True
    elif fault == "owner":
        imported.owner = (42, 42)
    elif fault == "current":
        imported.current = lambda: None
    elif fault == "not-created":
        imported.created = False
    else:
        imported = SimpleNamespace()
    with pytest.raises(ValueError):
        trace.sample_for_import(imported)
