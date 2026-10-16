"""Independent bytecode/map interleavings; kernel/PM positives are TEST only."""

import ctypes as c
import struct
from io import StringIO

import pytest
import test_runtime_uvm_lifecycle_probe as previous
from gpu_platform_agent import runtime_uvm_release_trace as m


class VM:
    def __init__(self):
        self.mem, self.threads, self.objects = {}, {}, {}
        self.outputs = set()
        self.address = 0x10000
        self.full = self.read_error = self.missing = self.delete_error = False
        for offset in range(0, 88, 8):
            self.put(0x2000 + offset, 0)

    def put(self, address, value, size=8):
        for i in range(size):
            self.mem[address + i] = (value >> (8 * i)) & 255

    def get(self, address, size=8):
        return sum(self.mem[address + i] << (8 * i) for i in range(size))

    def machine(self, kind, *, pointer=0x6000, pid=41, tid=41, group=77, status=0):
        self.address += 0x1000
        stack, context, output = self.address, self.address + 0x100, self.address + 0x200
        self.put(output, pointer)
        operation, phase = kind.split("-")
        if operation == "create" and phase == "entry":
            self.outputs.add(output)
        self.put(
            context,
            status
            if phase == "return"
            else (0x9000 if operation in {"create", "release"} else pointer),
        )
        self.put(context + 8, output if operation == "create" else pointer)
        raw = m.instructions(17, 18, 19, 77, 4, kind)
        regs = [0] * 11
        regs[1], regs[10] = context, stack
        pc, steps, mask = 0, 0, 2**64 - 1
        while pc < len(raw) // 8:
            steps += 1
            assert steps < 256
            op, bits, off, imm = struct.unpack_from("=BBhi", raw, pc * 8)
            dst, src = bits & 15, bits >> 4
            pc += 1
            if op == 0x18:
                _, _, _, high = struct.unpack_from("=BBhi", raw, pc * 8)
                regs[dst] = (high & 0xFFFFFFFF) << 32 | imm & 0xFFFFFFFF
                pc += 1
            elif op == 0xBF:
                regs[dst] = regs[src]
            elif op == 0xB7:
                regs[dst] = imm & mask
            elif op == 0x07:
                regs[dst] = (regs[dst] + imm) & mask
            elif op in {0x62, 0x7A}:
                self.put(regs[dst] + off, imm & mask, 4 if op == 0x62 else 8)
            elif op in {0x79, 0x61}:
                regs[dst] = self.get(regs[src] + off, 8 if op == 0x79 else 4)
            elif op == 0x7B:
                self.put(regs[dst] + off, regs[src])
            elif op == 0xDB:
                assert imm in {0, 1}
                address, value = regs[dst] + off, regs[src]
                old = self.get(address)
                self.put(address, (old + value) & mask)
                if imm:
                    regs[src] = old
            elif op in {0x05, 0x15, 0x55, 0x5D, 0x35}:
                if (
                    op == 0x05
                    or op == 0x15
                    and regs[dst] == imm
                    or op == 0x55
                    and regs[dst] != imm
                    or op == 0x5D
                    and regs[dst] != regs[src]
                    or op == 0x35
                    and regs[dst] >= imm
                ):
                    pc += off
            elif op == 0x85:
                assert imm in {1, 2, 3, 14, 113, 123}
                result = 0
                if imm == 14:
                    result = pid << 32 | tid
                elif imm == 123:
                    assert regs[1] == 4
                    result = group
                elif imm == 113:
                    assert regs[2] == 8 and regs[3] in self.outputs
                    if self.read_error:
                        result = -14
                    else:
                        self.put(regs[1], self.get(regs[3]))
                else:
                    table = self.threads if regs[1] == 18 else self.objects
                    key = (
                        (self.get(regs[2]), self.get(regs[2] + 8))
                        if regs[1] == 18
                        else self.get(regs[2], 4 if regs[1] == 17 else 8)
                    )
                    if imm == 1:
                        if regs[1] == 17:
                            assert self.get(regs[2], 4) == 0
                            result = 0 if self.missing else 0x2000
                        else:
                            result = table.get(key, 0)
                    elif imm == 2:
                        assert regs[1] in {18, 19} and regs[4] == 1
                        if key in table or self.full:
                            result = -12
                        else:
                            self.address += 0x1000
                            table[key] = self.address
                            size = 16 if regs[1] == 18 else 40
                            for i in range(0, size, 8):
                                self.put(self.address + i, self.get(regs[3] + i))
                    else:
                        if self.delete_error or key not in table:
                            result = -2
                        else:
                            del table[key]
                regs[0] = result & mask
                regs[1:6] = [0] * 5
            elif op == 0x95:
                assert regs[0] == 0
                return
            else:
                raise AssertionError(op)
            yield op, off, imm
        raise AssertionError("missing exit")

    def event(self, kind, **kwargs):
        list(self.machine(kind, **kwargs))

    def create(self, pointer=0x6000, *, tid=41, group=77):
        self.event("create-entry", pointer=pointer, tid=tid, group=group)
        self.event("create-return", pointer=pointer, tid=tid, group=group)

    def count(self, offset):
        return self.get(0x2000 + offset)


