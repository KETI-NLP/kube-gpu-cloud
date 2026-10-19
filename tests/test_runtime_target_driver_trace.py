"""Deterministic TEST bytecode/map fixtures; never real GPU authority."""

import struct
from io import StringIO

import pytest
import test_runtime_uvm_lifecycle_probe as original_tests
from gpu_platform_agent import runtime_target_driver_trace as m
from test_runtime_uvm_lifecycle_probe import VM as BaseVM


class VM(BaseVM):
    THREAD_BYTES = 16
    OBJECT_BYTES = 8

    def __init__(self, *, rm):
        super().__init__()
        self.rm, self.objects, self.next_address = rm, {}, 0x8000
        self.object_full = self.delete_error = False

    def event(
        self,
        kind,
        *,
        pid=41,
        tid=41,
        group=77,
        target=0x6000,
        output=0x5000,
        size=624,
        status=0,
        arguments=None,
    ):
        self.put(
            0x4000,
            status
            if kind.endswith("return")
            else output
            if kind == "create-entry" and self.rm
            else target,
        )
        self.put(0x4008, size if self.rm else output)
        if arguments is not None:
            assert kind.endswith("entry")
            for index, value in enumerate(arguments):
                self.put(0x4000 + 8 * index, value)
        raw = self.instructions(kind)
        regs = [0] * 11
        regs[1], regs[10] = 0x4000, 0x1000
        pc, steps, mask = 0, 0, 2**64 - 1
        while pc < len(raw) // 8:
            steps += 1
            assert steps < (512 if hasattr(self, "linked_tables") else 256)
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
            elif op == 0x87:
                regs[dst] = (-regs[dst]) & mask
            elif op == 0x4F:
                regs[dst] |= regs[src]
            elif op in {0x57, 0x47, 0x67, 0x77}:
                assert hasattr(self, "retirement")
                regs[dst] = (
                    (regs[dst] & (imm & mask))
                    if op == 0x57
                    else (regs[dst] | imm)
                    if op == 0x47
                    else (regs[dst] << imm) & mask
                    if op == 0x67
                    else regs[dst] >> imm
                )
            elif op in {0x62, 0x7A}:
                self.put(regs[dst] + off, imm & mask, 4 if op == 0x62 else 8)
            elif op in {0x79, 0x61}:
                regs[dst] = self.get(regs[src] + off, 8 if op == 0x79 else 4)
            elif op == 0x7B:
                self.put(regs[dst] + off, regs[src])
            elif op == 0x63:
                assert hasattr(self, "retirement")
                self.put(regs[dst] + off, regs[src] & 0xFFFFFFFF, 4)
            elif op in {0xDB, 0xC3}:
                if imm == 0xF1:
                    assert hasattr(self, "retirement")
                    assert (
                        off == 0
                        and regs[dst]
                        in (*self.objects.values(), *getattr(self, "extra_atomic_zero_rows", ()))
                    ) or (
                        off == 16
                        and regs[dst]
                        in (*self.test_arrays[23].values(), *getattr(self, "extra_atomic_rows", ()))
                    )
                    if hasattr(self, "before_atomic"):
                        self.before_atomic(regs[dst], off)
                    size = 4 if op == 0xC3 else 8
                    old = self.get(regs[dst] + off, size)
                    if old == regs[0]:
                        self.put(regs[dst] + off, regs[src], size)
                    regs[0] = old
                    continue
                elif hasattr(self, "linked_tables") and regs[dst] in (
                    0xF000,
                    *getattr(self, "extra_atomic_fetch_states", ()),
                ):
                    assert imm == 1 and off == 0
                elif regs[dst] in (
                    {0x2000, 0x2100, *getattr(self, "extra_atomic_states", ())}
                    if hasattr(self, "linked_tables")
                    else {0x2000}
                ):
                    assert imm == 0 and off in {8, 16, 24, 32, 40, 48}
                else:
                    assert hasattr(self, "diagnostics") and regs[dst] in self.diagnostics.values()
                    assert (off, imm) in (
                        {(0, 0), (8, 0x40), (16, 0x40), (24, 0)}
                        if hasattr(self, "linked_tables")
                        else {(0, 0), (8, 0x40), (16, 0x40)}
                    )
                value = self.get(regs[dst] + off)
                self.put(
                    regs[dst] + off,
                    (value | regs[src]) if imm == 0x40 else (value + regs[src]) & mask,
                )
                if imm == 1:
                    regs[src] = value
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
                    and regs[dst] >= (imm & mask)
                ):
                    pc += off
            elif op == 0x85:
                assert imm in {1, 2, 3, 14, 35, 67, 113, 123}
                result = 0
                if imm == 14:
                    result = pid << 32 | tid
                elif imm == 35:
                    result = self.task_current_pointer
                elif imm == 123:
                    assert regs[1] == getattr(self, "cgroup_level", 4)
                    result = group
                elif imm == 67:
                    assert regs[1] == 0x4000 and regs[3] == 64 and regs[4] == 0
                    frames = getattr(self, "stack_frames", [0x9000, 0x9100])
                    for i, frame in enumerate(frames):
                        self.put(regs[2] + i * 8, frame)
                    result = -22 if getattr(self, "stack_error", False) else len(frames) * 8
                elif imm == 1:
                    if hasattr(self, "before_linked_lookup"):
                        self.before_linked_lookup(regs[1])
                    if hasattr(self, "test_arrays") and regs[1] in self.test_arrays:
                        result = self.test_arrays[regs[1]].get(self.get(regs[2], 4), 0)
                    elif hasattr(self, "linked_tables") and regs[1] in self.linked_tables:
                        key = (
                            (self.get(regs[2]), self.get(regs[2] + 8))
                            if regs[1] in getattr(self, "incarnation_keys", ())
                            else self.get(regs[2])
                        )
                        result = self.linked_tables[regs[1]][0].get(key, 0)
                    elif hasattr(self, "linked_tables") and regs[1] in {21, 26}:
                        assert self.get(regs[2], 4) == 0
                        result = 0xF000 if regs[1] == 21 else 0x2100
                    elif regs[1] == 20 and hasattr(self, "diagnostics"):
                        slot = self.get(regs[2], 4)
                        assert slot in self.diagnostics
                        result = 0 if self.missing_diagnostic else self.diagnostics[slot]
                    elif regs[1] == 17:
                        assert self.get(regs[2], 4) == 0
                        result = 0 if self.missing else 0x2000
                    else:
                        table = self.threads if regs[1] == 18 else self.objects
                        assert regs[1] in {18, 19}
                        result = table.get(self.get(regs[2]), 0)
                elif imm == 2:
                    assert regs[4] == 1
                    if hasattr(self, "linked_tables"):
                        table, size = self.linked_tables[regs[1]]
                    else:
                        assert regs[1] in {18, 19}
                        table = self.threads if regs[1] == 18 else self.objects
                        size = self.THREAD_BYTES if regs[1] == 18 else self.OBJECT_BYTES
                    key = self.get(regs[2])
                    if key in table:
                        result = -17  # Linux BPF_NOEXIST: EEXIST, distinct from ENOMEM.
                    elif self.full if regs[1] == 18 else self.object_full:
                        result = -12
                    else:
                        address = self.next_address
                        self.next_address += max(32, (size + 31) // 32 * 32)
                        for i in range(0, size, 8):
                            self.put(address + i, self.get(regs[3] + i))
                        table[key] = address
                elif imm == 3:
                    table = (
                        self.linked_tables[regs[1]][0]
                        if hasattr(self, "linked_tables")
                        else self.threads
                        if regs[1] == 18
                        else self.objects
                    )
                    key = self.get(regs[2])
                    if self.delete_error or key not in table:
                        result = -2
                    else:
                        del table[key]
                else:
                    assert regs[2] == 8 and (
                        regs[3] == output or regs[3] in getattr(self, "public_read_addresses", ())
                    )
                    if self.read_error:
                        result = -14
                    else:
                        self.put(regs[1], self.get(regs[3]))
                regs[0] = result & mask
                regs[1:6] = [0] * 5
            elif op == 0x95:
                assert regs[0] == 0
                return
            else:
                raise AssertionError(op)
        raise AssertionError("missing exit")

    def instructions(self, kind):
        return m.instructions(17, 18, 19, 77, 4, kind, rm=self.rm)

    def create(self, *, tid=41, pointer=0x6000, group=77):
        self.put(0x5000, pointer)
        self.event("create-entry", tid=tid, group=group)
        self.event("create-return", tid=tid, group=group)

    def free(self, pointer=0x6000, *, tid=100):
        self.event("destroy-entry", pid=99, tid=tid, group=999, target=pointer)
        self.event("destroy-return", pid=99, tid=tid, group=999)


@pytest.mark.parametrize("rm", [True, False])
def test_multiple_overlapping_objects_from_target_threads_freed_elsewhere(rm):
    v = VM(rm=rm)
    for tid in range(41, 45):
        v.create(tid=tid, pointer=0x6000 + tid)
    assert v.counts[:5] == [4, 4, 0, 0, 0] and len(v.objects) == 4
    for tid in range(41, 45):
        v.free(0x6000 + tid, tid=100 + tid)
    assert v.counts[:5] == [4, 4, 4, 4, 0] and not v.objects and not v.threads


@pytest.mark.parametrize("rm", [True, False])
def test_other_cgroup_creation_cannot_be_adopted_or_freed(rm):
    v = VM(rm=rm)
    v.create(group=78)
    v.free()
    assert v.counts[:5] == [0] * 5 and not v.objects


def test_rm_other_sizes_do_not_become_candidates_or_consume_outer_return():
    v = VM(rm=True)
    v.event("create-entry", size=100)
    v.event("create-return")
    assert v.counts[:5] == [0] * 5
    v.event("create-entry")
    v.event("create-entry", size=100)
    v.event("create-return", status=17)
    assert v.counts[:5] == [1, 0, 0, 0, 0]
    v.event("create-return")
    assert v.counts[:5] == [1, 1, 0, 0, 0]


@pytest.mark.parametrize("rm", [True, False])
def test_nested_unrelated_free_return_and_wrong_thread_do_not_finish_outer(rm):
    v = VM(rm=rm)
    v.create()
    v.event("destroy-entry", tid=100)
    v.event("destroy-entry", tid=100, target=0x7000)
    v.event("destroy-return", tid=100)
    v.event("destroy-return", tid=101)
    assert v.counts[3] == 0
    v.event("destroy-return", tid=100)
    assert v.counts[:5] == [1, 1, 1, 1, 0]


@pytest.mark.parametrize("rm", [True, False])
@pytest.mark.parametrize(
    "fault",
    [
        "full",
        "object_full",
        "read_error",
        "delete_error",
        "status",
        "null",
        "duplicate",
        "nested-create",
        "nested-selected-free",
        "double-free",
        "ABA",
        "limit",
    ],
)
def test_all_ambiguous_or_incomplete_paths_latch_error(rm, fault):
    v = VM(rm=rm)
    if fault in {"full", "object_full", "read_error", "delete_error"}:
        setattr(v, fault, True)
    if fault == "null":
        v.put(0x5000, 0)
    if fault == "limit":
        v.put(0x2018, m.LIMIT)
    v.event("create-entry")
    if fault == "nested-create":
        v.event("create-entry")
    v.event("create-return", status=1 if fault == "status" else 0)
    if fault in {"duplicate", "ABA"}:
        v.create(tid=42)
    if fault == "nested-selected-free":
        v.create(tid=42, pointer=0x7000)
        v.event("destroy-entry", tid=100)
        v.event("destroy-entry", tid=100, target=0x7000)
    if fault == "double-free":
        v.event("destroy-entry", tid=100)
        v.event("destroy-entry", tid=101)
    assert v.counts[4] > 0


@pytest.mark.parametrize("rm", [True, False])
@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_callback_omission_never_means_balanced_complete(rm, missing):
    v = VM(rm=rm)
    for event in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if event != missing:
            v.event(event)
    assert v.counts[:5] != [1, 1, 1, 1, 0]


@pytest.mark.parametrize(
    "field,value",
    [
        ("group_id", 0),
        ("group_id", True),
        ("group_id", 2**63),
        ("level", 0),
        ("level", 33),
        ("level", False),
        ("rm", 1),
        ("objects_fd", -1),
    ],
)
def test_closed_scope_and_fd_arguments(field, value):
    args = dict(
        state_fd=17,
        threads_fd=18,
        objects_fd=19,
        group_id=77,
        level=4,
        kind="create-entry",
        rm=True,
    )
    args[field] = value
    with pytest.raises(ValueError):
        m.instructions(**args)


@pytest.mark.parametrize("rm", [True, False])
@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(rm, kind):
    raw = m.instructions(17, 18, 19, 77, 4, kind, rm=rm)
    count = len(raw) // 8
    starts, pending, visited = set(), [0], set()
    i = 0
    while i < count:
        starts.add(i)
        i += 2 if raw[i * 8] == 0x18 else 1
    while pending:
        i = pending.pop()
        assert i in starts
        if i in visited:
            continue
        visited.add(i)
        op, _, off, _ = struct.unpack_from("=BBhi", raw, i * 8)
        if op == 0x95:
            continue
        if op in {0x05, 0x15, 0x55, 0x5D, 0x35}:
            pending.append(i + off + 1)
        if op != 0x05:
            pending.append(i + (2 if op == 0x18 else 1))
    assert visited == starts


def native_backend(monkeypatch, rm, **kwargs):
    if rm:
        monkeypatch.setattr(original_tests.m, "CREATE", b"os_alloc_mem\0")
        monkeypatch.setattr(original_tests.m, "DESTROY", b"os_free_mem\0")
    trace, state = original_tests.native_backend(monkeypatch, **kwargs)
    trace.__class__ = m.TargetTrace  # Explicit TEST syscall port, not kernel authority.
    trace.group_id, trace.level, trace.rm = 77, 4, rm
    if rm:
        trace.CREATE_FUNCTION, trace.DESTROY_FUNCTION = b"os_alloc_mem\0", b"os_free_mem\0"
        trace.KERNEL_MODULE = "nvidia"
    trace.scope_pin = trace._scope()
    previous = trace._bpf

    def bpf(command, raw):
        if command == 0:
            shape = struct.unpack("=IIIII", raw)
            assert shape in {
                (2, 4, 64, 1, 0),
                (1, 8, trace.THREAD_VALUE_BYTES, 64, 0),
                (1, 8, getattr(trace, "OBJECT_VALUE_BYTES", 8), 1024, 0),
            }
            if shape[0] == 1:
                raw = struct.pack("=IIIII", 1, 8, 8, 64, 0)
        return previous(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)

    class Path(original_tests.m.Path):
        def open(self):
            return StringIO(
                ""
                if state["fault"] == "notrace"
                else "os_alloc_mem [nvidia]\nos_free_mem [nvidia]\n"
                if rm
                else "uvm_va_space_create [nvidia_uvm]\nuvm_va_space_destroy [nvidia_uvm]\n"
            )

    monkeypatch.setattr(original_tests.m, "Path", Path)
    return trace, state


@pytest.mark.parametrize("rm", [True, False])
def test_native_three_maps_fifteen_FDs_and_single_use(monkeypatch, rm):
    trace, state = native_backend(monkeypatch, rm)
    with trace:
        assert len(trace.coverage()) == 4
    assert len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("rm", [True, False])
@pytest.mark.parametrize("fail_at", range(1, 29))
def test_every_partial_extra_map_or_hook_failure_closes_owned_FDs(monkeypatch, rm, fail_at):
    trace, state = native_backend(monkeypatch, rm, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize(
    "field,value", [("group_id", 78), ("level", 3), ("rm", True), ("CREATE_FUNCTION", b"other\0")]
)
def test_scope_drift_never_rebases_loaded_trace_and_cleanup_still_works(monkeypatch, field, value):
    trace, state = native_backend(monkeypatch, False)
    trace.__enter__()
    setattr(trace, field, value)
    with pytest.raises(ValueError):
        trace.state()
    trace.close()
    assert state["closed"] == list(reversed(trace.fds))
