"""CPU/kernel-map model only. Original wake initiator != proc parent snapshot."""

import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_task_generations_program as program
from gpu_platform_agent import rm_task_lineage_decode as decode
from gpu_platform_agent.runtime_rm_user_tasks import select
from gpu_platform_evidence import runtime_task_process_window as window
from test_rm_dispatch_history import ACTOR
from test_rm_task_file_custody import scenario
from test_rm_task_generations import TASK
from test_task_object_incarnations import VM as Incarnations


class VM(Incarnations):
    def __init__(self):
        super().__init__()
        self.extra_arrays[22] = (0x50010000, 24, 256)
        self.write(0x50010000, bytes(24 * 256))

    def birth(self, worker=ACTOR, *, task=TASK, start=100, parent=ACTOR):
        self.worker_tasks[worker] = task
        self.put(task + program.PID_OFFSET, worker)
        self.put(task + program.START_OFFSET, start)
        self.task_public_reads.update(
            {(task + program.PID_OFFSET, 8), (task + program.START_OFFSET, 8)}
        )
        self.task_current_pointer = self.worker_tasks.get(parent, TASK + 65536)
        self.put(self.CONTEXT, task)
        self.pointer, self.command, self.parameter_bytes = task, 0x2B, 32
        return self.run(
            program.instructions(
                24,
                21,
                22,
                self.scope,
                (17, 18, 19),
                owner=ACTOR >> 32,
                incarnations=True,
                lineage=True,
            ),
            parent,
        )


def material(scope=None):
    """Original fixture native/file work is by child300, init200 has no GPU call."""
    _, original = scenario(scope)
    frames = list(original["frames"])
    calls = bytearray(frames[1])
    worker = 300 << 32 | 300
    for i in range(4):
        struct.pack_into("<Q", calls, i * 128 + 8, worker)
    frames[1] = bytes(calls)
    old = original["frames"][19]
    head = bytearray(old[:128])
    for off in (8, 16, 72, 80):
        struct.pack_into("<Q", head, off, 2)
    rows = struct.pack("<6Q", 200 << 32 | 200, 90, 0, worker, 100, 1) + bytes(24 * 254)
    slots = bytearray(old[4224:5248])
    for i in range(4):
        struct.pack_into("<I", slots, i * 4, 2)
    births = bytearray(old[5248:])
    struct.pack_into("<I", births, 4, 2)
    frames[19] = bytes(head) + rows + bytes(slots) + bytes(births)
    return dict(original, mode=decode.MODE, frames=tuple(frames))


def test_original_creator_chain_survives_address_reuse_and_keeps_earlier_rows():
    v = VM()
    first, second = 51 << 32 | 51, 61 << 32 | 61
    v.birth(first)
    original = v.read(0x50010000, 24)
    v.birth(second, task=TASK + 4096, start=101, parent=first)
    v.birth(first, start=102, parent=second)
    rows = list(struct.iter_unpack("<3Q", v.read(0x50010000, 72)))
    assert [r[2] for r in rows] == [0, 1, 2]
    assert v.read(0x50010000, 24) == original
    assert v.get(0x50000000 + 8) == v.get(0x50000000 + 16) == 3
    assert v.get(0x50000000 + 48) == 0 and len(v.task_hashes[21][0]) == 3


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "read",
        "insert",
        "parent-partial",
        "parent-row",
        "child-row",
        "child-parent",
        "full",
    ],
)
def test_failures_keep_sticky_gap_and_never_replace_original_edges(fault):
    v = VM()
    first = 51 << 32 | 51
    v.birth(first)
    old = v.read(0x50010000, 24)
    parent = v.task_hashes[21][0][(TASK, 100)]
    if fault == "duplicate":
        v.birth(first)
    else:
        if fault == "read":
            v.read_failure = True
        elif fault == "insert":
            v.insert_failure = True
        elif fault == "parent-partial":
            v.put(parent, 0)
        elif fault == "parent-row":
            v.put(0x50010000 + 8, 99)
        elif fault == "child-row":
            v.put(0x50010000 + 24 + 8, 99)
        elif fault == "child-parent":
            v.put(0x50010000 + 24 + 16, 99)
        else:
            v.put(0x50000000 + 8, 256)
        v.birth(61 << 32 | 61, task=TASK + 4096, start=101, parent=first)
    assert v.get(0x50000000 + 48)
    if fault != "parent-row":
        assert v.read(0x50010000, 24) == old


