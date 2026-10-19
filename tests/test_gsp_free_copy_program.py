"""CPU interpreter of emitted BPF, synthetic memory only; no verifier/hook/GPU proof."""

import dataclasses
import struct

import pytest
from gpu_platform_agent import gsp_free_copy_program as m
from gpu_platform_agent import gsp_free_diagnostic as diagnostic
from test_gsp_free_diagnostic import binding, packet


def seed(**changes):
    value = m.Seed(
        binding(),
        17,
        41 << 32 | 42,
        0x1000000,
        0x2000000,
    )
    return dataclasses.replace(value, **changes)


class VM:
    STATE, CONTEXT, STACK = 0x2000, 0x4000, 0x1000

    def __init__(self, selected=None, *, program_module=m, **addresses):
        self.module = program_module
        self.seed = selected or seed()
        self.ancestor_group = getattr(self.seed, "group_id", 0)
        self.tx_page = addresses.get("tx_page", 0x3000000)
        self.rx_page = addresses.get("rx_page", 0x4000000)
        self.workspace = addresses.get("workspace", 0x5000000)
        self.mem = {}
        self.reads, self.helpers, self.atomics = [], [], []
        self.read_failure = self.missing_map = False
        self.before_read = self.before_cas = None
        self.write(self.STATE, self.module.initial_state(self.seed))
        self.set_state(8, 1)  # TEST-only explicit arm, not a qualified loader/authority

    def write(self, address, data):
        for index, byte in enumerate(data):
            self.mem[address + index] = byte

    def put(self, address, value, size=8):
        self.write(address, (value & (2 ** (size * 8) - 1)).to_bytes(size, "little"))

    def read(self, address, size):
        return bytes(self.mem[address + index] for index in range(size))

    def get(self, address, size=8):
        return int.from_bytes(self.read(address, size), "little")

    def state(self, offset):
        return self.get(self.STATE + offset)

    def set_state(self, offset, value):
        self.put(self.STATE + offset, value)

    @property
    def raw(self):
        return self.read(self.STATE, self.module.STATE_BYTES)

    def snapshot(self, **kwargs):
        return self.module.decode_snapshot(
            self.seed, self.raw, current=kwargs.get("current", lambda: self.seed.binding)
        )

    def event(
        self,
        kind,
        direction="tx",
        *,
        owner=None,
        lr=None,
        source=None,
        destination=None,
        length=4096,
        element_index=0,
        raw=None,
        copy_head=True,
        result=None,
    ):
        m = self.module
        s = self.seed
        src = (
            source
            if source is not None
            else (self.workspace if direction == "tx" else self.rx_page)
        )
        dst = (
            destination
            if destination is not None
            else (self.tx_page if direction == "tx" else self.workspace)
        )
        call_lr = (
            lr
            if lr is not None
            else (s.send_function + 296 if direction == "tx" else s.receive_function + 120)
        )
        data = packet(direction) if raw is None else raw
        self.write(self.CONTEXT, bytes(272))
        if kind == "entry":
            self.write(src, data)
        elif copy_head:
            # Synthetic actor copies the relevant envelope, not a real 4096-byte
            # kernel operation. The BPF program itself can only read <=96 bytes.
            self.write(dst, data)
        self.put(self.CONTEXT, dst if kind == "entry" or result is None else result)
        self.put(self.CONTEXT + 8, src)
        self.put(self.CONTEXT + 16, length)
        self.put(self.CONTEXT + 240, call_lr)
        self.put(self.CONTEXT + m.ELEMENT_INDEX_OFFSET, element_index)
        code = m.instructions(17, s, kind)
        registers = [0] * 11
        registers[1], registers[10] = self.CONTEXT, self.STACK
        mask = 2**64 - 1
        pc, steps = 0, 0
        while pc < len(code) // 8:
            steps += 1
            assert steps < 512
            op, bits, off, imm = struct.unpack_from("=BBhi", code, pc * 8)
            dst_reg, src_reg = bits & 15, bits >> 4
            pc += 1
            if op == 0x18:
                high_op, high_bits, high_off, high = struct.unpack_from("=BBhi", code, pc * 8)
                assert (high_op, high_off) == (0, 0)
                assert high_bits == 0
                registers[dst_reg] = (high & 0xFFFFFFFF) << 32 | imm & 0xFFFFFFFF
                pc += 1
            elif op == 0xBF:
                registers[dst_reg] = registers[src_reg]
            elif op == 0xB7:
                registers[dst_reg] = imm & mask
            elif op == 0x07:
                registers[dst_reg] = (registers[dst_reg] + imm) & mask
            elif op == 0x57:
                registers[dst_reg] &= imm & mask
            elif op in (0x62, 0x63, 0x7A, 0x7B):
                address = registers[dst_reg] + off
                size = 4 if op in (0x62, 0x63) else 8
                assert (
                    self.STATE <= address <= self.STATE + m.STATE_BYTES - size
                    or self.STACK - 512 <= address <= self.STACK - size
                )
                self.put(address, registers[src_reg] if op in (0x63, 0x7B) else imm, size)
            elif op in (0x61, 0x79):
                address = registers[src_reg] + off
                size = 4 if op == 0x61 else 8
                assert (
                    self.STATE <= address <= self.STATE + m.STATE_BYTES - size
                    or self.STACK - 512 <= address <= self.STACK - size
                    or self.CONTEXT <= address <= self.CONTEXT + 272 - size
                )
                registers[dst_reg] = self.get(address, size)
            elif op == 0xDB:
                address = registers[dst_reg] + off
                assert registers[dst_reg] == self.STATE and off in (16, 48)
                if imm == 0xF1:
                    if self.before_cas:
                        self.before_cas(self, address)
                    old = self.get(address)
                    if old == registers[0]:
                        self.put(address, registers[src_reg])
                    registers[0] = old
                else:
                    assert imm == 0x40 and off == 48
                    old = self.get(address)
                    self.put(address, old | registers[src_reg])
                self.atomics.append((off, imm, old))
            elif op in (0x05, 0x15, 0x55, 0x5D, 0x1D, 0x35):
                jump = (
                    op == 0x05
                    or op == 0x15
                    and registers[dst_reg] == imm
                    or op == 0x55
                    and registers[dst_reg] != imm
                    or op == 0x5D
                    and registers[dst_reg] != registers[src_reg]
                    or op == 0x1D
                    and registers[dst_reg] == registers[src_reg]
                    or op == 0x35
                    and registers[dst_reg] >= imm
                )
                if jump:
                    pc += off
                    assert 0 <= pc < len(code) // 8
            elif op == 0x85:
                self.helpers.append(imm)
                if imm == 14:
                    value = s.owner if owner is None else owner
                elif imm == 1:
                    assert registers[1] == 17 and self.get(registers[2], 4) == 0
                    value = 0 if self.missing_map else self.STATE
                elif imm == 123:
                    assert registers[1] == s.level
                    value = self.ancestor_group
                else:
                    assert imm == 113
                    size, address = registers[2], registers[3]
                    assert size in {4, 16, 48, 60, 96, 112} | {
                        amount for _, amount in getattr(m, "ENTRY_READS", ())
                    }
                    assert (address, size) in (
                        tuple(
                            (src + off, amount)
                            for off, amount in getattr(
                                m, "ENTRY_READS", ((60, 4), (80, 16), (0, 60), (64, 16))
                            )
                        )
                        if kind == "entry"
                        else ((dst, getattr(m, "PREFIX_BYTES", 96)),)
                    )
                    assert self.STACK - 128 <= registers[1] <= self.STACK - size
                    self.reads.append((address, size))
                    if self.before_read:
                        self.before_read(self, address, size)
                    value = -14 if self.read_failure else 0
                    if value == 0:
                        self.write(registers[1], self.read(address, size))
                registers[0] = value & mask
                registers[1:6] = [0] * 5  # UAPI helper caller-saved clobbers
            elif op == 0x95:
                assert registers[0] == 0
                return
            else:
                raise AssertionError(f"unsupported synthetic opcode {op}")
        raise AssertionError("missing native-program exit")

    def tx(self):
        self.event("entry")
        self.event("return")

    def pair(self):
        self.tx()
        self.event("entry", "rx")
        self.event("return", "rx")


