"""CPU public task ABI/native causal map fixtures; not live user/GPU proof."""

import struct
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_dispatch_windows as w
from gpu_platform_agent import rm_task_generations_decode as m
from gpu_platform_agent import rm_task_generations_program as p
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_rm_allocation_inventory import VM as AllocationVM
from test_rm_allocation_inventory import memory
from test_rm_dispatch_history import ACTOR

TASK = 0xFFFF000000ABC000


class VM(AllocationVM):
    def __init__(self, selected=None):
        super().__init__(selected)
        self.extra_arrays.update(
            {22: (0x50010000, 16, 256), 23: (0x50020000, 4, 256), 24: (0x50000000, 64, 1)}
        )
        self.task_hashes = {21: ({}, 16)}
        self.task_public_reads = set()
        self.worker_tasks = {}
        self.task_current_pointer = TASK + 4096
        self.read_stack_limit = -512
        for base, width, count in self.extra_arrays.values():
            self.write(base, bytes(width * count))

    def program(self, kind):
        return w.instructions(
            17, 18, 19, self.scope, kind, allocation_fd=20, task_binding=(21, 22, 23)
        )

    def event(self, kind, data=None, *, worker=ACTOR, **kw):
        self.task_current_pointer = self.worker_tasks.get(worker, TASK + 4096)
        return super().event(kind, data, worker=worker, **kw)

    def birth(self, worker=ACTOR, *, task=TASK, start=100, group=None):
        self.worker_tasks[worker] = task
        self.put(task + p.PID_OFFSET, worker)
        self.put(task + p.START_OFFSET, start)
        self.task_public_reads.update({(task + p.PID_OFFSET, 8), (task + p.START_OFFSET, 8)})
        self.put(self.CONTEXT, task)
        self.pointer, self.command, self.parameter_bytes = task, 0x2B, 32
        old = self.group
        self.group = old if group is None else group
        try:
            return self.run(p.instructions(24, 21, 22, self.scope, (17, 18, 19)), ACTOR)
        finally:
            self.group = old

    def projection(self):
        raw = super().projection()
        head = self.read(0x50000000, 64)
        return dict(
            raw,
            mode=m.MODE,
            frames=(
                *raw["frames"],
                head + head + self.read(0x50010000, 4096) + self.read(0x50020000, 1024),
            ),
        )

    def batch(self, current=None):
        return m.decode(self.projection(), self.scope, current=current or (lambda: self.scope))


def scenario(selected=None):
    v = VM(selected)
    v.birth()
    v.parents()
    v.pair(memory(), command=0x27)
    v.close_root()
    assert v.seal() == 1
    return v


def test_original_initial_wake_matches_every_original_native_slot():
    v = scenario()
    raw = v.projection()
    value = v.batch()
    assert (
        len(value.tasks) == 1 and len(value.invocations) == len(value.allocations.native.calls) == 4
    )
    assert all(i.task_generation == value.tasks[0].generation for i in value.invocations)
    assert value.tasks[0].worker == ACTOR and value.tasks[0].start_boottime_ns == 100
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert sum(map(len, raw["frames"])) == 54512


def test_preexisting_numeric_worker_is_not_new_birth_or_adopted():
    v = VM()
    v.parents()
    assert v.get(v.STATE + 16) == 0 and not v.task_hashes[21][0]
    v.birth()
    v.parents()
    assert v.get(v.STATE + 16) == 2


def test_pointer_and_PID_reuse_need_exact_original_start_ns():
    v = VM()
    v.birth()
    v.put(TASK + p.START_OFFSET, 101)
    v.begin()
    assert v.get(v.STATE + 48) and v.get(v.STATE + 16) == 0


def test_same_PID_new_task_pointer_is_not_old_incarnation():
    v = VM()
    v.birth()
    v.worker_tasks[ACTOR] = TASK + 4096
    v.begin()
    assert not v.get(v.STATE + 16) and not v.get(v.STATE + 48)


