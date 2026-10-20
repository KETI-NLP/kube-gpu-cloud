"""LOCAL prospective close-bound Free VM; never firmware or physical authority."""

import struct

import pytest
from gpu_platform_agent import rm_close_free_program as p
from test_gsp_free_diagnostic import packet
from test_rm_control_copy_program import DESTINATION, SOURCE, TARGETS
from test_rm_control_queue_program import ACTOR, MQI, RPC, RTARGETS
from test_rm_control_queue_program import VM as Parent


class VM(Parent):
    FREE_STATE, FREE_ROWS, FREE_RECEIPTS = 0x71000000, 0x72000000, 0x73000000
    FREE_QUEUE_COUNTER = 0x76000000

    def __init__(self):
        super().__init__()
        self.extra_arrays |= {
            60: (self.FREE_STATE, 64, 1),
            61: (self.FREE_ROWS, p.ROW_BYTES, p.LIMIT),
            63: (self.FREE_RECEIPTS, p.RECEIPT_BYTES, p.RECEIPTS),
            64: (self.FREE_QUEUE_COUNTER, 8, 1),
        }
        self.task_hashes |= {51: ({}, 8), 52: ({}, 8), 62: ({}, 32), 65: ({}, 8)}
        for fd in (60, 61, 63, 64):
            base, width, count = self.extra_arrays[fd]
            self.write(base, bytes(width * count))
        self.task_hashes[65][0][MQI] = 0x74000000
        self.write(0x74000000, struct.pack("<Q", 1))
        self.put(self.FREE_QUEUE_COUNTER, 1)
        self.task_public_reads |= {(SOURCE + 60, 4), (SOURCE, 96), (DESTINATION, 96)}

    def bind(self, *, kind=1, generation=1, worker=ACTOR):
        address = 0x75000000 + kind * 65536 + (worker & 65535) * 8
        self.write(address, struct.pack("<Q", generation))
        self.task_hashes[50 + kind][0][worker] = address

    def program_free(self, kind, *, inherited=False):
        return p.instructions(
            self.scope,
            (17, 18, 19),
            23,
            (51, 52),
            (64, 65),
            60,
            61,
            62,
            63,
            TARGETS,
            RTARGETS,
            kind,
            inherited=inherited,
        )

    def free_copy(
        self,
        kind,
        *,
        direction="tx",
        worker=ACTOR,
        page=0,
        function=10,
        returned=DESTINATION,
        lr=None,
        shared=False,
    ):
        self.write(self.CONTEXT, bytes(272))
        if kind == "entry":
            raw = packet(direction, function=function)
            self.write(SOURCE, raw)
            self.write(DESTINATION, raw)
            for at, value in [
                (0, DESTINATION),
                (8, SOURCE),
                (16, 4096),
                (152, page),
                (240, TARGETS[0] + 296 if direction == "tx" else TARGETS[1] + 120),
            ]:
                self.put(self.CONTEXT + at, value)
            if lr is not None:
                self.put(self.CONTEXT + 240, lr)
        else:
            self.put(self.CONTEXT, returned)
        for at in (160, 168):
            self.put(self.CONTEXT + at, MQI)
        code = self.program_free(kind, inherited=shared)
        if shared:
            from gpu_platform_agent import rm_control_copy_program as old

            code = p.compose(
                old.instructions(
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
                    compact=True,
                ),
                code,
            )
        return self.run(code, worker)

    def free_poll(
        self, *, function=10, sequence=99, worker=ACTOR, parent=None, helper=None, shared=False
    ):
        self.write(self.CONTEXT, bytes(272))
        for at, value in [(240, RTARGETS[2] + 24), (232, self.TIMESTAMP_FP), (192, sequence)]:
            self.put(self.CONTEXT + at, value)
        self.put(self.TIMESTAMP_FP, self.HELPER_FP)
        self.put(self.TIMESTAMP_FP + 8, RTARGETS[0] + 44 if helper is None else helper)
        self.put(self.HELPER_FP + 8, RTARGETS[1] + 280 if parent is None else parent)
        self.put(self.HELPER_FP + 24, function)
        self.put(self.HELPER_FP + 40, RPC)
        self.put(RPC + 1296, MQI)
        code = self.program_free("receipt", inherited=shared)
        if shared:
            from gpu_platform_agent import rm_control_queue_program as old

            code = p.compose(
                old.receipt(
                    self.scope,
                    (17, 18, 19),
                    (21, 22, 23),
                    40,
                    43,
                    45,
                    47,
                    48,
                    RTARGETS,
                    compact=True,
                ),
                code,
            )
        return self.run(code, worker)

    def counts(self):
        return struct.unpack("<8Q", self.read(self.FREE_STATE, 64))


@pytest.mark.parametrize("kind", [1, 2])
@pytest.mark.parametrize("direction", ["tx", "rx"])
def test_original_close_selects_Free_without_inventing_native_invocation(kind, direction):
    v = VM()
    v.bind(kind=kind)
    clock = v.get(v.STATE + 40)
    v.free_copy("entry", direction=direction)
    v.free_copy("return")
    v.free_poll()
    assert v.counts() == (1, 1, 0, 2, 0, 0, 0, 1)
    row = v.read(v.FREE_ROWS, p.ROW_BYTES)
    assert struct.unpack_from("<8I", row) == (3, 1, kind, 1 if direction == "tx" else 2, 1, 2, 1, 0)
    assert row[32:128] == row[128:] == packet(direction)
    assert struct.unpack("<6I", v.read(v.FREE_RECEIPTS, 24)) == (1, kind, 1, 10, 99, 2)
    assert v.get(v.STATE + 40) == clock and v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert all(struct.pack("<Q", x) not in row for x in (SOURCE, DESTINATION, MQI, RPC))


