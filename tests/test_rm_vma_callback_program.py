"""TEST VM: callback generations, not clone/backing or physical authority."""

import struct

import pytest
from gpu_platform_agent import rm_vma_callback_program as p
from test_rm_dispatch_history import ACTOR
from test_rm_vma_mmap_program import MM, NVFP, OPS, PRIVATE, SOURCE_FILE, VMA
from test_rm_vma_mmap_program import VM as Mmaps


class VM(Mmaps):
    CALLBACK_STATE, CALLBACK_ROWS = 0x50300000, 0x50310000

    def __init__(self):
        self.task_hash_stride = 128  # wide frame slots must not overlap a later map value
        super().__init__()
        self.task_hashes[39] = ({}, 88)
        self.extra_arrays |= {40: (self.CALLBACK_STATE, 32, 1), 41: (self.CALLBACK_ROWS, 32, 64)}
        self.write(self.CALLBACK_STATE, bytes(32))
        self.write(self.CALLBACK_ROWS, bytes(2048))

    def callback(self, event, returning=False, *, vma=VMA, worker=ACTOR + 100):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, vma)
        return self.run(
            p.instructions(
                39, 40, 41, 36, self.scope, (17, 18, 19), (30, 31, 32), 23, event, returning
            ),
            worker,
        )

    def callbacks(self, event, **kwargs):
        self.callback(event, **kwargs)
        self.callback(event, True, **kwargs)

    def callback_counts(self):
        return struct.unpack("<4Q", self.read(self.CALLBACK_STATE, 32))

    def callback_rows(self):
        return list(struct.iter_unpack("<8I", self.read(self.CALLBACK_ROWS, 2048)))


def test_initial_mapping_close_entry_return_distinct_no_VMA_read_after_close():
    v = VM()
    v.opened()
    v.mapped()
    v.callback("close")
    base = v.task_hashes[36][0][VMA]
    assert v.get(base) == 7 | (1 << 32)
    assert v.callback_counts() == (1, 1, 1, 0)
    assert v.callback_rows()[0] == (1, 1, 1, 0, 2, 0, 1, 1)
    v.read_failure = True  # close may have destroyed its VMA/private backing
    v.callback("close", True)
    assert v.get(base) == 27 | (1 << 32)
    assert v.callback_counts() == (1, 2, 0, 1)
    assert v.callback_rows()[0] == (1, 3, 1, 2, 2, 0, 1, 1)
    assert v.mapping_rows()[0] == (1, 3, 1, 2, 0, 1, 0, 0)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert not v.task_hashes[39][0]


def test_fork_like_open_same_opaque_private_never_guesses_original_mmap_parent():
    v = VM()
    v.opened()
    v.mapped()
    clone = VMA + 8192
    v.prepare(clone, mm=MM + 8192)
    v.group += 1
    v.callbacks("open", vma=clone)
    base = v.task_hashes[36][0][clone]
    assert struct.unpack("<8Q", v.read(base, 64)) == (
        3 | ((p.OPEN_BASE + 1) << 32),
        SOURCE_FILE,
        MM + 8192,
        NVFP,
        3 | (1 << 32),
        OPS,
        PRIVATE,
        1,
    )
    assert v.callback_rows()[0] == (1, 3, 1, 2, 1, 1, 1, 1)
    v.callbacks("close", vma=clone, worker=ACTOR + 200)
    assert v.callback_rows()[1] == (1, 3, 3, 4, 2, 1, 1, 1)
    assert v.get(v.task_hashes[36][0][VMA]) == 3 | (1 << 32)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("event", ["open", "close"])
@pytest.mark.parametrize("ops,private,flags", [(OPS, 0, 3), (0, PRIVATE, 5), (0, 0, 7)])
def test_null_peer_io_or_unknown_ops_stays_unresolved(event, ops, private, flags):
    v = VM()
    v.opened()
    v.prepare(ops=ops, private=private)
    v.callbacks(event)
    assert v.callback_rows()[0] == (
        1,
        3,
        1,
        2,
        1 if event == "open" else 2,
        1 if event == "open" else 2,
        1 if event == "open" else 0,
        flags,
    )
    assert (VMA in v.task_hashes[36][0]) == (event == "open")
    assert v.get(v.STATE + 48) == 0


def test_unobserved_close_is_paired_but_not_late_mapping_adoption():
    v = VM()
    v.opened()
    v.callbacks("close")
    assert v.callback_rows()[0] == (1, 3, 1, 2, 2, 2, 0, 1)
    assert not v.task_hashes[36][0] and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("event", ["open", "close"])
