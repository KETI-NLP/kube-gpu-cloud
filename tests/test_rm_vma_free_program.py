"""TEST joint-state seeds, not actual callbacks, VMA end or physical release."""

import struct

import pytest
from gpu_platform_agent import rm_vma_free_program as p
from test_rm_dispatch_history import ACTOR
from test_rm_vma_dup_program import CHILD, VMA
from test_rm_vma_dup_program import VM as Duplicates


class VM(Duplicates):
    FREE_ROWS = 0x50420000

    def __init__(self):
        super().__init__()
        self.task_hashes[45] = ({}, 96)
        self.extra_arrays[46] = (self.FREE_ROWS, 32, 64)
        self.write(self.FREE_ROWS, bytes(2048))

    def free(self, returning=False, *, vma=VMA, worker=ACTOR + 200):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, 0 if returning else vma)
        return self.run(
            p.instructions(45, 43, 46, 36, self.scope, (17, 18, 19), 23, returning), worker
        )

    def free_rows(self):
        return list(struct.iter_unpack("<8I", self.read(self.FREE_ROWS, 2048)))


def ready():
    v = VM()
    v.opened()
    v.mapped()
    return v


def closed_seed():
    v = ready()
    # Explicit stand-in for the not-yet-implemented JOINT close producer.
    # Never project the OLD independent callback profile's clock or Raw.
    v.put(v.task_hashes[36][0][VMA], 19 | (1 << 32))
    for offset, value in ((0, 1), (8, 2), (24, 1)):
        v.put(v.JOINT_STATE + offset, value)
    return v


def test_original_closed_generation_waits_for_free_return_without_VMA_read():
    v = closed_seed()
    v.read_failure = True
    v.free()
    base = v.task_hashes[36][0][VMA]
    assert v.get(base) == 23 | (1 << 32)
    assert v.free_rows()[0] == (1, 1, 3, 0, 0, 1, 19, 0)
    v.free(True)
    assert v.get(base) == 27 | (1 << 32)
    assert v.free_rows()[0] == (1, 3, 3, 4, 0, 1, 19, 0)
    assert v.counts()[7:10] == (1, 0, 1)
    assert v.get(v.STATE + 32) == v.get(v.STATE + 48) == 0


def test_unopened_actual_VM_duplicate_can_be_freed_without_invented_open():
    v = ready()
    v.dup()
    v.dup(True)
    v.free(vma=CHILD)
    v.read_failure = True
    v.free(True)
    assert v.free_rows()[0] == (1, 3, 3, 4, 2, 1, 5, 0)
    assert v.get(v.task_hashes[36][0][CHILD]) == 27 | (131073 << 32)
    assert v.get(v.STATE + 48) == 0


def test_free_return_alone_permits_exact_retired_child_slot_reuse_not_old_row_rewrite():
    v = ready()
    v.dup()
    v.dup(True)
    old = v.dup_rows()[0]
    v.free(vma=CHILD)
    v.free(True)
    v.dup()
    v.dup(True)
    assert v.dup_rows()[0] == old
    assert v.dup_rows()[1] == (1, 3, 5, 6, 0, 1, 2, 0)
    assert v.get(v.task_hashes[36][0][CHILD]) == 5 | (131074 << 32)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("phase", [1, 3, 7, 23])
def test_missing_original_joint_close_is_not_laundered_into_free(phase):
    v = ready()
    base = v.task_hashes[36][0][VMA]
    v.put(base, phase | (1 << 32))
    v.free()
    assert v.get(base) == phase | (1 << 32)
    assert v.get(v.STATE + 48) != 0 and v.counts()[7] == 0


def test_keyless_and_foreign_free_are_not_discovered_or_adopted():
    v = VM()
    v.read_failure = True
    v.free()
    v.free(True)
    assert not any(v.counts()) and v.get(v.STATE + 48) == 0


def test_wrong_worker_return_preserves_original_pending_retirement():
    v = closed_seed()
    v.free()
    v.free(True, worker=ACTOR + 201)
    assert v.counts()[7:10] == (1, 1, 0)
    assert v.free_rows()[0][1] == 1
    v.free(True)
    assert v.counts()[7:10] == (1, 0, 1) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("when", ["entry", "return"])
def test_whole_stamp_CAS_does_not_retire_same_phase_different_generation(when):
    v = closed_seed()
    base = v.task_hashes[36][0][VMA]
    phase = 19
    if when == "return":
        v.free()
        phase = 23

    def race(vm, address, operation):
        if address == base and operation == 0xF1:
            vm.put(base, phase | (60 << 32))

    v.before_atomic = race
    v.free(when == "return")
    assert v.get(base) == phase | (60 << 32)
    assert v.get(v.STATE + 48) != 0 and v.counts()[9] == 0
