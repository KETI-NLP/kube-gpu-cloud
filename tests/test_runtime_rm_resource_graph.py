"""CPU/TEST public ABI, map CAS and owned graph ports; NOT GPU evidence."""

import copy
import ctypes as c
import struct
from io import StringIO
from types import SimpleNamespace

import pytest
import test_runtime_rm_retirement_trace as prior
import test_runtime_target_driver_trace as trace_tests
from gpu_platform_agent import runtime_rm_resource_graph as m
from gpu_platform_agent import runtime_target_driver_trace as target

MODES = ("rm_system_pages", "rm_dma", "rm_dmabuf_import")


class VM(prior.VM):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode
        self.linked_tables = {
            18: (self.threads, 72),
            19: (self.objects, 8),
            24: ({}, 8),
            25: ({}, 8),
        }
        self.test_arrays = {23: {i: 0x20000 + i * 80 for i in range(1025)}}
        for address in self.test_arrays[23].values():
            for off in range(0, 72, 8):
                self.put(address + off, 0)

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            77,
            4,
            kind,
            rm=True,
            **{self.mode: True},
            rm_resource_generation=(21, 19, 23),
            rm_page_backings=(24, 25) if self.mode == "rm_dma" else None,
        )

    def history(self, token):
        address = self.test_arrays[23][token]
        return tuple(self.get(address + off) for off in range(0, 72, 8))

    def allocate(self, pointer=0x6000, *, tid=41, group=77, status=0, backing=0xA000):
        self.put(0x5000, backing)
        args = {
            "rm_system_pages": (0x8000, pointer),
            "rm_dma": (0x8000, 4, 0x9000, 0, 0, 0x5000),
            "rm_dmabuf_import": (0x8000, 5, 0, 0, 0, 0x5000),
        }[self.mode]
        self.event("create-entry", tid=tid, group=group, arguments=args, output=0x5000)
        self.put(0x5000, pointer)
        self.event("create-return", tid=tid, group=group, status=status)

    def release(self, pointer=0x6000, *, tid=100, status=0):
        self.put(0x5000, pointer)
        args = (0x8000, 4, 0x9000, 0x5000) if self.mode == "rm_dma" else (pointer,)
        self.event("destroy-entry", pid=99, tid=tid, group=999, arguments=args)
        self.event("destroy-return", pid=99, tid=tid, group=999, status=status)

    def backing(self, kind, stamp, pointer=0xA000):
        table = self.linked_tables[23 + kind][0]
        address = 0x18000 + kind * 16
        table[pointer] = address
        self.put(address, stamp)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("pointer", [1, 0x6000, 0xFFFF000012340000])
def test_typed_success_and_reuse_preserve_both_generations(mode, pointer):
    v = VM(mode)
    v.allocate(pointer)
    assert v.history(1)[:3] == (pointer, 17, 3)
    if mode == "rm_dma":
        assert v.history(1)[3:] == (0x8000, 4, 0xA000, 0, 0, 0)
    if mode == "rm_dmabuf_import":
        assert v.history(1)[3:] == (0x8000, 5, 0, 0, 0, 41 << 32 | 41)
    v.release(pointer)
    first = v.history(1)
    assert first[2] == 27
    v.allocate(pointer, tid=42)
    v.release(pointer, tid=101)
    assert v.history(1) == first and v.history(2)[:3] == (pointer, 33, 27)
    assert len(v.objects) == 1 and not v.threads and v.counts[:5] == [2, 2, 2, 2, 0]


@pytest.mark.parametrize("kind", [1, 2])
def test_DMA_entry_captures_live_page_generation_and_return_retains_edge(kind):
    v = VM("rm_dma")
    v.backing(kind, 49)
    v.allocate()
    assert v.history(1)[5:8] == (0xA000, 49, kind)
    v.release()
    v.backing(kind, 65)  # later reuse can never relabel the original edge
    assert v.history(1)[5:8] == (0xA000, 49, kind)


