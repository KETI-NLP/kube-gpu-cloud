"""Synthetic BPF CPU/kernel memory tests; NOT live source or GPU authority."""

import struct

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_share_policy_program as policy
from test_rm_dispatch_history import ACTOR
from test_rm_task_generations import VM as Tasks

PARAMS = 0xFFFF000012340000


class VM(Tasks):
    def __init__(self):
        super().__init__()
        self.capacity = 1024
        self.write(self.RECORDS, bytes(1024 * 128))
        self.extra_arrays[20] = (self.DESCRIPTORS, 64, 1024)
        self.extra_arrays[23] = (0x50020000, 4, 1024)
        self.write(self.DESCRIPTORS, bytes(1024 * 64))
        self.birth()
        self.task_hashes[21] = (
            {(task, self.get(base + 8)): base for task, base in self.task_hashes[21][0].items()},
            16,
        )
        self.incarnation_keys = {21}
        self.parents()

    def program(self, kind):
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
        )

    def header(self, *, cmd=0xD04, flags=0, size=12, status=0):
        return struct.pack("<4IQII", 101, 101, cmd, flags, 0xFEDCBA9876543210, size, status)

    def policy(self, kind, *, target=123, access=1, typ=2, action=0, status=0, worker=ACTOR):
        self.write(PARAMS, struct.pack("<IIHB", target, access, typ, action) + b"X")
        self.task_public_reads |= {(PARAMS, 8), (PARAMS + 8, 3)}
        self.put(self.CONTEXT, status)
        self.put(self.CONTEXT + 8, PARAMS)
        return self.run(policy.instructions(17, 18, 19, 20, self.scope, kind), worker)

    def row(self, i=2):
        return struct.unpack("<8Q", self.read(self.DESCRIPTORS + i * 64, 64))


def complete(**kwargs):
    v = VM()
    v.begin(v.header(), command=0x2A)
    v.policy("policy-entry", **kwargs)
    v.policy("policy-return", **kwargs)
    v.end(v.header(), command=0x2A)
    return v


@pytest.mark.parametrize("typ", range(8))
@pytest.mark.parametrize("action", [0, 1, 2, 4, 7])
def test_exact_kernel_params_before_return_original_slot_no_padding_or_pointer(typ, action):
    v = complete(typ=typ, action=action)
    row = v.row()
    assert row == (123 | 1 << 32, typ | action << 16) * 2 + (0, 15, 2, 2)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert (PARAMS - v.pointer, 8) in v.reads and (PARAMS + 8 - v.pointer, 3) in v.reads
    assert struct.pack("<Q", PARAMS) not in v.read(v.DESCRIPTORS, 1024 * 64)


@pytest.mark.parametrize(
    "fault",
    [
        "missing-entry",
        "reentry",
        "missing-return",
        "repeat-return",
        "worker",
        "scope",
        "phase",
        "read",
        "active",
        "slot",
        "native-returned",
    ],
)
def test_original_missing_mutated_reentrant_or_failed_observation_is_sticky_Gap(fault):
    v = VM()
    v.begin(v.header(), command=0x2A)
    if fault != "missing-entry":
        v.policy("policy-entry")
    if fault == "reentry":
        v.policy("policy-entry")
    elif fault == "worker":
        v.policy("policy-return", worker=ACTOR + 1)
    elif fault == "scope":
        v.put(v.STATE, v.scope.epoch + 1)
    elif fault == "phase":
        v.put(v.DESCRIPTORS + 2 * 64 + 40, 1)
    elif fault == "read":
        v.read_failure = True
    elif fault == "active":
        v.hash.clear()
    elif fault == "slot":
        v.put(v.hash[ACTOR], 1025)
    elif fault == "native-returned":
        v.put(v.RECORDS + 2 * 128 + 24, 6)
    if fault not in {"missing-return", "scope"}:
        v.policy("policy-return")
        if fault == "repeat-return":
            v.policy("policy-return")
    if fault == "scope":
        v.put(v.STATE, v.scope.epoch)
    v.end(v.header(), command=0x2A)
    assert v.get(v.STATE + 48) != 0
    assert v.get(v.STATE + 32) == 0


def test_nonzero_return_and_mutated_kernel_policy_remain_raw_not_silently_success():
    v = VM()
    v.begin(v.header(), command=0x2A)
    v.policy("policy-entry")
    v.policy("policy-return", access=2, typ=0xFFFF, action=255, status=7)
    v.end(v.header(status=7), command=0x2A)
    assert v.row()[2:] == (123 | 2 << 32, 0xFFFFFF, 7, 15, 2, 2)
    assert v.get(v.STATE + 48) == 0


def test_handler_outside_original_native_call_never_creates_a_slot_or_policy():
    v = VM()
    before = v.read(v.DESCRIPTORS, 1024 * 64)
    v.policy("policy-entry")
    assert before == v.read(v.DESCRIPTORS, 1024 * 64)
    assert v.get(v.STATE + 48) != 0


@pytest.mark.parametrize(
    "fault", ["command", "size", "flags", "worker-row", "pointer-zero", "CAS", "changed-after-read"]
)
def test_exact_original_header_CAS_and_currentness_rechecked_before_publication(fault):
    v = VM()
    v.begin(v.header(), command=0x2A)
    if fault in {"command", "size"}:
        v.put(v.hash[ACTOR] + (16 if fault == "command" else 20), 99, 4)
    elif fault in {"flags", "worker-row"}:
        v.put(
            v.RECORDS + 2 * 128 + (60 if fault == "flags" else 8), 99, 4 if fault == "flags" else 8
        )
    elif fault == "CAS":

        def race(vm, address, operation):
            if address == vm.DESCRIPTORS + 2 * 64 + 40:
                vm.put(address, 7)

        v.before_atomic = race
    elif fault == "changed-after-read":

        def revoke(vm, address, size):
            if address == PARAMS:
                vm.put(vm.STATE, vm.scope.epoch + 1)

        v.before_read = revoke
    if fault == "pointer-zero":
        v.write(PARAMS, bytes(12))
        v.put(v.CONTEXT + 8, 0)
        v.run(policy.instructions(17, 18, 19, 20, v.scope, "policy-entry"), ACTOR)
    else:
        v.policy("policy-entry")
    v.before_atomic = v.before_read = None
    v.put(v.STATE, v.scope.epoch)
    v.end(v.header(), command=0x2A)
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0