def test_unknown_file_and_keyless_restart_return_cannot_adopt(event):
    v = VM()
    v.opened(status=-12)
    v.callbacks(event)
    assert v.callback_counts() == (0, 0, 0, 0) and not v.task_hashes[36][0]
    v.opened()
    v.callback(event, True)
    assert v.callback_counts() == (0, 0, 0, 0) and v.get(v.STATE + 48) == 0


def test_open_close_address_reuse_preserves_old_append_only_origin_and_rows():
    v = VM()
    v.opened()
    v.callbacks("open")
    v.callbacks("close")
    old = v.callback_rows()[:2]
    v.callbacks("open")
    v.callbacks("close")
    assert v.callback_rows()[:2] == old
    assert v.callback_rows()[2:][:2] == [(1, 3, 5, 6, 1, 1, 3, 1), (1, 3, 7, 8, 2, 1, 3, 1)]
    assert v.callback_counts() == (4, 8, 0, 4) and v.get(v.STATE + 48) == 0


def test_closed_initial_mmap_address_reuse_gets_new_mmap_ordinal_not_open_ordinal():
    v = VM()
    v.opened()
    v.mapped()
    v.callbacks("close")
    v.mapped()
    v.callbacks("close")
    assert v.callback_rows()[:2] == [(1, 3, 1, 2, 2, 0, 1, 1), (1, 3, 3, 4, 2, 0, 2, 1)]
    assert v.mapping_rows()[:2] == [(1, 3, 1, 2, 0, 1, 0, 0), (1, 3, 3, 4, 0, 1, 0, 0)]
    assert v.get(v.STATE + 48) == 0


def test_old_close_return_uses_saved_mapping_even_if_original_file_freed_and_reused():
    v = VM()
    v.opened()
    v.mapped()
    v.callback("close")
    v.freed()
    v.opened()
    v.callback("close", True)
    assert v.callback_rows()[0] == (1, 3, 1, 2, 2, 0, 1, 1)
    assert v.file_rows()[:2] == [(1, 27, 1, 2), (1, 3, 3, 0)]
    assert v.get(v.STATE + 48) == 0


def test_wide_original_frame_does_not_overlap_later_file_map_insert():
    v = VM()
    v.opened()
    v.mapped()
    v.callback("close")
    address = v.task_hashes[39][0][ACTOR + 100]
    original = v.read(address, 88)
    v.freed()
    v.opened()
    assert v.read(address, 88) == original
    v.callback("close", True)
    assert v.callback_counts() == (1, 2, 0, 1) and v.get(v.STATE + 48) == 0


def test_known_close_changed_file_is_Gap_before_following_foreign_file_pointer():
    v = VM()
    v.opened()
    v.mapped()
    v.put(VMA + 88, SOURCE_FILE + 8192)
    v.callback("close")  # VM would assert if the unknown file field were read
    assert v.get(v.STATE + 48) != 0 and v.callback_counts() == (0, 0, 0, 0)


def test_known_close_unknown_private_never_downgraded_to_ignored_foreign_file():
    v = VM()
    v.opened()
    v.mapped()
    v.put(SOURCE_FILE + 24, NVFP + 8192)
    v.callback("close")
    assert v.get(v.STATE + 48) != 0 and v.callback_counts() == (0, 0, 0, 0)


def test_unbound_close_return_does_not_close_mapping_created_later_at_same_address():
    v = VM()
    v.opened()
    v.callback("close")
    v.mapped()
    v.callback("close", True)
    assert v.get(v.task_hashes[36][0][VMA]) == 3 | (1 << 32)
    assert v.callback_rows()[0] == (1, 3, 1, 2, 2, 2, 0, 1)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("target", ["open", "mmap"])
def test_retired_slot_reservation_CAS_checks_whole_old_generation(target):
    v = VM()
    v.opened()
    v.mapped()
    v.callbacks("close")
    base = v.task_hashes[36][0][VMA]

    def race(vm, address, op):
        if address == base and op == 0xF1:
            vm.put(base, 27 | (60 << 32))

    v.before_atomic = race
    if target == "open":
        v.callback("open")
    else:
        v.mmap()
        v.mmap(True)
    assert v.get(v.STATE + 48) != 0
    assert v.get(base) == 27 | (60 << 32)


def test_mmap_return_cannot_overwrite_an_open_that_reserved_same_retired_slot():
    v = VM()
    v.opened()
    v.mapped()
    v.callbacks("close")
    v.mmap()
    v.callback("open")
    base = v.task_hashes[36][0][VMA]
    original = v.read(base, 64)
    v.mmap(True)
    assert v.get(v.STATE + 48) != 0 and v.read(base, 64) == original


