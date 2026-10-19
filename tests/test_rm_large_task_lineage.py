"""Synthetic wide typed Raw/cut, never live allocation/fence authority."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_task_lineage_capture as capture
from gpu_platform_agent import rm_task_lineage_decode as decode
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent.rm_typed_capacity import frames as layouts
from gpu_platform_agent.runtime_rm_user_tasks import select
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence import runtime_task_process_window as window
from test_rm_dispatch_windows import VM, pair
from test_rm_task_file_custody import scenario
from test_task_lineage_program import cut
from test_task_lineage_program import material as old_material


def material(scope=None, *, count=404):
    traces, _ = scenario(scope)
    scope = traces[0].scope
    raw = old_material(scope)
    old = raw["frames"]
    v = VM(scope, capacity=1024)
    v.write(v.RECORDS, old[1][:512])
    for off, val in ((16, 4), (24, 4), (40, 8)):
        v.put(v.STATE + off, val)
    for _ in range(count - 4):
        pair(v, bytes(56), bytes(56), command=0x4E, worker=300 << 32 | 300)
    v.seal()
    native = v.projection()
    descriptors = old[2][:256] + struct.pack("<8Q", *([0] * 7), 2) * (count - 4)
    descriptors += bytes(64 * (1024 - count))
    task = old[19]
    bindings = struct.pack("<I", 2) * count + bytes((1024 - count) * 4)
    return dict(
        mode=decode.LARGE_MODE,
        frames=(
            *native["frames"],
            descriptors,
            *old[3:15],
            old[15] + bytes(6144),
            *old[16:19],
            task[:6272] + bindings + task[7296:],
        ),
        status=raw["status"],
    )


@pytest.mark.parametrize("count", [404, 1024])
def test_high_counts_share_exact_typed_file_task_generations_without_rewriting_Raw(count):
    traces, _ = scenario()
    scope = traces[0].scope
    raw = material(scope, count=count)
    before = deepcopy(raw)
    value = decode.decode(raw, scope, current=lambda: scope)
    assert type(value) is decode.LargeInventory
    assert len(value.tasks.invocations) == len(value.tasks.allocations.native.calls) == count
    assert len(value.imports) == 1 and value.initiators == (0, 1)
    c = dict(cut(), mode=decode.LARGE_MODE, profile=window.LARGE_LINEAGE_PROFILE)
    selected = select(value, c, dict(pid=200), "a" * 64)
    assert len(selected.invocations) == count - 2 and len(selected.import_lifetimes) == 1
    assert raw == before and tuple(map(len, raw["frames"])) == wire.frame_sizes(decode.LARGE_MODE)
    assert sum(map(len, raw["frames"])) == 249296
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert not selected.physical_authority and not selected.accounting_eligible


@pytest.mark.parametrize("index", [1, 2, 15, 19])
def test_every_per_call_array_must_have_same_fixed_capacity(index):
    traces, _ = scenario()
    scope = traces[0].scope
    raw = material(scope)
    fs = list(raw["frames"])
    fs[index] = old_material(scope)["frames"][index]
    with pytest.raises(ValueError):
        decode.decode(dict(raw, frames=tuple(fs)), scope, current=lambda: scope)


@pytest.mark.parametrize("fault", ["slot", "descriptor", "tail", "Gap", "scope", "mode"])
def test_large_budget_does_not_hide_corruption_or_current_authority_loss(fault):
    traces, _ = scenario()
    scope = traces[0].scope
    raw = material(scope)
    fs = list(raw["frames"])
    if fault == "slot":
        value = bytearray(fs[19])
        struct.pack_into("<I", value, 6272 + 300 * 4, 0)
        fs[19] = bytes(value)
    elif fault == "descriptor":
        value = bytearray(fs[2])
        struct.pack_into("<Q", value, 300 * 64 + 56, 0)
        fs[2] = bytes(value)
    elif fault == "tail":
        fs[15] = fs[15][:-1] + b"\1"
    elif fault == "Gap":
        value = bytearray(fs[0])
        struct.pack_into("<Q", value, 48, 1)
        fs[0] = bytes(value)
    elif fault == "mode":
        raw["mode"] = decode.MODE
    with pytest.raises(ValueError):
        decode.decode(
            dict(raw, frames=tuple(fs)), scope, current=lambda: None if fault == "scope" else scope
        )


@pytest.mark.parametrize(
    "profile,mode",
    [
        (window.LINEAGE_PROFILE, decode.LARGE_MODE),
        (window.LARGE_LINEAGE_PROFILE, decode.MODE),
        (window.PROFILE, decode.LARGE_MODE),
    ],
)
def test_old_and_large_cut_cannot_substitute_for_each_other(profile, mode):
    with pytest.raises(ValueError):
        window.window(dict(cut(), profile=profile, mode=mode))


def test_large_cut_keeps_256_task_limit_and_1024_call_limit():
    c = dict(
        cut(),
        profile=window.LARGE_LINEAGE_PROFILE,
        mode=decode.LARGE_MODE,
        native_calls=1024,
        native_clock=2048,
    )
    window.window(c)
    for mutation in (dict(task_count=257), dict(native_calls=1025, native_clock=2050)):
        with pytest.raises(ValueError):
            window.window(c | mutation)


@pytest.mark.parametrize("capacity", [True, 512, 2048, None, "1024"])
def test_no_unbounded_capacity_tuning(capacity):
    with pytest.raises(ValueError):
        layouts("lineage", capacity)


def test_explicit_factory_shapes_do_not_widen_legacy_profile():
    assert history.PROFILES[history.TASK_LINEAGE_LARGE_PROFILE] == decode.LARGE_MODE
    assert capture._TaskLineageNative.CAPACITY == 256
    assert capture._LargeTaskLineageNative.CAPACITY == 1024
    assert [s[3] for s in capture._LargeTaskLineageNative.MAP_SHAPES] == [256, 256, 1024]
    assert capture._LargeTaskFileTrace.SHAPES[3] == (2, 4, 8, 1024, 0)
    assert capture._TaskFileTrace.SHAPES[3] == (2, 4, 8, 256, 0)
    for capacity in (256, 1024):
        assert (
            len(
                windows.instructions(
                    17,
                    18,
                    19,
                    tracescope(),
                    "call-entry",
                    allocation_fd=20,
                    task_binding=(21, 22, 23),
                    task_incarnations=True,
                    capacity=capacity,
                    _typed=capacity == 1024,
                )
            )
            > 0
        )


def tracescope():
    return scenario()[0][0].scope


@pytest.mark.parametrize("ordinal", [257, 404, 1024])
@pytest.mark.parametrize("fault", [None, "return-slot", "CAS"])
def test_typed_import_and_buffer_get_keep_original_high_native_slot(monkeypatch, ordinal, fault):
    from gpu_platform_agent import rm_buffer_custody_program as buffer
    from gpu_platform_agent import runtime_target_driver_trace as target
    from test_rm_buffer_custody import VM as BufferVM

    original_target, original_buffer = target.instructions, buffer.instructions

    def graph(*args, **kw):
        if kw.get("rm_native_graph") is not None:
            kw["rm_native_graph"] = (*kw["rm_native_graph"], 1024)
        return original_target(*args, **kw)

    def get(*args, **kw):
        return original_buffer(*args, **kw, capacity=1024)

    monkeypatch.setattr(target, "instructions", graph)
    monkeypatch.setattr(buffer, "instructions", get)
    v = BufferVM()
    v.test_arrays[31] = {ordinal - 1: 0x51000}
    v.put(0x51000, ordinal)
    v.put(0x52000, ordinal)
    v.test_arrays[45] = {i: 0xB0000 + i * 8 for i in range(1024)}
    for address in v.test_arrays[45].values():
        v.write(address, bytes(8))
    v.extra_atomic_zero_rows.update(v.test_arrays[45].values())
    v.birth()
    v.enter()
    if fault == "CAS":
        v.put(v.test_arrays[45][ordinal - 1], 259)
    v.callback("get", "entry", args=(5,))
    if fault == "return-slot":
        v.put(0x52000, ordinal - 1)
    from test_rm_buffer_custody import BUFFER

    v.callback("get", "return", result=BUFFER)
    if fault is None:
        v.returned()
        assert not v.errors("get") and v.compact() == ordinal << 12 | 3
        assert v.get(v.test_arrays[45][ordinal - 1]) == 259
    else:
        assert v.errors("get")
        if fault == "return-slot":
            assert v.get(v.test_arrays[45][ordinal - 1]) == 0
        else:
            assert v.get(v.test_arrays[45][ordinal - 1]) == 259
    # Admission counts executing hooks, not a suspended typed import frame.
    assert v.get(0x50000 + 32) == 0


@pytest.mark.parametrize("mode", [None, [], {}, True, 1024, "unknown"])
def test_malformed_mode_is_a_closed_decode_rejection(mode):
    raw = material(count=4)
    raw["mode"] = mode
    with pytest.raises(ValueError):
        decode.decode(raw, tracescope(), current=lambda: tracescope())


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "subclass",
        "native-only",
        "not-compact",
        "not-graph",
        "armed",
        "scope",
        "lost",
    ],
)
def test_graph_constructor_admits_only_fixed_large_typed_native_before_parent_IO(
    monkeypatch, fault
):
    from gpu_platform_agent import runtime_rm_resource_graph as graph

    calls = []
    cls = capture._LargeTaskLineageNative
    if fault == "subclass":

        class Other(cls):
            pass

        cls = Other
    elif fault == "native-only":
        cls = windows._LargeWindowTrace
    native = object.__new__(cls)
    native.scope = tracescope()
    native.started, native.closed, native.arm_attempted = True, False, fault == "armed"

    def fresh():
        calls.append("native")
        if fault == "lost":
            raise ValueError("TEST original native lost")

    native._fresh = fresh

    def parent(self, current, group, level, **kw):
        calls.append("parent")
        self.current, self.group_id, self.level = current, group, level

    monkeypatch.setattr(graph.RMOSBlockTrace, "__init__", parent)
    monkeypatch.setattr(graph._ResourceTrace, "_scope", lambda self: None)

    def construct():
        return graph._System(
            lambda: None,
            native.scope.group_id + (fault == "scope"),
            native.scope.level,
            native=native,
            native_graph=fault != "not-graph",
            compact=fault != "not-compact" and fault != "not-graph",
        )

    if fault is None:
        observed = construct()
        assert observed.native is native and observed.THREAD_VALUE_BYTES == 96
        assert calls == ["native", "parent"]
    else:
        with pytest.raises(ValueError):
            construct()
        assert "parent" not in calls
