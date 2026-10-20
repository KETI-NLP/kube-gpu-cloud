"""TEST ARM64 kernel VM, public prefix only, no actual GPU or kernel hooks."""

import struct

import pytest
from gpu_platform_agent import rm_control_copy_program as p
from test_rm_client_context_program import VM as ContextVM
from test_rm_dispatch_history import ACTOR
from test_rm_unix_registration_program import NVFP

ROOT, OBJECT, COMMAND = 101, 1001, 0x20810108
SOURCE, DESTINATION = 0xFFFF000032000000, 0xFFFF000034000000
TARGETS = (0xFFFF000050000000, 0xFFFF000060000000)


def prefix(*, function=76, params=992, reserved=0, rpc_flags=0, size=None):
    raw = bytearray(120)
    struct.pack_into("<QII", raw, 32, 11, 1, 0)
    struct.pack_into(
        "<8I",
        raw,
        48,
        0x03000000,
        0x43505256,
        72 + params if size is None else size,
        function,
        0xFFFFFFFF,
        0,
        7,
        0,
    )
    struct.pack_into("<8IQ", raw, 80, ROOT, OBJECT, COMMAND, 0, params, rpc_flags, 0, 0, reserved)
    return bytes(raw)


class VM(ContextVM):
    COPY_STATE, COPY_ROWS, UNBOUND_ROWS = 0x60000000, 0x61000000, 0x62000000

    def __init__(self):
        super().__init__()
        self.extra_arrays |= {
            40: (self.COPY_STATE, 64, 1),
            41: (self.COPY_ROWS, p.RECORD_BYTES, p.LIMIT),
            43: (self.UNBOUND_ROWS, p.UNBOUND_BYTES, p.LIMIT),
        }
        self.task_hashes[42] = ({}, p.PENDING_BYTES)
        self.write(self.COPY_STATE, bytes(64))
        self.write(self.COPY_ROWS, bytes(p.LIMIT * p.RECORD_BYTES))
        self.write(self.UNBOUND_ROWS, bytes(p.LIMIT * p.UNBOUND_BYTES))
        self.write(SOURCE, prefix())
        self.write(DESTINATION, prefix())
        self.task_public_reads |= {
            (SOURCE, 80),
            (SOURCE + 80, 40),
            (DESTINATION, 80),
            (DESTINATION, 120),
        }

    def start_control(self):
        self.opened()
        self.input = struct.pack("<4IQII", ROOT, OBJECT, COMMAND, 0, 0xFFFF000036000000, 992, 0)
        self.begin(self.input, command=0x2A, aliases={2: NVFP})

    def end_control(self):
        self.end(self.input, command=0x2A, aliases={2: NVFP})

    def copied(
        self,
        kind,
        *,
        direction="tx",
        lr=None,
        source=SOURCE,
        destination=DESTINATION,
        copied_bytes=4096,
        page=0,
        returned=DESTINATION,
        worker=ACTOR,
    ):
        self.write(self.CONTEXT, bytes(272))
        if kind == "entry":
            for at, value in (
                (0, destination),
                (8, source),
                (16, copied_bytes),
                (152, page),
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
        return self.run(
            p.instructions(self.scope, (17, 18, 19), (21, 22, 23), 40, 41, 42, 43, TARGETS, kind),
            worker,
        )

    def row(self, i=0):
        return self.read(self.COPY_ROWS + p.RECORD_BYTES * i, p.RECORD_BYTES)


@pytest.mark.parametrize("direction", ["tx", "rx"])
def test_complete_original_copy_preserves120_header_and_no_params_or_private_pointers(direction):
    v = VM()
    v.start_control()
    native_clock = v.get(v.STATE + 40)
    v.copied("entry", direction=direction)
    assert v.get(v.STATE + 40) == native_clock and v.get(v.COPY_STATE + 40) == 1
    v.copied("return")
    assert v.get(v.STATE + 40) == native_clock and v.get(v.STATE + 32) == 0
    v.end_control()
    meta = struct.unpack_from("<4Q2I3Q", v.row())
    assert meta == (
        1,
        v.get(v.STATE + 16),
        ACTOR,
        1,
        120,
        (p.TX if direction == "tx" else p.RX) | p.CONTROL,
        1,
        2,
        2,
    )
    assert v.row()[64:184] == v.row()[184:] == prefix()
    assert struct.unpack("<8Q", v.read(v.COPY_STATE, 64)) == (1, 1, 0, 2, 0, 0, 0, 0)
    assert not v.task_hashes[42][0] and v.get(v.STATE + 48) == 0
    assert all(struct.pack("<Q", ptr) not in v.row() for ptr in (SOURCE, DESTINATION, NVFP))
    assert {size for _, size in v.reads if _ in (SOURCE, SOURCE + 80, DESTINATION)} <= {40, 80, 120}


def test_original_native_clock_and_repeated_copy_ordinals_are_distinct():
    v = VM()
    v.start_control()
    clock = v.get(v.STATE + 40)
    for direction in ("tx", "rx", "tx"):
        v.copied("entry", direction=direction)
        v.copied("return")
    assert v.get(v.STATE + 40) == clock and v.get(v.COPY_STATE) == 3
    assert [struct.unpack_from("<Q", v.row(i))[0] for i in range(3)] == [1, 2, 3]
    v.end_control()
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("function", [0, 10, 103, 0xFFFFFFFF])
def test_other_function_is_explicit_opaque80_never_reads_parameter_or_reserved_data(function):
    v = VM()
    v.start_control()
    raw = prefix(function=function, reserved=SOURCE)
    v.write(SOURCE, raw)
    v.write(DESTINATION, raw)
    v.copied("entry")
    v.copied("return")
    assert struct.unpack_from("<2I", v.row(), 32) == (80, p.TX | p.OPAQUE)
    assert v.row()[64:184] == raw[:80] + bytes(40)
    assert struct.pack("<Q", SOURCE) not in v.row()
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "change",
    [
        {"page": 1},
        {"copied_bytes": 512},
        {"source": 0},
        {"source": SOURCE + 8},
        {"destination": DESTINATION + 8},
        {"destination": SOURCE},
    ],
)
def test_unsupported_arguments_retained_without_mistaking_continuation_payload_for_header(change):
    v = VM()
    v.start_control()
    v.copied("entry", **change)
    v.copied("return")
    assert struct.unpack_from("<2I", v.row(), 32) == (0, p.TX | p.UNSUPPORTED)
    assert v.row()[64:] == bytes(240) and v.get(v.STATE + 48) == 0


