"""Synthetic memory/BPF CPU model; not kernel/source or physical evidence."""

import ctypes as c
import dataclasses
import struct

import pytest
from gpu_platform_agent import rm_dispatch_history as h
from gpu_platform_agent import rm_dispatch_lineage as m
from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_origin_trace import configure
from test_rm_dispatch_completion import alloc, scope

ACTOR = 41 << 32 | 42


class VM:
    STATE, RECORDS, CONTEXT, STACK, KERNEL = 0x2000, 0x10000000, 0x4000, 0x1000, 0x3000000

    def __init__(self, selected=None):
        self.scope = selected or scope()
        self.mem = {}
        self.write(self.STATE, h.initial_state(self.scope))
        self.write(self.RECORDS, bytes(h.LIMIT * h.RECORD_BYTES))
        self.put(self.STATE + 8, 1)  # explicit TEST arm, not an authority adapter
        self.group = self.scope.group_id
        self.reads = []
        self.helpers = []
        self.before_read = self.before_atomic = None
        self.read_failure = self.missing_state = self.missing_records = False

    def write(self, address, data):
        self.mem.update({address + i: b for i, b in enumerate(data)})

    def read(self, address, size):
        return bytes(self.mem[address + i] for i in range(size))

    def put(self, address, value, size=8):
        self.write(address, (value & (2 ** (size * 8) - 1)).to_bytes(size, "little"))

    def get(self, address, size=8):
        return int.from_bytes(self.read(address, size), "little")

    @property
    def state(self):
        return self.read(self.STATE, h.STATE_BYTES)

    @property
    def records(self):
        return self.read(self.RECORDS, h.LIMIT * h.RECORD_BYTES)

    def projection(self, before=None, after=None):
        return h.project(self.scope, before or self.state, self.records, after or self.state)

    def batch(self, **kw):
        return m.decode(
            self.projection(), self.scope, current=kw.get("current", lambda: self.scope)
        )

    def event(self, data=None, *, command=0x2B, size=None, status=0, worker=ACTOR, pointer=None):
        data = alloc() if data is None else data
        self.command, self.parameter_bytes = command, len(data) if size is None else size
        self.write(self.CONTEXT, bytes(272))
        self.write(self.KERNEL, data)
        for register, value in (
            (0, status),
            (20, self.KERNEL if pointer is None else pointer),
            (21, command),
            (23, self.parameter_bytes),
        ):
            self.put(self.CONTEXT + register * 8, value)
        return self.run(h.instructions(17, 18, self.scope), worker)

    def seal(self):
        return self.run(h.seal_instructions(17, self.scope), ACTOR)

    def run(self, code, worker):
        regs = [0] * 11
        regs[1] = self.CONTEXT
        regs[10] = self.STACK
        pc = steps = 0
        mask = 2**64 - 1
        while pc < len(code) // 8:
            steps += 1
            assert steps < 512
            op, bits, off, imm = struct.unpack_from("=BBhi", code, pc * 8)
            pc += 1
            dst, src = bits & 15, bits >> 4
            if op == 0x18:
                nxt = struct.unpack_from("=BBhi", code, pc * 8)
                pc += 1
                assert nxt[:3] == (0, 0, 0)
                regs[dst] = (nxt[3] & 0xFFFFFFFF) << 32 | imm & 0xFFFFFFFF
            elif op == 0xBF:
                regs[dst] = regs[src]
            elif op == 0xB7:
                regs[dst] = imm & mask
            elif op == 0x07:
                regs[dst] = (regs[dst] + imm) & mask
            elif op == 0x57:
                regs[dst] &= imm & mask
            elif op in (0x61, 0x79):
                size = 4 if op == 0x61 else 8
                addr = regs[src] + off
                assert self.allowed(addr, size, context=True)
                regs[dst] = self.get(addr, size)
            elif op in (0x62, 0x63, 0x7A, 0x7B):
                size = 4 if op in (0x62, 0x63) else 8
                addr = regs[dst] + off
                assert self.allowed(addr, size)
                self.put(addr, regs[src] if op in (0x63, 0x7B) else imm, size)
            elif op == 0xDB:
                addr = regs[dst] + off
                assert self.allowed(addr, 8)
                if self.before_atomic:
                    self.before_atomic(self, addr, imm)
                old = self.get(addr)
                if imm == 0xF1:
                    if old == regs[0]:
                        self.put(addr, regs[src])
                    regs[0] = old
                elif imm == 1:
                    self.put(addr, old + regs[src])
                    regs[src] = old
                elif imm == 0x40:
                    self.put(addr, old | regs[src])
                else:
                    assert imm == 0
                    self.put(addr, old + regs[src])
            elif op in (0x05, 0x15, 0x55, 0x5D, 0x35):
                jump = (
                    op == 0x05
                    or op == 0x15
                    and regs[dst] == imm
                    or op == 0x55
                    and regs[dst] != imm
                    or op == 0x5D
                    and regs[dst] != regs[src]
                    or op == 0x35
                    and regs[dst] >= imm
                )
                if jump:
                    pc += off
                    assert 0 <= pc < len(code) // 8
            elif op == 0x85:
                self.helpers.append(imm)
                if imm == 1:
                    if regs[1] == 17:
                        assert self.get(regs[2], 4) == 0
                        result = 0 if self.missing_state else self.STATE
                    else:
                        assert regs[1] == 18
                        index = self.get(regs[2], 4)
                        assert index < h.LIMIT
                        result = (
                            0 if self.missing_records else self.RECORDS + index * h.RECORD_BYTES
                        )
                elif imm == 123:
                    assert regs[1] == self.scope.level
                    result = self.group
                elif imm == 14:
                    result = worker
                else:
                    assert imm == 113
                    addr, size = regs[3], regs[2]
                    spans = h.SPECS[(self.command, self.parameter_bytes)][1]
                    assert (addr - self.KERNEL, size) in {(s, n) for s, n, _ in spans}
                    assert self.STACK - 128 <= regs[1] <= self.STACK - size
                    self.reads.append((addr - self.KERNEL, size))
                    if self.before_read:
                        self.before_read(self, addr, size)
                    result = -14 if self.read_failure else 0
                    if result == 0:
                        self.write(regs[1], self.read(addr, size))
                regs[0] = result & mask
                regs[1:6] = [0] * 5
            else:
                assert op == 0x95
                return regs[0]
        pytest.fail("no native exit")

    def allowed(self, address, size, context=False):
        return (
            self.STATE <= address <= self.STATE + h.STATE_BYTES - size
            or self.RECORDS <= address <= self.RECORDS + h.LIMIT * h.RECORD_BYTES - size
            or self.STACK - 512 <= address <= self.STACK - size
            or context
            and self.CONTEXT <= address <= self.CONTEXT + 272 - size
        )