@pytest.mark.parametrize("phase", [0, 2, 3])
def test_absent_or_nonlive_backing_cannot_become_prospective_edge(phase):
    v = VM("rm_dma")
    if phase:
        v.backing(1, 16 + phase)
    v.allocate()
    assert v.history(1)[5:8] == (0xA000, 0, 0) and v.counts[4] == 0


@pytest.mark.parametrize("change", ["new", "free-entry", "free-return", "reuse", "missing"])
def test_page_change_between_map_entry_and_return_never_joins_later_generation(change):
    v = VM("rm_dma")
    if change != "new":
        v.backing(1, 17)
    v.put(0x5000, 0xA000)
    v.event("create-entry", arguments=(0x8000, 4, 0, 0, 0, 0x5000))
    if change == "missing":
        v.linked_tables[24][0].clear()
    else:
        v.backing(1, {"new": 17, "free-entry": 18, "free-return": 19, "reuse": 33}[change])
    v.put(0x5000, 0x6000)
    v.event("create-return")
    if change == "new":
        assert v.history(1)[6:8] == (0, 0) and v.counts[4] == 0
    else:
        assert not v.objects and v.counts[4] == 1


def test_ambiguous_live_system_and_contiguous_backings_rejected():
    v = VM("rm_dma")
    v.backing(1, 17)
    v.backing(2, 17)
    v.allocate()
    assert not v.objects and v.counts[4] == 1


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("phase", [1, 2])
def test_live_or_free_inflight_reuse_is_sticky_error_not_replacement(mode, phase):
    v = VM(mode)
    v.allocate()
    if phase == 2:
        args = (0x8000, 4, 0, 0x5000) if mode == "rm_dma" else (0x6000,)
        v.put(0x5000, 0x6000)
        v.event("destroy-entry", tid=100, arguments=args)
    stamp = v.get(v.objects[0x6000])
    v.allocate(tid=42)
    assert v.counts[4] == 1 and v.get(v.objects[0x6000]) == stamp
    assert v.history(2)[:3] == (0x6000, 33, 1)


@pytest.mark.parametrize("mode", MODES)
def test_delayed_original_free_return_cannot_retire_reused_generation(mode):
    v = VM(mode)
    v.allocate()
    args = (0x8000, 4, 0, 0x5000) if mode == "rm_dma" else (0x6000,)
    v.put(0x5000, 0x6000)
    v.event("destroy-entry", pid=99, tid=100, arguments=args)
    frame_key = 99 << 32 | 100
    old_frame = v.threads[frame_key]
    v.event("destroy-return", pid=99, tid=100)
    v.allocate(tid=42)
    row = v.history(2)
    v.threads[frame_key] = old_frame
    v.event("destroy-return", pid=99, tid=100)
    assert v.counts[4] == 1 and v.get(v.objects[0x6000]) == 33 and v.history(2) == row


@pytest.mark.parametrize("mode", MODES)
def test_CAS_loser_preserves_winner_and_failed_new_generation(mode):
    v = VM(mode)
    v.allocate()
    v.release()
    master = v.objects[0x6000]

    def race(address, offset):
        if (address, offset) == (master, 0):
            v.put(master, 49)

    v.before_atomic = race
    v.allocate(tid=42)
    assert v.get(master) == 49 and v.history(2)[2] == 1 and v.counts[4] == 1


@pytest.mark.parametrize("mode", MODES)
def test_foreign_creation_and_empty_restart_do_not_adopt(mode):
    v = VM(mode)
    v.allocate(group=78)
    v.release()
    assert not v.objects and v.counts[:5] == [0] * 5
    v = VM(mode)
    v.release()
    assert not v.objects and v.history_tuple() == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("fault", ["status", "threads-full", "objects-full", "limit", "read"])