def test_both_births_survive_PID_reuse_and_each_native_call_keeps_original_ordinal():
    v = VM()
    v.birth()
    v.pair(b"", command=0x5C)
    v.birth(task=TASK + 4096, start=101)
    v.pair(b"", command=0x5C)
    assert v.seal() == 1
    value = v.batch()
    assert [i.task_generation[1] for i in value.invocations] == [1, 2]
    assert len(value.tasks) == 2 and value.tasks[0].worker == value.tasks[1].worker


def test_initial_wake_pointer_collision_is_sticky_gap_not_map_replacement():
    v = VM()
    v.birth()
    first = dict(v.task_hashes[21][0])
    v.birth(start=101)
    assert v.get(0x50000000 + 48) and v.task_hashes[21][0] == first


def test_different_task_from_same_threadgroup_has_distinct_birth():
    v = VM()
    v.birth()
    v.birth(ACTOR + 1, task=TASK + 4096, start=100)
    v.pair(b"", command=0x5C, worker=ACTOR + 1)
    assert v.seal() == 1
    assert v.batch().invocations[0].task_generation[1] == 2


@pytest.mark.parametrize(
    "worker,start", [(0, 100), (ACTOR, 0), (1 << 63 | 42, 100), (41 << 32, 100)]
)
def test_malformed_public_task_fields_never_become_birth(worker, start):
    v = VM()
    v.birth(worker, start=start)
    assert v.get(0x50000000 + 48) and not v.task_hashes[21][0]


def test_foreign_parent_group_does_not_create_or_adopt_child():
    v = VM()
    v.birth(group=v.scope.group_id + 1)
    v.begin()
    assert not v.task_hashes[21][0] and not v.get(v.STATE + 16)


@pytest.mark.parametrize("fault", ["read", "insert", "full", "row"])
def test_failed_or_partial_birth_keeps_sticky_error_without_reset(fault):
    v = VM()
    if fault == "read":
        v.read_failure = True
    if fault == "insert":
        v.insert_failure = True
    if fault == "full":
        v.put(0x50000000 + 8, 256)
    if fault == "row":
        v.put(0x50010000 + 8, 1)
    v.birth()
    assert v.get(0x50000000 + 48) and v.get(v.STATE + 32) == 0


def test_native_return_checks_same_original_task_mapping_not_just_PID():
    v = VM()
    v.birth()
    v.begin()
    v.put(TASK + p.START_OFFSET, 101)
    v.end()
    assert v.get(v.STATE + 48) and v.get(v.STATE + 24) == 0


def test_native_entry_ordinal_cannot_be_replaced_at_return():
    v = VM()
    v.birth()
    v.begin()
    v.put(0x50020000, 2, 4)
    v.end()
    assert v.get(v.STATE + 48) and v.get(v.STATE + 24) == 0


@pytest.mark.parametrize(
    "fault", ["header", "partial", "tail", "zero", "ordinal", "call-tail", "worker", "current"]
)
def test_committed_task_bytes_fail_closed_on_partial_or_foreign_binding(fault):
    v = scenario()
    raw = v.projection()
    frames = list(raw["frames"])
    b = bytearray(frames[3])
    if fault != "current":
        offset = {
            "header": 48,
            "partial": 16,
            "tail": 144,
            "zero": 128,
            "ordinal": 4224,
            "call-tail": 4240,
            "worker": 128,
        }[fault]
        struct.pack_into(
            "<I" if fault in {"ordinal", "call-tail"} else "<Q",
            b,
            offset,
            0 if fault in {"partial", "zero", "ordinal"} else 1,
        )
    frames[3] = bytes(b)
    raw["frames"] = tuple(frames)
    with pytest.raises(DiagnosticError):
        m.decode(
            raw,
            v.scope,
            current=lambda: (
                replace(v.scope, group_id=v.scope.group_id + 1) if fault == "current" else v.scope
            ),
        )
