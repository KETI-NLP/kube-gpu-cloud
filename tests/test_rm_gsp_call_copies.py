"""Synthetic CPU/kernel-memory model only: no live source or GPU authority."""

import struct
from dataclasses import asdict, replace

import pytest
from gpu_platform_agent import rm_dispatch_windows as native
from gpu_platform_agent import rm_gsp_call_copies as m
from gpu_platform_agent import rm_gsp_call_decode as decode
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_free_diagnostic import packet
from test_rm_dispatch_completion import alloc
from test_rm_dispatch_history import ACTOR
from test_rm_dispatch_windows import VM as NativeVM

TARGETS = (2**32, 2**33)


class VM(NativeVM):
    COPIES, PENDING, SOURCE, DEST = 0x30000000, 0x40000000, 0x50000000, 0x60000000

    def __init__(self):
        super().__init__()
        self.pending = {}
        self.extra_arrays = {}  # Optional fixed TEST map shapes; existing VM semantics unchanged.
        self.extra_hashes = {}  # Optional TEST-only (table,limit,size,base,counter) shapes.
        self.storage["next_pending"] = 0
        self.write(self.COPIES, bytes(m.LIMIT * m.RECORD_BYTES))

    @property
    def copies(self):
        return self.read(self.COPIES, m.LIMIT * m.RECORD_BYTES)

    def projection(self, before=None, after=None):
        return m.project(
            self.scope, before or self.state, self.records, self.copies, after or self.state
        )

    def batch(self, **kw):
        return decode.decode(
            self.projection(), self.scope, current=kw.get("current", lambda: self.scope)
        )

    def allowed(self, address, size, context=False):
        return (
            super().allowed(address, size, context)
            or self.COPIES <= address <= self.COPIES + m.LIMIT * m.RECORD_BYTES - size
            or any(
                base <= address <= base + m.PENDING_BYTES - size for base in self.pending.values()
            )
            or any(
                base <= address <= base + stride * count - size
                for base, stride, count in self.extra_arrays.values()
            )
            or any(
                address0 <= address <= address0 + shape[2] - size
                for shape in self.extra_hashes.values()
                for address0 in shape[0].values()
            )
        )

    def copy(
        self,
        kind,
        *,
        worker=ACTOR,
        direction="tx",
        raw=None,
        page=0,
        length=4096,
        source=None,
        destination=None,
        lr=None,
        result=None,
    ):
        source = self.SOURCE if source is None else source
        destination = self.DEST if destination is None else destination
        data = packet(direction) if raw is None else raw
        self.write(self.CONTEXT, bytes(272))
        self.write(source if kind == "entry" else destination, data)
        values = {
            0: destination if result is None else result,
            1: source,
            2: length,
            19: page,
            30: lr
            if lr is not None
            else TARGETS[direction == "rx"] + (120 if direction == "rx" else 296),
        }
        for index, value in values.items():
            self.put(self.CONTEXT + index * 8, value)
        return self.run(
            m.instructions(17, 18, 19, 20, 21, self.scope, TARGETS, "copy-" + kind), worker
        )

    def run(self, code, worker):
        regs, pc, steps, mask = [0] * 11, 0, 0, 2**64 - 1
        regs[1], regs[10] = self.CONTEXT, self.STACK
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
            elif op == 0x27:
                regs[dst] = (regs[dst] * imm) & mask
            elif op == 0x57:
                regs[dst] &= imm & mask
            elif op == 0x47:
                regs[dst] |= imm & mask
            elif op in (0x61, 0x79):
                size = 4 if op == 0x61 else 8
                assert self.allowed(regs[src] + off, size, True)
                regs[dst] = self.get(regs[src] + off, size)
            elif op in (0x62, 0x63, 0x7A, 0x7B):
                size = 4 if op in (0x62, 0x63) else 8
                assert self.allowed(regs[dst] + off, size)
                self.put(regs[dst] + off, regs[src] if op in (0x63, 0x7B) else imm, size)
            elif op == 0xDB:
                addr = regs[dst] + off
                assert self.allowed(addr, 8)
                if self.before_atomic:
                    self.before_atomic(self, addr, imm)
                previous = self.get(addr)
                if imm == 0xF1:
                    if previous == regs[0]:
                        self.put(addr, regs[src])
                    regs[0] = previous
                elif imm == 1:
                    self.put(addr, previous + regs[src])
                    regs[src] = previous
                elif imm == 0x40:
                    self.put(addr, previous | regs[src])
                else:
                    assert imm == 0
                    self.put(addr, previous + regs[src])
            elif op in (0x05, 0x15, 0x55, 0x5D, 0x35, 0x1D, 0xAD, 0x25, 0x3D):
                jump = (
                    op == 0x05
                    or op == 0x15
                    and regs[dst] == (imm & (2**64 - 1))
                    or op == 0x55
                    and regs[dst] != (imm & (2**64 - 1))
                    or op == 0x5D
                    and regs[dst] != regs[src]
                    or op == 0x35
                    and regs[dst] >= imm
                    or op == 0x1D
                    and regs[dst] == regs[src]
                    or op == 0xAD
                    and regs[dst] < regs[src]
                    or op == 0x25
                    and regs[dst] > imm
                    or op == 0x3D
                    and regs[dst] >= regs[src]
                )
                if jump:
                    pc += off
                    assert 0 <= pc < len(code) // 8
            elif op == 0x85:
                self.helpers.append(imm)
                if self.before_helper:
                    self.before_helper(self, imm, regs)
                if imm == 1:
                    fd, key = (
                        regs[1],
                        self.get(
                            regs[2],
                            4 if regs[1] in (17, 18, 20) or regs[1] in self.extra_arrays else 8,
                        ),
                    )
                    if fd in self.extra_arrays:
                        base, stride, count = self.extra_arrays[fd]
                        assert key < count
                        value = base + key * stride
                    elif fd == 17:
                        assert key == 0
                        value = 0 if self.missing_state else self.STATE
                    elif fd == 18:
                        assert key < native.LIMIT
                        value = (
                            0 if self.missing_records else self.RECORDS + key * native.RECORD_BYTES
                        )
                    elif fd == 20:
                        assert key < m.LIMIT
                        value = self.COPIES + key * m.RECORD_BYTES
                    elif fd in self.extra_hashes:
                        value = self.extra_hashes[fd][0].get(key, 0)
                    else:
                        assert fd in (19, 21)
                        value = (self.hash if fd == 19 else self.pending).get(key, 0)
                elif imm in (2, 3):
                    fd, key = regs[1], self.get(regs[2])
                    assert fd in (19, 21) or fd in self.extra_hashes
                    table, limit, size, base, counter = (
                        (self.hash, native.LIMIT, native.ACTIVE_BYTES, self.ACTIVE, "next_active")
                        if fd == 19
                        else (self.pending, m.LIMIT, m.PENDING_BYTES, self.PENDING, "next_pending")
                    )
                    if fd in self.extra_hashes:
                        table, limit, size, base, counter = self.extra_hashes[fd]
                    if imm == 2:
                        assert regs[4] == 1
                        value = (
                            -12
                            if self.insert_failure
                            else -17
                            if key in table
                            else -7
                            if len(table) >= limit
                            else 0
                        )
                        if value == 0:
                            self.storage[counter] += 1
                            address = base + self.storage[counter] * size
                            self.write(address, self.read(regs[3], size))
                            table[key] = address
                    else:
                        value = -2 if self.delete_failure or key not in table else 0
                        if value == 0:
                            table.pop(key)
                elif imm == 123:
                    assert regs[1] == self.scope.level
                    value = self.group
                elif imm == 14:
                    value = worker
                else:
                    assert imm == 113
                    address, size = regs[3], regs[2]
                    assert self.STACK - 128 <= regs[1] <= self.STACK - size
                    if address >= self.SOURCE:
                        assert size in (16, 32, 80, 96, 112)
                    self.reads.append((address, size))
                    if self.before_read:
                        self.before_read(self, address, size)
                    value = -14 if self.read_failure else 0
                    if value == 0:
                        self.write(regs[1], self.read(address, size))
                regs[0], regs[1:6] = value & mask, [0] * 5
            else:
                assert op == 0x95
                return regs[0]
        pytest.fail("no joint exit")