def test_concurrent_two_opens_same_private_not_merged_and_reverse_returns():
    v = VM()
    v.opened()
    v.prepare(VMA + 8192)
    v.callback("open")
    v.callback("open", vma=VMA + 8192, worker=ACTOR + 101)
    v.callback("open", True, worker=ACTOR + 101)
    v.callback("open", True)
    assert v.callback_rows()[:2] == [(1, 3, 1, 4, 1, 1, 1, 1), (1, 3, 2, 3, 1, 1, 2, 1)]
    assert v.callback_counts() == (2, 4, 0, 2) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("event", ["open", "close"])
def test_missing_wrong_worker_return_retains_original_pending(event):
    v = VM()
    v.opened()
    if event == "close":
        v.mapped()
    v.callback(event)
    v.callback(event, True, worker=ACTOR + 101)
    assert v.callback_counts() == (1, 1, 1, 0)
    v.callback(event, True)
    assert v.callback_counts() == (1, 2, 0, 1) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("event", ["open", "close"])
@pytest.mark.parametrize(
    "fault",
    [
        "read",
        "insert",
        "delete",
        "overflow",
        "clock",
        "nested",
        "wrong-return",
        "same-vma",
        "file",
        "mm",
        "ops",
        "private",
        "file-stamp",
        "mapping-stamp",
        "row-CAS",
        "epoch",
        "config",
    ],
)
def test_partial_changed_failed_racing_observation_is_same_native_Gap(event, fault):
    v = VM()
    v.opened()
    if event == "close":
        v.mapped()
    if fault == "read":
        v.read_failure = True
    if fault == "insert":
        v.insert_failure = True
    if fault == "overflow":
        v.put(v.CALLBACK_STATE, 64)
    if fault == "clock":
        v.put(v.CALLBACK_STATE + 8, 128)
    v.callback(event)
    if fault == "nested":
        v.callback("close" if event == "open" else "open")
    elif fault == "wrong-return":
        v.callback("close" if event == "open" else "open", True)
    elif fault == "same-vma":
        v.callback(event, worker=ACTOR + 101)
    elif fault in {"file", "mm", "ops", "private"}:
        offset, value = {
            "file": (88, SOURCE_FILE),
            "mm": (16, MM),
            "ops": (72, OPS),
            "private": (96, PRIVATE),
        }[fault]
        if event == "close":
            # Entry must match original identity; return MUST NOT read VMA.
            v.callback(event, True)
            v.mapped()
        v.put(VMA + offset, value + 8)
        if event == "close":
            v.callback(event)
    elif fault == "file-stamp":
        if event == "close":
            v.callback(event, True)
            v.mapped()
        base = v.task_hashes[30][0][NVFP]
        v.before_atomic = lambda vm, address, op: (
            vm.put(base, 3 | (2 << 32)) if address == base and op == 0xF1 else None
        )
        if event == "close":
            v.callback(event)
    elif fault == "mapping-stamp":
        base = v.task_hashes[36][0][VMA]
        v.before_atomic = lambda vm, address, op: (
            vm.put(base, 1 | ((p.OPEN_BASE + 60) << 32)) if address == base and op == 0xF1 else None
        )
    elif fault == "row-CAS":
        v.before_atomic = lambda vm, address, op: (
            vm.put(address, 3, 4) if address == v.CALLBACK_ROWS + 4 and op == 0xF1 else None
        )
    elif fault in {"epoch", "config"}:
        offset = 0 if fault == "epoch" else 64
        v.before_atomic = lambda vm, address, op: (
            vm.put(vm.STATE + offset, 0)
            if address == v.task_hashes[36][0][VMA] and op == 0xF1
            else None
        )
    elif fault == "delete":
        v.delete_failure = True
    v.callback(event, True)
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0


@pytest.mark.parametrize("event", ["open", "close"])
def test_disarm_between_entry_return_cannot_complete_pending(event):
    v = VM()
    v.opened()
    if event == "close":
        v.mapped()
    v.callback(event)
    v.put(v.STATE + 8, 0)
    v.callback(event, True)
    assert v.callback_counts() == (1, 1, 1, 0)
    assert v.get(v.STATE + 32) == 0


@pytest.mark.parametrize("bad", [True, -1, 2**31, 17])
def test_closed_owned_FDs_before_emission(bad):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(bad, 40, 41, 36, v.scope, (17, 18, 19), (30, 31, 32), 23, "open", False)


@pytest.mark.parametrize(
    "event,returning", [("free", False), (True, False), ("open", 1), ("close", None)]
)
def test_closed_event_and_return_modes(event, returning):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(39, 40, 41, 36, v.scope, (17, 18, 19), (30, 31, 32), 23, event, returning)
