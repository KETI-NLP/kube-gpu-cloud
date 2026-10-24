"""Synthetic BPF CPU/map/memory model ONLY; no kernel/source/GPU authority."""

import struct
from dataclasses import asdict, replace

import pytest
from gpu_platform_agent import rm_dispatch_history as old
from gpu_platform_agent import rm_dispatch_window_decode as decode
from gpu_platform_agent import rm_dispatch_windows as w
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_program_cfg import unreachable
from test_rm_dispatch_completion import alloc, scope
from test_rm_dispatch_history import ACTOR
from test_rm_dispatch_history import VM as Memory


class VM(Memory):
    ACTIVE = 0x20000000

    def __init__(self, selected=None, *, capacity=w.LIMIT):
        self.capacity = capacity
        self.scope = selected or scope()
        self.mem, self.hash, self.pointers = {}, {}, {}
        self.write(self.STATE, w.initial_state(self.scope))
        self.write(self.RECORDS, bytes(self.capacity * w.RECORD_BYTES))
        self.put(self.STATE + 8, 1)
        self.group = self.scope.group_id
        self.reads, self.helpers = [], []
        self.before_read = self.before_atomic = self.before_helper = None
        self.missing_state = self.missing_records = self.read_failure = False
        self.insert_failure = self.delete_failure = False
        self.storage = {"next_active": 0}
        self.extra_arrays = {}
        self.extra_reads = set()
        self.read_stack_limit = -128

    @property
    def records(self):
        return self.read(self.RECORDS, self.capacity * w.RECORD_BYTES)

    def projection(self, before=None, after=None):
        return w.project(
            self.scope,
            before or self.state,
            self.records,
            after or self.state,
            capacity=self.capacity,
        )

    def batch(self, **kw):
        return decode.decode(
            self.projection(), self.scope, current=kw.get("current", lambda: self.scope)
        )

    def event(
        self,
        kind,
        data=None,
        *,
        command=0x2B,
        size=None,
        status=0,
        worker=ACTOR,
        pointer=None,
        aliases=None,
    ):
        data = alloc() if data is None else data
        self.command, self.parameter_bytes = command, len(data) if size is None else size
        if worker not in self.pointers:
            self.pointers[worker] = self.KERNEL + len(self.pointers) * 4096
        self.pointer = self.pointers[worker] if pointer is None else pointer
        self.write(self.CONTEXT, bytes(272))
        self.write(self.pointer, data)
        for register, value in {
            0: status,
            3: command,
            4: self.pointer,
            5: self.parameter_bytes,
            20: self.pointer,
            21: command,
            23: self.parameter_bytes,
            **(aliases or {}),
        }.items():
            self.put(self.CONTEXT + register * 8, value)
        return self.run(self.program(kind), worker)

    def program(self, kind):
        return w.instructions(17, 18, 19, self.scope, kind, capacity=self.capacity)

    def begin(self, data=None, **kw):
        return self.event("call-entry", data, **kw)

    def end(self, data=None, **kw):
        return self.event("call-exit", data, **kw)

    def seal(self):
        return self.run(old.seal_instructions(17, self.scope), ACTOR)

    def allowed(self, address, size, context=False):
        return (
            self.STATE <= address <= self.STATE + w.STATE_BYTES - size
            or self.RECORDS <= address <= self.RECORDS + self.capacity * w.RECORD_BYTES - size
            or self.STACK - 512 <= address <= self.STACK - size
            or any(
                base
                <= address
                <= base + getattr(self, "active_record_bytes", w.ACTIVE_BYTES) - size
                for base in self.hash.values()
            )
            or any(
                base <= address <= base + width * count - size
                for base, width, count in self.extra_arrays.values()
            )
            or any(
                base <= address <= base + width - size
                for table, width in getattr(self, "task_hashes", {}).values()
                for base in table.values()
            )
            or context
            and self.CONTEXT <= address <= self.CONTEXT + 272 - size
        )

    def task_key(self, fd, address):
        # Optional TEST-only composite map ABI. Existing one/two-word fixtures
        # retain their exact keys; new private depth frames need three words.
        words = getattr(self, "task_key_words", {}).get(fd)
        if words is not None:
            return tuple(self.get(address + i * 8) for i in range(words))
        if fd in getattr(self, "incarnation_keys", ()):
            return self.get(address), self.get(address + 8)
        return self.get(address)

    def run(self, code, worker):
        regs, pc, steps, mask = [0] * 11, 0, 0, 2**64 - 1
        regs[1], regs[10] = self.CONTEXT, self.STACK
        while pc < len(code) // 8:
            steps += 1
            assert steps < (1024 if hasattr(self, "task_hashes") else 512)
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
            elif op == 0x0F:
                regs[dst] = (regs[dst] + regs[src]) & mask
            elif op == 0x67:
                regs[dst] = (regs[dst] << imm) & mask
            elif op == 0x57:
                regs[dst] &= imm & mask
            elif op == 0x47:
                regs[dst] |= imm & mask
            elif op == 0x77:
                regs[dst] >>= imm
            elif op in (0x61, 0x79):
                size = 4 if op == 0x61 else 8
                assert self.allowed(regs[src] + off, size, True)
                regs[dst] = self.get(regs[src] + off, size)
            elif op in (0x62, 0x63, 0x7A, 0x7B):
                size = 4 if op in (0x62, 0x63) else 8
                assert self.allowed(regs[dst] + off, size)
                self.put(regs[dst] + off, regs[src] if op in (0x63, 0x7B) else imm, size)
            elif op in {0xDB, 0xC3}:
                addr = regs[dst] + off
                width = 4 if op == 0xC3 else 8
                assert self.allowed(addr, width)
                if self.before_atomic:
                    self.before_atomic(self, addr, imm)
                previous = self.get(addr, width)
                if imm == 0xF1:
                    if previous == regs[0]:
                        self.put(addr, regs[src], width)
                    regs[0] = previous
                elif imm == 1:
                    self.put(addr, previous + regs[src], width)
                    regs[src] = previous
                elif imm == 0x40:
                    self.put(addr, previous | regs[src], width)
                else:
                    assert imm == 0
                    self.put(addr, previous + regs[src], width)
            elif op in (0x05, 0x15, 0x1D, 0x55, 0x5D, 0x25, 0x35, 0x3D, 0xAD):
                jump = (
                    op == 0x05
                    or op == 0x15
                    and regs[dst] == (imm & mask)
                    or op == 0x1D
                    and regs[dst] == regs[src]
                    or op == 0x25
                    and regs[dst] > (imm & mask)
                    or op == 0xAD
                    and regs[dst] < regs[src]
                    or op == 0x55
                    and regs[dst] != (imm & mask)
                    or op == 0x3D
                    and regs[dst] >= regs[src]
                    or op == 0x5D
                    and regs[dst] != regs[src]
                    or op == 0x35
                    and regs[dst] >= (imm & mask)
                )
                if jump:
                    pc += off
                    assert 0 <= pc < len(code) // 8
            elif op == 0x85:
                self.helpers.append(imm)
                if self.before_helper:
                    self.before_helper(self, imm, regs)
                if imm == 1:
                    if regs[1] == 17:
                        assert self.get(regs[2], 4) == 0
                        value = 0 if self.missing_state else self.STATE
                    elif regs[1] == 18:
                        index = self.get(regs[2], 4)
                        assert index < self.capacity
                        value = 0 if self.missing_records else self.RECORDS + index * w.RECORD_BYTES
                    elif regs[1] in self.extra_arrays:
                        base, width, count = self.extra_arrays[regs[1]]
                        index = self.get(regs[2], 4)
                        assert index < count
                        value = base + index * width
                    elif regs[1] in getattr(self, "task_hashes", {}):
                        key = self.task_key(regs[1], regs[2])
                        value = self.task_hashes[regs[1]][0].get(key, 0)
                    else:
                        assert regs[1] == 19
                        value = self.hash.get(self.get(regs[2]), 0)
                elif imm == 2:
                    if regs[1] in getattr(self, "task_hashes", {}):
                        assert regs[4] == 1
                        table, width = self.task_hashes[regs[1]]
                        key = self.task_key(regs[1], regs[2])
                        value = (
                            -12
                            if self.insert_failure
                            else -17
                            if key in table
                            else -7
                            if len(table) >= self.capacity
                            else 0
                        )
                        if value == 0:
                            self.storage["next_active"] += 1
                            stride = getattr(self, "task_hash_stride", 64)
                            if hasattr(self, "task_hash_stride"):
                                assert stride >= width and stride % 64 == 0
                            base = self.ACTIVE + 0x100000 + self.storage["next_active"] * stride
                            self.write(base, self.read(regs[3], width))
                            table[key] = base
                        regs[0], regs[1:6] = value & mask, [0] * 5
                        continue
                    assert regs[1] == 19 and regs[4] == 1
                    key = self.get(regs[2])
                    value = (
                        -12
                        if self.insert_failure
                        else -17
                        if key in self.hash
                        else -7
                        if len(self.hash) >= self.capacity
                        else 0
                    )
                    if value == 0:
                        self.storage["next_active"] += 1
                        active_bytes = getattr(self, "active_record_bytes", w.ACTIVE_BYTES)
                        base = self.ACTIVE + self.storage["next_active"] * active_bytes
                        self.write(base, self.read(regs[3], active_bytes))
                        self.hash[key] = base
                elif imm == 3:
                    if regs[1] in getattr(self, "task_hashes", {}):
                        table, _ = self.task_hashes[regs[1]]
                        key = self.task_key(regs[1], regs[2])
                        value = -2 if self.delete_failure or key not in table else 0
                        if value == 0:
                            table.pop(key)
                        regs[0], regs[1:6] = value & mask, [0] * 5
                        continue
                    assert regs[1] == 19
                    key = self.get(regs[2])
                    value = -2 if self.delete_failure or key not in self.hash else 0
                    if value == 0:
                        self.hash.pop(key)
                elif imm == 123:
                    assert regs[1] == self.scope.level
                    value = self.group
                elif imm == 14:
                    value = worker
                elif imm == 35:
                    value = self.task_current_pointer
                else:
                    assert imm == 113
                    addr, size = regs[3], regs[2]
                    assert (addr, size) in getattr(self, "task_public_reads", set()) or (
                        addr - self.pointer,
                        size,
                    ) in self.extra_reads | {
                        (s, n)
                        for s, n, _ in old.SPECS.get((self.command, self.parameter_bytes), (0, ()))[
                            1
                        ]
                    }
                    assert self.STACK + self.read_stack_limit <= regs[1] <= self.STACK - size
                    self.reads.append((addr - self.pointer, size))
                    if self.before_read:
                        self.before_read(self, addr, size)
                    value = -14 if self.read_failure else 0
                    if value == 0:
                        self.write(regs[1], self.read(addr, size))
                regs[0], regs[1:6] = value & mask, [0] * 5
            else:
                assert op == 0x95
                return regs[0]
        pytest.fail("no native exit")