def observed(vm=None, **kw):
    vm = vm or VM()
    vm.begin(alloc(obj=0))
    vm.copy("entry", **kw)
    vm.copy("return", **kw)
    vm.end(alloc(obj=22))
    assert vm.seal() == 1
    return vm


@pytest.mark.parametrize("direction", ["tx", "rx"])
def test_actual_active_map_stamp_within_original_native_call_not_authority(direction):
    vm = observed(direction=direction)
    batch = vm.batch()
    call, copy = batch.calls[0], batch.copies[0]
    assert (call.begin, copy.begin, copy.end, call.end) == (1, 2, 3, 4)
    assert copy.invocation == call.token and copy.worker == call.worker == ACTOR
    assert copy.inside_original_call and copy.supported_prefix and copy.direction == direction
    assert copy.entry == copy.copied == packet(direction) and copy.function == 10
    assert not vm.hash and not vm.pending
    assert all(
        value is False
        for name, value in asdict(batch).items()
        if name not in {"calls", "copies", "unmatched", "opaque", "unsupported"}
    )


def test_two_workers_same_process_interleave_no_handle_time_or_completion_join():
    vm = VM()
    a, b = ACTOR, ACTOR + 1
    vm.begin(worker=a)
    vm.copy("entry", worker=a)
    vm.begin(worker=b)
    vm.copy("entry", worker=b)
    vm.copy("return", worker=b)
    vm.end(worker=b)
    vm.copy("return", worker=a)
    vm.end(worker=a)
    assert vm.seal() == 1
    batch = vm.batch()
    assert [(c.worker, c.invocation[1]) for c in batch.copies] == [(a, 1), (b, 2)]
    assert [(c.begin, c.end) for c in batch.copies] == [(2, 7), (4, 5)]


