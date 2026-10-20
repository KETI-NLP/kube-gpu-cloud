"""TEST immutable object/start keys; real runc errno evidence is separate."""

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_task_generations_program as p
from gpu_platform_agent.rm_task_file_capture import _TaskFileNative
from gpu_platform_agent.rm_task_generations_capture import SHAPES, _TaskNative
from test_rm_dispatch_history import ACTOR
from test_rm_task_generations import TASK
from test_rm_task_generations import VM as LegacyVM


class VM(LegacyVM):
    def __init__(self, selected=None):
        super().__init__(selected)
        self.incarnation_keys = {21}

    def program(self, kind):
        return windows.instructions(
            17,
            18,
            19,
            self.scope,
            kind,
            allocation_fd=20,
            task_binding=(21, 22, 23),
            task_incarnations=True,
        )

    def birth(self, worker=ACTOR, *, task=TASK, start=100, parent=ACTOR):
        self.worker_tasks[worker] = task
        self.put(task + p.PID_OFFSET, worker)
        self.put(task + p.START_OFFSET, start)
        self.task_public_reads.update({(task + p.PID_OFFSET, 8), (task + p.START_OFFSET, 8)})
        self.task_current_pointer = self.worker_tasks.get(parent, TASK + 65536)
        self.put(self.CONTEXT, task)
        self.pointer, self.command, self.parameter_bytes = task, 0x2B, 32
        return self.run(
            p.instructions(
                24, 21, 22, self.scope, (17, 18, 19), owner=ACTOR >> 32, incarnations=True
            ),
            parent,
        )


def test_same_kernel_address_new_birth_keeps_both_original_generations_and_calls():
    v = VM()
    v.birth()
    v.pair(b"", command=0x5C)
    old = v.read(0x50010000, 16)
    original = v.task_hashes[21][0][(TASK, 100)]
    v.birth(start=101)
    v.pair(b"", command=0x5C)
    assert v.seal() == 1
    result = v.batch()
    assert [t.start_boottime_ns for t in result.tasks] == [100, 101]
    assert [i.task_generation[1] for i in result.invocations] == [1, 2]
    assert v.read(0x50010000, 16) == old and v.get(original) == 1 and v.get(original + 8) == 100
    assert len(v.task_hashes[21][0]) == 2


def test_same_address_and_start_duplicate_stays_a_gap_without_replacing_original():
    v = VM()
    v.birth()
    before = dict(v.task_hashes[21][0])
    old = v.read(0x50010000, 16)
    v.birth()
    assert v.get(0x50000000 + 48) and v.task_hashes[21][0] == before
    assert v.read(0x50010000, 16) == old


def test_late_snapshot_of_reused_pointer_without_original_wake_is_never_adopted():
    v = VM()
    v.birth()
    v.put(TASK + p.START_OFFSET, 101)
    v.begin()
    assert v.get(v.STATE + 16) == 0 and len(v.task_hashes[21][0]) == 1


def test_foreign_parent_reusing_an_old_address_is_ignored_before_native_admission():
    v = VM()
    v.birth()
    v.put(TASK + p.START_OFFSET, 101)
    parent = 99 << 32 | 99
    v.worker_tasks[parent] = TASK
    v.birth(100 << 32 | 100, task=TASK + 4096, start=102, parent=parent)
    assert v.get(0x50000000 + 8) == v.get(0x50000000 + 16) == 1
    assert v.get(0x50000000 + 48) == v.get(v.STATE + 32) == 0


def test_successive_rooted_parents_follow_latest_exact_birth_not_old_pointer():
    v = VM()
    child = 51 << 32 | 51
    v.birth(child)
    v.birth(child, start=101)
    v.birth(61 << 32 | 61, task=TASK + 4096, start=102, parent=child)
    assert len(v.task_hashes[21][0]) == 3 and v.get(0x50000000 + 16) == 3
    assert v.get(0x50000000 + 48) == 0


@pytest.mark.parametrize("fault", ["read", "insert", "row", "full"])
def test_failed_or_partial_original_birth_still_has_sticky_gap(fault):
    v = VM()
    if fault == "read":
        v.read_failure = True
    elif fault == "insert":
        v.insert_failure = True
    elif fault == "row":
        v.put(0x50010000 + 8, 1)
    else:
        v.put(0x50000000 + 8, 256)
    v.birth()
    assert v.get(0x50000000 + 48) and v.get(v.STATE + 32) == 0


