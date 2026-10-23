"""LOCAL synthetic joint VM, not actual S1, source, allocation or fence."""

import hashlib

import pytest
from gpu_platform_agent import rm_vma_callback_program as p
from gpu_platform_agent.rm_dispatch_completion import Scope
from test_rm_dispatch_history import ACTOR
from test_rm_vma_dup_program import CHILD, MM, NVFP, VMA
from test_rm_vma_free_program import VM as Frees


class VM(Frees):
    def callback(self, event, returning=False, *, vma=VMA, worker=ACTOR + 100):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, vma)
        return self.run(
            p.instructions(
                39,
                43,
                41,
                36,
                self.scope,
                (17, 18, 19),
                (30, 31, 32),
                23,
                event,
                returning,
                joint=True,
                duplicate_rows=44,
            ),
            worker,
        )


def ready():
    v = VM()
    v.opened()
    v.mapped()
    return v


def duplicated():
    v = ready()
    v.dup()
    v.dup(True)
    return v


@pytest.mark.parametrize(
    "event,returning,expected",
    [
        ("open", False, "637cc06b46156f5a412513ed1428473a25df00c83903abedeb23e6e8425942f2"),
        ("open", True, "ea53c689f5f0388e3cd9d91f14a0ba0710baf1d077bcb256cd625338908f3b35"),
        ("close", False, "ebcbbe7db4d6ed9f4e4f886cd4537d36c0407ac88ae025e85497e3e8dc7522bf"),
        ("close", True, "56a1273e439ce5b9cfa63bcde7eb215be443d6a0dd7babaaa0be3b989b063fc0"),
    ],
)
def test_original_default_profile_bytecode_unchanged(event, returning, expected):
    # Golden emitted by original ab27618c source, fixed synthetic Scope/FDs.
    s = Scope(*(f"00000000-0000-4000-8000-{i:012d}" for i in range(1, 7)), 1, 17, 1234, 3)
    raw = p.instructions(39, 40, 41, 36, s, (17, 18, 19), (30, 31, 32), 23, event, returning)
    assert hashlib.sha256(raw).hexdigest() == expected


def test_original_mmap_close_is_not_reusable_until_original_free_return():
    v = ready()
    v.callback("close")
    v.read_failure = True
    v.callback("close", True)
    base = v.task_hashes[36][0][VMA]
    assert v.get(base) == 19 | (1 << 32)
    assert v.callback_rows()[0] == (1, 3, 1, 2, 2, 0, 1, 1)
    v.free()
    assert v.get(base) == 23 | (1 << 32)
    v.free(True)
    assert v.get(base) == 27 | (1 << 32)
    assert v.free_rows()[0] == (1, 3, 3, 4, 0, 1, 19, 0)
    assert v.get(v.STATE + 48) == 0


def test_original_duplicate_open_close_free_same_generation_and_joint_clock():
    v = duplicated()
    v.put(CHILD + 16, MM + 32768)  # actual child mm assigned AFTER vm_area_dup return
    base = v.task_hashes[36][0][CHILD]
    assert v.get(base + 16) == 0
    v.callback("open", vma=CHILD)
    assert v.get(base) == 9 | (131073 << 32) and v.get(base + 16) == MM + 32768
    v.callback("open", True, vma=CHILD)
    assert v.get(base) == 3 | (131073 << 32)
    v.callbacks("close", vma=CHILD)
    assert v.get(base) == 19 | (131073 << 32)
    v.free(vma=CHILD)
    v.read_failure = True
    v.free(True)
    assert v.get(base) == 27 | (131073 << 32)
    assert v.callback_rows()[:2] == [(1, 3, 3, 4, 1, 2, 1, 1), (1, 3, 5, 6, 2, 2, 1, 1)]
    assert v.free_rows()[0] == (1, 3, 7, 8, 2, 1, 19, 0)
    assert v.counts() == (2, 8, 0, 2, 1, 0, 1, 1, 0, 1, 0, 0)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0


def test_grandchild_parent_is_original_duplicate_generation_not_pointer_guess():
    v = duplicated()
    v.callbacks("open", vma=CHILD)
    grandchild = CHILD + 8192
    v.prepare(grandchild, mm=MM + 65536)
    v.dup(parent=CHILD)
    v.dup(True, child=grandchild)
    assert v.dup_rows()[1] == (1, 3, 5, 6, 2, 1, 2, 0)
    v.callbacks("open", vma=grandchild)
    assert v.callback_rows()[1] == (1, 3, 7, 8, 1, 2, 2, 1)
    assert v.get(v.task_hashes[36][0][CHILD]) == 3 | (131073 << 32)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("offset,value", [(0, 2), (4, 1), (24, 1)])
def test_missing_or_changed_original_dup_row_cannot_activate_child(offset, value):
    v = duplicated()
    v.put(v.DUP_ROWS + offset, value, 4)
    v.callback("open", vma=CHILD)
    base = v.task_hashes[36][0][CHILD]
    assert v.get(base) == 5 | (131073 << 32) and v.get(base + 16) == 0
    assert v.get(v.STATE + 48) != 0


def test_changed_child_mm_during_open_cannot_activate_or_be_freed_as_closed():
    v = duplicated()
    v.callback("open", vma=CHILD)
    v.put(CHILD + 16, MM + 65536)
    v.callback("open", True, vma=CHILD)
    v.free(vma=CHILD)
    assert v.get(v.task_hashes[36][0][CHILD]) == 9 | (131073 << 32)
    assert v.callback_rows()[0][1] == 1 and v.get(v.STATE + 48) != 0