def test_unmatched_async_response_is_retained_not_guessed_into_other_thread():
    vm = VM()
    vm.begin()
    vm.copy("entry", worker=ACTOR + 1, direction="rx")
    vm.copy("return", worker=ACTOR + 1, direction="rx")
    vm.end()
    vm.seal()
    batch = vm.batch()
    assert batch.unmatched == (batch.copies[0].token,)
    assert batch.copies[0].invocation is None and not batch.copies[0].inside_original_call


@pytest.mark.parametrize(
    "field,value",
    [("function", 9), ("gfid", 1), ("count", 2), ("version", 0), ("signature", 0), ("length", 49)],
)
def test_opaque_frame_kept_as_header_only(field, value):
    vm = observed(raw=packet(**{field: value}))
    batch = vm.batch()
    assert batch.opaque == (batch.copies[0].token,)
    assert batch.copies[0].prefix_bytes == 80 and not batch.copies[0].supported_prefix
    assert [(address, size) for address, size in vm.reads if address >= vm.SOURCE] == [
        (vm.SOURCE, 80),
        (vm.DEST, 80),
    ]


@pytest.mark.parametrize(
    "kw",
    [
        dict(page=1),
        dict(length=4095),
        dict(source=0),
        dict(source=VM.SOURCE + 1),
        dict(destination=VM.DEST + 1),
        dict(destination=VM.SOURCE),
    ],
)
def test_unsupported_context_explicit_no_payload_read(kw):
    vm = observed(**kw)
    batch = vm.batch()
    assert batch.unsupported == (batch.copies[0].token,)
    assert batch.copies[0].prefix_bytes == 0 and not batch.copies[0].supported_prefix
    assert not [(address, size) for address, size in vm.reads if address >= vm.SOURCE]


@pytest.mark.parametrize("length", [64, 4048])
def test_allocation_fixed_prefix_does_not_read_parameter_arrays(length):
    raw = packet(function=103, length=length) + bytes(16)
    vm = observed(raw=raw)
    assert vm.batch().copies[0].entry == raw
    assert [(address, size) for address, size in vm.reads if address >= vm.SOURCE] == [
        (vm.SOURCE, 80),
        (vm.SOURCE + 80, 32),
        (vm.DEST, 112),
    ]


@pytest.mark.parametrize("length", [0, 63, 4049, 2**32 - 1])
def test_unsupported_alloc_length_not_read_as_parameter_prefix(length):
    vm = observed(raw=packet(function=103, length=length))
    assert vm.batch().opaque and vm.batch().copies[0].prefix_bytes == 80


def test_nested_copy_depth_preserves_outer_and_ignores_inner_lr():
    vm = VM()
    vm.begin()
    vm.copy("entry")
    vm.copy("entry", lr=0)
    vm.copy("return", lr=0)
    vm.copy("return")
    vm.end()
    vm.seal()
    assert len(vm.batch().copies) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "missing-return",
        "wrong-worker",
        "lost-binding",
        "changed-binding",
        "changed-return",
        "changed-copy",
        "insert",
        "delete",
        "read",
        "nested-overflow",
        "full",
        "scope-loss",
    ],
)
def test_failure_gap_no_partial_promotion_and_bounded_cleanup(fault):
    vm = VM()
    vm.begin()
    if fault == "insert":
        vm.insert_failure = True
    if fault == "full":
        vm.put(vm.STATE + 96, m.LIMIT)
    if fault == "read":
        vm.read_failure = True
    vm.copy("entry")
    vm.insert_failure = vm.read_failure = False
    if fault == "lost-binding":
        vm.hash.pop(ACTOR)
    if fault == "changed-binding":
        vm.put(vm.hash[ACTOR], 77)
    if fault == "nested-overflow":
        for _ in range(9):
            vm.copy("entry", lr=0)
    if fault == "delete":
        vm.delete_failure = True
    if fault == "scope-loss":
        vm.group += 1
    if fault != "missing-return":
        vm.copy(
            "return",
            worker=ACTOR + 1 if fault == "wrong-worker" else ACTOR,
            result=17 if fault == "changed-return" else None,
            raw=packet(sequence=100) if fault == "changed-copy" else None,
        )
    vm.delete_failure = False
    vm.end()
    vm.seal()
    with pytest.raises(DiagnosticError):
        vm.batch()
    assert vm.get(vm.STATE + 32) == 0
    if fault in {"changed-return", "changed-copy", "changed-binding", "lost-binding"}:
        assert vm.get(vm.COPIES + 272) == 2 and vm.copies[160:256] != bytes(96)