@pytest.mark.parametrize("selected", [False, True])
def test_nested_same_private_inner_and_outer_choose_original_outer_or_reject_conflict(selected):
    v = VM()
    v.bind()
    v.bind(kind=2, generation=1 if selected else 2)
    v.free_copy("entry")
    assert bool(v.get(v.STATE + 48)) is (not selected)
    if selected:
        v.free_copy("return")
        assert v.counts()[1] == 1


def test_foreign_workers_and_unselected_pages_or_functions_have_no_payload_adoption():
    v = VM()
    v.bind()
    v.free_copy("entry", worker=ACTOR + 1)
    v.free_copy("return", worker=ACTOR + 1)
    v.free_poll(worker=ACTOR + 1)
    v.free_copy("entry", page=1)
    v.free_copy("return")
    v.free_copy("entry", function=76)
    v.free_copy("return")
    v.free_poll(function=76)
    v.free_poll(parent=RTARGETS[1] + 4)
    v.free_poll(helper=RTARGETS[0] + 4)
    assert v.counts() == (0,) * 8 and v.get(v.STATE + 48) == 0


def test_non_Free_and_continuation_never_require_an_existing_queue_or_create_one():
    v = VM()
    v.bind()
    v.task_hashes[65][0].clear()
    before = v.get(v.FREE_QUEUE_COUNTER)
    v.free_copy("entry", function=76)
    v.free_copy("return")
    v.free_copy("entry", page=1)
    v.free_copy("return")
    assert v.counts() == (0,) * 8 and v.get(v.STATE + 48) == 0
    assert not v.task_hashes[65][0] and v.get(v.FREE_QUEUE_COUNTER) == before


def test_new_typed_Free_observes_bounded_private_queue_ordinal_not_queue_birth():
    v = VM()
    v.bind()
    v.task_hashes[65][0].clear()
    v.free_copy("entry")
    v.free_copy("return")
    v.free_poll()
    assert v.counts() == (1, 1, 0, 2, 0, 0, 0, 1)
    assert v.get(v.FREE_ROWS + 24, 4) == 2 and v.get(v.FREE_QUEUE_COUNTER) == 2
    assert not v.task_hashes[45][0] and v.get(v.COUNTER) == 0
    assert struct.unpack("<6I", v.read(v.FREE_RECEIPTS, 24))[2] == 2


def test_legitimate_nested_other_copy_return_does_not_complete_outer_copy():
    v = VM()
    v.bind()
    v.free_copy("entry")
    v.free_copy("entry", lr=TARGETS[0] + 4)
    v.free_copy("return", returned=0)
    assert v.counts()[1] == 0 and v.counts()[5] == 1
    v.write(DESTINATION, packet())
    v.free_copy("return")
    assert v.counts() == (1, 1, 0, 2, 0, 0, 0, 0)


@pytest.mark.parametrize(
    "fault",
    [
        "changed-private",
        "lost-private",
        "changed-origin",
        "changed-prefix",
        "return-pointer",
        "duplicate",
        "nested-selected",
        "queue",
        "overflow",
        "clock",
        "insert",
        "delete",
        "read",
        "receipt-overflow",
    ],
)
def test_failures_keep_original_native_sticky_Gap_never_rebind_or_complete(fault):
    v = VM()
    v.bind()
    if fault == "overflow":
        v.put(v.FREE_STATE, p.LIMIT)
    if fault == "clock":
        v.put(v.FREE_STATE + 24, p.LIMIT * 2)
    if fault == "insert":
        v.insert_failure = True
    if fault == "read":
        v.read_failure = True
    if fault == "queue":
        v.task_hashes[65][0].clear()
        v.put(v.FREE_QUEUE_COUNTER, 128)
    if fault == "receipt-overflow":
        v.put(v.FREE_STATE + 56, p.RECEIPTS)
        v.free_poll()
    else:
        v.free_copy("entry")
        if fault == "changed-private":
            v.bind(generation=2)
        if fault == "lost-private":
            v.task_hashes[51][0].clear()
        if fault == "changed-origin":
            v.task_hashes[51][0].clear()
            v.bind(kind=2)
        if fault == "changed-prefix":
            v.put(DESTINATION + 88, 99, 4)
        if fault == "delete":
            v.delete_failure = True
        if fault == "nested-selected":
            v.free_copy("entry")
        v.free_copy("return", returned=0 if fault == "return-pointer" else DESTINATION)
        if fault == "duplicate":
            # A duplicate publication cannot overwrite the same append-only row.
            v.put(v.FREE_STATE, 0)
            v.free_copy("entry")
    assert v.get(v.STATE + 48) != 0 and v.get(v.STATE + 32) == 0
    assert v.counts()[2] and v.counts()[4] == v.counts()[6] > 0
