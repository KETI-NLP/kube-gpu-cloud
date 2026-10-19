"""TEST original callback maps/task generations; not live GPU/source proof."""

import struct
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_task_file_decode as m
from gpu_platform_agent import rm_task_file_program as p
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.rm_task_generations_program import START_OFFSET
from test_rm_buffer_custody import BUFFER, OPS
from test_rm_buffer_custody import scenario as buffer_scenario
from test_rm_file_custody import EVENTS
from test_rm_file_custody import VM as FileVM
from test_rm_task_generations import TASK
from test_rm_task_generations import VM as TaskVM


class VM(FileVM):
    def __init__(self, selected=None):
        super().__init__(selected)
        self.task_current_pointer = TASK
        self.public_read_addresses.add(TASK + START_OFFSET)
        self.put(TASK + START_OFFSET, 100)
        self.incarnation_keys = {61}
        self.linked_tables[61] = ({(TASK, 100): 0xD0000}, 16)
        self.put(0xD0000, 1)
        self.put(0xD0008, 100)
        self.test_arrays[62] = {i: 0xD1000 + i * 16 for i in range(256)}
        self.put(0xD1000, 41 << 32 | 42)
        self.put(0xD1008, 100)
        self.test_arrays[63] = {i: 0xD3000 + i * 4 for i in range(256)}
        self.test_arrays[64] = {i: 0xD4000 + i * 4 for i in range(1025)}
        self.extra_atomic_zero_rows.update(self.test_arrays[64].values())
        for a in self.test_arrays[64].values():
            self.write(a, bytes(4))
        self.native = TaskVM(self.scope)
        self.native.birth()
        self.native.parents()
        from test_rm_allocation_inventory import ROOT
        from test_rm_dispatch_completion import alloc

        self.native.begin(alloc(root=ROOT, parent=1001, obj=1003, klass=0x71))

    def instructions(self, kind):
        if self.buffer_event is None:
            return super().instructions(kind)
        i = EVENTS.index(self.buffer_event)
        return p.instructions(
            60 if i == 3 else 50 + i,
            (53, 54, 55, 56)[i],
            self.scope,
            (30, 31, 32),
            (40, 43, 44, 45, 46, 47, 64),
            18,
            99 << 32 | 100,
            OPS,
            self.buffer_event,
            kind.split("-")[-1],
            (61, 62, 63),
        )


def scenario(selected=None):
    traces, raw = buffer_scenario(selected, _vm=VM)
    v = traces[2]
    v.finish()
    native = v.native.projection()
    header = b"".join(struct.pack("<Q", v.get(0x910C0 + j * 8)) for j in range(8)) * 2
    phases = b"".join(struct.pack("<I", v.get(v.test_arrays[47][i], 4)) for i in range(1025))
    births = b"".join(struct.pack("<I", v.get(v.test_arrays[64][i], 4)) for i in range(1025))
    return traces, dict(
        raw,
        mode=m.MODE,
        frames=(
            *native["frames"][:3],
            *raw["frames"][3:],
            header,
            phases,
            native["frames"][3] + births,
        ),
    )


def test_same_original_task_to_file_import_typed_chain_without_worker_adoption():
    traces, raw = scenario()
    scope = traces[0].scope
    result = m.decode(raw, scope, current=lambda: scope)
    assert len(raw["frames"]) == 20 and sum(map(len, raw["frames"])) == 90576
    assert len(result.births) == len(result.imports) == 1
    assert result.births[0].task_generation == result.imports[0].task_generation
    assert result.imports[0].same_creator_task
    assert result.files.files[0].file_release_callback_returned
    assert all(getattr(result, f.name) is False for f in fields(result) if not f.init)


def test_callback_selection_uses_original_task_not_observer_worker():
    v = VM()
    v.birth()
    assert v.get(v.test_arrays[64][1], 4) == 1 and not v.errors("birth")
    # Configured observer is99/100, but actual callback41/42 has the original task.
    assert v.get(0x90000) == 1


@pytest.mark.parametrize("fault", ["missing", "new-pointer", "start", "pid", "partial"])
def test_same_numeric_PID_cannot_create_file_for_missing_or_changed_task(fault):
    v = VM()
    if fault == "missing":
        v.linked_tables[61][0].clear()
    elif fault == "new-pointer":
        v.task_current_pointer += 4096
        v.public_read_addresses.add(v.task_current_pointer + START_OFFSET)
        v.put(v.task_current_pointer + START_OFFSET, 101)
    elif fault == "start":
        v.put(TASK + START_OFFSET, 101)
    elif fault == "pid":
        v.put(0xD1000, 41 << 32 | 43)
    else:
        v.put(0xD0000, 0)
    v.birth()
    assert not v.get(0x90000) and not v.get(v.test_arrays[64][1], 4)