def free(client, obj=None, status=0):
    return struct.pack("<4I", client, 0, client if obj is None else obj, status)


def native(vm, client, parent, obj, klass=0x80, **kw):
    vm.event(alloc(root=client, parent=parent, obj=obj, klass=klass), **kw)


@pytest.mark.parametrize("command,size", list(h.SPECS))
def test_every_public_ABI_retains_only_declared_scalar_spans(command, size):
    vm = VM()
    data = bytes(range(size))
    vm.event(data, command=command)
    record = vm.batch().records[0]
    spec, spans = h.SPECS[(command, size)]
    expected = bytearray(32)
    for source, count, destination in spans:
        expected[destination : destination + count] = data[source : source + count]
    assert record.scalars == struct.unpack("<8I", expected)
    assert record.kind == spec and vm.reads == [(s, n) for s, n, _ in spans]
    assert record.sequence == 1 and record.worker == ACTOR
    assert not record.successful


@pytest.mark.parametrize(
    "command,size",
    [(0x5C, 32), (0x5D, 48), (0x4E, 56), (0x4F, 40), (0x2B, 40), (0x35, 25), (0xFFFFFFFF, 0)],
)
def test_unknown_or_different_ABI_is_numbered_opaque_not_silently_dropped(command, size):
    vm = VM()
    vm.event(bytes(size), command=command)
    record = vm.batch().records[0]
    assert record.kind == 0 and record.command == command and record.parameter_bytes == size
    assert record.scalars == (0, 0, 0, 0, 0, 0, 0xFFFFFFFF, 0) and not vm.reads
    assert m.lineage(vm.batch()).unresolved_sequences == (1,)