@pytest.mark.parametrize("deferred", [False, True])
def test_exact_object_destroy_not_FD_return_and_deferred_tail_is_separate(deferred):
    v = VM()
    v.create()
    assert v.count(80) == v.count(40) == 0 and v.objects
    if deferred:
        v.event("deferred-entry", tid=99, group=999)
    v.event("destroy-entry", tid=99, group=999)
    v.event("destroy-return", tid=99, group=999)
    if deferred:
        assert v.count(80) == 0 and v.objects
        v.event("deferred-return", tid=99, group=999)
    assert v.count(80) == 1 and v.count(48) == 0 and not v.objects and not v.threads
    assert v.count(64) == v.count(72) == int(deferred)


def test_competing_return_retirement_is_atomic_and_not_double_counted():
    v = VM()
    v.create()
    v.event("deferred-entry", tid=42)
    v.event("destroy-entry", tid=99)
    # Synthetic interleaving, NOT proof of an actual kernel branch.
    machine = v.machine("destroy-return", tid=99)
    for op, off, imm in machine:
        if (op, off, imm) == (0xDB, 24, 1):
            break
    v.event("deferred-return", tid=42)
    assert v.count(80) == 1
    list(machine)
    assert v.count(48) == 0 and v.count(80) == 1 and not v.objects and not v.threads


def test_multiple_objects_and_foreign_nested_return_keep_exact_frames():
    v = VM()
    v.create()
    v.create(0x7000, tid=42)
    v.event("destroy-entry")
    v.event("destroy-entry", pointer=0x9999)
    v.event("destroy-return", pointer=0x9999)
    v.event("destroy-return")
    assert v.count(80) == 1
    v.event("deferred-entry", pointer=0x7000, tid=99)
    v.event("destroy-entry", pointer=0x7000, tid=99)
    v.event("destroy-return", pointer=0x7000, tid=99)
    assert v.count(80) == 1
    v.event("deferred-return", pointer=0x7000, tid=99)
    assert v.count(80) == 2 and v.count(48) == 0 and not v.objects and not v.threads


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate-deferred",
        "deferred-return-before-destroy",
        "duplicate-destroy",
        "ABA",
        "read",
        "capacity",
        "delete",
        "depth",
        "recursive-create",
    ],
)
def test_ambiguous_or_incomplete_sequences_latch_never_complete(fault):
    v = VM()
    if fault == "read":
        v.read_error = True
    if fault == "capacity":
        v.put(0x2000 + 24, 1024)
    if fault == "recursive-create":
        v.event("create-entry")
        v.event("create-entry")
    else:
        v.create()
        if fault in {"duplicate-deferred", "deferred-return-before-destroy"}:
            v.event("deferred-entry", tid=99)
            v.event("deferred-entry", tid=98) if fault == "duplicate-deferred" else v.event(
                "deferred-return", tid=99
            )
        elif fault == "duplicate-destroy":
            v.event("destroy-entry", tid=99)
            v.event("destroy-entry", tid=98)
        elif fault == "ABA":
            v.event("deferred-entry")
            v.event("destroy-entry")
            v.event("destroy-return")
            v.create(tid=42)
        elif fault == "delete":
            v.event("destroy-entry")
            v.delete_error = True
            v.event("destroy-return")
        elif fault == "depth":
            v.event("deferred-entry")
            for _ in range(8):
                v.event("deferred-entry", pointer=0x9999)
    assert v.count(48) > 0 and v.count(80) == 0


@pytest.mark.parametrize("missing", ["deferred-return", "destroy-entry", "destroy-return"])
def test_missing_required_return_never_retired(missing):
    v = VM()
    v.create()
    for kind in ("deferred-entry", "destroy-entry", "destroy-return", "deferred-return"):
        if kind != missing:
            v.event(kind, tid=99)
    assert v.count(80) == 0