def test_failed_allocation_or_public_read_cannot_publish(mode, fault):
    v = VM(mode)
    v.full = fault == "threads-full"
    v.object_full = fault == "objects-full"
    if fault == "limit":
        v.put(0xF000, 1024)
    if fault == "read" and mode != "rm_system_pages":
        v.read_error = True
    v.allocate(status=1 if fault == "status" else 0)
    if fault == "read" and mode == "rm_system_pages":
        assert v.counts[4] == 0  # opaque page identity is NEVER dereferenced
    else:
        assert v.counts[4] > 0 and not v.objects


@pytest.mark.parametrize(
    "bad", [True, [], (), (21, 19), (21, 19, True), (17, 19, 23), (21, 20, 23)]
)
def test_generation_layout_rejected_before_native_IO(bad):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            rm_system_pages=True,
            rm_resource_generation=bad,
        )


@pytest.mark.parametrize("bad", [None, [], (24,), (24, 24), (18, 25), (True, 25)])
def test_DMA_requires_two_distinct_owned_page_maps(bad):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            rm_dma=True,
            rm_resource_generation=(21, 19, 23),
            rm_page_backings=bad,
        )


def reader(mode="rm_dma"):
    cls = {"rm_dma": m._DMA, "rm_system_pages": m._System, "rm_dmabuf_import": m._Import}[mode]
    trace = object.__new__(cls)
    trace.map_fd, trace.counter_fd, trace.objects_fd, trace.history_fd = 17, 21, 19, 23
    trace._fresh = lambda: None
    row = [0x6000, 17, 27, 0x8000, 4, 0xA000, 17, 1, 0]
    if mode == "rm_system_pages":
        row[3:] = [0] * 6
    if mode == "rm_dmabuf_import":
        row[5:] = [0, 0, 0, 41 << 32 | 41]
    state = SimpleNamespace(
        raw=[0, 1, 1, 1, 1, 1, 0, 0], count=1, rows={1: row}, master={0x6000: 19}
    )

    def bpf(command, raw):
        assert command == 1
        fd, _, key, value, _ = struct.unpack("=IIQQQ", raw)
        if fd == 17:
            result = state.raw
        elif fd == 21:
            result = [state.count]
        elif fd == 23:
            result = state.rows[c.c_uint32.from_address(key).value]
        else:
            assert fd == 19
            result = [state.master[c.c_uint64.from_address(key).value]]
        c.memmove(value, struct.pack("=" + "Q" * len(result), *result), len(result) * 8)

    trace._bpf = bpf
    trace._next_key = lambda previous: next(iter(state.master), None) if previous is None else None
    return trace, state


@pytest.mark.parametrize("mode", MODES)
def test_private_history_reader_exports_only_counts_and_retains_authority_false(mode):
    trace, _ = reader(mode)
    result = trace.sample()
    assert result["retained_generations"] == result["positive_free_returns"] == 1
    assert not result["whole_GPU_return_verified"] and not result["physical_release_verified"]
    assert "0x6000" not in str(result) and "backing" not in result


@pytest.mark.parametrize(
    "fault",
    [
        "error",
        "inflight",
        "count",
        "identity",
        "flags",
        "master",
        "device",
        "quantity",
        "stamp",
        "kind",
        "creator",
    ],
)
def test_inconsistent_history_or_failed_publication_is_not_sampled_as_success(fault):
    trace, state = reader()
    if fault == "error":
        state.raw[6] = 1
    elif fault == "inflight":
        state.raw[2] += 1
    elif fault == "count":
        state.count = 0
    elif fault == "master":
        state.master[0x6000] = 35
    else:
        offset = {
            "identity": 0,
            "flags": 2,
            "device": 3,
            "quantity": 4,
            "stamp": 6,
            "kind": 7,
            "creator": 8,
        }[fault]
        state.rows[1][offset] = 2 if fault == "flags" else 99 if fault in {"kind", "creator"} else 0
    with pytest.raises(ValueError):
        trace.sample()


