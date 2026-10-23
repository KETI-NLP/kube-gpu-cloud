"""TEST instruction emulator, not native kernel, GPU or physical authority."""

import json
import struct
from dataclasses import asdict

import pytest
from gpu_platform_agent import rm_locked_client_program as program
from gpu_platform_agent import runtime_rm_locked_clients as capture
from gpu_platform_evidence import runtime_gpu_driver as authority


class VM:
    def __init__(self):
        self.mem, self.seen = {}, set()
        self.full = self.read_error = self.missing = self.missing_rows = False
        self.reads = []
        for address, size in ((0x2000, 64), (0x3000, 256), (0x4000, 272)):
            self.mem.update(dict.fromkeys(range(address, address + size), 0))

    def put(self, address, value, size=8):
        self.mem.update((address + i, (value >> (8 * i)) & 255) for i in range(size))

    def get(self, address, size=8):
        return int.from_bytes(bytes(self.mem[address + i] for i in range(size)), "little")

    def event(self, kind, value=0, *, owner=(41, 41), klass=0x2080, raw=None):
        self.put(0x4000, value)
        self.put(0x4008, klass)
        raw = program.instructions(17, 18, 19, (41, 41), "create-" + kind) if raw is None else raw
        regs = [0] * 11
        regs[1], regs[10] = 0x4000, 0x1000
        pc, steps, mask = 0, 0, 2**64 - 1
        while pc < len(raw) // 8:
            steps += 1
            assert steps < 256
            op, bits, off, imm = struct.unpack_from("=BBhi", raw, pc * 8)
            dst, src = bits & 15, bits >> 4
            pc += 1
            if op == 0x18:
                high = struct.unpack_from("=BBhi", raw, pc * 8)[3]
                regs[dst] = (high & 0xFFFFFFFF) << 32 | imm & 0xFFFFFFFF
                pc += 1
            elif op == 0xBF:
                regs[dst] = regs[src]
            elif op == 0xB7:
                regs[dst] = imm & mask
            elif op == 0x07:
                regs[dst] = (regs[dst] + imm) & mask
            elif op == 0x57:
                regs[dst] &= imm & mask
            elif op == 0x67:
                regs[dst] = (regs[dst] << imm) & mask
            elif op in {0x62, 0x7A}:
                assert 0 < regs[dst] + off < 0x4000  # Stack/maps only, never kernel/context.
                self.put(regs[dst] + off, imm & mask, 4 if op == 0x62 else 8)
            elif op in {0x79, 0x61}:
                regs[dst] = self.get(regs[src] + off, 8 if op == 0x79 else 4)
            elif op in {0x7B, 0x63}:
                assert 0 < regs[dst] + off < 0x4000
                self.put(regs[dst] + off, regs[src], 8 if op == 0x7B else 4)
            elif op == 0xDB:
                assert regs[dst] == 0x2000 and off in {8, 16, 48, 56}
                self.put(regs[dst] + off, (self.get(regs[dst] + off) + regs[src]) & mask)
            elif op in {0x05, 0x15, 0x55, 0x5D, 0x35, 0xAD}:
                jump = (
                    op == 0x05
                    or (op == 0x15 and regs[dst] == imm & mask)
                    or (op == 0x55 and regs[dst] != imm & mask)
                    or (op == 0x5D and regs[dst] != regs[src])
                    or (op == 0x35 and regs[dst] >= imm & mask)
                    or (op == 0xAD and regs[dst] < regs[src])
                )
                if jump:
                    pc += off
            elif op == 0x85:
                assert imm in {1, 2, 14, 113}
                result = 0
                if imm == 14:
                    result = owner[0] << 32 | owner[1]
                elif imm == 1:
                    index = self.get(regs[2], 4)
                    if regs[1] == 17:
                        assert index == 0
                        result = 0 if self.missing else 0x2000
                    else:
                        assert regs[1] == 19 and index < program.MAX_SWEEPS
                        result = 0 if self.missing_rows else 0x3000 + index * 32
                elif imm == 2:
                    assert regs[1] == 18 and regs[4] == 1
                    key = (self.get(regs[2]), self.get(regs[2] + 8))
                    assert self.get(regs[3]) == 1
                    if self.full or key in self.seen:
                        result = -12
                    else:
                        self.seen.add(key)
                else:
                    assert regs[2] == 8
                    self.reads.append(regs[3])
                    if self.read_error:
                        result = -14
                    else:
                        self.put(regs[1], self.get(regs[3]))
                regs[0] = result & mask
                regs[1:6] = [0] * 5  # Linux helper caller-saved registers.
            elif op == 0x95:
                assert regs[0] == 0
                return
            else:
                raise AssertionError(f"unexpected opcode {op}")
        raise AssertionError("missing exit")

    def first(self, n=2):
        self.event("sweep-entry")
        for i in range(n):
            cell, client = 0xFFFF000010000000 + i * 8, 0xFFFF000020000000 + i * 8
            self.put(cell, client)
            if i:
                self.event("next-entry", cell - 8)
            self.event("first-return" if i == 0 else "next-return", cell)
        if n:
            self.event("next-entry", cell)
        self.event("next-return" if n else "first-return", 0)

    def complete(self, n=2, status=0):
        self.first(n)
        self.event("sweep-return", status)

    def projection(self):
        names = (
            "active",
            "entered",
            "completed",
            "first_seen",
            "next_pending",
            "previous_cell_present",
            "errors",
            "client_count",
        )
        values = [self.get(0x2000 + 8 * i) for i in range(8)]
        values[5] = bool(values[5])
        rows = bytes(self.mem[0x3000 + i] for i in range(256))
        return dict(zip(names, values, strict=True)), rows

    def decoded(self):
        return capture.decode(*self.projection())


