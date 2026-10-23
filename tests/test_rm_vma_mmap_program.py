"""TEST VM only; successful mmap never establishes backing/fence authority."""

import struct

import pytest
from gpu_platform_agent import rm_vma_mmap_program as p
from test_rm_dispatch_history import ACTOR
from test_rm_unix_file_program import NVFP, SOURCE_FILE
from test_rm_unix_file_program import VM as Files

VMA, MM, OPS, PRIVATE = (0xFFFF000023000000 + 4096 * i for i in range(4))


class VM(Files):
    MAP_STATE, MAP_ROWS = 0x50200000, 0x50210000

    def __init__(self):
        super().__init__()
        self.task_hashes |= {35: ({}, 48), 36: ({}, 64)}
        self.extra_arrays |= {37: (self.MAP_STATE, 32, 1), 38: (self.MAP_ROWS, 32, 64)}
        self.write(self.MAP_STATE, bytes(32))
        self.write(self.MAP_ROWS, bytes(2048))
        self.prepare()

    def prepare(self, vma=VMA, filp=SOURCE_FILE, mm=MM, ops=OPS, private=PRIVATE):
        self.write(vma, bytes(192))
        for offset, value in ((16, mm), (72, ops), (88, filp), (96, private)):
            self.put(vma + offset, value)
            self.task_public_reads.add((vma + offset, 8))

    def mmap(self, returning=False, *, vma=VMA, filp=SOURCE_FILE, status=0, worker=ACTOR):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, status if returning else filp)
        self.put(self.CONTEXT + 8, vma)
        return self.run(
            p.instructions(35, 36, 37, 38, self.scope, (17, 18, 19), (30, 31, 32), 23, returning),
            worker,
        )

    def mapped(self, **kwargs):
        self.mmap(**kwargs)
        self.mmap(True, **kwargs)

    def mapping_counts(self):
        return struct.unpack("<4Q", self.read(self.MAP_STATE, 32))

    def mapping_rows(self):
        return list(struct.iter_unpack("<8I", self.read(self.MAP_ROWS, 2048)))


def test_original_initial_mmap_not_open_callback_and_pointer_free_safe_rows():
    v = VM()
    v.opened()
    v.mmap()
    assert v.mapping_rows()[0] == (1, 1, 1, 0, 0, 0, 0, 0)
    assert not v.task_hashes[36][0] and v.mapping_counts() == (1, 1, 1, 0)
    v.mmap(True)
    assert v.mapping_rows()[0] == (1, 3, 1, 2, 0, 1, 0, 0)
    assert v.mapping_counts() == (1, 2, 0, 1)
    base = v.task_hashes[36][0][VMA]
    assert struct.unpack("<8Q", v.read(base, 64)) == (
        3 | (1 << 32),
        SOURCE_FILE,
        MM,
        NVFP,
        3 | (1 << 32),
        OPS,
        PRIVATE,
        0,
    )
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert not v.task_hashes[35][0]
    assert all(
        struct.pack("<Q", x) not in v.read(v.MAP_ROWS, 2048)
        for x in (VMA, MM, OPS, PRIVATE, SOURCE_FILE, NVFP)
    )
    assert all(
        address in (SOURCE_FILE + 24, VMA + 16, VMA + 72, VMA + 88, VMA + 96)
        for address, _ in v.task_public_reads
        if address >= SOURCE_FILE and address < VMA + 192
    )


@pytest.mark.parametrize("status", [-12, -1, 1, 7])
def test_failed_mmap_is_immutable_attempt_not_mapping_or_release(status):
    v = VM()
    v.opened()
    v.mmap()
    v.read_failure = True  # failure return must not dereference a destroyed VMA
    v.mmap(True, status=status)
    assert v.mapping_rows()[0] == (1, 5, 1, 2, status & 0xFFFFFFFF, 0, 0, 0)
    assert not v.task_hashes[36][0] and v.mapping_counts() == (1, 2, 0, 1)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("ops,private,flags", [(OPS, 0, 3), (0, PRIVATE, 5), (0, 0, 7)])