def test_many_clients_objects_duplication_and_handle_reuse_have_distinct_epoch_sequences():
    vm = VM()
    vm.event(alloc(obj=11))
    vm.event(alloc(obj=22))
    native(vm, 11, 11, 100)
    native(vm, 22, 22, 100)
    vm.event(struct.pack("<7I", 22, 22, 101, 11, 100, 0, 0), command=0x34)
    vm.event(free(11), command=0x29)
    vm.event(alloc(obj=11))
    native(vm, 11, 11, 100)
    vm.event(free(22), command=0x29)
    vm.event(free(11), command=0x29)
    assert vm.seal() == 1
    batch = vm.batch()
    result = m.lineage(batch)
    assert len(batch.records) == 10 and len(result.clients) == 3 and len(result.objects) == 4
    assert [c.generation[1] for c in result.clients] == [1, 2, 7]
    assert [o.generation[1] for o in result.objects] == [3, 4, 5, 8]
    assert result.objects[2].duplicated_from == (
        result.clients[0].generation,
        result.objects[0].generation,
    )
    assert result.objects[0].client_generation != result.objects[3].client_generation
    assert result.native_metadata_closed and not result.unresolved_sequences
    assert all(
        getattr(result, n) is False
        for n in [
            "generation_authority",
            "original_source_authenticated",
            "complete_GPU_inventory",
            "physical_authority",
            "accounting_eligible",
        ]
    )
    # These classes deliberately use the opaque object repr, not generated field
    # repr. A numeric handle substring can occur in Python's unrelated heap address.
    assert type(result).__repr__ is object.__repr__
    assert type(result.clients[0]).__repr__ is object.__repr__


def test_seal_is_one_way_no_more_reservations_and_no_error_reset():
    vm = VM()
    vm.event(alloc(obj=11))
    before = vm.records
    assert vm.seal() == 1
    saved = vm.state
    assert vm.seal() == 0
    vm.event(alloc(obj=12))
    assert vm.records == before and vm.state == saved
    assert not m.lineage(vm.batch()).native_metadata_closed  # observed live client remains


@pytest.mark.parametrize("fault", ["read", "missing-record", "null", "unaligned"])
def test_failed_reservation_is_never_reused_or_published_as_complete(fault):
    vm = VM()
    if fault == "read":
        vm.read_failure = True
    if fault == "missing-record":
        vm.missing_records = True
    vm.event(pointer=0 if fault == "null" else vm.KERNEL + 1 if fault == "unaligned" else None)
    assert vm.get(vm.STATE + 16) == 1 and vm.get(vm.STATE + 24) == 0 and vm.get(vm.STATE + 48) == 1
    vm.read_failure = vm.missing_records = False
    vm.event(alloc(obj=12))
    assert vm.get(vm.RECORDS + 64) == 2
    assert vm.seal() == 1 and vm.get(vm.STATE + 48) == 1
    with pytest.raises(DiagnosticError, match="gap"):
        vm.batch()


@pytest.mark.parametrize("count", [h.LIMIT, 2**64 - 1])
def test_capacity_and_u64_wrap_never_overwrite_or_reuse_old_slots(count):
    vm = VM()
    vm.put(vm.STATE + 16, count)
    vm.put(vm.STATE + 24, count)
    before = vm.records
    vm.event()
    assert vm.records == before and vm.get(vm.STATE + 16) == count and vm.get(vm.STATE + 48) == 1
    with pytest.raises(DiagnosticError, match="gap"):
        vm.batch()