def test_foreign_generation_at_known_address_does_not_become_a_creator():
    v = VM()
    first = 51 << 32 | 51
    v.birth(first)
    v.put(TASK + program.START_OFFSET, 101)
    v.birth(61 << 32 | 61, task=TASK + 4096, start=102, parent=first)
    assert v.get(0x50000000 + 8) == v.get(0x50000000 + 16) == 1
    assert v.get(0x50000000 + 48) == 0


@pytest.mark.parametrize("value", [None, 1, 0, "true", {}, lambda: True])
def test_no_truthy_or_provider_lineage_mode(value):
    v = VM()
    with pytest.raises(ValueError):
        program.instructions(
            24, 21, 22, v.scope, (17, 18, 19), owner=41, incarnations=True, lineage=value
        )


def test_decoder_retains_original_raw_and_complete_authority_flags_false():
    traces, _ = scenario()
    scope = traces[0].scope
    raw = material(scope)
    original = raw["frames"]
    value = decode.decode(raw, scope, current=lambda: scope)
    assert value.initiators == (0, 1) and len(value.imports) == 1
    assert value.tasks.invocations[0].task_generation[1] == 2
    assert raw["frames"] is original and sum(map(len, original)) == 92624
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)


@pytest.mark.parametrize(
    "fault", ["self", "future", "cycle", "tail", "future-birth", "short", "old-mode"]
)
def test_corrupt_creator_edges_or_mixed_raw_never_decode(fault):
    traces, _ = scenario()
    scope = traces[0].scope
    raw = material(scope)
    frame = bytearray(raw["frames"][19])
    if fault == "self":
        struct.pack_into("<Q", frame, 128 + 24 + 16, 2)
    elif fault == "future":
        struct.pack_into("<Q", frame, 128 + 16, 2)
    elif fault == "cycle":
        struct.pack_into("<Q", frame, 128 + 16, 2)
        struct.pack_into("<Q", frame, 128 + 24 + 16, 1)
    elif fault == "tail":
        struct.pack_into("<Q", frame, 128 + 48 + 16, 1)
    elif fault == "future-birth":
        struct.pack_into("<Q", frame, 128 + 8, 101)
    elif fault == "short":
        frame.pop()
    else:
        raw["mode"] = "rm-native-task-file-custody"
    raw["frames"] = (*raw["frames"][:19], bytes(frame))
    with pytest.raises(ValueError):
        decode.decode(raw, scope, current=lambda: scope)


def cut():
    return dict(
        profile=window.LINEAGE_PROFILE,
        mode=decode.MODE,
        begin_sha256="1" * 64,
        ready_sha256="2" * 64,
        native_calls=2,
        native_clock=4,
        task_count=2,
        observer_worker=41 << 32 | 42,
        observer_start_ticks=1,
        origin_task=dict(ordinal=1, worker=200 << 32 | 200, start_boottime_ns=90),
    )


def test_GPUless_init_selects_child_generation_not_just_matching_TGID():
    traces, _ = scenario()
    scope = traces[0].scope
    raw = material(scope)
    value = decode.decode(raw, scope, current=lambda: scope)
    view = select(value, cut(), dict(pid=200), "a" * 64)
    assert [i[1] for i in view.invocations] == [3, 4]
    assert {i[1] for i in view.task_generations} == {2} and len(view.imports) == 1
    assert not any(c.worker >> 32 == 200 for c in value.tasks.allocations.native.calls)
    assert not view.physical_authority and not view.accounting_eligible


def test_unrelated_observer_root_does_not_become_user_descendant():
    traces, _ = scenario()
    scope = traces[0].scope
    raw = material(scope)
    frame = bytearray(raw["frames"][19])
    struct.pack_into("<Q", frame, 128 + 24 + 16, 0)
    raw["frames"] = (*raw["frames"][:19], bytes(frame))
    value = decode.decode(raw, scope, current=lambda: scope)
    assert select(value, cut(), dict(pid=200), "a" * 64).invocations == ()