def test_exact_synthetic_pair_feeds_existing_decoder_without_raw_or_authority():
    vm = VM()
    vm.pair()
    assert [size for _, size in vm.reads] == [4, 16, 60, 16, 96] * 2
    assert vm.state(16) == 4 and vm.state(24) == vm.state(56) == vm.state(48) == 0
    assert vm.raw[192:288] == packet() and vm.raw[288:384] == packet("rx")
    result = vm.snapshot()
    assert result.phase == "captured-copies" and result.response.rpc_result == 0
    assert not result.identity_authenticated and not result.queue_currentness_verified
    assert result.frames == (packet(), packet("rx"))
    assert result.physical_authority is result.accounting_eligible is False
    assert "raw" not in dataclasses.asdict(result) and "0x" not in repr(vm.seed)


@pytest.mark.parametrize("owner", [41 << 32 | 41, 42 << 32 | 42, 42 << 32 | 41])
@pytest.mark.parametrize("kind", ["entry", "return"])
def test_other_thread_unrelated_caller_never_reads_kernel_memory(owner, kind):
    vm = VM()
    before = vm.raw
    vm.event(kind, owner=owner, lr=0x6000000)
    assert vm.raw == before and not vm.reads and vm.helpers == [14, 1]


@pytest.mark.parametrize(
    "lr", [0x1000000 + 504, 0x1000000 + 292, 0x2000000 + 116, 0x1000000 + 32, 0]
)
def test_call_pc_cc_aad_or_unrelated_caller_not_return_lr(lr):
    vm = VM()
    vm.event("entry", lr=lr)
    assert not vm.reads and vm.state(16) == 0
    vm.event("return", destination=0x6000000, copy_head=False)
    assert vm.state(24) == 0 and vm.state(48) == 0