def pair(vm, before=None, after=None, **kw):
    vm.begin(before, **kw)
    vm.end(after, **kw)


def test_same_call_before_after_not_completion_order_or_handles_no_authority():
    vm = VM()
    a, b = ACTOR, ACTOR + 1
    vm.begin(alloc(obj=0), worker=a)
    vm.begin(alloc(obj=0), worker=b)
    vm.end(alloc(obj=22), worker=b)
    vm.end(alloc(obj=11), worker=a)
    assert vm.seal() == 1
    result = vm.batch()
    left, right = result.calls
    assert (left.begin, right.begin, right.end, left.end) == (1, 2, 3, 4)
    assert left.before[2] == right.before[2] == 0
    assert (left.after[2], right.after[2]) == (11, 22)
    assert left.token == (vm.scope.capture_epoch, 1) and right.token[1] == 2
    assert left.successful and right.successful and not vm.hash
    assert all(value is False for name, value in asdict(result).items() if name != "calls")


@pytest.mark.parametrize("command,size", list(old.SPECS))
def test_every_public_ABI_records_only_declared_pre_and_post_scalars(command, size):
    vm = VM()
    data = bytes(range(size))
    pair(vm, data, data, command=command)
    assert vm.seal() == 1
    result = vm.batch().calls[0]
    expected = bytearray(32)
    for source, count, destination in old.SPECS[(command, size)][1]:
        expected[destination : destination + count] = data[source : source + count]
    assert result.before == result.after == struct.unpack("<8I", expected)
    assert (
        not result.successful
        and vm.reads == [(s, n) for s, n, _ in old.SPECS[(command, size)][1]] * 2
    )


