"""Candidate CPU VM only; no loader/physical authority or installed profile."""

import struct

import pytest
from gpu_platform_agent import rm_mapping_context_program as p
from gpu_platform_agent import rm_task_generations_program as tasks_program
from test_rm_dispatch_history import ACTOR
from test_rm_task_generations import TASK
from test_rm_unix_file_program import NVFP, SOURCE_FILE
from test_rm_unix_file_program import VM as Files

ALLOCATION = 0xFFFF000030000000
OUT = 0xFFFF000031000000


class VM(Files):
    CSTATE, CROWS = 0x50300000, 0x50310000

    def __init__(self):
        super().__init__()
        # Candidate thread values are104 bytes; do not overlap adjacent TEST
        # hash values using the inherited legacy64-byte allocation stride.
        self.task_hash_stride = 128
        self.task_hashes |= {41: ({}, 104), 42: ({}, 64), 45: ({}, 8), 46: ({}, 8), 47: ({}, 8)}
        self.extra_arrays |= {43: (self.CSTATE, 32, 1), 44: (self.CROWS, 48, 64)}
        self.write(self.CSTATE, bytes(32))
        self.write(self.CROWS, bytes(48 * 64))
        self.opened()
        self.new_task(ACTOR + 1, task=TASK + 8192, start=123)
        self.insert(45, ALLOCATION, struct.pack("<Q", 17))
        self.write(OUT, struct.pack("<Q", SOURCE_FILE))
        self.task_public_reads.add((OUT, 8))

    def new_task(self, worker, *, task, start):
        self.worker_tasks[worker] = task
        self.put(task + tasks_program.PID_OFFSET, worker)
        self.put(task + tasks_program.START_OFFSET, start)
        self.task_public_reads |= {
            (task + tasks_program.PID_OFFSET, 8),
            (task + tasks_program.START_OFFSET, 8),
        }
        self.put(self.CONTEXT, task)
        return self.run(
            tasks_program.instructions(
                24, 21, 22, self.scope, (17, 18, 19), owner=ACTOR >> 32, incarnations=True
            ),
            ACTOR,
        )

    def insert(self, fd, key, value):
        bucket, width = self.task_hashes[fd]
        address = 0x61000000 + fd * 0x100000 + len(bucket) * 256
        assert len(value) == width
        self.write(address, value)
        bucket[key] = address

    def context_event(self, event, returning=False, args=(), worker=ACTOR):
        self.task_current_pointer = self.worker_tasks.get(worker, TASK + 4096)
        self.write(self.CONTEXT, bytes(272))
        for i, value in enumerate(args):
            self.put(self.CONTEXT + i * 8, value)
        return self.run(
            p.instructions(
                41,
                42,
                43,
                44,
                self.scope,
                (17, 18, 19),
                (45, 46, 47),
                (30, 31, 32),
                (21, 22, 23),
                event,
                returning,
            ),
            worker,
        )

    def setter(self, returning=False, *, status=0, allocation=ALLOCATION, fd=5, worker=ACTOR):
        return self.context_event(
            "setter", returning, (status,) if returning else (1, 2, 3, allocation, 0, fd), worker
        )

    def resolver(self, returning=False, *, result=NVFP, ctl=4, fd=5, worker=ACTOR):
        return self.context_event(
            "resolver", returning, (result,) if returning else (fd, ctl, OUT), worker
        )

    def resolved(self, **kwargs):
        self.setter()
        self.resolver(**kwargs)
        self.resolver(True, **kwargs)

    def completed(self, **kwargs):
        self.resolved(**kwargs)
        self.setter(True)

    def counts(self):
        return struct.unpack("<4Q", self.read(self.CSTATE, 32))

    def row(self, index=0):
        return struct.unpack("<12I", self.read(self.CROWS + index * 48, 48))


def test_original_resolver_binding_private_values_never_enter_safe_rows():
    v = VM()
    v.completed()
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert v.counts() == (1, 3, 0, 1)
    assert v.row() == (1, 3, 1, 1, 1, 1, 2, 3, 0, 0, 1, 2)
    assert NVFP in v.task_hashes[42][0] and not v.task_hashes[41][0]
    value = v.task_hashes[42][0][NVFP]
    assert struct.unpack("<8Q", v.read(value, 64)) == (
        3 | (1 << 32),
        ALLOCATION,
        17,
        1,
        SOURCE_FILE,
        3 | (1 << 32),
        0,
        0,
    )
    for pointer in (ALLOCATION, NVFP, SOURCE_FILE, OUT):
        assert struct.pack("<Q", pointer) not in v.read(v.CROWS, 48 * 64)


@pytest.mark.parametrize("status", [-1, 1, 31, 99])
def test_failed_setter_keeps_attempt_without_adopting_context(status):
    v = VM()
    v.resolved()
    v.setter(True, status=status)
    assert v.row()[1] == 5 and v.row()[8] == status & 0xFFFFFFFF
    assert not v.task_hashes[42][0] and v.counts() == (1, 3, 0, 1)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("which", ["allocation", "file", "control"])
