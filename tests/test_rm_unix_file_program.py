"""TEST kernel VM: prospective original NVFP birth/final-free, no FD adoption."""

import struct

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_unix_file_program as file
from test_rm_dispatch_history import ACTOR
from test_rm_unix_registration_program import CONTROL, FILE, NVFP
from test_rm_unix_registration_program import VM as RegistrationVM

SOURCE_FILE = 0xFFFF000012390000


class VM(RegistrationVM):
    COUNTERS, FILE_ROWS = 0x50040000, 0x50050000

    def __init__(self):
        self.file_ready = False
        super().__init__()
        self.active_record_bytes = 80
        self.task_hashes |= {30: ({}, 16), 33: ({}, 16), 34: ({}, 16)}
        self.extra_arrays |= {31: (self.COUNTERS, 32, 1), 32: (self.FILE_ROWS, 16, 64)}
        self.write(self.COUNTERS, bytes(32))
        self.write(self.FILE_ROWS, bytes(1024))
        for i in range(self.get(self.STATE + 16)):
            self.put(self.RECORDS + i * 128 + 124, 1, 4)
        self.file_ready = True

    def program(self, kind):
        if not self.file_ready:
            return RegistrationVM.program(self, kind)
        return windows.instructions(
            17,
            18,
            19,
            self.scope,
            kind,
            allocation_fd=20,
            task_binding=(21, 22, 23),
            task_incarnations=True,
            capacity=1024,
            _typed=True,
            _share_policy=True,
            _policy_copy=True,
            _unix_registration=True,
            _unix_files=(30, 31, 32),
        )

    def opened(self, ptr=NVFP, *, filp=SOURCE_FILE, status=0):
        self.write(filp, bytes(184))
        self.put(filp + 24, ptr)
        self.task_public_reads.add((filp + 24, 8))
        self.fd_event("open", False, filp)
        self.fd_event("open", True, status)

    def fd_event(self, event, returning, argument, *, worker=ACTOR):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT + (8 if event == "open" and not returning else 0), argument)
        return self.run(
            file.instructions(
                33 if event == "open" else 34,
                self.scope,
                (17, 18, 19),
                (30, 31, 32),
                (21, 22, 23),
                event,
                returning,
            ),
            worker,
        )

    def freed(self, ptr=NVFP, *, worker=ACTOR + 100):
        self.fd_event("free", False, ptr, worker=worker)
        self.fd_event("free", True, 0, worker=worker)

    def file_rows(self):
        return list(struct.iter_unpack("<4I", self.read(self.FILE_ROWS, 1024)))

    def counts(self):
        return struct.unpack("<4Q", self.read(self.COUNTERS, 32))


def test_successful_original_file_birth_cross_worker_final_free_no_pointers_exported():
    v = VM()
    v.opened()
    assert v.counts() == (1, 1, 0, 0)
    assert v.file_rows()[0] == (1, 3, 1, 0)
    v.freed()
    assert v.counts() == (1, 2, 0, 0) and v.file_rows()[0] == (1, 27, 1, 2)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    raw = v.read(v.FILE_ROWS, 1024)
    assert all(struct.pack("<Q", p) not in raw for p in (NVFP, SOURCE_FILE))
    assert not v.task_hashes[33][0] and not v.task_hashes[34][0]


@pytest.mark.parametrize("status", [1, 7, -1, -12])
def test_failed_open_never_adopts_private_pointer(status):
    v = VM()
    v.opened(status=status)
    assert v.counts() == (0, 0, 0, 0) and not v.task_hashes[30][0]
    v.freed()
    assert v.counts() == (0, 0, 0, 0) and v.get(v.STATE + 48) == 0


def test_private_pointer_reuse_only_after_original_final_free_return():
    v = VM()
    v.opened()
    v.freed()
    v.opened()
    assert v.counts() == (2, 3, 0, 0)
    assert v.file_rows()[:2] == [(1, 27, 1, 2), (1, 3, 3, 0)]
    v.freed()
    assert v.file_rows()[1] == (1, 27, 3, 4)


@pytest.mark.parametrize("phase", ["live", "free-entered"])
def test_no_reuse_of_live_or_inflight_private_generation(phase):
    v = VM()
    v.opened()
    if phase == "free-entered":
        v.fd_event("free", False, NVFP)
    v.opened()
    assert v.get(v.STATE + 48) != 0


def test_free_entry_is_not_cleanup_return_or_physical_release():
    v = VM()
    v.opened()
    v.fd_event("free", False, NVFP, worker=ACTOR + 100)
    assert v.counts() == (1, 1, 0, 1) and v.file_rows()[0] == (1, 7, 1, 0)
    v.fd_event("free", True, 0, worker=ACTOR + 101)
    assert v.counts() == (1, 1, 0, 1) and v.get(v.STATE + 48) == 0