def test_sibling_cgroup_and_changed_scope_stamp_do_not_read_or_reserve():
    vm = VM()
    vm.group += 1
    before = vm.state
    vm.event()
    assert vm.state == before and not vm.reads
    vm.group = vm.scope.group_id
    vm.put(vm.STATE + 64, 1)
    before = vm.state
    vm.event()
    assert vm.state == before and not vm.reads


def test_scope_loss_after_scalar_read_leaves_a_permanent_unpublished_hole():
    vm = VM()
    vm.before_read = lambda vm, *_: setattr(vm, "group", 0)
    vm.event()
    assert vm.get(vm.STATE + 16) == 1 and vm.get(vm.STATE + 24) == 0
    assert vm.get(vm.STATE + 48) == 1
    with pytest.raises(DiagnosticError, match="gap"):
        vm.batch()


def test_record_collision_is_not_replaced_and_new_capture_cannot_adopt_old_generation():
    vm = VM()
    vm.put(vm.RECORDS, 99)
    old = vm.records
    vm.event()
    assert vm.records == old
    with pytest.raises(DiagnosticError, match="gap"):
        vm.batch()
    fresh = VM()
    fresh.event(free(11), command=0x29)
    with pytest.raises(DiagnosticError, match="missing-client"):
        m.lineage(fresh.batch())


def test_same_numeric_client_in_a_different_capture_epoch_has_different_token():
    a = VM()
    b = VM(dataclasses.replace(a.scope, capture_epoch="00000000-0000-0000-0000-000000000099"))
    a.event(alloc(obj=11))
    b.event(alloc(obj=11))
    assert m.lineage(a.batch()).clients[0].generation != m.lineage(b.batch()).clients[0].generation


@pytest.mark.parametrize("stage", ["before", "after"])
def test_current_is_rechecked_and_private_callback_error_redacted(stage):
    vm = VM()
    vm.event()
    calls = []

    def current():
        calls.append(1)
        if len(calls) == (1 if stage == "before" else 2):
            raise RuntimeError("private kernel address")
        return vm.scope

    with pytest.raises(DiagnosticError, match="^rm-history-current-reader$"):
        vm.batch(current=current)


def peer(vm):
    other = VM(vm.scope)
    other.mem = vm.mem
    # Separate per-invocation context/stack, shared kernel maps only.
    for name in ("STACK", "CONTEXT", "KERNEL"):
        setattr(other, name, getattr(vm, name) + 0x10000)
    return other


def test_concurrent_publication_out_of_order_keeps_slots_and_rejects_pending_hole():
    vm = VM()
    other = peer(vm)
    observed = []

    def race(vm, address, operation):
        if address == vm.STATE + 16 and operation == 1:
            vm.before_atomic = None
            # Complete slot1 before the original producer even reserves slot2.
            other.event(alloc(obj=22), worker=ACTOR + 1)
            observed.append(other.get(other.RECORDS))
            with pytest.raises(DiagnosticError, match="gap"):
                other.batch()  # original invocation is still active
        elif address == vm.RECORDS + 64 and operation == 0xF1:
            pytest.fail("disabled callback unexpectedly invoked")

    vm.before_atomic = race
    vm.event(alloc(obj=11))
    assert observed == [1]
    assert [r.scalars[2] for r in vm.batch().records] == [22, 11]
    assert vm.get(vm.STATE + 32) == 0


def test_second_reserved_slot_can_publish_first_without_filling_a_pending_hole():
    vm = VM()
    other = peer(vm)

    def race(vm, address, operation):
        if address == vm.RECORDS and operation == 0xF1:
            vm.before_atomic = None
            other.event(alloc(obj=22), worker=ACTOR + 1)
            assert other.get(other.RECORDS) == 0 and other.get(other.RECORDS + 64) == 2
            with pytest.raises(DiagnosticError, match="gap"):
                other.batch()

    vm.before_atomic = race
    vm.event(alloc(obj=11))
    assert [r.scalars[2] for r in vm.batch().records] == [11, 22]
    assert vm.get(vm.STATE + 24) == 2 and vm.get(vm.STATE + 32) == 0