@pytest.mark.parametrize("direction", ["tx", "rx"])
@pytest.mark.parametrize("change", ["client", "parent", "object"])
def test_nonowned_target_reads_only_function4_target16_and_publishes_nothing(direction, change):
    vm = VM()
    if direction == "rx":
        vm.tx()
    before = vm.raw[96:]
    start = len(vm.reads)
    raw = packet(direction, **{change: 123})
    vm.event("entry", direction, raw=raw)
    vm.event("return", direction, raw=raw)
    assert vm.raw[96:] == before and vm.state(48) == 0
    assert [size for _, size in vm.reads[start:]] == [4, 16]
    assert vm.state(24) == 0


@pytest.mark.parametrize("direction", ["tx", "rx"])
@pytest.mark.parametrize("argument", ["source", "destination", "length"])
def test_bad_alignment_workspace_or_size_not_read(direction, argument):
    vm = VM()
    if direction == "rx":
        vm.tx()
    start = len(vm.reads)
    vm.event("entry", direction, **{argument: 4095 if argument == "length" else 0x6000001})
    assert len(vm.reads) == start


@pytest.mark.parametrize(
    "word,value",
    [
        ("count", 0),
        ("count", 2),
        ("version", 0),
        ("signature", 0),
        ("length", 0xFFFFFFFF),
        ("gfid", 1),
    ],
)
def test_owned_protocol_mismatch_is_sticky_gap_before_retention(word, value):
    vm = VM()
    vm.event("entry", raw=packet(**{word: value}))
    assert vm.state(48) == 1 and vm.raw[96:] == bytes(304)
    before = vm.raw
    vm.event("return")
    vm.event("entry")
    assert vm.raw == before
    with pytest.raises(diagnostic.DiagnosticError, match="native-incomplete-or-gap"):
        vm.snapshot()


def test_filtered_nested_return_cannot_complete_outer_selected_copy():
    vm = VM()
    vm.event("entry")
    vm.event("entry", lr=0x6000000, source=0x7000000, destination=0x8000000)
    vm.event("return", result=0x8000000, copy_head=False)
    assert vm.state(16) == 1 and vm.state(24) == 1 and vm.state(56) == vm.seed.owner + 1
    vm.event("return")
    assert vm.state(16) == 2 and vm.state(24) == vm.state(56) == 0