def test_retired_pointer_reused_outside_scope_is_not_adopted_by_free():
    v = VM()
    v.opened()
    v.freed()
    before = (v.counts(), v.file_rows())
    v.freed()
    assert (v.counts(), v.file_rows()) == before and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "fault", ["read", "insert", "delete", "overflow", "stale-scope", "duplicate-free"]
)
def test_missing_failed_or_racing_observation_sticks_native_Gap(fault):
    v = VM()
    if fault == "read":
        v.read_failure = True
    if fault == "insert":
        v.insert_failure = True
    if fault == "delete":
        v.delete_failure = True
    if fault == "overflow":
        v.put(v.COUNTERS, 64)
    v.opened()
    if fault == "stale-scope":
        v.before_atomic = lambda vm, addr, op: (
            vm.put(vm.STATE, vm.scope.epoch + 1) if addr == vm.COUNTERS + 24 else None
        )
        v.fd_event("free", False, NVFP)
    if fault == "duplicate-free":
        v.fd_event("free", False, NVFP, worker=ACTOR + 100)
        v.fd_event("free", False, NVFP, worker=ACTOR + 101)
    assert v.get(v.STATE + 48) != 0


def test_original_registration_binds_born_source_and_exact_held_target_file():
    v = VM()
    v.opened()
    v.opened(CONTROL, filp=FILE)
    assert v.registered() == (1 | (1 << 32), 0, 0, 1 | (2 << 32), 2, 16, 5, 2)
    assert v.get(v.STATE + 48) == 0


def test_unknown_generation_is_explicit_zero_not_late_adoption():
    v = VM()
    assert v.registered() == (1, 0, 0, 1, 2, 16, 5, 2)
    assert not v.task_hashes[30][0] and v.get(v.STATE + 48) == 0


def test_held_file_pointer_cannot_be_replaced_by_same_target_presence():
    v = VM()
    v.opened()
    v.opened(CONTROL, filp=FILE + 8)
    v.registered()
    assert v.get(v.STATE + 48) != 0


@pytest.mark.parametrize("ptr", [0, NVFP + 1, 2**64 - 14])
def test_null_unaligned_or_error_private_pointer_does_not_create_generation(ptr):
    v = VM()
    v.opened(ptr)
    assert v.get(v.STATE + 48) != 0 and not v.task_hashes[30][0]


def test_unrelated_cgroup_open_and_unknown_free_do_not_create_keys_or_dereference():
    v = VM()
    v.group += 1
    v.opened()
    assert v.counts() == (0, 0, 0, 0) and not v.task_hashes[30][0]
    before = list(v.reads)
    v.freed()
    assert v.reads == before and v.get(v.STATE + 48) == 0


def test_same_phase_different_generation_cannot_win_original_reuse_CAS():
    v = VM()
    v.opened()
    v.freed()
    base = v.task_hashes[30][0][NVFP]

    def racing(vm, addr, op):
        if addr == base and op == 0xF1:
            vm.put(base, 27 | (99 << 32))

    v.before_atomic = racing
    v.opened()
    assert v.get(v.STATE + 48) != 0


def test_failed_private_map_insert_after_open_return_is_sticky_Gap():
    v = VM()
    v.before_helper = lambda vm, helper, regs: setattr(
        vm, "insert_failure", helper == 2 and regs[1] == 30
    )
    v.opened()
    assert v.get(v.STATE + 48) != 0 and not v.task_hashes[30][0]


@pytest.mark.parametrize("op", [0x15, 0x55, 0x35])
@pytest.mark.parametrize("value", [0, NVFP, 2**64 - 4095, 2**64 - 1])
def test_TEST_VM_unsigned_64_immediate_jumps_sign_extend_UAPI_immediate(op, value):
    low, high = value & 0xFFFFFFFF, value >> 32

    def signed(v):
        return v - 2**32 if v & 2**31 else v

    words = [
        (0x18, 1, 0, signed(low)),
        (0, 0, 0, signed(high)),
        (op, 1, 2, -4095),
        (0xB7, 0, 0, 0),
        (0x95, 0, 0, 0),
        (0xB7, 0, 0, 1),
        (0x95, 0, 0, 0),
    ]
    result = VM().run(b"".join(struct.pack("=BBhi", *r) for r in words), ACTOR)
    threshold = 2**64 - 4095
    assert result == int(
        value == threshold
        if op == 0x15
        else value != threshold
        if op == 0x55
        else value >= threshold
    )


@pytest.mark.parametrize("command", [0x2B, 0x7E])
def test_every_original_native_call_has_prospective_file_origin_not_just_registration(command):
    from test_rm_dispatch_history import alloc

    v = VM()
    v.opened()
    data = alloc() if command == 0x2B else bytes(4)
    v.begin(data, command=command, aliases={2: NVFP})
    v.end(data, command=command, aliases={2: NVFP})
    assert struct.unpack_from("<2I", v.records, 2 * 128 + 120) == (1, 1)
    assert v.get(v.STATE + 48) == 0 and not v.hash


def test_original_native_file_generation_cannot_change_during_call():
    v = VM()
    v.opened()
    data = bytes(4)
    v.begin(data, command=0x7E, aliases={2: NVFP})
    v.freed()
    v.opened()
    v.end(data, command=0x7E, aliases={2: NVFP})
    assert v.get(v.STATE + 48) != 0
