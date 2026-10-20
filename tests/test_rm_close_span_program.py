"""TEST BPF VM only: original generations, races and deferred worker returns."""

import struct

import pytest
from gpu_platform_agent import rm_close_span_program as p
from test_rm_dispatch_history import ACTOR
from test_rm_unix_file_program import NVFP
from test_rm_unix_file_program import VM as Files


class VM(Files):
    CLOSE_STATE, CLOSE_ROWS = 0x50100000, 0x50110000

    def __init__(self):
        super().__init__()
        self.task_hashes[35] = ({}, 8)
        self.extra_arrays |= {36: (self.CLOSE_STATE, 32, 1), 37: (self.CLOSE_ROWS, 16, 64)}
        self.write(self.CLOSE_STATE, bytes(32))
        self.write(self.CLOSE_ROWS, bytes(1024))

    def close_event(self, returning=False, ptr=NVFP, worker=ACTOR + 100):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, ptr)
        return self.run(
            p.instructions(35, self.scope, (17, 18, 19), (30, 31, 32), 36, 37, 23, returning),
            worker,
        )

    def close_counts(self):
        return struct.unpack("<4Q", self.read(self.CLOSE_STATE, 32))

    def close_rows(self):
        return list(struct.iter_unpack("<4I", self.read(self.CLOSE_ROWS, 1024)))


def test_deferred_worker_completes_original_generation_not_its_own_task_or_FD():
    v = VM()
    v.opened()
    v.close_event()
    assert v.close_counts() == (1, 1, 1, 0)
    v.freed()
    v.close_event(True)
    assert v.close_counts() == (1, 2, 0, 1) and v.close_rows()[0] == (3, 1, 2, 27)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert not v.task_hashes[35][0]
    assert struct.pack("<Q", NVFP) not in v.read(v.CLOSE_ROWS, 1024)


def test_private_address_reuse_before_old_callback_return_keeps_old_append_only_generation():
    v = VM()
    v.opened()
    v.close_event()
    v.freed()
    v.opened()
    v.close_event(True)
    assert v.close_rows()[:2] == [(3, 1, 2, 27), (0, 0, 0, 0)]
    v.close_event(worker=ACTOR + 101)
    v.freed(worker=ACTOR + 101)
    v.close_event(True, worker=ACTOR + 101)
    assert v.close_rows()[:2] == [(3, 1, 2, 27), (3, 3, 4, 27)]
    assert v.get(v.STATE + 48) == 0


def test_unknown_or_retired_key_never_adopted_and_wrong_worker_cannot_return():
    v = VM()
    v.close_event()
    v.close_event(True)
    assert v.close_counts() == (0, 0, 0, 0)
    v.opened()
    v.close_event()
    v.freed()
    v.close_event(True, worker=ACTOR + 101)
    assert v.close_counts() == (1, 1, 1, 0)
    v.close_event(True)
    v.close_event()
    v.close_event(True)
    assert v.close_counts() == (1, 2, 0, 1) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "fault",
    [
        "nested-foreign",
        "duplicate-worker",
        "duplicate-other-worker",
        "missing-free",
        "free-entered-only",
        "insert",
        "delete",
        "clock-overflow",
        "bad-generation",
    ],
)
def test_missing_racing_or_partial_span_is_sticky_Gap_never_completion(fault):
    v = VM()
    v.opened()
    if fault == "bad-generation":
        address = v.task_hashes[30][0][NVFP]
        v.put(address + 4, 65, 4)
    if fault == "insert":
        v.insert_failure = True
    if fault == "clock-overflow":
        v.put(v.CLOSE_STATE + 8, 128)
    v.close_event()
    if fault == "nested-foreign":
        v.close_event(ptr=NVFP + 4096)
    elif fault.startswith("duplicate"):
        v.close_event(worker=ACTOR + (101 if fault.endswith("other-worker") else 100))
    elif fault == "free-entered-only":
        v.fd_event("free", False, NVFP)
        v.close_event(True)
    elif fault == "missing-free":
        v.close_event(True)
    elif fault == "delete":
        v.freed()
        v.delete_failure = True
        v.close_event(True)
    assert v.get(v.STATE + 48) != 0
    assert v.get(v.STATE + 32) == 0


@pytest.mark.parametrize("returning", [False, True])
def test_bad_own_FD_inputs_are_rejected_before_program_emission(returning):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(17, v.scope, (17, 18, 19), (30, 31, 32), 36, 37, 23, returning)