def test_missing_deferred_entry_is_ambiguous_and_requires_zero_miss_coverage():
    from gpu_platform_evidence import runtime_target_driver as contract

    v = VM()
    v.create()
    v.event("destroy-entry", tid=99)
    v.event("destroy-return", tid=99)
    v.event("deferred-return", tid=99)
    # Counts ALONE look synchronous; raw counts cannot detect this gap.
    assert v.count(80) == 1
    rows = [
        dict(
            kind=k,
            link_id=i + 1,
            program_id=i + 101,
            program_tag="a" * 16,
            kernel_probe_missed=int(k == "deferred-entry"),
            BPF_recursion_missed=0,
        )
        for i, k in enumerate(m.KINDS)
    ]
    with pytest.raises(ValueError):
        contract.coverage(rows, release=True)


def test_outside_subtree_creation_not_adopted():
    v = VM()
    v.create(group=78)
    for kind in ("deferred-entry", "destroy-entry", "destroy-return", "deferred-return"):
        v.event(kind)
    assert v.count(24) == v.count(80) == v.count(48) == 0


@pytest.mark.parametrize("kind", m.KINDS)
def test_all_instruction_starts_reachable_and_no_jump_into_LDIMM_tail(kind):
    raw = m.instructions(17, 18, 19, 77, 4, kind)
    starts, i = set(), 0
    while i < len(raw) // 8:
        starts.add(i)
        i += 2 if raw[i * 8] == 0x18 else 1
    visited, pending = set(), [0]
    while pending:
        i = pending.pop()
        if i in visited:
            continue
        assert i in starts
        visited.add(i)
        op, _, off, _ = struct.unpack_from("=BBhi", raw, i * 8)
        if op == 0x95:
            continue
        if op in {0x05, 0x15, 0x55, 0x5D, 0x35}:
            pending.append(i + off + 1)
        if op != 0x05:
            pending.append(i + (2 if op == 0x18 else 1))
    assert visited == starts


def native_backend(monkeypatch, **kwargs):
    trace, state = previous.native_backend(monkeypatch, **kwargs)
    trace.__class__ = m.TargetUVMReleaseTrace  # Explicit TEST syscall port.
    trace.group_id, trace.level = 77, 4
    trace.scope_pin = trace._scope()
    bpf, syscall, path = trace._bpf, trace.libc.syscall, previous.m.Path

    def extended(command, raw):
        if command == 0:
            assert struct.unpack("=IIIII", raw) in {
                (2, 4, 88, 1, 0),
                (1, 16, 16, 64, 0),
                (1, 8, 40, 1024, 0),
            }
            raw = struct.pack(
                "=IIIII",
                *((2, 4, 64, 1, 0) if struct.unpack_from("=I", raw)[0] == 2 else (1, 8, 8, 64, 0)),
            )
        return bpf(command, raw)

    def perf(*args):
        raw = bytearray(c.string_at(args[1], 128))
        name = c.string_at(struct.unpack_from("=Q", raw, 56)[0])
        if name not in {previous.m.CREATE[:-1], previous.m.DESTROY[:-1]}:
            assert name in {b"uvm_release_va_space", b"uvm_release_deferred"}
            old = c.create_string_buffer(previous.m.DESTROY)
            struct.pack_into("=Q", raw, 56, c.addressof(old))
            data = c.create_string_buffer(bytes(raw), 128)
            args = (args[0], c.byref(data), *args[2:])
        fd = syscall(*args)
        state["events"][fd] = (name, state["events"][fd][1])
        return fd

    class Path(path):
        def open(self):
            return StringIO(
                ""
                if state["fault"] == "notrace"
                else "".join(n[:-1].decode() + " [nvidia_uvm]\n" for n in m.FUNCTIONS.values())
            )

    monkeypatch.setattr(trace, "_bpf", extended)
    monkeypatch.setattr(trace.libc, "syscall", perf)
    monkeypatch.setattr(previous.m, "Path", Path)
    return trace, state


def test_owned_21_FDs_six_links_exact_functions_and_zero_misses(monkeypatch):
    trace, state = native_backend(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 6 and len(trace.fds) == 21
        assert trace.state() == trace.initial_state()
    assert state["closed"] == list(reversed(trace.fds)) and trace.closed


@pytest.mark.parametrize("fail_at", range(1, 41))
def test_every_partial_map_hook_enable_info_failure_closes_own_FDs(monkeypatch, fail_at):
    trace, state = native_backend(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert state["closed"] == list(reversed(trace.fds)) and trace.closed


@pytest.mark.parametrize("fault", ["probe-miss", "recursion", "cookie", "foreign-prog", "notrace"])
def test_gap_or_unsupported_never_becomes_coverage(monkeypatch, fault):
    trace, state = native_backend(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert state["closed"] == list(reversed(trace.fds))