@pytest.mark.parametrize(
    "command,size", [(0x5C, 32), (0x5D, 48), (0x4E, 56), (0x2B, 40), (0xFFFFFFFF, 0)]
)
def test_unknown_ABI_is_numbered_opaque_without_header_or_pointer_reads(command, size):
    vm = VM()
    pair(vm, bytes(size), bytes(size), command=command, status=7)
    vm.seal()
    call = vm.batch().calls[0]
    assert call.kind == 0 and call.command == command and call.parameter_bytes == size
    assert call.before == (0,) * 6 + (0xFFFFFFFF, 0)
    assert call.after == (0,) * 6 + (0xFFFFFFFF, 7) and not vm.reads


@pytest.mark.parametrize(
    "fault",
    [
        "worker",
        "pointer",
        "command",
        "size",
        "duplicate-entry",
        "missing-entry",
        "read",
        "insert",
        "delete",
        "missing-record",
    ],
)
def test_wrong_custody_reentry_or_IO_failure_is_permanent_Gap_not_adoption(fault):
    vm = VM()
    if fault == "missing-record":
        vm.missing_records = True
    if fault != "missing-entry":
        if fault == "read":
            vm.read_failure = True
        if fault == "insert":
            vm.insert_failure = True
        vm.begin()
    if fault == "duplicate-entry":
        before = dict(vm.hash)
        vm.begin()
        assert vm.hash == before
    if fault == "delete":
        vm.delete_failure = True
    vm.end(
        worker=ACTOR + int(fault == "worker"),
        pointer=vm.KERNEL + 8 if fault == "pointer" else None,
        command=0x29 if fault == "command" else 0x2B,
        size=48 if fault == "size" else None,
    )
    vm.seal()
    assert vm.get(vm.STATE + 48) != 0 and vm.get(vm.STATE + 32) == 0
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize("register,value", [(4, 0), (3, 0x29), (5, 16)])
def test_exact_pre_CALL_argument_aliases_checked_before_reservation_or_kernel_read(register, value):
    vm = VM()
    vm.begin(aliases={register: value})
    assert not vm.reads and not vm.hash and vm.get(vm.STATE + 16) == 0
    assert vm.get(vm.STATE + 48) == 1 and vm.get(vm.STATE + 32) == 0


