"""Deterministic TEST DMA public-ABI/map ports, never hardware DMA authority."""

import ctypes as c
import hashlib
import struct
from io import StringIO
from types import SimpleNamespace

import pytest
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_dma_map_trace as m
from gpu_platform_agent import runtime_rm_system_pages_trace as pages_module
from gpu_platform_agent import runtime_target_driver_trace as target


class VM(prior.VM):
    THREAD_BYTES, OBJECT_BYTES = 48, 32

    def __init__(self):
        super().__init__(rm=True)

    def instructions(self, kind):
        return target.instructions(17, 18, 19, 77, 4, kind, rm=True, rm_dma=True)

    def map(
        self,
        *,
        backing=0x6000,
        mapping=0x7000,
        slot=0x5000,
        device=0x8000,
        count=4,
        status=0,
        tid=41,
        group=77,
    ):
        self.put(slot, backing)
        self.event(
            "create-entry",
            tid=tid,
            group=group,
            output=slot,
            arguments=(device, count, 0x9000, 0, 0, slot),
        )
        self.put(slot, mapping)
        self.event("create-return", tid=tid, group=group, output=slot, status=status)

    def unmap(self, *, mapping=0x7000, slot=0x5100, device=0x8000, count=4, status=0, tid=100):
        self.put(slot, mapping)
        self.event(
            "destroy-entry",
            pid=99,
            tid=tid,
            group=999,
            output=slot,
            arguments=(device, count, 0x9000, slot),
        )
        # The public input/output slot may be changed by unmap. NEVER re-read it to identify a completed mapping.
        self.put(slot, 0xDEAD)
        self.event("destroy-return", pid=99, tid=tid, group=999, output=slot, status=status)


@pytest.mark.parametrize("mapping", [1, 0x7000, 2**32 + 5, 0xFFFF000012340000])
@pytest.mark.parametrize("backing", [0, 0x6000])
def test_public_map_output_to_same_unmap_input_different_slot_thread_and_scope(mapping, backing):
    v = VM()
    v.map(mapping=mapping, backing=backing)
    ptr = v.objects[mapping]
    assert [v.get(ptr + 8 * i) for i in range(4)] == [1, 0x8000, 4, backing]
    v.unmap(mapping=mapping)
    assert v.counts[:5] == [1, 1, 1, 1, 0] and v.get(ptr) == 3 and not v.threads


@pytest.mark.parametrize(
    "fault",
    [
        "map-status",
        "null-map",
        "null-device",
        "zero-count",
        "map-read",
        "unmap-status",
        "wrong-device",
        "wrong-count",
        "unmap-read",
        "duplicate",
        "reuse",
        "double-unmap",
        "nested-map",
        "limit",
        "threads-full",
        "objects-full",
        "delete",
    ],
)
def test_failure_mismatch_missing_and_ABA_are_errors_never_adoption(fault):
    v = VM()
    if fault == "map-read":
        v.read_error = True
    if fault == "threads-full":
        v.full = True
    if fault == "objects-full":
        v.object_full = True
    if fault == "limit":
        v.put(0x2018, target.LIMIT)
    if fault == "nested-map":
        v.put(0x5000, 0x6000)
        v.event("create-entry", arguments=(0x8000, 4, 0x9000, 0, 0, 0x5000))
    v.map(
        status=1 if fault == "map-status" else 0,
        mapping=0 if fault == "null-map" else 0x7000,
        device=0 if fault == "null-device" else 0x8000,
        count=0 if fault == "zero-count" else 4,
    )
    if fault == "unmap-read":
        v.read_error = True
    if fault == "delete":
        v.delete_error = True
    if fault == "duplicate":
        v.map(tid=42)
    elif fault == "double-unmap":
        v.put(0x5100, 0x7000)
        for tid in [100, 101]:
            v.event("destroy-entry", tid=tid, output=0x5100, arguments=(0x8000, 4, 0x9000, 0x5100))
    else:
        v.unmap(
            status=1 if fault == "unmap-status" else 0,
            device=0x8001 if fault == "wrong-device" else 0x8000,
            count=5 if fault == "wrong-count" else 4,
        )
        if fault == "reuse":
            v.map(tid=42)
    assert v.counts[4] > 0