def test_missing_supported_provenance_remains_explicit_unresolved(which):
    v = VM()
    if which == "allocation":
        v.task_hashes[45][0].clear()
    if which == "file":
        v.task_hashes[30][0].clear()
    v.completed(ctl=0 if which == "control" else 4)
    assert v.row()[1] == 3 and v.row()[9] == {"allocation": 1, "file": 2, "control": 4}[which]
    assert not v.task_hashes[42][0] and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("where", ["setter", "resolver"])
def test_nested_original_frame_cannot_be_overwritten(where):
    v = VM()
    v.setter()
    if where == "resolver":
        v.resolver()
    before = dict(v.task_hashes[41][0])
    v.setter() if where == "setter" else v.resolver()
    assert v.get(v.STATE + 48) and v.task_hashes[41][0] == before
    assert not v.task_hashes[42][0]


@pytest.mark.parametrize("which", ["allocation", "file"])
def test_changed_generation_between_resolver_and_setter_return_is_sticky(which):
    v = VM()
    v.resolved()
    fd, key = (45, ALLOCATION) if which == "allocation" else (30, NVFP)
    address = v.task_hashes[fd][0][key]
    v.put(address, v.get(address) + (16 if which == "allocation" else 1 << 32))
    v.setter(True)
    assert v.get(v.STATE + 48) and not v.task_hashes[42][0]


def test_no_dereference_after_put_reference_dropped():
    v = VM()
    v.resolved()
    v.task_public_reads -= {(OUT, 8), (SOURCE_FILE + 24, 8)}
    v.setter(True)
    assert v.get(v.STATE + 48) == 0 and v.row()[1] == 3


def test_resolver_output_must_be_exact_same_public_file_private():
    v = VM()
    v.setter()
    v.resolver()
    v.put(SOURCE_FILE + 24, NVFP + 4096)
    v.resolver(True)
    assert v.get(v.STATE + 48) and not v.task_hashes[42][0]


def test_missing_resolver_or_partial_return_cannot_publish():
    v = VM()
    v.setter()
    v.setter(True)
    assert v.get(v.STATE + 48) and v.counts()[2] == 1 and not v.task_hashes[42][0]


def test_cold_late_return_cannot_adopt_old_pointer():
    v = VM()
    v.setter(True)
    v.resolver(True)
    assert v.counts() == (0, 0, 0, 0) and not v.task_hashes[42][0]


def test_wrong_fd_inside_original_nested_resolver_is_rejected():
    v = VM()
    v.setter()
    v.resolver(fd=6)
    assert v.get(v.STATE + 48) and not v.task_hashes[42][0]


def test_foreign_worker_return_leaves_original_frame_pending():
    v = VM()
    v.resolved()
    v.setter(True, worker=ACTOR + 1)
    assert v.counts() == (1, 2, 1, 0) and not v.task_hashes[42][0]
    v.setter(True)
    assert v.row()[1] == 3


def test_ambiguous_original_typed_ownership_rejected_at_entry():
    v = VM()
    v.insert(46, ALLOCATION, struct.pack("<Q", 17))
    v.setter()
    assert v.get(v.STATE + 48) and not v.task_hashes[41][0]


def test_context_cannot_overwrite_original_live_file_binding():
    v = VM()
    v.completed()
    value = v.task_hashes[42][0][NVFP]
    before = v.read(value, 64)
    v.completed()
    assert v.get(v.STATE + 48) and v.read(value, 64) == before
    assert v.row()[1] == 3 and v.row(1)[1] == 1


def test_context_address_reuse_requires_original_file_final_free_return_history():
    v = VM()
    v.completed()
    first = v.row()
    v.freed()
    v.opened()
    v.completed()
    assert v.get(v.STATE + 48) == 0 and v.counts() == (2, 6, 0, 2)
    assert v.row() == first and v.row(1)[1:5] == (3, 2, 1, 1)
    value = v.task_hashes[42][0][NVFP]
    assert v.get(value) == 3 | (2 << 32) and v.get(value + 40) == 3 | (2 << 32)


@pytest.mark.parametrize("historical_phase", [0, 1, 3, 7])
def test_missing_exact_file_retirement_cannot_recycle_old_context(historical_phase):
    v = VM()
    v.completed()
    value = v.task_hashes[42][0][NVFP]
    before = v.read(value, 64)
    v.freed()
    v.opened()
    v.put(v.FILE_ROWS + 4, historical_phase, 4)
    v.completed()
    assert v.get(v.STATE + 48) and v.read(value, 64) == before
    assert v.row()[1] == 3 and v.row(1)[1] == 1


def test_native_epoch_loss_before_resolver_return_stops_observation():
    v = VM()
    v.setter()
    v.resolver()
    v.put(v.STATE, v.scope.epoch + 1)
    v.resolver(True)
    assert v.counts() == (1, 1, 1, 0) and not v.task_hashes[42][0]