def test_unselected_outer_lifetime_is_not_a_condition_for_the_target_pair():
    vm = VM()
    vm.event("entry", lr=0x6000000, source=0x7000000, destination=0x8000000)
    vm.tx()
    assert vm.state(24) == 0 and vm.state(16) == 2
    vm.event("entry", "rx")
    vm.event("return", "rx")
    assert not vm.snapshot().physical_authority
    vm.event("return", result=0x8000000, copy_head=False)
    assert vm.snapshot().phase == "captured-copies"


@pytest.mark.parametrize("direction", ["tx", "rx"])
def test_recursive_selected_caller_is_ambiguous_not_another_frame(direction):
    vm = VM()
    vm.event("entry")
    vm.event("entry", direction)
    assert vm.state(48) == 1 and vm.raw[192:384] == bytes(192)


def test_depth_bound_and_missing_nested_return_fail_closed():
    vm = VM()
    vm.event("entry")
    for _ in range(m.MAX_DEPTH):
        vm.event("entry", lr=0x6000000, source=0x7000000, destination=0x8000000)
    assert vm.state(48) == 1
    with pytest.raises(diagnostic.DiagnosticError):
        vm.snapshot()


@pytest.mark.parametrize("direction", ["tx", "rx"])
def test_missing_selected_return_or_restarted_map_cannot_complete(direction):
    vm = VM()
    if direction == "rx":
        vm.tx()
    vm.event("entry", direction)
    with pytest.raises(diagnostic.DiagnosticError):
        vm.snapshot()
    restarted = VM()
    restarted.event("return", direction)
    assert restarted.state(16) == 0
    with pytest.raises(diagnostic.DiagnosticError):
        restarted.snapshot()


@pytest.mark.parametrize("fault", ["read-entry", "read-return", "wrong-return", "changed-byte"])
def test_failed_read_or_partial_changed_copy_is_not_a_success(fault):
    vm = VM()
    vm.read_failure = fault == "read-entry"
    vm.event("entry")
    vm.read_failure = fault == "read-return"
    raw = bytearray(packet())
    raw[95] ^= 1
    vm.event(
        "return",
        result=0 if fault == "wrong-return" else None,
        raw=bytes(raw) if fault == "changed-byte" else None,
    )
    assert vm.state(48) == 1 and vm.raw[192:384] == bytes(192)


@pytest.mark.parametrize("offset,value", [(0, 18), (8, 0), (64, 0)])
@pytest.mark.parametrize("when", ["before-entry", "after-target-read", "after-return-read"])
def test_epoch_source_stamp_or_revoke_prevents_publication(offset, value, when):
    vm = VM()
    if when == "before-entry":
        vm.set_state(offset, value)
    else:

        def raced(instance, _address, size):
            if size == (16 if when == "after-target-read" else 96):
                instance.set_state(offset, value)

        vm.before_read = raced
    vm.event("entry")
    vm.event("return")
    with pytest.raises(diagnostic.DiagnosticError):
        vm.snapshot()
    assert vm.raw[192:384] == bytes(192)


@pytest.mark.parametrize("boundary", ["entry", "return"])
def test_phase_CAS_competitor_cannot_publish_a_second_copy(boundary):
    vm = VM()
    if boundary == "return":
        vm.event("entry")
    vm.before_cas = lambda instance, _address: instance.set_state(16, 7)
    vm.event(boundary)
    assert vm.state(48) == 1
    with pytest.raises(diagnostic.DiagnosticError):
        vm.snapshot()


def test_duplicate_driver_copy_is_not_transport_retransmission():
    vm = VM()
    vm.tx()
    vm.event("entry")
    assert vm.state(48) == 1


def test_checksum_and_result_still_require_existing_decoder():
    vm = VM()
    vm.tx()
    raw = bytearray(packet("rx"))
    raw[32] ^= 1  # C-style copy can finish; unchanged decoder rejects checksum.
    vm.event("entry", "rx", raw=bytes(raw))
    vm.event("return", "rx", raw=bytes(raw))
    assert vm.state(16) == 4
    with pytest.raises(diagnostic.DiagnosticError, match="checksum"):
        vm.snapshot()