def test_foreign_map_cannot_become_discovered_mapping():
    v = VM()
    v.map(group=78)
    v.unmap()
    assert not v.objects and v.counts[:5] == [0] * 5


def test_overlapping_threads_retain_distinct_original_backing_device_and_count():
    v = VM()
    v.put(0x5000, 0x6001)
    v.event("create-entry", tid=41, output=0x5000, arguments=(0x8001, 3, 0x9000, 0, 0, 0x5000))
    v.put(0x5100, 0x6002)
    v.event("create-entry", tid=42, output=0x5100, arguments=(0x8002, 5, 0x9000, 0, 0, 0x5100))
    v.put(0x5100, 0x7002)
    v.event("create-return", tid=42, output=0x5100)
    v.put(0x5000, 0x7001)
    v.event("create-return", tid=41, output=0x5000)
    v.unmap(mapping=0x7001, device=0x8001, count=3)
    v.unmap(mapping=0x7002, device=0x8002, count=5)
    assert v.counts[:5] == [2, 2, 2, 2, 0]


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_lost_callback_never_balanced(missing):
    v = VM()
    v.put(0x5000, 0x6000)
    for kind in ["create-entry", "create-return", "destroy-entry", "destroy-return"]:
        if kind == "create-return":
            v.put(0x5000, 0x7000)
        if kind == missing:
            continue
        args = (
            (0x8000, 4, 0x9000, 0, 0, 0x5000)
            if kind == "create-entry"
            else (0x8000, 4, 0x9000, 0x5000)
        )
        v.event(kind, output=0x5000, arguments=args if kind.endswith("entry") else None)
    assert v.counts[:5] != [1, 1, 1, 1, 0]


@pytest.mark.parametrize(
    "extra",
    [
        dict(rm=False),
        dict(rm_dma=1),
        dict(rm_system_pages=True),
        dict(rm_rwlock=True),
        dict(all_rm_blocks=True),
        dict(all_rm_blocks=True, rm_block_sizes=True),
        dict(all_rm_blocks=True, rm_block_sizes=True, rm_block_callers=True),
    ],
)
def test_DMA_mode_cannot_be_combined_or_enabled_implicitly(extra):
    kw = dict(rm=True, rm_dma=True)
    kw.update(extra)
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", **kw)


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_CFG_no_unreachable_or_tail_jumps(monkeypatch, kind):
    original = target.instructions
    monkeypatch.setattr(prior.m, "instructions", lambda *a, **kw: original(*a, **kw, rm_dma=True))
    prior.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def native(monkeypatch, **kw):
    trace, state = prior.native_backend(monkeypatch, True, **kw)
    monkeypatch.setattr(prior.original_tests.m, "CREATE", b"nv_dma_map_alloc\0")
    monkeypatch.setattr(prior.original_tests.m, "DESTROY", b"nv_dma_unmap_alloc\0")
    trace.__class__ = m.RMDMAMapTrace
    trace.CREATE_FUNCTION, trace.DESTROY_FUNCTION = b"nv_dma_map_alloc\0", b"nv_dma_unmap_alloc\0"
    trace.scope_pin = trace._scope()

    class Path(prior.original_tests.m.Path):
        def open(self):
            return StringIO(
                ""
                if state["fault"] == "notrace"
                else "nv_dma_map_alloc [nvidia]\nnv_dma_unmap_alloc [nvidia]\n"
            )

    monkeypatch.setattr(prior.original_tests.m, "Path", Path)
    return trace, state