@pytest.mark.parametrize("event", ["birth", "get"])
def test_exact_task_generation_rechecked_at_callback_return(event):
    v = VM()
    if event == "get":
        v.birth()
        v.enter()
    v.callback(event, "entry", args=(0x70000,) if event == "birth" else (5,))
    # Same pointer and public start, but original generation row changed.
    v.put(0xD0000, 2)
    v.put(v.test_arrays[62][1], 41 << 32 | 42)
    v.put(v.test_arrays[62][1] + 8, 100)
    v.callback(event, "return", result=BUFFER)
    assert v.errors(event)
    assert (
        not v.get(v.test_arrays[64][1], 4) if event == "birth" else not v.get(v.test_arrays[45][2])
    )


def test_CAS_conflict_preserves_original_creator_and_sticky_gap():
    v = VM()
    v.put(v.test_arrays[64][1], 7, 4)
    v.birth()
    assert v.errors("birth") and v.get(v.test_arrays[64][1], 4) == 7


def test_empty_restart_does_not_adopt_preexisting_file_or_task():
    v = VM()
    v.linked_tables[61][0].clear()
    v.birth()
    v.file_release()
    assert not v.get(0x90000) and not v.linked_tables[46][0]


@pytest.mark.parametrize("fault", ["zero", "tail", "header", "slot", "current"])
def test_incomplete_task_or_creator_lane_is_not_a_joined_inventory(fault):
    traces, raw = scenario()
    data = bytearray(raw["frames"][19])
    if fault == "zero":
        struct.pack_into("<I", data, 5248 + 4, 0)
    elif fault == "tail":
        struct.pack_into("<I", data, 5248 + 8, 1)
    elif fault == "header":
        data[48] = 1
    elif fault == "slot":
        struct.pack_into("<I", data, 4224 + 8, 2)
    raw["frames"] = (*raw["frames"][:19], bytes(data))
    scope = traces[0].scope
    with pytest.raises(DiagnosticError):
        m.decode(
            raw, scope, current=lambda: replace(scope, epoch=2) if fault == "current" else scope
        )


def test_old_worker_only_profile_cannot_accept_nonworker_imports_without_original_tasks():
    from gpu_platform_agent import rm_file_custody_decode as file

    traces, raw = scenario()
    frames = list(raw["frames"][:19])
    frames[16] = struct.pack("<7Q", 99 << 32 | 100, 1, 0, 0, 100, 200, traces[0].scope.group_id)
    original = dict(raw, mode=file.MODE, frames=tuple(frames))
    with pytest.raises(DiagnosticError):
        file.decode(original, traces[0].scope, current=lambda: traces[0].scope)
    result = m.decode(
        dict(raw, frames=(*frames, raw["frames"][19])),
        traces[0].scope,
        current=lambda: traces[0].scope,
    )
    assert result.files.buffers.worker != result.tasks.tasks[0].worker


def test_different_original_creator_and_importer_are_preserved_not_delegation_closure():
    traces, raw = scenario()
    data = bytearray(raw["frames"][19])
    for header in (0, 64):
        struct.pack_into("<Q", data, header + 8, 2)
        struct.pack_into("<Q", data, header + 16, 2)
    struct.pack_into("<2Q", data, 144, 77 << 32 | 78, 101)
    struct.pack_into("<I", data, 5248 + 4, 2)
    raw["frames"] = (*raw["frames"][:19], bytes(data))
    scope = traces[0].scope
    result = m.decode(raw, scope, current=lambda: scope)
    assert result.births[0].task_generation != result.imports[0].task_generation
    assert not result.imports[0].same_creator_task
    assert not result.delegation_closed and not result.physical_authority


def test_file_pointer_reuse_keeps_each_original_creator_ordinal():
    v = VM()
    v.birth()
    v.release_buffer()
    second = TASK + 4096
    v.task_current_pointer = second
    v.linked_tables[61][0][(second, 101)] = 0xD0020
    v.put(0xD0020, 2)
    v.put(0xD0028, 101)
    v.put(second + START_OFFSET, 101)
    v.public_read_addresses.add(second + START_OFFSET)
    v.put(v.test_arrays[62][1], 41 << 32 | 42)
    v.put(v.test_arrays[62][1] + 8, 101)
    v.birth()
    assert not v.errors("birth")
    assert [v.get(v.test_arrays[64][i], 4) for i in (1, 2)] == [1, 2]