def test_null_private_or_ops_preserves_unresolved_not_zero_backing(ops, private, flags):
    v = VM()
    v.opened()
    v.prepare(ops=ops, private=private)
    v.mapped()
    assert v.mapping_rows()[0][5] == flags and v.get(v.STATE + 48) == 0


def test_driver_installs_ops_and_private_between_entry_and_success():
    v = VM()
    v.opened()
    v.prepare(ops=0, private=0)
    v.mmap()
    v.put(VMA + 72, OPS)
    v.put(VMA + 96, PRIVATE)
    v.mmap(True)
    assert v.mapping_rows()[0][5] == 1 and v.get(v.STATE + 48) == 0


def test_delegated_file_foreign_worker_is_observed_not_adopted_as_task_ownership():
    v = VM()
    v.opened()
    v.group += 1
    v.mapped(worker=ACTOR + 500)
    assert v.mapping_counts() == (1, 2, 0, 1)
    assert v.mapping_rows()[0] == (1, 3, 1, 2, 0, 1, 0, 0)
    assert v.get(v.STATE + 48) == 0


def test_unknown_file_and_keyless_restart_return_never_adopt():
    v = VM()
    v.opened(status=-1)
    v.mapped()
    assert v.mapping_counts() == (0, 0, 0, 0)
    v.opened()
    v.mmap(True)
    assert v.mapping_counts() == (0, 0, 0, 0) and not v.task_hashes[36][0]
    assert v.get(v.STATE + 48) == 0


def test_missing_wrong_worker_return_retains_pending_original_frame():
    v = VM()
    v.opened()
    v.mmap()
    v.mmap(True, worker=ACTOR + 1)
    assert v.mapping_counts() == (1, 1, 1, 0) and not v.task_hashes[36][0]
    v.mmap(True)
    assert v.mapping_counts() == (1, 2, 0, 1)


def test_concurrent_distinct_mappings_keep_distinct_ordinals_same_original_file():
    v = VM()
    v.opened()
    v.prepare(VMA + 8192)
    v.mmap()
    v.mmap(vma=VMA + 8192, worker=ACTOR + 1)
    v.mmap(True, worker=ACTOR + 1)
    v.mmap(True)
    assert v.mapping_rows()[:2] == [(1, 3, 1, 4, 0, 1, 0, 0), (1, 3, 2, 3, 0, 1, 0, 0)]
    assert v.mapping_counts() == (2, 4, 0, 2) and v.get(v.STATE + 48) == 0


def test_two_threads_racing_same_vma_cannot_overwrite_first_original_generation():
    v = VM()
    v.opened()
    v.mmap()
    v.mmap(worker=ACTOR + 1)
    v.mmap(True)
    base = v.task_hashes[36][0][VMA]
    original = v.read(base, 64)
    v.mmap(True, worker=ACTOR + 1)
    assert v.read(base, 64) == original
    assert v.mapping_rows()[1][1] == 1 and v.get(v.STATE + 48) != 0


def test_failed_attempt_retry_uses_new_ordinal_without_rewriting_original_failure():
    v = VM()
    v.opened()
    v.mmap()
    v.mmap(True, status=-12)
    v.mapped()
    assert v.mapping_rows()[:2] == [
        (1, 5, 1, 2, 0xFFFFFFF4, 0, 0, 0),
        (1, 3, 3, 4, 0, 1, 0, 0),
    ]
    assert v.mapping_counts() == (2, 4, 0, 2) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "saved,word",
    [
        ("file", 0),
        ("file", SOURCE_FILE + 1),
        ("vma", 0),
        ("vma", VMA + 1),
        ("mm", 0),
        ("mm", MM + 1),
    ],
)
def test_invalid_public_pointer_never_becomes_mapping(saved, word):
    v = VM()
    v.opened()
    if saved == "mm":
        v.put(VMA + 16, word)
    v.mmap(**({"filp": word} if saved == "file" else {"vma": word} if saved == "vma" else {}))
    assert v.get(v.STATE + 48) != 0 and not v.task_hashes[36][0]