def test_closed_three_map_layout_and_original_fifteen_FDs(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert len(trace.fds) == 15 and trace.closed and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_each_partial_setup_closes_original_FDs(monkeypatch, fail_at):
    trace, state = native(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["probe-miss", "recursion", "cookie", "foreign-prog", "notrace"])
def test_missing_or_wrong_coverage_never_qualified(monkeypatch, fault):
    trace, state = native(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.fixture
def reader(monkeypatch):
    trace = object.__new__(m.RMDMAMapTrace)
    trace.map_fd = 17
    trace._fresh = lambda: None
    state = SimpleNamespace(
        raw=[0, 1, 1, 1, 1, 1, 0, 0], rows={0x7000: (3, 0x8000, 4, 0x6000)}, reads=0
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
    return trace, state


def test_local_unmap_keeps_exporter_and_whole_DMA_authority_false(reader):
    trace, state = reader
    report = trace.sample()
    assert report["positive_local_unmap_returns"] == 1 and report["pending_blocks"] == 0
    assert (
        report["null_backing_inputs"] == 0
        and not report["imported_exporter_or_peer_unmap_verified"]
    )
    assert (
        not report["whole_DMA_return_verified"]
        and not report["physical_release_verified"]
        and not report["accounting_or_execution_authority"]
    )
    assert "backing" not in report and "pointer" not in report and "0x7000" not in str(report)
    state.rows[0x7000] = (3, 0x8000, 4, 0)
    assert trace.sample()["null_backing_inputs"] == 1


@pytest.mark.parametrize(
    "fault", ["missing", "phase", "device", "count", "incomplete", "error", "race", "inflight"]
)
def test_unstable_or_inconsistent_snapshot_rejected(reader, fault):
    trace, state = reader
    if fault == "missing":
        state.rows.clear()
    elif fault == "phase":
        state.rows[0x7000] = (4, 0x8000, 4, 0x6000)
    elif fault == "device":
        state.rows[0x7000] = (3, 0, 4, 0x6000)
    elif fault == "count":
        state.rows[0x7000] = (3, 0x8000, 0, 0x6000)
    elif fault == "incomplete":
        state.rows[0x7000] = (1, 0x8000, 4, 0x6000)
    elif fault == "error":
        state.raw[6] = 1
    elif fault == "race":
        state.race = True
    else:
        state.raw[2] = 2
    with pytest.raises(ValueError):
        trace.sample()


@pytest.fixture
def pair(monkeypatch):
    pages = object.__new__(pages_module.RMSystemPagesTrace)
    dma = object.__new__(m.RMDMAMapTrace)

    def current():
        return None

    for trace in (pages, dma):
        trace.owner = (41, 41)
        trace.group_id = 77
        trace.level = 4
        trace.current = current
        trace.cpus = (0, 1, 19)
        trace.sample = lambda: dict(captured_blocks=1)
    state = SimpleNamespace(page_phases={0x6000: 3}, dma_rows={0x7000: (3, 0x8000, 4, 0x6000)})
    monkeypatch.setattr(m, "_phases", lambda _: dict(state.page_phases))
    monkeypatch.setattr(m, "_rows", lambda _: dict(state.dma_rows))
    return pages, dma, state


def test_exact_original_backing_not_same_count_or_unrelated_address(pair):
    pages, dma, state = pair
    result = m.linked_sample(pages, dma)
    assert (
        result["exact_backing_links"]
        == result["positive_unmapped_backings_with_positive_page_free"]
        == 1
    )
    assert not result["whole_return_or_accounting_or_execution_authority"]
    state.dma_rows[0x7000] = (3, 0x8000, 4, 0x6001)
    result = m.linked_sample(pages, dma)
    assert result["exact_backing_links"] == 0 and result["unlinked_or_preexisting_inputs"] == 1
    assert result["positive_unmapped_backings_with_positive_page_free"] == 0


@pytest.mark.parametrize("phase", [1, 2])
def test_backing_page_must_also_have_positive_free_for_completed_link(pair, phase):
    pages, dma, state = pair
    state.page_phases[0x6000] = phase
    assert m.linked_sample(pages, dma)["positive_unmapped_backings_with_positive_page_free"] == 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("owner", (99, 99)),
        ("group_id", 78),
        ("level", 3),
        ("current", lambda: None),
        ("cpus", (0,)),
    ],
)
def test_foreign_scope_cannot_link_even_equal_pointer(pair, field, value):
    pages, dma, _ = pair
    setattr(dma, field, value)
    with pytest.raises(ValueError):
        m.linked_sample(pages, dma)


@pytest.mark.parametrize("fault", ["counter-race", "map-missing"])
def test_linked_snapshot_race_or_missing_rows_denied(pair, fault):
    pages, dma, state = pair
    if fault == "map-missing":
        state.dma_rows.clear()
    else:
        calls = []

        def sample():
            calls.append(1)
            return dict(captured_blocks=len(calls))

        pages.sample = sample
    with pytest.raises(ValueError):
        m.linked_sample(pages, dma)


@pytest.mark.parametrize("contiguous", [False, True])
@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "pending",
        "register",
        "allocate",
        "duplicate",
        "source-free",
        "last-free",
        "close-gpu",
        "close-control",
        "trace-enter3",
        "trace-enter4",
        "coverage",
        "current",
    ],
)
def test_original_shared_probe_DMA_and_contiguous_cleanup_contract(monkeypatch, contiguous, fault):
    import test_runtime_rm_shared_probe as shared

    shared.test_whole_own_probe_partial_failure_closes_each_root_and_fd_once(
        monkeypatch, fault, True, contiguous, True
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(contiguous=1),
        dict(contiguous=True),
        dict(observe_dma=True),
        dict(observe_dma=1),
        dict(observe_system_pages=True, observe_dma=None),
    ],
)
def test_explicit_modes_rejected_before_any_context_IO(monkeypatch, kwargs):
    from gpu_platform_agent import runtime_rm_shared_probe as shared

    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no context IO"))
    with pytest.raises(ValueError):
        shared.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None, **kwargs)