def test_same_worker_pointer_handle_reuse_has_new_call_token_not_old_generation():
    vm = VM()
    for _ in range(2):
        pair(vm, alloc(obj=0), alloc(obj=11))
    vm.seal()
    a, b = vm.batch().calls
    assert a.after == b.after and a.worker == b.worker and a.token != b.token
    assert a.end < b.begin and len(vm.pointers) == 1


@pytest.mark.parametrize(
    "where", ["before-callback", "after-admission", "during-copy", "inflight-call"]
)
def test_one_way_seal_races_never_publish_false_complete_call(where):
    vm = VM()
    if where == "before-callback":
        vm.seal()
    elif where == "after-admission":

        def before(machine, address, operation):
            if address == vm.STATE + 32 and machine.get(vm.STATE + 32) == 0:
                vm.before_atomic = None
                vm.seal()

        vm.before_atomic = before
    elif where == "during-copy":

        def before(*_):
            vm.before_read = None
            vm.seal()

        vm.before_read = before
    vm.begin()
    if where == "inflight-call":
        vm.seal()
    assert vm.get(vm.STATE + 32) == 0
    if where in {"before-callback", "after-admission"}:
        assert vm.batch().calls == () and not vm.reads
    else:
        with pytest.raises(DiagnosticError):
            vm.batch()
    saved = vm.state, vm.records
    vm.end()
    assert (vm.state, vm.records) == saved
    assert vm.seal() == 0


@pytest.mark.parametrize(
    "mutation",
    [
        "phase",
        "clock",
        "duplicate-clock",
        "tail",
        "pointer-padding",
        "overlap",
        "status-type",
        "current",
    ],
)
def test_parser_rejects_corruption_or_lost_current_without_granting_any_authority(mutation):
    vm = VM()
    pair(vm)
    pair(vm)
    vm.seal()
    if mutation == "phase":
        vm.put(vm.RECORDS + 112, 1)
    elif mutation == "clock":
        vm.put(vm.RECORDS + 16, 0)
    elif mutation == "duplicate-clock":
        vm.put(vm.RECORDS + 128 + 24, 2)
    elif mutation == "tail":
        vm.put(vm.RECORDS + 256, 1)
    elif mutation == "pointer-padding":
        vm.put(vm.RECORDS + 48 + 20, 9, 4)
    elif mutation == "overlap":
        vm.put(vm.RECORDS + 24, 3)
        vm.put(vm.RECORDS + 128 + 16, 2)
    projection = vm.projection()
    if mutation == "status-type":
        projection["status"]["sealed"] = 1

    def current():
        return replace(vm.scope, source_revision=2) if mutation == "current" else vm.scope

    with pytest.raises(DiagnosticError):
        decode.decode(projection, vm.scope, current=current)