def test_nonzero_reserved64_compared_privately_and_redacted_from_both_safe_prefixes():
    v = VM()
    v.start_control()
    raw = prefix(reserved=SOURCE)
    v.write(SOURCE, raw)
    v.write(DESTINATION, raw)
    v.copied("entry")
    v.copied("return")
    assert struct.unpack_from("<I", v.row(), 36)[0] == p.TX | p.CONTROL | p.RESERVED
    assert v.row()[64:184] == v.row()[184:] == raw[:112] + bytes(8)
    assert struct.pack("<Q", SOURCE) not in v.row() and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "fault",
    [
        "changed-prefix",
        "reserved-changed",
        "return-pointer",
        "native-slot",
        "arg-copy",
        "task",
        "phase",
        "delete",
        "insert",
        "overflow",
        "duplicate-target",
        "depth",
    ],
)
def test_failure_race_or_original_binding_loss_is_sticky_without_reset_or_alias_adoption(fault):
    v = VM()
    v.start_control()
    if fault == "insert":
        v.insert_failure = True
    if fault == "overflow":
        v.put(v.COPY_STATE, p.LIMIT)
    v.copied("entry")
    if fault == "changed-prefix":
        v.put(DESTINATION + 88, COMMAND + 1, 4)
    if fault == "reserved-changed":
        v.put(DESTINATION + 112, SOURCE)
    if fault in {"native-slot", "arg-copy"}:
        v.put(v.hash[ACTOR] + (0 if fault == "native-slot" else 8), 99)
    if fault == "task":
        v.task_current_pointer += 4096
    if fault == "phase":
        v.put(v.COPY_ROWS + 56, 99)
    if fault == "delete":
        v.delete_failure = True
    if fault == "duplicate-target":
        v.copied("entry")
    if fault == "depth":
        for _ in range(8):
            v.copied("entry", lr=TARGETS[0] + 4)
    v.copied("return", returned=0 if fault == "return-pointer" else DESTINATION)
    assert v.get(v.STATE + 48) != 0
    assert v.get(v.STATE + 32) == 0
    assert v.get(v.COPY_STATE + 16) > 0
    assert v.get(v.COPY_STATE + 32) == v.get(v.COPY_STATE + 48) > 0