def test_unrelated_NULL_unmap_never_adopts_or_poison_selected_mapping():
    v = VM()
    v.map()
    v.event("destroy-entry", pid=99, tid=100, arguments=(0x8000, 4, 0x9000, 0))
    v.event("destroy-return", pid=99, tid=100)
    assert v.counts[:5] == [1, 1, 0, 0, 0]


def test_previous_system_pages_four_instruction_SHA_unchanged():
    import subprocess
    import types

    old = types.ModuleType("frozen664")
    exec(
        compile(
            subprocess.check_output(
                [
                    "git",
                    "show",
                    "2f7a355:packages/agent/src/gpu_platform_agent/runtime_target_driver_trace.py",
                ]
            ),
            "old",
            "exec",
        ),
        old.__dict__,
    )
    for k in ["create-entry", "create-return", "destroy-entry", "destroy-return"]:
        assert (
            hashlib.sha256(
                target.instructions(17, 18, 19, 77, 4, k, rm=True, rm_system_pages=True)
            ).digest()
            == hashlib.sha256(
                old.instructions(17, 18, 19, 77, 4, k, rm=True, rm_system_pages=True)
            ).digest()
        )


@pytest.mark.parametrize(
    "fault", ["none", "duplicate-key", "current-before", "current-after", "lookup"]
)
def test_private_owned_mapping_row_enumeration_exact_layout_and_loss(monkeypatch, fault):
    reads = []
    fresh = []
    values = {0x7000: (3, 0x8000, 4, 0x6000), 0x7001: (1, 0x8000, 4, 0)}
    keys = iter([0x7000, 0x7000] if fault == "duplicate-key" else [0x7000, 0x7001, None])

    def current():
        fresh.append(1)
        if fault == ("current-before" if len(fresh) == 1 else "current-after"):
            raise PermissionError

    def bpf(command, raw):
        assert command == 1
        fd, _, key, value, _ = struct.unpack("=IIQQQ", raw)
        assert fd == 19
        reads.append(c.c_uint64.from_address(key).value)
        if fault == "lookup":
            raise OSError
        c.memmove(value, struct.pack("=4Q", *values[reads[-1]]), 32)

    trace = SimpleNamespace(_next_key=lambda _: next(keys), _fresh=current, _bpf=bpf, objects_fd=19)
    if fault == "none":
        assert m._rows(trace) == values and reads == [0x7000, 0x7001]
    else:
        with pytest.raises((ValueError, OSError)):
            m._rows(trace)


def test_in_progress_unmap_is_pending_never_positive_return(reader):
    trace, state = reader
    state.raw[5] = 0
    state.rows[0x7000] = (2, 0x8000, 4, 0x6000)
    result = trace.sample()
    assert result["positive_local_unmap_returns"] == 0 and result["pending_blocks"] == 1