def test_seal_during_reserved_producer_cannot_hide_inflight_or_adopt_late_data():
    vm = VM()
    other = peer(vm)

    def race(vm, *_):
        vm.before_read = None
        assert other.seal() == 1
        with pytest.raises(DiagnosticError, match="gap"):
            other.batch()

    vm.before_read = race
    vm.event()
    assert vm.get(vm.STATE + 32) == 0
    assert vm.get(vm.STATE + 48) == 1
    with pytest.raises(DiagnosticError, match="gap"):
        vm.batch()


def test_seal_between_initial_guard_and_admission_allows_no_late_reservation():
    vm = VM()
    other = peer(vm)

    def race(vm, address, operation):
        if address == vm.STATE + 32 and operation == 0:
            vm.before_atomic = None
            assert other.seal() == 1
            assert not other.batch().records

    vm.before_atomic = race
    vm.event()
    assert vm.get(vm.STATE + 16) == vm.get(vm.STATE + 24) == vm.get(vm.STATE + 32) == 0
    assert not vm.batch().records


@pytest.mark.parametrize("field", [8, 16, 24, 32, 48, 64])
def test_snapshot_drift_or_inflight_is_never_interpreted_as_closed(field):
    vm = VM()
    before = vm.state
    vm.put(vm.STATE + field, 5)
    with pytest.raises(DiagnosticError):
        m.decode(vm.projection(before=before), vm.scope, current=lambda: vm.scope)


@pytest.mark.parametrize("offset", [0, 8, 56, 60, 64])
def test_torn_sequence_invalid_worker_ABI_padding_and_tail_reject(offset):
    vm = VM()
    vm.event()
    vm.put(vm.RECORDS + offset, 0 if offset in (0, 8, 56) else 1, 4 if offset == 56 else 8)
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize("failed", ["parameter", "dispatcher", "opaque", "share", "control"])
def test_unresolved_native_paths_never_become_closed_even_after_all_client_free(failed):
    vm = VM()
    vm.event(alloc(obj=11))
    if failed == "parameter":
        vm.event(alloc(root=11, parent=11, obj=12, klass=0x80, status=5))
    elif failed == "dispatcher":
        native(vm, 11, 11, 12, status=5)
    elif failed == "opaque":
        vm.event(bytes(40), command=0x5C)
    elif failed == "share":
        vm.event(struct.pack("<6I", 11, 12, 22, 1, 0, 0), command=0x35)
    else:
        vm.event(struct.pack("<4IQ2I", 11, 12, 0xBAD, 0, 0, 0, 0), command=0x2A)
    vm.event(free(11), command=0x29)
    vm.seal()
    result = m.lineage(vm.batch())
    assert result.unresolved_sequences == (2,) and not result.native_metadata_closed


def test_object_reuse_and_parent_subtree_retirement_do_not_retire_duplicate_peer():
    vm = VM()
    vm.event(alloc(obj=11))
    vm.event(alloc(obj=22))
    native(vm, 11, 11, 100)
    native(vm, 11, 100, 101)
    vm.event(struct.pack("<7I", 22, 22, 102, 11, 101, 0, 0), command=0x34)
    vm.event(free(11, 100), command=0x29)
    native(vm, 11, 11, 100)
    result = m.lineage(vm.batch())
    assert [o.native_retired_at for o in result.objects] == [6, 6, None, None]
    assert result.objects[0].generation != result.objects[3].generation
    assert not result.native_metadata_closed and not result.physical_authority


def test_concurrent_dependency_completion_cannot_be_silently_reordered():
    vm = VM()
    native(vm, 11, 11, 100)  # parent allocation has not published yet
    vm.event(alloc(obj=11))
    with pytest.raises(DiagnosticError, match="missing-client"):
        m.lineage(vm.batch())