@pytest.mark.parametrize(
    "fault",
    ["file-stamp-CAS", "allocation-stamp-CAS", "row-CAS", "insert", "delete", "scope", "full"],
)
def test_partial_effects_and_races_leave_sticky_error_not_success(fault):
    v = VM()
    v.resolved()
    if fault in {"file-stamp-CAS", "allocation-stamp-CAS"}:
        fd, key = (30, NVFP) if fault == "file-stamp-CAS" else (45, ALLOCATION)
        address = v.task_hashes[fd][0][key]
        v.before_atomic = lambda vm, at, op: (
            vm.put(at, vm.get(at) + 16) if at == address and op == 0xF1 else None
        )
    elif fault == "row-CAS":
        v.before_atomic = lambda vm, at, op: (
            vm.put(at, 5, 4) if at == vm.CROWS + 4 and op == 0xF1 else None
        )
    elif fault == "insert":
        v.before_helper = lambda vm, h, r: setattr(vm, "insert_failure", h == 2 and r[1] == 42)
    elif fault == "delete":
        v.delete_failure = True
    elif fault == "scope":
        v.before_helper = lambda vm, h, r: (
            vm.put(vm.STATE, vm.scope.epoch + 1) if h == 2 and r[1] == 42 else None
        )
    else:
        v.put(v.CSTATE + 8, p.LIMIT * 3)
    v.setter(True)
    assert v.get(v.STATE + 48) and v.get(v.STATE + 32) == 0


def test_keyless_restart_does_not_rebuild_original_pending_frame():
    v = VM()
    v.setter()
    v.resolver()
    v.task_hashes[41][0].clear()
    before = v.row()
    v.resolver(True)
    v.setter(True)
    assert v.row() == before and v.counts() == (1, 1, 1, 0) and not v.task_hashes[42][0]


@pytest.mark.parametrize("fd", [True, -1, 2**31, 17])
def test_closed_fd_contract_precedes_emission(fd):
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(
            fd,
            42,
            43,
            44,
            v.scope,
            (17, 18, 19),
            (45, 46, 47),
            (30, 31, 32),
            (21, 22, 23),
            "setter",
            False,
        )


def test_missing_nonzero_resolver_result_preserves_failed_attempt():
    v = VM()
    v.setter()
    v.resolver()
    v.resolver(True, result=0)
    v.setter(True, status=31)
    assert v.row()[1] == 5 and v.counts() == (1, 3, 0, 1) and not v.task_hashes[42][0]


def test_two_worker_returns_cannot_overwrite_original_context_or_history():
    v = VM()
    v.setter()
    v.resolver()
    v.resolver(True)
    v.setter(worker=ACTOR + 1)
    v.resolver(worker=ACTOR + 1)
    v.resolver(True, worker=ACTOR + 1)
    v.setter(True)
    value = v.task_hashes[42][0][NVFP]
    before = v.read(value, 64)
    v.setter(True, worker=ACTOR + 1)
    assert v.get(v.STATE + 48) and v.read(value, 64) == before
    assert v.row()[1] == 3 and v.row(1)[1] == 1


def test_scope_loss_during_reuse_keeps_reserved_context_and_original_history():
    v = VM()
    v.completed()
    first = v.row()
    value = v.task_hashes[42][0][NVFP]
    v.freed()
    v.opened()
    v.resolved()

    def revoke(vm, at, op):
        if at == value and op == 0xF1:
            vm.put(vm.STATE, vm.scope.epoch + 1)
            vm.before_atomic = None

    v.before_atomic = revoke
    v.setter(True)
    assert v.get(v.STATE + 48) and v.get(value) & 0xFFFFFFFF == 1
    assert v.row() == first and v.row(1)[1] == 1


@pytest.mark.parametrize("where", ["resolver-entry", "resolver-return", "setter-return"])
def test_original_task_incarnation_cannot_be_replaced_by_reused_PID_TID(where):
    v = VM()
    v.setter()
    if where != "resolver-entry":
        v.resolver()
    if where == "setter-return":
        v.resolver(True)
    v.new_task(ACTOR, task=TASK, start=200)
    if where == "resolver-entry":
        v.resolver()
    elif where == "resolver-return":
        v.resolver(True)
    else:
        v.setter(True)
    assert v.get(v.STATE + 48) and not v.task_hashes[42][0]


def test_unobserved_task_birth_is_not_adopted_at_setter_entry():
    v = VM()
    v.worker_tasks[ACTOR] = TASK + 16384
    v.put(TASK + 16384 + tasks_program.START_OFFSET, 300)
    v.task_public_reads.add((TASK + 16384 + tasks_program.START_OFFSET, 8))
    v.setter()
    assert not v.task_hashes[41][0] and v.counts() == (0, 0, 0, 0)


@pytest.mark.parametrize("entered_resolver", [False, True])
def test_failed_setter_return_does_not_erase_missing_nested_resolver_return(entered_resolver):
    v = VM()
    v.setter()
    if entered_resolver:
        v.resolver()
    v.setter(True, status=31)
    assert v.get(v.STATE + 48) and v.row()[1] == 1 and v.row()[8] == 0
    assert v.counts() == (1, 1, 1, 0) and not v.task_hashes[42][0]