def test_incarnations_do_not_evict_reset_or_expand_the_256_birth_limit():
    v = VM()
    for i in range(256):
        v.birth(start=100 + i)
    assert len(v.task_hashes[21][0]) == 256 and v.get(0x50000000 + 16) == 256
    old = v.read(0x50010000, 4096)
    v.birth(start=356)
    assert v.get(0x50000000 + 48) and v.read(0x50010000, 4096) == old
    assert len(v.task_hashes[21][0]) == 256


@pytest.mark.parametrize("value", [None, 0, 1, {}, "true"])
def test_closed_key_mode_never_accepts_a_provider_or_truthy_flag(value):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(24, 21, 22, v.scope, (17, 18, 19), owner=41, incarnations=value)


def test_composite_key_is_selected_only_for_task_file_and_keeps_values_and_FDs():
    assert _TaskNative.MAP_SHAPES == SHAPES and not _TaskNative.INCARNATIONS
    assert _TaskFileNative.MAP_SHAPES == ((1, 16, 16, 256, 0), *SHAPES[1:])
    assert _TaskFileNative.INCARNATIONS and len(_TaskFileNative.MAP_SHAPES) == 3


def graph_native(monkeypatch, cls):
    from types import SimpleNamespace

    from gpu_platform_agent import runtime_rm_resource_graph as graph

    native = object.__new__(cls)
    native.scope = SimpleNamespace(group_id=23, level=3)
    native.started, native.closed, native.arm_attempted = True, False, False
    monkeypatch.setattr(cls, "_fresh", lambda self: None, raising=False)

    def base(self, current, group_id, level, *, thread_bound):
        self.current, self.group_id, self.level = current, group_id, level

    monkeypatch.setattr(graph.RMOSBlockTrace, "__init__", base)
    monkeypatch.setattr(graph.RMOSBlockTrace, "_scope", lambda self: ("TEST-base",))
    return graph, native


@pytest.mark.parametrize("cls", [_TaskNative, _TaskFileNative])
def test_real_typed_constructor_accepts_only_declared_concrete_native(monkeypatch, cls):
    graph, native = graph_native(monkeypatch, cls)
    trace = graph._System(lambda: None, 23, 3, native=native, native_graph=True)
    assert trace.native is native and trace.THREAD_VALUE_BYTES == 96


@pytest.mark.parametrize("cls", [type("Provider", (), {}), type("Derived", (_TaskFileNative,), {})])
def test_real_typed_constructor_never_accepts_provider_or_arbitrary_subclass(monkeypatch, cls):
    graph, native = graph_native(monkeypatch, cls)
    with pytest.raises(ValueError):
        graph._System(lambda: None, 23, 3, native=native, native_graph=True)


@pytest.mark.parametrize("fault", ["not-started", "closed", "armed", "group", "level"])
def test_new_concrete_native_keeps_existing_constructor_state_and_scope_gates(monkeypatch, fault):
    graph, native = graph_native(monkeypatch, _TaskFileNative)
    if fault == "not-started":
        native.started = False
    elif fault == "closed":
        native.closed = True
    elif fault == "armed":
        native.arm_attempted = True
    elif fault == "group":
        native.scope.group_id += 1
    else:
        native.scope.level += 1
    with pytest.raises(ValueError):
        graph._System(lambda: None, 23, 3, native=native, native_graph=True)


def test_private_key_shape_and_mode_are_rechecked_not_replaced(monkeypatch):
    from gpu_platform_agent.rm_allocation_descriptor_trace import _AllocationTrace

    native = object.__new__(_TaskFileNative)
    native.task_layout_pin = (
        native.MAP_SHAPES,
        native.INCARNATIONS,
        native.SHARE_POLICY,
        native.POLICY_COPY,
        native.UNIX_REGISTRATION,
    )
    native.task_binding = None
    monkeypatch.setattr(_AllocationTrace, "_fresh", lambda self: None)
    native._fresh()
    native.MAP_SHAPES = SHAPES
    with pytest.raises(ValueError):
        native._fresh()