def loader(monkeypatch):
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    trace = h._HistoryTrace(lambda: None, scope())
    state = configure(monkeypatch, trace)
    original_bpf, original_extra = trace._bpf, trace._extra_call
    state.update(records=bytes(h.LIMIT * h.RECORD_BYTES), record_identity=500, record_reads=[])

    def bpf(command, raw):
        if command == 0 and struct.unpack("=5I", raw) == (2, 4, 64, 1024, 0):
            return 500
        if command == 15 and struct.unpack_from("=I", raw)[0] == trace.records_fd:
            _, size, ptr = struct.unpack("=IIQ", raw)
            data = struct.pack("=6I", 2, state["record_identity"], 4, 64, 1024, 0)
            c.memmove(ptr, data + bytes(size - len(data)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] == trace.records_fd:
            _, zero, key, ptr, flags = struct.unpack("=IIQQQ", raw)
            index = c.c_uint32.from_address(key).value
            assert zero == flags == 0 and index < 1024
            state["record_reads"].append(index)
            c.memmove(ptr, state["records"][index * 64 : (index + 1) * 64], 64)
            return 0
        return original_bpf(command, raw)

    def extra(command, raw):
        if command == 10 and struct.unpack_from("=I", raw)[0] == getattr(trace, "seal_fd", None):
            vm = VM(trace.scope)
            vm.write(vm.STATE, state["raw"])
            retval = vm.seal()
            state["raw"] = vm.state
            after = bytearray(raw)
            struct.pack_into("=I", after, 4, retval)
            return bytes(after)
        return original_extra(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)
    monkeypatch.setattr(trace, "_extra_call", extra)
    return trace, state


def test_owned_loader_single_arm_seal_and_snapshot_read_each_reserved_slot_once(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 7 and len(trace.links) == 1
        assert trace.records_pin == (500, 500)
        trace.arm()
        vm = VM(trace.scope)
        vm.event(alloc(obj=11))
        vm.event(free(11), command=0x29)
        state.update(raw=vm.state, records=vm.records)
        trace.seal()
        projection, rows = trace.sample()
        assert m.lineage(
            m.decode(projection, trace.scope, current=lambda: trace.scope)
        ).native_metadata_closed
        assert state["record_reads"] == [0, 1] and rows == trace.baseline_coverage
        with pytest.raises(ValueError):
            trace.seal()
        with pytest.raises(ValueError):
            trace.arm()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))


def test_changed_map_identity_is_rejected_without_sampling_or_adoption(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        state["record_identity"] = 501
        with pytest.raises(ValueError):
            trace.sample()
        with pytest.raises(ValueError):
            trace.seal()
        assert not state["record_reads"] and not trace.seal_attempted
    assert trace.close_result


def test_ambiguous_seal_is_consumed_before_syscall_and_never_retried(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        calls = []

        def lost(*args):
            calls.append(1)
            raise OSError("TEST ambiguous RUN outcome")

        monkeypatch.setattr(trace, "_extra_call", lost)
        with pytest.raises(OSError):
            trace.seal()
        with pytest.raises(ValueError):
            trace.seal()
        assert calls == [1] and trace.seal_attempted
    assert trace.close_result


@pytest.mark.parametrize("operation", ["map-create", "map-info", "seal-load", "probe-load"])
def test_partial_loader_failure_closes_only_own_FDs_once(monkeypatch, operation):
    trace, state = loader(monkeypatch)
    original = trace._bpf

    def fail(command, raw):
        should_fail = (
            operation == "map-create"
            and command == 0
            and len(trace.fds) == 1
            or operation == "map-info"
            and command == 15
            and trace.records_fd is not None
            or operation == "seal-load"
            and command == 5
            and len(trace.fds) == 3
            or operation == "probe-load"
            and command == 5
            and len(trace.fds) == 4
        )
        if should_fail:
            raise OSError("TEST fixed failure")
        return original(command, raw)

    monkeypatch.setattr(trace, "_bpf", fail)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and trace.close_result
    assert state["closed"] == list(reversed(trace.fds))