def test_first_rejection_site_is_immutable_and_never_turns_gap_into_success():
    v = VM()
    v.start_control()
    v.copied("entry")
    v.put(DESTINATION + 88, COMMAND + 1, 4)
    v.copied("return")
    first = v.get(v.COPY_STATE + 16)
    assert first & 0x10000
    v.copied("entry")
    v.copied("entry")
    assert v.get(v.COPY_STATE + 16) == first
    assert v.get(v.COPY_STATE + 32) == v.get(v.COPY_STATE + 48) >= 2
    assert v.get(v.STATE + 48) != 0


def test_unrelated_nested_return_does_not_publish_the_original_copy():
    v = VM()
    v.start_control()
    v.copied("entry")
    v.copied("entry", lr=TARGETS[0] + 4)
    v.copied("return", returned=0)
    assert v.get(v.COPY_ROWS + 56) == 1
    v.copied("return")
    assert v.get(v.COPY_ROWS + 56) == 2 and v.get(v.STATE + 48) == 0


def test_unselected_site_and_foreign_cgroup_create_no_rows_or_privileged_reads():
    v = VM()
    v.start_control()
    v.copied("entry", lr=TARGETS[0] + 4)
    v.copied("return")
    assert v.get(v.COPY_STATE) == 0 and v.get(v.STATE + 48) == 0
    v.group += 1
    v.copied("entry")
    assert v.get(v.COPY_STATE) == 0


def test_original_seal_does_not_make_a_missing_return_complete():
    v = VM()
    v.start_control()
    v.copied("entry")
    v.put(v.STATE + 8, 2)
    v.copied("return")
    assert v.get(v.COPY_ROWS + 56) == 1 and v.get(v.COPY_STATE + 40) == 1


def test_exact_disjoint_map_and_callsite_inputs_only():
    v = VM()
    with pytest.raises(ValueError):
        p.instructions(v.scope, (17, 18, 19), (21, 22, 23), 40, 41, 17, 43, TARGETS, "entry")


@pytest.mark.parametrize("direction", ["tx", "rx"])
def test_outside_native_entry_is_retained_without_payload_read_return_or_late_adoption(direction):
    v = VM()
    v.start_control()
    v.end_control()
    old_reads = len(v.reads)
    v.copied("entry", direction=direction)
    v.copied("return")
    assert v.get(v.STATE + 48) == v.get(v.COPY_STATE) == 0
    assert v.get(v.COPY_STATE + 56) == 1
    assert struct.unpack("<Q2I", v.read(v.UNBOUND_ROWS, 16)) == (
        ACTOR,
        1,
        p.TX if direction == "tx" else p.RX,
    )
    assert all(
        address not in {SOURCE, SOURCE + 80, DESTINATION} for address, _ in v.reads[old_reads:]
    )
    assert not v.task_hashes[42][0]


def test_outside_native_overflow_fails_closed_without_overwrite():
    v = VM()
    v.start_control()
    v.end_control()
    v.put(v.COPY_STATE + 56, p.LIMIT)
    v.copied("entry")
    assert v.get(v.STATE + 48) != 0 and v.read(v.UNBOUND_ROWS, 16) == bytes(16)


def test_nonzero_queue_reserved_never_exported_even_as_opaque_prefix():
    v = VM()
    v.start_control()
    v.put(SOURCE, SOURCE)
    v.copied("entry")
    assert v.get(v.STATE + 48) != 0 and v.row() == bytes(p.RECORD_BYTES)
