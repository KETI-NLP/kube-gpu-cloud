"""TEST BPF model: original public file/private identity, never physical proof."""

import hashlib
import struct

import pytest
from gpu_platform_agent import rm_close_span_program as p
from test_rm_close_span_program import VM as InnerVM
from test_rm_dispatch_history import ACTOR
from test_rm_unix_file_program import NVFP, SOURCE_FILE


class VM(InnerVM):
    OUTER_STATE, OUTER_ROWS = 0x50200000, 0x50210000

    def __init__(self):
        super().__init__()
        self.task_hashes[38] = ({}, 8)
        self.extra_arrays |= {39: (self.OUTER_STATE, 32, 1), 40: (self.OUTER_ROWS, 8, 64)}
        self.write(self.OUTER_STATE, bytes(32))
        self.write(self.OUTER_ROWS, bytes(512))

    def outer(self, returning=False, *, filp=SOURCE_FILE, status=0, worker=ACTOR + 100):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT + (0 if returning else 8), status if returning else filp)
        return self.run(
            p.instructions(
                38, self.scope, (17, 18, 19), (30, 31, 32), 39, 40, 23, returning, outer=True
            ),
            worker,
        )

    def outer_counts(self):
        return struct.unpack("<4Q", self.read(self.OUTER_STATE, 32))

    def outer_row(self, index=0):
        packed, status = struct.unpack("<2I", self.read(self.OUTER_ROWS + index * 8, 8))
        return (*(packed >> shift & 255 for shift in (0, 8, 16, 24)), status)


@pytest.mark.parametrize(
    "returning,sha",
    [
        (False, "824f557a6d11d376e8c899ce2ff6ca16cbc398c29545bc4e6cfa4ebf299cd6bd"),
        (True, "b494f9e49ed10d52a39537b0332561986d2519f4fd430b7cfbb790fdf9804a2b"),
    ],
)
def test_original_v0825_callback_program_bytes_are_unchanged(returning, sha):
    v = VM()
    code = p.instructions(35, v.scope, (17, 18, 19), (30, 31, 32), 36, 37, 23, returning)
    assert hashlib.sha256(code).hexdigest() == sha


def test_control_close_without_device_callback_selects_same_original_file_and_generation():
    v = VM()
    v.opened()
    v.outer()
    assert v.outer_counts() == (1, 1, 1, 0)
    v.freed()
    v.put(SOURCE_FILE + 24, 0)  # return MUST NOT reread file.private_data
    v.outer(True)
    assert v.outer_counts() == (1, 2, 0, 1) and v.outer_row() == (3, 1, 2, 27, 0)
    assert v.close_counts() == (0, 0, 0, 0) and v.get(v.STATE + 48) == 0
    assert all(
        struct.pack("<Q", key) not in v.read(v.OUTER_ROWS, 512) for key in (SOURCE_FILE, NVFP)
    )


def test_synchronous_device_callback_is_distinct_nested_span_not_false_recursion():
    v = VM()
    v.opened()
    v.outer()
    v.close_event()
    v.freed()
    v.close_event(True)
    v.outer(True)
    assert v.close_counts() == v.outer_counts() == (1, 2, 0, 1)
    assert v.outer_row() == (3, 1, 2, 27, 0) and v.get(v.STATE + 48) == 0


def test_return0_before_deferred_worker_keeps_original_phase3_even_after_final_free():
    v = VM()
    v.opened()
    v.outer()
    v.outer(True)
    before = v.read(v.OUTER_ROWS, 512)
    assert v.outer_row() == (3, 1, 2, 3, 0)
    worker = ACTOR + 999
    v.close_event(worker=worker)
    v.freed(worker=worker)
    v.close_event(True, worker=worker)
    assert v.read(v.OUTER_ROWS, 512) == before and v.file_rows()[0][1] == 27
    assert v.get(v.STATE + 48) == 0


def test_return_during_pending_private_free_records_phase7_not_completion():
    v = VM()
    v.opened()
    v.outer()
    v.fd_event("free", False, NVFP)
    v.outer(True)
    assert v.outer_row() == (3, 1, 2, 7, 0) and v.get(v.STATE + 48) == 0


def test_private_address_reuse_before_old_return_never_adopts_new_generation():
    v = VM()
    v.opened()
    v.outer()
    v.freed()
    new_file = SOURCE_FILE + 4096
    v.opened(filp=new_file)
    v.outer(True)
    assert v.outer_row() == (3, 1, 2, 27, 0) and v.outer_row(1) == (0, 0, 0, 0, 0)
    v.outer(filp=new_file)
    v.freed()
    v.outer(True)
    assert v.outer_row(1) == (3, 3, 4, 27, 0) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("status", [-1, -5, 1, 42, 2**31 - 1])
def test_nonzero_kernel_int_return_is_retained_not_firmware_success(status):
    v = VM()
    v.opened()
    v.outer()
    v.freed()
    v.outer(True, status=status)
    assert v.outer_row() == (3, 1, 2, 27, status & 0xFFFFFFFF) and v.get(v.STATE + 48) == 0


def test_unknown_file_and_wrong_return_worker_cannot_adopt_live_original_private_key():
    v = VM()
    unknown = SOURCE_FILE + 4096
    v.write(unknown, bytes(184))
    v.task_public_reads.add((unknown + 24, 8))
    v.outer(filp=unknown)
    v.outer(True)
    assert v.outer_counts() == (0, 0, 0, 0)
    v.opened()
    v.outer()
    v.freed()
    v.outer(True, worker=ACTOR + 101)
    assert v.outer_counts() == (1, 1, 1, 0)
    v.outer(True)
    assert not v.task_hashes[38][0] and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "fault",
    [
        "alias-file",
        "read",
        "insert",
        "delete",
        "nested-foreign",
        "duplicate-worker",
        "duplicate-other-worker",
        "row-tail",
        "clock",
        "generation",
    ],
)
def test_failures_and_races_are_sticky_Gap_never_silently_completed(fault):
    v = VM()
    v.opened()
    if fault == "alias-file":
        alias = SOURCE_FILE + 4096
        v.write(alias, bytes(184))
        v.put(alias + 24, NVFP)
        v.task_public_reads.add((alias + 24, 8))
        v.outer(filp=alias)
    else:
        if fault == "read":
            v.read_failure = True
        if fault == "insert":
            v.insert_failure = True
        if fault == "row-tail":
            v.put(v.OUTER_ROWS + 4, 1, 4)
        if fault == "clock":
            v.put(v.OUTER_STATE + 8, 128)
        if fault == "generation":
            v.put(v.task_hashes[30][0][NVFP] + 4, 65, 4)
        v.outer()
        if fault == "delete":
            v.freed()
            v.delete_failure = True
            v.outer(True)
        if fault == "nested-foreign":
            v.outer(filp=SOURCE_FILE + 8192)
        if fault.startswith("duplicate"):
            v.outer(worker=ACTOR + (101 if fault.endswith("other-worker") else 100))
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0