@pytest.mark.parametrize(
    "field",
    ["source_revision", "process_birth", "client_generation", "object_generation", "execution_uid"],
)
def test_current_revalidation_after_capture_not_replaced_by_map_stamp(field):
    vm = VM()
    vm.pair()
    old = getattr(vm.seed.binding, field)
    changed = dataclasses.replace(
        vm.seed.binding, **{field: binding().source_uid if field == "execution_uid" else old + 1}
    )
    with pytest.raises(diagnostic.DiagnosticError, match="current-binding"):
        vm.snapshot(current=lambda: changed)


@pytest.mark.parametrize(
    "field,value",
    [
        ("owner", True),
        ("epoch", 0),
        ("owner", 41 << 32),
        ("send_function", 2**64 - 4),
        ("send_function", 0x2000000),
        ("receive_function", True),
        ("epoch", 2**64),
    ],
)
def test_seed_shape_bounds_and_private_repr(field, value):
    with pytest.raises(diagnostic.DiagnosticError):
        seed(**{field: value})


def test_fake_high64_addresses_are_not_truncated_to_u32():
    s = seed(
        send_function=0xFFFF800001000000,
        receive_function=0xFFFF800002000000,
    )
    vm = VM(s, tx_page=0xFFFF000003000000, rx_page=0xFFFF000004000000, workspace=0xFFFF000005000000)
    vm.pair()
    assert vm.snapshot().phase == "captured-copies"


@pytest.mark.parametrize("kind", ["entry", "return"])
def test_closed_program_has_no_output_map_write_helpers_or_kernel_walk(kind):
    code = m.instructions(17, seed(), kind)
    assert len(code) // 8 < 512
    helpers = {
        struct.unpack_from("=BBhi", code, offset)[3]
        for offset in range(0, len(code), 8)
        if code[offset] == 0x85
    }
    assert helpers <= {1, 14, 113}  # no trace_printk/perf/ring output, user write or map replace
    assert not hasattr(m, "main") and not hasattr(m, "probe")


@pytest.mark.parametrize("size", [4, 16, 60, 96])
def test_each_exact_read_failure_rejects_without_a_complete_record(size):
    vm = VM()

    def failed(instance, _address, amount):
        if amount == size:
            instance.read_failure = True

    vm.before_read = failed
    vm.tx()
    assert vm.state(48) == 1
    assert vm.raw[192:384] == bytes(192)


@pytest.mark.parametrize("result", [1, 0xFF100002, 0xFFFFFFFF])
def test_firmware_result_is_not_rewritten_by_capture_program(result):
    vm = VM()
    vm.tx()
    raw = packet("rx", result=result)
    vm.event("entry", "rx", raw=raw)
    vm.event("return", "rx", raw=raw)
    assert vm.state(16) == 4
    if result == 0xFFFFFFFF:
        with pytest.raises(diagnostic.DiagnosticError, match="response-pending"):
            vm.snapshot()
    else:
        state = vm.snapshot()
        assert state.response.rpc_result == result and not state.physical_authority


def test_missing_map_and_stale_epoch_never_fall_back_or_adopt_first_packet():
    vm = VM()
    vm.missing_map = True
    before = vm.raw
    vm.pair()
    assert vm.raw == before and not vm.reads
    stale = VM()
    stale.set_state(0, stale.seed.epoch + 1)
    before = stale.raw
    stale.pair()
    assert stale.raw == before and not stale.reads


@pytest.mark.parametrize("change", ["owner", "epoch", "send_function", "receive_function"])
def test_old_map_cannot_be_read_as_a_new_capture_generation(change):
    vm = VM()
    vm.pair()
    value = getattr(vm.seed, change)
    step = 4 if "function" in change else 1
    replacement = dataclasses.replace(vm.seed, **{change: value + step})
    with pytest.raises(diagnostic.DiagnosticError, match="native-incomplete-or-gap"):
        m.decode_snapshot(replacement, vm.raw, current=lambda: replacement.binding)


