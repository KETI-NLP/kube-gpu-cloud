"""TEST task/native origin branches and immutable generations, not GPU truth."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_task_lineage_decode as old_decode
from gpu_platform_agent import rm_task_page_decode as decode
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_agent.rm_task_generations_program import START_OFFSET
from gpu_platform_evidence.runtime_gsp_diagnostic import TASK_PAGE_MODE
from test_rm_large_task_lineage import material as large_material
from test_rm_large_task_lineage import tracescope
from test_rm_page_native_guard import VM as NativeVM
from test_rm_task_generations import TASK


class VM(NativeVM):
    def __init__(self, role=1, *, outside=True):
        super().__init__(role)
        if outside:
            self.linked_tables[32][0].clear()
        self.task_current_pointer = TASK
        self.public_read_addresses = {TASK + START_OFFSET}
        self.put(TASK + START_OFFSET, 100)
        self.incarnation_keys = {61}
        self.linked_tables[61] = ({(TASK, 100): 0xD0000}, 16)
        self.put(0xD0000, 1)
        self.put(0xD0008, 100)
        self.test_arrays[62] = {i: 0xD1000 + i * 24 for i in range(256)}
        self.put(0xD1000, 41 << 32 | 42)
        self.put(0xD1008, 100)

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            self.scope.group_id,
            self.scope.level,
            kind,
            rm=True,
            rm_system_pages=True,
            rm_resource_generation=(21, 19, 23),
            rm_native_graph=(self.scope, 30, 31, 32, 33, self.role, 4, 1024),
            rm_error_sites_fd=20,
            rm_native_page_sites=True,
            rm_page_tasks=(61, 62, 63),
        )


@pytest.mark.parametrize("role", [1, 2])
@pytest.mark.parametrize("outside", [False, True])
def test_same_original_native_or_wake_task_is_selected_at_entry_and_free_preserves_tag(
    role, outside
):
    v = VM(role, outside=outside)
    v.enter()
    v.returned()
    origin = 1025 if outside else 3
    assert v.compact() == origin << 12 | 3
    v.release()
    assert v.compact() == origin << 12 | 27 and not v.sites() and v.get(0x50000 + 32) == 0


@pytest.mark.parametrize(
    "fault",
    [
        "missing_task",
        "pointer_reuse",
        "start_reuse",
        "row_start",
        "row_worker",
        "ordinal_zero",
        "ordinal257",
    ],
)
def test_absent_or_changed_task_is_sticky_Gap_not_new_task_or_discarded_page(fault):
    v = VM()
    if fault == "missing_task":
        v.linked_tables[61][0].clear()
    elif fault == "pointer_reuse":
        v.task_current_pointer = TASK + 4096
        v.public_read_addresses.add(TASK + 4096 + START_OFFSET)
        v.put(TASK + 4096 + START_OFFSET, 100)
    elif fault == "start_reuse":
        v.put(TASK + START_OFFSET, 101)
    elif fault == "row_start":
        v.put(0xD1008, 101)
    elif fault == "row_worker":
        v.put(0xD1000, 41 << 32 | 43)
    elif fault == "ordinal_zero":
        v.put(0xD0000, 0)
    else:
        v.put(0xD0000, 257)
    v.enter()
    assert v.get(0x2000 + 48) == 1 and v.get(0x50000 + 32) == 0 and not v.objects


@pytest.mark.parametrize("fault", ["task_changed", "late_native", "scope", "CAS"])
def test_task_origin_return_cannot_adopt_late_native_or_changed_generation(fault):
    v = VM()
    v.enter()
    if fault == "task_changed":
        v.put(TASK + START_OFFSET, 101)
    elif fault == "late_native":
        v.linked_tables[32][0][41 << 32 | 42] = 0x52000
    elif fault == "scope":

        def changed_after_admission(fd):
            if fd == 18:
                v.put(0x50000, v.get(0x50000) + 1)

        v.before_linked_lookup = changed_after_admission
    else:
        v.put(v.test_arrays[33][1], 1, 4)
    v.returned()
    assert v.get(0x2000 + 48) == 1 and v.get(0x50000 + 32) == 0


def test_native_origin_loss_at_return_is_not_relabelled_as_task():
    v = VM(outside=False)
    v.enter()
    v.linked_tables[32][0].clear()
    v.returned()
    assert v.sites() == [("create-return", "native_active_missing", 1, 0)] and not v.compact()


def material(scope=None):
    raw = large_material(scope, count=4)
    fs = list(raw["frames"])
    # TEST one observed page's origin: original task2 rather than a native call.
    table = bytearray(fs[8])
    struct.pack_into("<I", table, 4, (1024 + 2) << 12 | 27)
    fs[8] = bytes(table)
    return dict(raw, mode=TASK_PAGE_MODE, frames=(*fs, bytes(3072), bytes(3072)))


def test_task_origin_retains_original_task_incarnation_and_unresolved_native_fact():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    result = decode.decode(raw, scope, current=lambda: scope)
    page = result.lineage.files.buffers.graph.resources[0]
    assert page.task_generation == (scope.capture_epoch, 2) and page.invocation is None
    assert page.native_release_observed and "native-invocation-not-observed" in page.unresolved
    assert all(getattr(result, f.name) is False for f in fields(result) if not f.init)
    assert raw == before
    with pytest.raises(ValueError):
        old_decode.decode(
            dict(raw, mode=old_decode.LARGE_MODE, frames=raw["frames"][:20]),
            scope,
            current=lambda: scope,
        )


@pytest.mark.parametrize("origin", [0, 1024, 1281, 2**19])
def test_unknown_or_out_of_range_origin_cannot_be_a_new_incarnation(origin):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    table = bytearray(fs[8])
    struct.pack_into("<I", table, 4, origin << 12 | 27)
    fs[8] = bytes(table)
    with pytest.raises(ValueError):
        decode.decode(dict(raw, frames=tuple(fs)), scope, current=lambda: scope)