def test_bound_saturation_no_eviction_reset_or_rearm():
    vm = VM()
    for _ in range(w.LIMIT):
        pair(vm)
    original = vm.records
    vm.begin()
    assert vm.records == original and vm.get(vm.STATE + 48) != 0
    vm.seal()
    with pytest.raises(DiagnosticError):
        vm.batch()


def peer(vm):
    other = VM(vm.scope)
    other.mem, other.hash, other.storage = vm.mem, vm.hash, vm.storage
    for name in ("STACK", "CONTEXT", "KERNEL"):
        setattr(other, name, getattr(vm, name) + 0x10000)
    return other


def test_other_CPU_completes_while_first_entry_publication_is_pending_no_false_pair():
    vm = VM()
    other = peer(vm)

    def race(machine, address, operation):
        if address == vm.RECORDS + 112 and operation == 0xF1:
            vm.before_atomic = None
            pair(other, alloc(obj=0), alloc(obj=22), worker=ACTOR + 1)
            assert other.get(other.RECORDS + 112) == 0
            assert other.get(other.RECORDS + w.RECORD_BYTES + 112) == 2
            with pytest.raises(DiagnosticError):
                other.batch()

    vm.before_atomic = race
    pair(vm, alloc(obj=0), alloc(obj=11))
    vm.seal()
    a, b = vm.batch().calls
    assert (a.begin, b.begin, b.end, a.end) == (1, 2, 3, 4)
    assert (a.after[2], b.after[2]) == (11, 22) and not vm.hash


def test_racing_last_reservation_cannot_overwrite_last_peer_or_wrap_capacity():
    vm = VM()
    for _ in range(w.LIMIT - 1):
        pair(vm)
    before = vm.records[: -w.RECORD_BYTES]
    other = peer(vm)

    def race(machine, address, operation):
        if address == vm.STATE + 16 and operation == 1:
            vm.before_atomic = None
            pair(other, alloc(obj=0), alloc(obj=22), worker=ACTOR + 1)

    vm.before_atomic = race
    vm.begin()
    assert vm.records[: -w.RECORD_BYTES] == before
    assert vm.get(vm.RECORDS + (w.LIMIT - 1) * w.RECORD_BYTES + 80 + 8, 4) == 22
    assert vm.get(vm.STATE + 16) == w.LIMIT + 1
    assert vm.get(vm.STATE + 48) == 1 and vm.get(vm.STATE + 32) == 0
    vm.seal()
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize("loss", ["cgroup", "scope-stamp"])
def test_scope_change_after_scalar_read_never_publishes_a_complete_pair(loss):
    vm = VM()

    def changed(*_):
        vm.before_read = None
        if loss == "cgroup":
            vm.group += 1
        else:
            vm.put(vm.STATE + 64, 0)

    vm.before_read = changed
    vm.begin()
    assert vm.get(vm.RECORDS + 112) == 0 and not vm.hash
    assert vm.get(vm.STATE + 32) == 0 and vm.reads
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize("stage", ["before", "after"])
def test_current_reader_error_is_closed_not_a_leak_of_native_details(stage):
    vm = VM()
    pair(vm)
    vm.seal()
    calls = []

    def current():
        calls.append(1)
        if len(calls) == (1 if stage == "before" else 2):
            raise RuntimeError("TEST private kernel pointer and credentials")
        return vm.scope

    with pytest.raises(DiagnosticError, match="^rm-windows-current-reader$"):
        vm.batch(current=current)


@pytest.mark.parametrize("kind", list(w.OFFSETS))
def test_CFG_instruction_and_fixed_memory_bounds_no_unreachable_or_user_probe_helpers(kind):
    code = w.instructions(17, 18, 19, scope(), kind)
    assert len(code) // 8 < 512 and unreachable(code) == set()
    helpers = [imm for op, _, _, imm in struct.iter_unpack("=BBhi", code) if op == 0x85]
    assert set(helpers) == {1, 2 if kind == "call-entry" else 3, 14, 113, 123}
    assert w.OFFSETS == {"call-entry": 1488, "call-exit": 1492}