@pytest.mark.parametrize("count", [0, 1, 4, program.MAX_CLIENTS])
def test_unfiltered_original_traversal_including_NULL_first_is_NOT_GPU_inventory(count):
    v = VM()
    v.complete(count)
    result = v.decoded()
    assert result.sweeps == (capture.Sweep(1, 0x2080, count, 0),)
    assert len(v.reads) == count and len(v.seen) == 2 * count
    assert all(v.get(pointer) >= 2**32 for pointer in v.reads)
    text = json.dumps(asdict(result))
    assert "ffff" not in text and "pointer" not in text
    assert not any(
        (
            result.complete_GPU_inventory,
            result.original_source_authenticated,
            result.physical_authority,
            result.accounting_eligible,
        )
    )
    with pytest.raises(ValueError):
        authority.physical_declaration(asdict(result))


def test_same_addresses_in_next_sweep_are_NOT_cross_sweep_lifetime_identities():
    v = VM()
    for _ in range(program.MAX_SWEEPS):
        v.complete(4)
    assert len(v.decoded().sweeps) == 8 and len(v.seen) == 64
    assert {key[0] for key in v.seen} == set(range(2, 18))
    v.event("sweep-entry")
    with pytest.raises(ValueError):
        v.decoded()


@pytest.mark.parametrize("duplicate", ["cell", "client"])
def test_cycle_and_duplicate_client_use_distinct_private_NOEXIST_key_spaces(duplicate):
    v = VM()
    cell, client = 0xFFFF000010000000, 0xFFFF000020000000
    v.put(cell, client)
    v.event("sweep-entry")
    v.event("first-return", cell)
    v.event("next-entry", cell)
    if duplicate == "cell":
        v.put(cell, client + 8)  # Changed payload cannot hide a repeated list cell.
    else:
        cell += 8
        v.put(cell, client)  # Different cell cannot hide a repeated client.
    v.event("next-return", cell)
    assert v.get(0x2030) == 1
    with pytest.raises(ValueError):
        v.decoded()


@pytest.mark.parametrize("bad", [8, 2**32 - 8, 2**64 - 8])
@pytest.mark.parametrize("where", ["cell", "client"])
def test_invalid_low_or_error_pointer_is_rejected_without_reading_object(bad, where):
    v = VM()
    cell = 0xFFFF000010000000
    v.put(cell, bad)
    v.event("sweep-entry")
    v.event("first-return", bad if where == "cell" else cell)
    assert v.get(0x2030) == 1 and len(v.reads) == int(where == "client")


def test_fresh_process_map_cannot_adopt_prior_partial_traversal_or_seen_set():
    prior, fresh = VM(), VM()
    prior.first(4)
    with pytest.raises(ValueError):
        prior.decoded()
    with pytest.raises(ValueError):
        fresh.decoded()
    fresh.complete(4)
    assert fresh.decoded().sweeps[0].ordinal == 1 and prior.get(0x2010) == 0


@pytest.mark.parametrize("owner", [(41, 42), (42, 41), (42, 42)])
def test_every_hook_ignores_foreign_thread_process_and_migration_labels(owner):
    v = VM()
    before = dict(v.mem)
    for kind in program.KINDS:
        v.event(kind.removeprefix("create-"), 2**64 - 1, owner=owner)
    assert v.get(0x2008) == v.get(0x2030) == 0 and not v.reads and not v.seen
    assert all(v.mem[a] == before[a] for a in range(0x2000, 0x3100) if a in before)


