"""TEST VM only: original native/task + private MQI + fixed public poll ABI."""

import struct

import pytest
from gpu_platform_agent import gsp_queue_window as window
from gpu_platform_agent import rm_control_copy_program as copy
from gpu_platform_agent import rm_control_queue_program as p
from test_rm_control_copy_program import DESTINATION, SOURCE, TARGETS
from test_rm_control_copy_program import VM as CopyVM
from test_rm_dispatch_history import ACTOR

MQI, OTHER_MQI, RPC = 0xFFFF000068000000, 0xFFFF000069000000, 0xFFFF00006A000000
RTARGETS = (2**34, 2**35, 2**36)
WTARGETS = (2**37, 2**38, 2**39)


class VM(CopyVM):
    COUNTER, QUEUES, WINDOW, RECEIPT_STATE, RECEIPTS = (
        0x63000000,
        0x64000000,
        0x65000000,
        0x66000000,
        0x67000000,
    )
    TIMESTAMP_FP, HELPER_FP = 0xFFFF00006B000000, 0xFFFF00006C000000

    def __init__(self):
        super().__init__()
        self.kernel_reads = []

        def before_helper(instance, number, registers):
            if number == 113:
                self.kernel_reads.append((registers[3], registers[2]))

        self.before_helper = before_helper
        self.extra_arrays |= {
            43: (self.UNBOUND_ROWS, 8, 512),
            44: (self.COUNTER, 8, 1),
            46: (self.QUEUES, 4, copy.LIMIT),
            47: (self.RECEIPT_STATE, 32, 1),
            48: (self.RECEIPTS, 24, p.RECEIPT_LIMIT),
            49: (self.WINDOW, 32, 1),
        }
        self.task_hashes[45] = ({}, 8)
        for fd in (43, 44, 46, 47, 48, 49):
            base, width, count = self.extra_arrays[fd]
            self.write(base, bytes(width * count))
        self.task_public_reads |= {
            (self.TIMESTAMP_FP, 8),
            (self.TIMESTAMP_FP + 8, 8),
            (self.HELPER_FP + 8, 8),
            (self.HELPER_FP + 24, 8),
            (self.HELPER_FP + 40, 8),
            (RPC + 1296, 8),
        }

    def copied(self, kind, *, direction="tx", queue=MQI, returned=DESTINATION, lr=None):
        self.write(self.CONTEXT, bytes(272))
        if kind == "entry":
            for at, value in (
                (0, DESTINATION),
                (8, SOURCE),
                (16, 4096),
                (152, 0),
                (
                    240,
                    (TARGETS[0] + 296 if direction == "tx" else TARGETS[1] + 120)
                    if lr is None
                    else lr,
                ),
            ):
                self.put(self.CONTEXT + at, value)
        else:
            self.put(self.CONTEXT, returned)
        for register in (20, 21):
            self.put(self.CONTEXT + register * 8, queue)
        return self.run(
            copy.instructions(
                self.scope,
                (17, 18, 19),
                (21, 22, 23),
                40,
                41,
                42,
                43,
                TARGETS,
                kind,
                queues=(44, 45, 46),
            ),
            ACTOR,
        )

    def recognize(self, *, function=76, sequence=7, queue=MQI, parent=None, lr=None, helper=None):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT + 240, RTARGETS[2] + 24 if lr is None else lr)
        self.put(self.CONTEXT + 232, self.TIMESTAMP_FP)
        self.put(self.CONTEXT + 192, sequence)
        self.put(self.TIMESTAMP_FP, self.HELPER_FP)
        self.put(self.TIMESTAMP_FP + 8, RTARGETS[0] + 44 if helper is None else helper)
        self.put(self.HELPER_FP + 8, RTARGETS[1] + 280 if parent is None else parent)
        self.put(self.HELPER_FP + 24, function)
        self.put(self.HELPER_FP + 40, RPC)
        self.put(RPC + 1296, queue)
        return self.run(
            p.receipt(self.scope, (17, 18, 19), (21, 22, 23), 40, 43, 45, 47, 48, RTARGETS), ACTOR
        )

    def pair(self):
        for direction in ("tx", "rx"):
            self.copied("entry", direction=direction)
            self.copied("return")


def test_same_original_call_MQI_and_receipt_preserve_native_clock_and_no_pointer_export():
    v = VM()
    v.start_control()
    clock = v.get(v.STATE + 40)
    v.pair()
    v.recognize()
    assert v.get(v.STATE + 40) == clock and v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert v.get(v.COUNTER) == 1
    assert [v.get(v.QUEUES + i * 4, 4) for i in range(2)] == [257, 257]
    row = struct.unpack("<6I", v.read(v.RECEIPTS, 24))
    assert row == (4 | 4 << 16, v.get(v.STATE + 16), 1, 76, 7, 65537)
    assert struct.unpack("<4Q", v.read(v.RECEIPT_STATE, 32)) == (1, 1, 0, 0)
    assert all(
        struct.pack("<Q", pointer) not in v.read(v.RECEIPTS, 24)
        for pointer in (*RTARGETS, MQI, RPC, v.TIMESTAMP_FP, v.HELPER_FP)
    )
    assert not any(address in {MQI, OTHER_MQI} for address, _ in v.kernel_reads)


def test_both_unbound_copy_entries_and_poll_are_retained_without_native_or_return_adoption():
    v = VM()
    v.start_control()
    v.end_control()
    v.pair()
    start = len(v.reads)
    v.recognize()
    assert v.get(v.STATE + 48) == v.get(v.COPY_STATE) == v.get(v.RECEIPT_STATE) == 0
    assert v.get(v.COPY_STATE + 56) == 3 and v.get(v.RECEIPT_STATE + 16) == 1
    assert [struct.unpack("<2I", v.read(v.UNBOUND_ROWS + i * 8, 8)) for i in range(3)] == [
        (1, 257),
        (1, 258),
        (1, 260),
    ]
    assert (v.HELPER_FP + 24, 8) not in v.reads[start:]