def graph():
    item = m.RMResourceGraphTrace(lambda: None, 77, 4)
    item.started = True
    page, pstate = reader("rm_system_pages")
    pstate.rows[1][0] = 0xA000
    pstate.master = {0xA000: 19}
    dma, dstate = reader()
    empty = copy.deepcopy(page._history())
    empty = (
        {
            **empty[0],
            **{
                k: 0
                for k in (
                    "captured_blocks",
                    "created_entries",
                    "created_returns",
                    "destroy_entries",
                    "destroy_returns",
                    "pending_blocks",
                )
            },
        },
        {},
        {},
    )
    item.traces = [
        page,
        SimpleNamespace(_history=lambda: empty, sample=lambda: {}),
        dma,
        SimpleNamespace(_history=lambda: empty, sample=lambda: {}),
    ]
    for index, trace in enumerate(item.traces):
        rows = [dict(link_id=index * 4 + n, program_id=index * 4 + n) for n in range(4)]
        trace.baseline_coverage = rows
        trace.coverage = lambda rows=rows: rows
    item.trace_pins = tuple(item.traces)
    return item, pstate, dstate


def test_graph_uses_captured_generation_not_current_page_address_and_never_claims_authority():
    item, page, dma = graph()
    page.raw[1:6] = [2, 2, 2, 1, 1]
    page.rows[2] = [0xA000, 33, 3, 0, 0, 0, 0, 0, 0]
    page.count, page.master[0xA000] = 2, 33
    result = item.sample()
    assert result["positive_unmap_and_same_generation_page_free"] == 1
    assert result["prospective_page_DMA_edges"] == 1
    assert not result["whole_GPU_or_fence_or_accounting_or_execution_authority"]
    dma.rows[1][6:8] = [0, 0]
    result = item.sample()
    assert result["prospective_page_DMA_edges"] == 0
    assert result["unresolved_or_preexisting_DMA_inputs"] == 1


@pytest.mark.parametrize("fault", ["missing-generation", "wrong-address", "race", "lost-observer"])
def test_graph_failure_latches_and_cannot_resample_after_repair(fault):
    item, page, dma = graph()
    if fault == "missing-generation":
        dma.rows[1][6] = 33
    elif fault == "wrong-address":
        dma.rows[1][5] = 0xA001
    elif fault == "lost-observer":
        item.traces[2]._fresh = lambda: (_ for _ in ()).throw(ValueError("TEST owner lost"))
    else:
        original = item.traces[2]._history
        calls = []

        def changing():
            value = copy.deepcopy(original())
            calls.append(1)
            if len(calls) > 1:
                value[1][1] = (*value[1][1][:5], 0xA001, *value[1][1][6:])
            return value

        item.traces[2]._history = changing
    with pytest.raises(ValueError):
        item.sample()
    assert item.failed
    dma.rows[1][5:8] = [0xA000, 17, 1]
    with pytest.raises(ValueError):
        item.sample()