@pytest.mark.parametrize(
    "fault",
    [
        "missing-first",
        "missing-next-entry",
        "missing-next-return",
        "wrong-next-cell",
        "first-twice",
        "next-after-terminal",
        "recursive-sweep",
        "duplicate-client",
        "NULL-client",
        "bad-cell-alignment",
        "bad-client-alignment",
        "error-pointer",
        "read-failed",
        "hash-full",
        "rows-missing",
        "nonzero-status",
        "missing-return",
        "unmatched-return",
        "overflow",
        "wrong-class",
    ],
)
def test_incomplete_wrong_source_nested_duplicate_failed_or_overflow_never_completes(fault):
    v = VM()
    cell, client = 0xFFFF000010000000, 0xFFFF000020000000
    v.put(cell, client)
    if fault == "unmatched-return":
        v.event("sweep-return")
    elif fault == "overflow":
        v.complete(program.MAX_CLIENTS + 1)
    elif fault == "wrong-class":
        v.event("sweep-entry", klass=0x80)
    elif fault == "missing-first":
        v.event("sweep-entry")
        v.event("sweep-return")
    else:
        v.missing_rows = fault == "rows-missing"
        v.event("sweep-entry")
        if fault == "recursive-sweep":
            v.event("sweep-entry")
        if fault == "NULL-client":
            v.put(cell, 0)
        if fault == "bad-client-alignment":
            v.put(cell, client + 1)
        v.read_error = fault == "read-failed"
        v.full = fault == "hash-full"
        v.event(
            "first-return",
            (
                cell + 1
                if fault == "bad-cell-alignment"
                else 2**64 - 14
                if fault == "error-pointer"
                else cell
            ),
        )
        if fault == "first-twice":
            v.event("first-return", cell)
        if fault != "missing-next-entry":
            v.event("next-entry", cell + (8 if fault == "wrong-next-cell" else 0))
        if fault != "missing-next-return":
            v.event("next-return", cell if fault == "duplicate-client" else 0)
        if fault == "next-after-terminal":
            v.event("next-entry", cell)
        if fault != "missing-return":
            v.event("sweep-return", int(fault == "nonzero-status"))
    with pytest.raises(ValueError):
        v.decoded()
    # No later good sequence can overwrite a Gap or failed retained row.
    v.read_error = v.full = v.missing_rows = False
    v.complete(1)
    with pytest.raises(ValueError):
        v.decoded()


@pytest.mark.parametrize(
    "field",
    ["active", "entered", "completed", "first_seen", "next_pending", "errors", "client_count"],
)
def test_projection_rejects_bool_as_integer(field):
    v = VM()
    v.complete()
    state, rows = v.projection()
    state[field] = bool(state[field])
    with pytest.raises(ValueError):
        capture.decode(state, rows)


@pytest.mark.parametrize(
    "mutation",
    [
        "tail",
        "ordinal",
        "class",
        "status",
        "returned",
        "count",
        "short",
        "bytearray",
        "extra-field",
    ],
)
def test_closed_pointer_free_projection_shape_and_terminal_bytes(mutation):
    v = VM()
    v.complete()
    state, rows = v.projection()
    raw = bytearray(rows)
    if mutation == "tail":
        raw[-1] = 1
    elif mutation in {"ordinal", "class", "count", "status", "returned"}:
        at = {"ordinal": 0, "class": 8, "count": 16, "status": 24, "returned": 28}[mutation]
        struct.pack_into("<I", raw, at, 999)
    elif mutation == "short":
        raw.pop()
    elif mutation == "extra-field":
        state["pointer"] = 0
    with pytest.raises(ValueError):
        capture.decode(state, raw if mutation == "bytearray" else bytes(raw))


@pytest.mark.parametrize(
    "args",
    [
        (True, 18, 19, (41, 41), program.KINDS[0]),
        (17, 17, 19, (41, 41), program.KINDS[0]),
        (-1, 18, 19, (41, 41), program.KINDS[0]),
        (17, 18, 2**31, (41, 41), program.KINDS[0]),
        (17, 18, 19, (True, 41), program.KINDS[0]),
        (17, 18, 19, (41, 0), program.KINDS[0]),
        (17, 18, 19, [41, 41], program.KINDS[0]),
        (17, 18, 19, (41, 41), "caller-function"),
    ],
)
def test_closed_fixed_bytecode_inputs(args):
    with pytest.raises(ValueError):
        program.instructions(*args)