@pytest.mark.parametrize("fault", ["ordinal", "worker", "start", "process", "profile"])
def test_cut_root_cannot_be_replaced_by_another_numeric_PID_or_snapshot(fault):
    traces, _ = scenario()
    scope = traces[0].scope
    value = decode.decode(material(scope), scope, current=lambda: scope)
    v = cut()
    p = dict(pid=200)
    if fault == "ordinal":
        v["origin_task"]["ordinal"] = 2
    elif fault == "worker":
        v["origin_task"]["worker"] = 201 << 32 | 201
    elif fault == "start":
        v["origin_task"]["start_boottime_ns"] = 91
    elif fault == "process":
        p["pid"] = 300
    else:
        v["profile"] = window.PROFILE
    with pytest.raises(ValueError):
        select(value, v, p, "a" * 64)


@pytest.mark.parametrize(
    "name,bad",
    [
        ("ordinal", True),
        ("ordinal", 0),
        ("ordinal", 3),
        ("worker", 200 << 32 | 201),
        ("worker", 41 << 32 | 41),
        ("start_boottime_ns", False),
        ("start_boottime_ns", 0),
        ("start_boottime_ns", 2**64),
    ],
)
def test_closed_new_cut_scalar_shape(name, bad):
    v = cut()
    v["origin_task"][name] = bad
    with pytest.raises(ValueError):
        window.window(v)


@pytest.fixture
def boundary(monkeypatch):
    import ctypes as c
    from types import SimpleNamespace

    from gpu_platform_agent.rm_task_file_capture import _TaskFileCapture
    from gpu_platform_agent.rm_task_lineage_capture import _TaskLineageCapture

    rows = [(200 << 32 | 200, 90, 0)]
    base = dict(
        native_calls=0,
        native_clock=0,
        task_count=1,
        observer_worker=41 << 32 | 42,
        observer_start_ticks=1,
    )
    state = dict(drift=False, reads=0, read_error=False)

    def baseline(self):
        state["reads"] += 1
        return dict(
            base, task_count=base["task_count"] + int(state["drift"] and state["reads"] > 1)
        )

    def read(command, raw):
        if state["read_error"]:
            raise OSError("TEST original row read failed")
        assert command == 1
        fd, _, key, dest, _ = struct.unpack("=IIQQQ", raw)
        assert fd == 22
        data = struct.pack("<3Q", *rows[c.c_uint32.from_address(key).value])
        c.memmove(dest, data, len(data))

    monkeypatch.setattr(_TaskFileCapture, "boundary", baseline)
    trace = object.__new__(_TaskLineageCapture)
    trace.birth = SimpleNamespace(_bpf=read)
    trace.native = SimpleNamespace(task_binding=(21, 22, 23))
    trace._current = lambda: None
    return trace, rows, base, state


def test_original_row_is_read_between_two_equal_complete_cuts(boundary):
    trace, _, _, state = boundary
    v = trace.boundary(init_pid=200)
    assert v["origin_task"] == dict(ordinal=1, worker=200 << 32 | 200, start_boottime_ns=90)
    assert state["reads"] == 2


@pytest.mark.parametrize(
    "fault", ["missing", "reuse", "drift", "partial", "parent", "worker", "read"]
)
def test_missing_ambiguous_or_partial_birth_does_not_create_an_origin_seed(boundary, fault):
    trace, rows, base, state = boundary
    if fault == "missing":
        rows[0] = (201 << 32 | 201, 90, 0)
    elif fault == "reuse":
        rows.append((200 << 32 | 200, 91, 1))
        base["task_count"] = 2
    elif fault == "drift":
        state["drift"] = True
    elif fault == "partial":
        rows[0] = (200 << 32 | 200, 0, 0)
    elif fault == "parent":
        rows[0] = (200 << 32 | 200, 90, 1)
    elif fault == "worker":
        rows[0] = (0, 90, 0)
    else:
        state["read_error"] = True
    with pytest.raises((ValueError, OSError)):
        trace.boundary(init_pid=200)


@pytest.mark.parametrize("pid", [None, True, False, 0, 1, -1, 2**31, "200"])
def test_cut_never_accepts_an_untyped_pid_or_provider(boundary, pid):
    with pytest.raises(ValueError):
        boundary[0].boundary(init_pid=pid)