def test_known_child_changed_file_is_Gap_before_foreign_file_dereference():
    v = duplicated()
    v.put(CHILD + 88, 0xFFFF0000FEDC0000)
    v.callback("open", vma=CHILD)
    assert v.get(v.STATE + 48) != 0 and v.counts()[0] == 0


def test_keyless_open_return_cannot_adopt_original_provisional_duplicate():
    v = duplicated()
    v.read_failure = True
    v.callback("open", True, vma=CHILD)
    assert v.get(v.task_hashes[36][0][CHILD]) == 5 | (131073 << 32)
    assert v.counts()[0] == 0 and v.get(v.STATE + 48) == 0


def test_independent_open_stays_unparented_and_unbound_close_uses_new_namespace():
    v = VM()
    v.opened()
    v.callbacks("close")
    assert v.callback_rows()[0] == (1, 3, 1, 2, 2, 3, 0, 1)
    assert VMA not in v.task_hashes[36][0]
    v.callbacks("open")
    assert v.callback_rows()[1] == (1, 3, 3, 4, 1, 1, 2, 1)
    assert v.get(v.task_hashes[36][0][VMA]) == 3 | ((p.OPEN_BASE + 2) << 32)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "joint,rows", [(1, 44), (False, 44), (True, None), (True, 39), (True, True)]
)
def test_joint_shape_is_explicit_and_original_owned_FDs_remain_distinct(joint, rows):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(
            39,
            43,
            41,
            36,
            v.scope,
            (17, 18, 19),
            (30, 31, 32),
            23,
            "open",
            False,
            joint=joint,
            duplicate_rows=rows,
        )


@pytest.mark.parametrize("event", ["open", "close"])
@pytest.mark.parametrize(
    "fault",
    [
        "read",
        "overflow",
        "clock",
        "file-stamp",
        "row-CAS",
        "epoch",
        "config",
        "delete",
        "wrong-return",
    ],
)
def test_joint_failure_remains_same_native_Gap_and_no_claim_of_complete_lifetime(event, fault):
    v = duplicated()
    if event == "close":
        v.callbacks("open", vma=CHILD)
    base = v.task_hashes[36][0][CHILD]
    row_phase = v.CALLBACK_ROWS + v.counts()[0] * 32 + 4
    if fault == "read":
        v.read_failure = True
    elif fault == "overflow":
        v.put(v.JOINT_STATE, 64)
    elif fault == "clock":
        v.put(v.JOINT_STATE + 8, 384)
    elif fault == "file-stamp":
        filp = v.task_hashes[30][0][NVFP]
        v.before_atomic = lambda vm, address, op: (
            vm.put(filp, 3 | (2 << 32)) if address == filp and op == 0xF1 else None
        )
    elif fault == "row-CAS":
        v.before_atomic = lambda vm, address, op: (
            vm.put(address, 3, 4) if address == row_phase and op == 0xF1 else None
        )
    elif fault in {"epoch", "config"}:
        offset = 0 if fault == "epoch" else 64
        v.before_atomic = lambda vm, address, op: (
            vm.put(vm.STATE + offset, 0) if address == base and op == 0xF1 else None
        )
    v.callback(event, vma=CHILD)
    if fault == "delete":
        v.delete_failure = True
    elif fault == "wrong-return":
        v.callback("close" if event == "open" else "open", True, vma=CHILD)
    v.callback(event, True, vma=CHILD)
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0


@pytest.mark.parametrize("event", ["open", "close"])
@pytest.mark.parametrize("when", ["entry", "return"])
def test_joint_child_whole_stamp_CAS_never_activates_or_closes_a_reused_generation(event, when):
    v = duplicated()
    if event == "close":
        v.callbacks("open", vma=CHILD)
    base = v.task_hashes[36][0][CHILD]
    if when == "return":
        v.callback(event, vma=CHILD)
    phase = v.get(base) & 0xFFFFFFFF

    def race(vm, address, operation):
        if address == base and operation == 0xF1:
            vm.put(base, phase | ((131072 + 60) << 32))

    v.before_atomic = race
    v.callback(event, when == "return", vma=CHILD)
    assert v.get(base) == phase | ((131072 + 60) << 32)
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0


@pytest.mark.parametrize("event", ["open", "close"])
def test_joint_wrong_worker_cannot_complete_original_pending_callback(event):
    v = duplicated()
    if event == "close":
        v.callbacks("open", vma=CHILD)
    v.callback(event, vma=CHILD)
    v.callback(event, True, vma=CHILD, worker=ACTOR + 101)
    assert v.counts()[2] == 1 and v.get(v.STATE + 48) == 0
    v.callback(event, True, vma=CHILD)
    assert v.counts()[2] == 0 and v.get(v.STATE + 48) == 0


def test_joint_close_return_cannot_be_reused_as_a_new_open_before_original_free():
    v = duplicated()
    v.callbacks("open", vma=CHILD)
    v.callbacks("close", vma=CHILD)
    base = v.task_hashes[36][0][CHILD]
    before = v.callback_rows()[:2]
    v.callback("open", vma=CHILD)
    assert v.get(base) == 19 | (131073 << 32)
    assert v.callback_rows()[:2] == before and v.get(v.STATE + 48) != 0