@pytest.mark.parametrize(
    "fd,kind", [(True, "entry"), (-1, "entry"), (2**31, "return"), (17, "unapproved-function")]
)
def test_generator_argument_surface_closed(fd, kind):
    with pytest.raises(diagnostic.DiagnosticError):
        m.instructions(fd, seed(), kind)


def test_lost_nested_return_cannot_be_repaired_by_the_outer_or_next_copy():
    vm = VM()
    vm.event("entry")
    vm.event("entry", lr=0x6000000, source=0x7000000, destination=0x8000000)
    vm.event("return")  # nested return was lost; this is the real outer return
    assert vm.state(16) == 1 and vm.state(24) == 1
    with pytest.raises(diagnostic.DiagnosticError):
        vm.snapshot()
    vm.event("entry", "rx")
    assert vm.state(48) == 1


def test_foreign_return_cannot_steal_pending_selected_frame():
    vm = VM()
    vm.event("entry")
    before = vm.raw
    vm.event("return", owner=42 << 32 | 42)
    assert vm.raw == before
    vm.event("return")
    vm.event("entry", "rx")
    vm.event("return", "rx")
    assert vm.snapshot().phase == "captured-copies"


def test_revocation_after_last_guard_still_prevents_snapshot_export():
    vm = VM()
    vm.tx()
    vm.event("entry", "rx")
    vm.before_cas = lambda instance, _address: instance.set_state(8, 0)
    vm.event("return", "rx")
    # CAS is of phase, not a transaction with independent revocation. A raw
    # private map may contain bytes; the reader MUST reject a revoked snapshot.
    assert vm.state(16) == 4 and vm.state(8) == 0
    with pytest.raises(diagnostic.DiagnosticError, match="native-incomplete-or-gap"):
        vm.snapshot()


@pytest.mark.parametrize("raw", [b"", bytes(399), bytes(401), bytearray(400)])
def test_snapshot_shape_bounded_before_parsing_or_current_callback(raw):
    def forbidden():
        raise AssertionError("should not read current on malformed map")

    with pytest.raises(diagnostic.DiagnosticError, match="native-snapshot-shape"):
        m.decode_snapshot(seed(), raw, current=forbidden)


def test_new_map_defaults_disarmed_without_source_or_raw_history():
    selected = seed()
    raw = m.initial_state(selected)
    assert len(raw) == 400
    assert struct.unpack_from("<8Q", raw) == (17, 0, 0, 0, 0, 0, 0, 0)
    assert raw[96:] == bytes(304)
    vm = VM(selected)
    vm.write(vm.STATE, raw)
    vm.pair()
    assert vm.raw == raw and not vm.reads
    with pytest.raises(diagnostic.DiagnosticError, match="native-incomplete-or-gap"):
        vm.snapshot()


@pytest.mark.parametrize("direction", ["tx", "rx"])
@pytest.mark.parametrize("index", [1, 2, 15, 0xFFFFFFFF, 2**32])
def test_forged_Free_in_a_continuation_page_is_rejected_before_any_memory_read(direction, index):
    vm = VM()
    if direction == "rx":
        vm.tx()
    before = vm.raw
    count = len(vm.reads)
    # Valid signature/checksum/target/sequence alone are forgeable in the body
    # of another RPC. The pinned CALL's real element index is independent of it.
    vm.event("entry", direction, raw=packet(direction), element_index=index)
    vm.event("return", direction)
    assert vm.raw == before and len(vm.reads) == count


@pytest.mark.parametrize("worker", [0, 1 << 32 | 1, 99 << 32 | 101])
def test_deferred_other_worker_can_carry_only_the_same_original_target(worker):
    vm = VM()
    vm.tx()
    vm.event("entry", "rx", owner=worker)
    vm.event("return", "rx", owner=worker)
    result = vm.snapshot()
    assert result.worker_ids == (vm.seed.owner, worker)
    assert result.phase == "captured-copies"
    assert not result.identity_authenticated and not result.queue_currentness_verified
    assert not result.physical_authority and not result.accounting_eligible