def test_legacy_bytecodes_are_unchanged():
    prior.test_prior_forty_bytecodes_remain_unchanged()
    prior.test_previous_generation_eight_bytecode_SHA_unchanged()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_no_unreachable_instruction_or_jump_into_ldimm_tail(monkeypatch, mode, kind):
    original = target.instructions
    monkeypatch.setattr(
        trace_tests.m,
        "instructions",
        lambda *args, **kw: original(
            *args,
            **kw,
            **{mode: True},
            rm_resource_generation=(21, 19, 23),
            rm_page_backings=(24, 25) if mode == "rm_dma" else None,
        ),
    )
    trace_tests.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def native(monkeypatch, cls, *, fail_at=None, fault=None):
    original = trace_tests.original_tests
    trace, state = original.native_backend(monkeypatch, fail_at=fail_at, fault=fault)
    trace.__class__ = cls
    trace.group_id, trace.level, trace.rm = 77, 4, True
    trace.resource_pins = trace.io_pins = None
    # This syscall fixture deliberately bypasses _ResourceTrace.__init__.
    # Model the default (unbound) option explicitly, like the other pins.
    trace.native = trace.binding_fd = trace.binding_pin = None
    trace.failure_fd = trace.failure_pin = None
    trace.guard_pages = trace.native_page_sites = trace.task_page_origins = False
    trace.native_graph = False
    trace.compact = False
    trace.CREATE_FUNCTION, trace.DESTROY_FUNCTION = cls.FUNCTIONS
    trace.KERNEL_MODULE, trace.pages = "nvidia", None
    if cls is m._DMA:
        pages = []
        for index, page_cls in enumerate((m._System, m._Contiguous)):
            page = object.__new__(page_cls)
            page.current, page.group_id, page.level = trace.current, 77, 4
            page.owner, page.cpus, page.closed, page.started = trace.owner, trace.cpus, False, True
            page.objects_fd, page._fresh = 24 + index, lambda: None
            pages.append(page)
        trace.pages = tuple(pages)
    trace.scope_pin = trace._scope()
    monkeypatch.setattr(original.m, "CREATE", cls.FUNCTIONS[0])
    monkeypatch.setattr(original.m, "DESTROY", cls.FUNCTIONS[1])
    base_bpf = trace._bpf
    state["shapes"] = []

    def bpf(command, raw):
        if command == 0:
            shape = struct.unpack("=IIIII", raw)
            assert shape in {
                (2, 4, 64, 1, 0),
                (1, 8, 72, 64, 0),
                (2, 4, 8, 1, 0),
                (1, 8, 8, 1024, 0),
                (2, 4, 72, 1025, 0),
            }
            state["shapes"].append(shape)
            raw = struct.pack("=IIIII", 2, 4, 64, 1, 0)
        return base_bpf(command, raw)

    trace._bpf = bpf

    class Path(original.m.Path):
        def open(self):
            return StringIO(
                ""
                if fault == "notrace"
                else "".join(f"{name[:-1].decode()} [nvidia]\n" for name in cls.FUNCTIONS)
            )

    monkeypatch.setattr(original.m, "Path", Path)
    return trace, state


@pytest.mark.parametrize("cls", [m._System, m._Contiguous, m._DMA, m._Import])
def test_native_owned_maps_and_all_four_public_hooks_close_once(monkeypatch, cls):
    trace, state = native(monkeypatch, cls)
    with trace:
        assert len(state["ops"]) == 30 and len(state["shapes"]) == 5
        assert trace.resource_pins == (trace.counter_fd, trace.objects_fd, trace.history_fd)
        assert len(trace.coverage()) == 4
    assert len(trace.fds) == 17 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("cls", [m._System, m._Contiguous, m._DMA, m._Import])
@pytest.mark.parametrize("step", range(1, 31))
def test_every_partial_native_map_program_link_or_enable_failure_cleans(monkeypatch, cls, step):
    trace, state = native(monkeypatch, cls, fail_at=step)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("cls", [m._System, m._Contiguous, m._DMA, m._Import])