@pytest.mark.parametrize(
    "fault", ["new-queue", "unpublished", "changed-first", "changed-second", "bad-pointer"]
)
def test_copy_return_cannot_create_a_new_queue_or_overwrite_an_immutable_binding(fault):
    v = VM()
    v.start_control()
    v.copied("entry")
    if fault == "unpublished":
        v.put(v.QUEUES, 0, 4)
    elif fault == "changed-first":
        v.put(v.QUEUES, 2, 4)
    elif fault == "changed-second":
        v.put(v.QUEUES, 257, 4)
    v.copied(
        "return", queue=OTHER_MQI if fault == "new-queue" else 0 if fault == "bad-pointer" else MQI
    )
    assert v.get(v.STATE + 48) != 0 and v.get(v.COUNTER) == 1
    assert v.get(v.STATE + 32) == 0


@pytest.mark.parametrize(
    "fault", ["unknown-queue", "bad-RPC", "queue-id", "overflow", "dirty-row", "arg-copy", "scope"]
)
def test_receipt_failure_preserves_original_gap_without_alias_or_late_queue_creation(fault):
    v = VM()
    v.start_control()
    v.pair()
    if fault == "queue-id":
        v.put(v.task_hashes[45][0][MQI], 129)
    elif fault == "overflow":
        v.put(v.RECEIPT_STATE, 128)
    elif fault == "dirty-row":
        v.put(v.RECEIPTS + 20, 1, 4)
    original = v.read

    def read(address, size):
        value = original(address, size)
        if address == v.HELPER_FP + 24 and fault == "arg-copy":
            v.put(v.hash[ACTOR] + 8, 99)
        if address == v.HELPER_FP + 24 and fault == "scope":
            v.put(v.STATE, 99)
        return value

    v.read = read
    if fault == "bad-RPC":
        prior = v.before_helper

        def failed_helper(instance, number, registers):
            prior(instance, number, registers)
            if number == 113 and registers[3] == RPC + 1296:
                instance.read_failure = True

        v.before_helper = failed_helper
    v.recognize(queue=OTHER_MQI if fault == "unknown-queue" else MQI)
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0
    assert v.get(v.COUNTER) == 1


def test_unknown_parent_never_reads_function_or_RPC_pointer_and_stays_an_obligation():
    v = VM()
    v.start_control()
    v.recognize(parent=RTARGETS[1] + 4, function=2**63)
    assert v.get(v.STATE + 48) == v.get(v.COUNTER) == 0
    assert struct.unpack("<2I", v.read(v.UNBOUND_ROWS, 8)) == (1, p.OTHER_PARENT)
    assert (v.HELPER_FP + 24, 8) not in v.reads and (RPC + 1296, 8) not in v.reads


@pytest.mark.parametrize("kind,continuation", [("queue-memset", 68), ("queue-free", 1164)])
def test_selected_global_transition_from_a_foreign_cgroup_invalidates_original_native(
    kind, continuation
):
    v = VM()
    v.start_control()
    clock = v.get(v.STATE + 40)
    v.group += 1
    v.write(v.CONTEXT, bytes(272))
    v.put(v.CONTEXT + 240, WTARGETS[0] + continuation)
    v.run(window.instructions(17, 49, v.scope, WTARGETS, kind), ACTOR + 7)
    assert v.get(v.STATE + 48) != 0 and v.get(v.WINDOW) == 1
    assert v.get(v.STATE + 40) == clock and v.get(v.STATE + 32) == 0


def test_unrelated_timestamp_and_unrelated_nested_copy_do_not_mint_queue_or_receipt():
    v = VM()
    v.start_control()
    v.recognize(lr=RTARGETS[2] + 4)
    v.copied("entry", lr=TARGETS[0] + 4)
    assert v.get(v.COUNTER) == v.get(v.RECEIPT_STATE) == v.get(v.STATE + 48) == 0


def test_queue_identity_EEXIST_uses_the_concurrent_winner_without_replacement():
    v = VM()
    v.start_control()
    old = v.before_helper
    inserted = []

    def race(instance, number, registers):
        old(instance, number, registers)
        if number == 2 and registers[1] == 45 and not inserted:
            inserted.append(True)
            private = 0xFFFF00006D000000
            instance.task_hashes[45][0][MQI] = private
            instance.put(private, 2)
            instance.put(instance.COUNTER, 2)

    v.before_helper = race
    v.pair()
    v.recognize()
    assert v.get(v.STATE + 48) == 0 and v.get(v.COUNTER) == 2
    assert v.get(v.QUEUES, 4) == v.get(v.QUEUES + 4, 4) == 514
    assert struct.unpack_from("<I", v.read(v.RECEIPTS, 24), 20)[0] == 65538


def test_copy_queue_publication_CAS_race_cannot_replace_an_existing_slot():
    v = VM()
    v.start_control()

    def race(instance, address, operation):
        if address == instance.QUEUES and operation == 0xF1:
            instance.put(address, 257, 4)

    v.before_atomic = race
    v.copied("entry")
    assert v.get(v.STATE + 48) != 0 and v.get(v.QUEUES, 4) == 257


def test_mixed_unbound_capacity_overflow_cannot_drop_or_overwrite_the_first_obligation():
    v = VM()
    v.start_control()
    v.end_control()
    v.copied("entry")
    first = v.read(v.UNBOUND_ROWS, 8)
    v.put(v.COPY_STATE + 56, 512)
    v.recognize()
    assert v.get(v.STATE + 48) != 0 and v.read(v.UNBOUND_ROWS, 8) == first