@pytest.mark.parametrize("function", [0, 9, 103, 0xFFFFFFFF])
def test_other_RPC_reads_function4_only_and_never_any_payload(function):
    vm = VM()
    raw = packet(function=function)
    vm.event("entry", raw=raw)
    vm.event("return", raw=raw)
    assert [size for _, size in vm.reads] == [4]
    assert vm.raw[96:] == bytes(304) and vm.state(16) == 0


@pytest.mark.parametrize("sequence", [0, 101, 0xFFFFFFFF])
def test_observed_queue_pages_and_numbers_are_data_not_a_preseeded_authority(sequence):
    vm = VM(tx_page=0x3001000, rx_page=0x4002000, workspace=0x5003000)
    tx = packet(queue=0xFFFFFFFF, sequence=sequence)
    rx = packet("rx", queue=42, sequence=sequence)
    vm.event("entry", raw=tx)
    vm.event("return", raw=tx)
    vm.event("entry", "rx", raw=rx)
    vm.event("return", "rx", raw=rx)
    result = vm.snapshot()
    assert result.tx.queue_sequence == 0xFFFFFFFF and result.response.queue_sequence == 42
    assert result.tx.rpc_sequence == result.response.rpc_sequence == sequence
    assert result.frames == (tx, rx)
    assert not result.queue_currentness_verified and not result.physical_authority
    assert not (
        {"tx_page", "rx_page", "workspace", "rpc_sequence"} & set(m.Seed.__dataclass_fields__)
    )


def test_capture_does_not_feed_observed_numbers_back_as_trusted_expected_anchors(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("capture must not self-qualify queue currentness")

    monkeypatch.setattr(diagnostic, "FreeCopySession", forbidden)
    vm = VM()
    vm.pair()
    assert not vm.snapshot().queue_currentness_verified


def test_independently_expected_queue_anchor_can_reject_a_captured_stale_packet():
    vm = VM()
    vm.tx()
    raw = packet("rx", queue=6)
    vm.event("entry", "rx", raw=raw)
    vm.event("return", "rx", raw=raw)
    captured = vm.snapshot()
    assert captured.phase == "captured-copies" and not captured.queue_currentness_verified
    # Independent TEST expectation, NOT derived from the captured raw6.
    strict = diagnostic.FreeCopySession(binding(), tx_queue=7, rx_queue=11, rpc_sequence=99)
    strict.observe(
        copy=diagnostic.Copy(binding(), 0, "tx", diagnostic.CALLSITES["tx"], captured.frames[0]),
        expected_revision=0,
        current=binding,
    )
    with pytest.raises(diagnostic.DiagnosticError, match="queue-sequence"):
        strict.observe(
            copy=diagnostic.Copy(
                binding(), 1, "rx", diagnostic.CALLSITES["rx"], captured.frames[1]
            ),
            expected_revision=1,
            current=binding,
        )


def test_RX_cannot_correlate_a_different_RPC_sequence():
    vm = VM()
    vm.tx()
    raw = packet("rx", sequence=98)
    vm.event("entry", "rx", raw=raw)
    assert vm.state(48) == 1 and vm.raw[288:384] == bytes(96)


def test_capture_current_reader_rechecked_and_error_content_redacted():
    vm = VM()
    vm.pair()
    count = 0

    def current():
        nonlocal count
        count += 1
        if count == 2:
            raise RuntimeError("TEST-sensitive-value")
        return vm.seed.binding

    with pytest.raises(diagnostic.DiagnosticError, match="^native-current-reader-failed$"):
        vm.snapshot(current=current)
    assert count == 2


def test_diagnostic_projection_cannot_be_constructed_as_physical_or_current_authority():
    vm = VM()
    vm.pair()
    value = vm.snapshot()
    for flag in (
        "identity_authenticated",
        "queue_currentness_verified",
        "physical_authority",
        "accounting_eligible",
    ):
        with pytest.raises(ValueError):
            dataclasses.replace(value, **{flag: True})


def test_pointer_shaped_corruption_cannot_be_exported_as_a_worker_ID():
    vm = VM()
    vm.pair()
    vm.put(vm.STATE + m.WORKERS, 0xFFFF800001234000)  # synthetic, NOT a host address
    with pytest.raises(diagnostic.DiagnosticError, match="^native-worker-shape$"):
        vm.snapshot()
