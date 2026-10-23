"""Synthetic VM only: original duplication, never clone/backing/fence authority."""

import struct

import pytest
from gpu_platform_agent import rm_vma_dup_program as p
from test_rm_dispatch_history import ACTOR
from test_rm_vma_callback_program import MM, NVFP, OPS, PRIVATE, SOURCE_FILE, VMA
from test_rm_vma_callback_program import VM as Callbacks

CHILD = VMA + 16384


class VM(Callbacks):
    JOINT_STATE, DUP_ROWS = 0x50400000, 0x50410000

    def __init__(self):
        super().__init__()
        self.task_hashes[42] = ({}, 88)
        self.extra_arrays |= {43: (self.JOINT_STATE, 96, 1), 44: (self.DUP_ROWS, 32, 64)}
        self.write(self.JOINT_STATE, bytes(96))
        self.write(self.DUP_ROWS, bytes(2048))
        self.prepare(CHILD, mm=MM + 4096)

    def dup(self, returning=False, *, parent=VMA, child=CHILD, worker=ACTOR + 100):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, child if returning else parent)
        return self.run(
            p.instructions(42, 43, 44, 36, self.scope, (17, 18, 19), (30, 31, 32), 23, returning),
            worker,
        )

    def dup_rows(self):
        return list(struct.iter_unpack("<8I", self.read(self.DUP_ROWS, 2048)))

    def counts(self):
        return struct.unpack("<12Q", self.read(self.JOINT_STATE, 96))


def ready():
    v = VM()
    v.opened()
    v.mapped()
    return v


def test_original_arg_return_birth_is_provisional_mm_unbound_and_pointer_free():
    v = ready()
    v.dup()
    assert v.dup_rows()[0] == (1, 1, 1, 0, 0, 1, 0, 0)
    assert CHILD not in v.task_hashes[36][0]
    v.dup(True)
    assert v.dup_rows()[0] == (1, 3, 1, 2, 0, 1, 2, 0)
    assert struct.unpack("<8Q", v.read(v.task_hashes[36][0][CHILD], 64)) == (
        5 | ((p.DUP_BASE + 1) << 32),
        SOURCE_FILE,
        0,
        NVFP,
        3 | (1 << 32),
        OPS,
        PRIVATE,
        2,
    )
    assert v.counts() == (0, 2, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0)
    assert v.get(v.STATE + 32) == v.get(v.STATE + 48) == 0
    assert not v.task_hashes[42][0]
    assert all(
        struct.pack("<Q", x) not in v.read(v.DUP_ROWS, 2048)
        for x in (VMA, CHILD, SOURCE_FILE, MM, NVFP, OPS, PRIVATE)
    )


def test_null_return_never_reads_destroyed_VMA_or_births_a_child():
    v = ready()
    v.dup()
    v.freed()
    v.read_failure = True
    v.dup(True, child=0)
    assert v.dup_rows()[0] == (1, 3, 1, 2, 0, 1, 1, 0)
    assert CHILD not in v.task_hashes[36][0] and v.get(v.STATE + 48) == 0


def test_foreign_arg_and_keyless_return_skip_before_admission_or_public_reads():
    v = VM()
    v.read_failure = True
    v.dup(parent=VMA + 32768)
    v.dup(True)
    assert not any(v.counts()) and v.get(v.STATE + 48) == 0


def test_return_without_original_worker_keeps_original_pending_frame():
    v = ready()
    v.dup()
    v.dup(True, worker=ACTOR + 101)
    assert v.dup_rows()[0] == (1, 1, 1, 0, 0, 1, 0, 0)
    assert v.counts()[4:7] == (1, 1, 0)
    v.dup(True)
    assert v.counts()[4:7] == (1, 0, 1)


@pytest.mark.parametrize("offset", [88, 72, 96])
def test_changed_returned_child_identity_is_Gap_not_a_guessed_clone(offset):
    v = ready()
    v.dup()
    v.put(CHILD + offset, 0)
    v.dup(True)
    assert CHILD not in v.task_hashes[36][0]
    assert v.dup_rows()[0][1] == 1 and v.get(v.STATE + 48) != 0


@pytest.mark.parametrize("when", ["entry", "return"])
def test_whole_original_parent_stamp_CAS_denies_same_phase_other_generation(when):
    v = ready()
    base = v.task_hashes[36][0][VMA]
    if when == "return":
        v.dup()

    def race(vm, address, operation):
        if address == base and operation == 0xF1:
            vm.put(base, 3 | (60 << 32))

    v.before_atomic = race
    v.dup(when == "return")
    assert v.get(base) == 3 | (60 << 32)
    assert CHILD not in v.task_hashes[36][0] and v.get(v.STATE + 48) != 0


def test_shared_joint_clock_is_not_mmap_or_old_callback_clock_join():
    v = ready()
    # A prior joint callback pair, explicitly TEST; no old table projection.
    for offset, value in ((0, 1), (8, 2), (24, 1)):
        v.put(v.JOINT_STATE + offset, value)
    v.put(v.CALLBACK_STATE + 8, 1234)
    v.dup()
    v.dup(True)
    assert v.dup_rows()[0] == (1, 3, 3, 4, 0, 1, 2, 0)
    assert v.get(v.CALLBACK_STATE + 8) == 1234


@pytest.mark.parametrize("fault", ["same-address", "nested", "overflow", "provisional-parent"])
def test_ambiguous_effects_are_Gap_with_no_new_completed_child(fault):
    v = ready()
    if fault == "overflow":
        v.put(v.JOINT_STATE + 32, 64)
    if fault == "provisional-parent":
        v.put(v.task_hashes[36][0][VMA], 5 | ((p.DUP_BASE + 1) << 32))
    v.dup()
    if fault == "same-address":
        v.dup(True, child=VMA)
    elif fault == "nested":
        v.dup()
    assert CHILD not in v.task_hashes[36][0] and v.get(v.STATE + 48) != 0


def test_concurrent_distinct_children_keep_original_pairings_and_shared_clock():
    v = ready()
    other = CHILD + 8192
    v.prepare(other)
    v.dup()
    v.dup(worker=ACTOR + 101)
    v.dup(True, child=other, worker=ACTOR + 101)
    v.dup(True)
    assert v.dup_rows()[:2] == [(1, 3, 1, 4, 0, 1, 2, 0), (1, 3, 2, 3, 0, 1, 2, 0)]
    assert v.counts()[4:7] == (2, 0, 2) and v.get(v.STATE + 48) == 0


def test_two_returns_cannot_overwrite_first_provisional_child():
    v = ready()
    v.dup()
    v.dup(worker=ACTOR + 101)
    v.dup(True)
    base = v.task_hashes[36][0][CHILD]
    original = v.read(base, 64)
    v.dup(True, worker=ACTOR + 101)
    assert v.read(base, 64) == original and v.dup_rows()[1][1] == 1
    assert v.get(v.STATE + 48) != 0


@pytest.mark.parametrize("offset,value", [(0, 2), (4, 3), (16, 1), (20, 2)])
def test_changed_original_row_rejected_before_child_publication(offset, value):
    v = ready()
    v.dup()
    v.write(v.DUP_ROWS + offset, struct.pack("<I", value))
    v.dup(True)
    assert CHILD not in v.task_hashes[36][0] and v.get(v.STATE + 48) != 0