@pytest.mark.parametrize(
    "fault",
    [
        "entry-read",
        "return-read",
        "frame-insert",
        "mapping-insert",
        "delete",
        "attempt-overflow",
        "clock-overflow",
        "nested",
        "same-vma",
        "file-mismatch",
        "mm-changed",
        "file-changed",
        "private-changed",
        "free-entered",
        "free-reused",
        "stamp-race",
        "row-race",
        "scope-race",
        "disarmed",
        "stamp-changed",
    ],
)
def test_faults_races_and_partial_observations_stick_same_native_Gap(fault):
    v = VM()
    v.opened()
    if fault == "entry-read":
        v.read_failure = True
    elif fault == "frame-insert":
        v.insert_failure = True
    elif fault == "attempt-overflow":
        v.put(v.MAP_STATE, 64)
    elif fault == "clock-overflow":
        v.put(v.MAP_STATE + 8, 128)
    elif fault == "file-mismatch":
        v.put(v.task_hashes[30][0][NVFP] + 8, SOURCE_FILE + 8)
    v.mmap()
    if fault == "nested":
        v.mmap(filp=SOURCE_FILE + 8)
    elif fault == "same-vma":
        v.mmap(True)
        v.mmap(worker=ACTOR + 1)
    elif fault == "mm-changed":
        v.put(VMA + 16, MM + 8)
    elif fault == "file-changed":
        v.put(VMA + 88, SOURCE_FILE + 8)
    elif fault == "private-changed":
        v.put(SOURCE_FILE + 24, NVFP + 8)
    elif fault == "free-entered":
        v.fd_event("free", False, NVFP)
    elif fault == "free-reused":
        v.freed()
        v.opened()
    elif fault == "return-read":
        v.read_failure = True
    elif fault == "mapping-insert":
        v.before_helper = lambda vm, helper, regs: setattr(
            vm, "insert_failure", helper == 2 and regs[1] == 36
        )
    elif fault == "delete":
        v.delete_failure = True
    elif fault == "stamp-race":
        base = v.task_hashes[30][0][NVFP]
        v.before_atomic = lambda vm, address, op: (
            vm.put(base, 3 | (2 << 32)) if address == base and op == 0xF1 else None
        )
    elif fault == "row-race":
        v.before_atomic = lambda vm, address, op: (
            vm.put(address, 5, 4) if address == v.MAP_ROWS + 4 and op == 0xF1 else None
        )
    elif fault == "scope-race":
        v.before_helper = lambda vm, helper, regs: (
            vm.put(vm.STATE, vm.scope.epoch + 1) if helper == 2 and regs[1] == 36 else None
        )
    elif fault == "disarmed":
        v.put(v.STATE + 8, 0)
        v.mmap(True)
        assert v.mapping_counts() == (1, 1, 1, 0) and not v.task_hashes[36][0]
        return
    elif fault == "stamp-changed":
        # Whole native config stamp changes during an admitted callback.
        v.before_helper = lambda vm, helper, regs: (
            vm.put(vm.STATE + 64, 0) if helper == 2 and regs[1] == 36 else None
        )
    v.mmap(True)
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0


@pytest.mark.parametrize("bad", [True, -1, 2**31, 17])
def test_closed_FD_contract_before_emission(bad):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(bad, 36, 37, 38, v.scope, (17, 18, 19), (30, 31, 32), 23, False)


@pytest.mark.parametrize("returning", [0, 1, None, "yes"])
def test_closed_return_mode(returning):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(35, 36, 37, 38, v.scope, (17, 18, 19), (30, 31, 32), 23, returning)