@pytest.mark.parametrize("fault", ["notrace", "probe-miss", "recursion", "cookie", "foreign-prog"])
def test_unsupported_or_missing_native_hook_rejected_and_cleaned(monkeypatch, cls, fault):
    trace, state = native(monkeypatch, cls, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize(
    "field",
    ["group_id", "level", "CREATE_FUNCTION", "history_fd", "counter_fd", "map_fd", "threads_fd"],
)
def test_trace_scope_and_original_map_drift_rejected_but_owned_cleanup_available(
    monkeypatch, field
):
    trace, state = native(monkeypatch, m._System)
    trace.__enter__()
    setattr(trace, field, b"other\0" if field == "CREATE_FUNCTION" else 999)
    with pytest.raises(ValueError):
        trace._fresh()
    trace.close()
    assert state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fail_at", [None, 1, 2, 3, 4])
def test_composite_setup_orders_pages_before_DMA_closes_partial_and_never_rearms(
    monkeypatch, fail_at
):
    events, traces = [], []

    class Fake:
        def __init__(self, current, group, level, *, thread_bound, pages):
            self.closed = False
            self.index = len(traces) + 1
            assert (group, level, thread_bound) == (77, 4, True)
            assert pages == tuple(traces[:2]) if self.index == 3 else pages is None
            traces.append(self)

        def __enter__(self):
            events.append(("start", self.index))
            if self.index == fail_at:
                raise OSError("TEST partial setup")
            return self

        def close(self):
            if not self.closed:
                self.closed = True
                events.append(("close", self.index))

        def __exit__(self, *exc):
            self.close()

    # Separate class identities keep the composite's closed construction order.
    for name in ("_System", "_Contiguous", "_DMA", "_Import"):
        monkeypatch.setattr(m, name, type(name, (Fake,), {}))
    item = m.RMResourceGraphTrace(lambda: None, 77, 4, thread_bound=True)
    if fail_at is not None:
        with pytest.raises(OSError):
            item.__enter__()
        assert item.failed
    else:
        with item:
            assert item.trace_pins == tuple(traces) and not item.closed
    assert item.closed and all(t.closed for t in traces)
    assert [i for kind, i in events if kind == "close"] == list(range(len(traces), 0, -1))
    with pytest.raises(ValueError):
        item.__enter__()
    with pytest.raises(ValueError):
        item.sample()


@pytest.mark.parametrize(
    "fault", ["coverage", "duplicate-link", "duplicate-program", "scope", "ports"]
)
def test_graph_coverage_and_scope_drift_are_sticky(fault):
    item, _, _ = graph()
    if fault == "coverage":
        item.traces[0].coverage = lambda: []
    elif fault.startswith("duplicate"):
        key = "link_id" if fault == "duplicate-link" else "program_id"
        item.traces[0].baseline_coverage[0][key] = item.traces[1].baseline_coverage[0][key]
    elif fault == "scope":
        item.group_id = 78
    else:
        item.traces.reverse()
    with pytest.raises(ValueError):
        item.sample()
    assert item.failed


@pytest.mark.parametrize("fault", ["device", "count", "status"])
def test_original_DMA_device_count_and_unmap_success_remain_required(fault):
    v = VM("rm_dma")
    v.allocate()
    v.put(0x5000, 0x6000)
    v.event(
        "destroy-entry",
        pid=99,
        tid=100,
        arguments=(
            0x8001 if fault == "device" else 0x8000,
            5 if fault == "count" else 4,
            0,
            0x5000,
        ),
    )
    v.event("destroy-return", pid=99, tid=100, status=1 if fault == "status" else 0)
    assert v.counts[4] == 1 and v.history(1)[2] == 11
    assert v.get(v.objects[0x6000]) == 18  # no positive RETURN, no retirement


@pytest.mark.parametrize("mode", MODES)
def test_original_free_entry_without_return_never_drains_or_restarts(mode):
    v = VM(mode)
    v.allocate()
    v.put(0x5000, 0x6000)
    args = (0x8000, 4, 0, 0x5000) if mode == "rm_dma" else (0x6000,)
    v.event("destroy-entry", pid=99, tid=100, arguments=args)
    assert v.history(1)[2] == 11 and v.counts[:5] == [1, 1, 1, 0, 0]
    fresh = VM(mode)
    fresh.event("destroy-return", pid=99, tid=100)
    assert not fresh.objects and v.history(1)[2] == 11


@pytest.mark.parametrize("phase", [1, 2])
def test_still_live_or_free_inflight_backing_never_counts_positive_graph_completion(phase):
    item, page, _ = graph()
    page.rows[1][2] = 3 if phase == 1 else 11
    page.master[0xA000] = 16 + phase
    page.raw[4:6] = [0 if phase == 1 else 1, 0]
    assert item.sample()["positive_unmap_and_same_generation_page_free"] == 0


def test_same_graph_coverage_failure_is_sticky_even_without_sample():
    item, _, _ = graph()
    original = item.traces[0].coverage
    item.traces[0].coverage = lambda: []
    with pytest.raises(ValueError):
        item.coverage()
    item.traces[0].coverage = original
    with pytest.raises(ValueError):
        item.coverage()