@pytest.mark.parametrize("offset", [8, 16, 24, 32, 40, 48, 56, 96, 104, 112, 120, 128, 136])
def test_any_unreconciled_header_field_closed(offset):
    vm = observed()
    vm.put(vm.STATE + offset, vm.get(vm.STATE + offset) + 1)
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize(
    "offset,value,size",
    [
        (0, 2, 8),
        (8, 2, 8),
        (16, ACTOR + 1, 8),
        (24, 1, 8),
        (32, 4, 8),
        (40, 95, 4),
        (44, 3, 4),
        (44, 17, 4),
        (44, 65, 4),
        (48, 1, 1),
        (160, 1, 1),
        (272, 1, 8),
        (280, 1, 8),
        (288, 1, 8),
    ],
)
def test_copy_raw_corruption_or_unused_slot_closed(offset, value, size):
    vm = observed()
    vm.put(vm.COPIES + offset, value, size)
    with pytest.raises(DiagnosticError):
        vm.batch()


def test_no_post_read_current_loss_or_old_mode_masquerade():
    vm = observed()
    calls = []

    def current():
        calls.append(1)
        return vm.scope if len(calls) == 1 else replace(vm.scope, revision=vm.scope.revision + 1)

    with pytest.raises(DiagnosticError):
        vm.batch(current=current)
    projection = vm.projection()
    projection["mode"] = native.MODE
    with pytest.raises(DiagnosticError):
        decode.decode(projection, vm.scope, current=lambda: vm.scope)


def test_capacity_exact_no_eviction_and_extra_event_closed_before_payload_read():
    vm = VM()
    vm.begin()
    for _ in range(m.LIMIT):
        vm.copy("entry")
        vm.copy("return")
    vm.end()
    vm.seal()
    assert len(vm.batch().copies) == m.LIMIT
    old = vm.copies
    vm.put(vm.STATE + 8, 1)  # TEST illegal rearm, producer still cannot overwrite
    reads = len(vm.reads)
    vm.copy("entry")
    assert vm.copies == old and len(vm.reads) == reads and vm.get(vm.STATE + 48)


def test_seal_between_read_and_publish_keeps_partial_raw_but_gap():
    vm = VM()
    vm.begin()

    def race(current, address, size):
        if address == vm.SOURCE:
            current.put(current.STATE + 8, 2)

    vm.before_read = race
    vm.copy("entry")
    assert vm.get(vm.STATE + 96) == 1 and vm.get(vm.STATE + 104) == 0
    assert vm.get(vm.STATE + 32) == 0
    with pytest.raises(DiagnosticError):
        vm.batch()


@pytest.mark.parametrize("kind", ["copy-entry", "copy-return"])
def test_fixed_emitter_all_instructions_reachable_bounded_and_no_user_memory_helper(kind):
    from test_gsp_program_cfg import unreachable

    code = m.instructions(17, 18, 19, 20, 21, VM().scope, TARGETS, kind)
    assert len(code) // 8 < 512 and not unreachable(code)
    helpers = {imm for op, _, _, imm in struct.iter_unpack("=BBhi", code) if op == 0x85}
    assert helpers <= {1, 2, 3, 14, 113, 123} and 112 not in helpers


@pytest.mark.parametrize("at", [0, 8, 16, 24, 44, 76])
def test_encrypted_or_foreign_queue_header_remains_opaque(at):
    data = bytearray(packet())
    data[at] = 1
    vm = observed(raw=bytes(data))
    assert vm.batch().opaque and vm.batch().copies[0].prefix_bytes == 80


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "extra",
        "frames-list",
        "short",
        "status-bool",
        "status-extra",
        "drift",
        "current-reader",
    ],
)
def test_closed_projection_contract_cannot_masquerade_as_authenticated_mode(fault):
    vm = observed()
    projection = vm.projection()

    def current():
        if fault == "current-reader":
            raise OSError("TEST unavailable original scope")
        return vm.scope

    if fault == "mode":
        projection["mode"] = native.MODE
    elif fault == "extra":
        projection["authority"] = True
    elif fault == "frames-list":
        projection["frames"] = list(projection["frames"])
    elif fault == "short":
        projection["frames"] = (b"", *projection["frames"][1:])
    elif fault == "status-bool":
        projection["status"]["stable"] = 1
    elif fault == "status-extra":
        projection["status"]["authority"] = False
    elif fault == "drift":
        projection["status"]["stable"] = False
    with pytest.raises(DiagnosticError):
        decode.decode(projection, vm.scope, current=current)
