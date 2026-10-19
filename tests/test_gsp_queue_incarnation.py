"""CPU-emitted storage/CAS model, not actual queue/source/fence authority."""

import hashlib
import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import gsp_queue_incarnation as m
from gpu_platform_agent import gsp_queue_incarnation_program as program
from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent import rm_gsp_call_copies as copies
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_program_cfg import unreachable
from test_gsp_receipt_queue import VM as PriorVM
from test_gsp_receipt_queue import Scenario as PriorScenario
from test_gsp_reply_recognition import TARGETS as REPLY_TARGETS
from test_rm_dispatch_history import ACTOR
from test_rm_gsp_call_copies import TARGETS as COPY_TARGETS

TARGETS = (2**34, 2**35, 2**36)


class VM(PriorVM):
    HEADER, EVENTS, STATES, COPY_TAGS, RECEIPT_TAGS = (
        0x76000000,
        0x77000000,
        0x78000000,
        0x79000000,
        0x7A000000,
    )

    def __init__(self):
        super().__init__()
        for fd, address, shape in zip(
            range(28, 33),
            (self.HEADER, self.EVENTS, self.STATES, self.COPY_TAGS, self.RECEIPT_TAGS),
            program.SHAPES,
            strict=True,
        ):
            _, _, size, limit, _ = shape
            self.extra_arrays[fd] = (address, size, limit)
            self.write(address, bytes(size * limit))
        self.trigger_transition = False

    def transition(self, kind, *, worker=ACTOR + 77, pointer=None, adjacent=0):
        caller, offset, register, delta = program.SITES[kind - 1]
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT + 30 * 8, TARGETS[caller] + offset + adjacent)
        self.put(self.CONTEXT + register * 8, self.queue - delta if pointer is None else pointer)
        return self.run(
            program.instructions(
                17,
                (24, 25),
                (28, 29, 30),
                self.scope,
                TARGETS,
                "queue-memset" if kind <= 3 else "queue-free",
            ),
            worker,
        )

    def birth(self):
        for kind in (1, 2, 3):
            self.transition(kind)

    def retire(self):
        for kind in (5, 6):
            self.transition(kind)

    def seal(self):
        if self.trigger_transition:
            self.transition(1)  # duplicate birth, no inferred adoption
            self.transition(1)
        return super().seal()

    def run(self, code, worker=ACTOR):
        for kind in ("copy-entry", "copy-return"):
            old = copies.instructions(17, 18, 19, 20, 21, self.scope, COPY_TARGETS, kind)
            if code == old:
                self.put(self.CONTEXT + 20 * 8, self.queue)
                self.put(self.CONTEXT + 21 * 8, self.queue)
                code = copies.instructions(
                    17,
                    18,
                    19,
                    20,
                    21,
                    self.scope,
                    COPY_TARGETS,
                    kind,
                    queue_maps=(24, 25, 26),
                    incarnation_maps=(30, 31),
                )
        old = reply.instructions(17, 18, 19, 22, 23, self.scope, REPLY_TARGETS)
        if code == old:
            self.put(self.HELPER_FP + 40, self.rpc_pointer)
            self.put(self.RPC + 1296, self.queue)
            code = reply.instructions(
                17,
                18,
                19,
                22,
                23,
                self.scope,
                REPLY_TARGETS,
                queue_maps=(25, 27),
                incarnation_maps=(30, 32),
            )
        return super().run(code, worker)

    def queue_projection(self):
        base = super().queue_projection()
        header = self.read(self.HEADER, 32)
        return dict(
            mode=m.MODE,
            status=base["status"],
            frames=(
                *base["frames"],
                header + self.read(self.EVENTS, 4096) + header,
                self.read(self.COPY_TAGS, 4096),
                self.read(self.RECEIPT_TAGS, 2048),
            ),
        )

    def incarnations(self):
        return m.decode(self.queue_projection(), self.scope, current=lambda: self.scope)


class Scenario(PriorScenario):
    def __init__(self):
        super().__init__()
        self.vm = VM()

    def run(self):
        if self.vm.trigger_transition:
            with pytest.raises(DiagnosticError):
                return super().run()
        else:
            return super().run()


def test_positive_storage_birth_copy_receipt_tags_replay_without_any_authority():
    s = Scenario()
    s.vm.group += 77  # Lifecycle callbacks are global, not cgroup filtered.
    s.vm.birth()
    s.vm.group = s.vm.scope.group_id
    s.run()
    result = s.vm.incarnations()
    assert len(result.events) == 3 and not result.unresolved
    assert len(result.qualified_recognition.matched_pairs) == 12
    assert not result.qualified_lifetimes.unresolved
    assert {v for _, v in result.copy_bindings} == {(s.vm.scope.capture_epoch, 1)}
    assert not any(getattr(result, f.name) for f in fields(result) if not f.init)
    assert s.vm.queue not in struct.unpack("<512Q", s.vm.read(s.vm.EVENTS, 4096))


def test_borrowed_quiet_stream_has_no_birth_no_qualified_interpretation():
    s = Scenario()
    s.run()
    result = s.vm.incarnations()
    assert len(result.unresolved) == 36 and not result.events
    assert result.qualified_recognition is result.qualified_lifetimes is None
    assert len(result.queues.recognition.matched_pairs) == 12


def test_address_reuse_changes_birth_token_not_private_MQI_ID_or_rpc_sequence():
    vm = VM()
    vm.birth()
    first = vm.get(vm.STATES)
    vm.retire()
    vm.birth()
    assert vm.get(vm.COUNTER) == 1 and vm.get(vm.STATES) == 6 * 8 + program.WORKING
    assert first == 1 * 8 + program.WORKING
    assert vm.seal() == 1
    result = vm.incarnations()
    assert [e[0] for e in result.events if e[2] == 1] == [1, 6]
    assert result.qualified_recognition is None


@pytest.mark.parametrize("kind", range(1, 8))
def test_exact_global_register_sites_no_pointer_dereference_or_old_clock_change(kind):
    vm = VM()
    if kind != 1:
        vm.birth()
        if kind == 6:
            vm.transition(5)
    reads, clock = list(vm.reads), vm.get(vm.STATE + 40)
    vm.transition(kind)
    assert vm.reads == reads and vm.get(vm.STATE + 40) == clock
    assert not vm.get(vm.STATE + 32)
    row = struct.unpack("<8Q", vm.read(vm.EVENTS + (vm.get(vm.HEADER) - 1) * 64, 64))
    assert row[2] == kind and row[7] == 2
    assert set(vm.helpers) <= {1, 2}


@pytest.mark.parametrize("kind", range(1, 8))
def test_adjacent_call_does_not_read_or_fabricate_lifecycle(kind):
    vm = VM()
    vm.transition(kind, adjacent=4)
    assert vm.get(vm.HEADER) == vm.get(vm.COUNTER) == 0 and not vm.reads


@pytest.mark.parametrize("kind", [2, 3, 4, 5, 6, 7])
def test_missing_birth_remains_explicit_unknown_never_adopted(kind):
    vm = VM()
    vm.transition(kind)
    assert vm.get(vm.HEADER + 16) == 1 and vm.get(vm.STATES) == 0
    assert not vm.get(vm.STATE + 48)
    vm.seal()
    assert vm.incarnations().events[0][5] == program.UNKNOWN


@pytest.mark.parametrize("kind", [1, 2, 3, 6])
def test_duplicate_reset_or_parent_free_cannot_end_live_workarea(kind):
    vm = VM()
    vm.birth()
    before = vm.get(vm.STATES)
    vm.transition(kind)
    assert vm.get(vm.STATE + 48) and vm.get(vm.STATES) == before
    assert vm.get(vm.HEADER + 24) == 1
    vm.seal()
    with pytest.raises(DiagnosticError):
        vm.incarnations()


def test_same_queue_CAS_race_keeps_conflict_raw_sticky_gap_no_rewrite():
    vm = VM()
    vm.birth()

    def race(memory, address, operation):
        if address == vm.STATES and operation == 0xF1:
            memory.put(address, 99)

    vm.before_atomic = race
    vm.transition(5)
    assert vm.get(vm.STATES) == 99 and vm.get(vm.STATE + 48)
    assert vm.get(vm.EVENTS + 3 * 64 + 40) == program.CONFLICT
    assert vm.get(vm.HEADER) == vm.get(vm.HEADER + 8) == 4


def test_copy_crossing_retire_and_same_address_rebirth_is_unresolved_not_joined():
    vm = VM()
    vm.birth()
    vm.copy("entry")
    vm.retire()
    vm.birth()
    vm.copy("return")
    vm.seal()
    result = vm.incarnations()
    assert result.unresolved == (("copy", 1),) and result.qualified_recognition is None


def test_same_MQI_address_RPC_sequence_restart_uses_distinct_observed_birth_domains():
    s = Scenario()
    s.vm.birth()
    s.create()
    s.children()
    s.free(root=True)
    s.vm.retire()
    s.vm.birth()
    s.seq = 0
    s.create()
    s.children()
    s.free(root=True)
    s.vm.seal()
    result = s.vm.incarnations()
    assert not result.unresolved and result.qualified_recognition is not None
    assert len(result.qualified_recognition.matched_pairs) == 12
    assert len({v for _, v in result.copy_bindings}) == 2
    assert not result.qualified_lifetimes.unresolved


def test_receipt_metadata_read_crossing_retirement_is_sticky_gap_not_new_token_join():
    vm = VM()
    vm.birth()
    vm.copy("entry")
    vm.copy("return")

    def changed(memory, address, size):
        if address == vm.HELPER_FP + 24:
            memory.put(vm.STATES, 11)  # another callback's retired CAS

    vm.before_read = changed
    vm.recognize()
    assert vm.get(vm.STATE + 48) and not vm.get(vm.META + 8)
    assert vm.get(vm.RECEIPT_TAGS) == 10 and vm.get(vm.RECEIPT_TAGS + 8) == 2


def test_duplicate_slot_admission_never_overwrites_immutable_entry_tag():
    vm = VM()
    vm.birth()
    vm.put(vm.COPY_TAGS, 777)
    vm.put(vm.COPY_TAGS + 16, 2)
    vm.copy("entry")
    assert vm.get(vm.STATE + 48) and vm.get(vm.COPY_TAGS) == 777


@pytest.mark.parametrize("slot,value", [(0, 0), (7, 1), (3, 999), (4, 999), (5, 1), (1, 129)])
def test_invalid_immutable_event_chain_or_publication_rejected(slot, value):
    vm = VM()
    vm.birth()
    vm.seal()
    raw = vm.queue_projection()
    data = bytearray(raw["frames"][6])
    struct.pack_into("<Q", data, 32 + slot * 8, value)
    raw["frames"] = (*raw["frames"][:6], bytes(data), *raw["frames"][7:])
    with pytest.raises(DiagnosticError):
        m.decode(raw, vm.scope, current=lambda: vm.scope)


@pytest.mark.parametrize("value", [64, 2**64 - 1])
def test_event_saturation_never_wraps_or_clears_old_records(value):
    vm = VM()
    vm.put(vm.HEADER, value)
    vm.transition(1)
    assert vm.get(vm.HEADER) == value and vm.get(vm.STATE + 48)


@pytest.mark.parametrize("pointer", [0, 8, 2**32 - 8, 2**64 - 8, 2**40 + 1])
def test_invalid_collection_pointer_never_creates_birth(pointer):
    vm = VM()
    vm.transition(1, pointer=pointer)
    assert vm.get(vm.STATE + 48) and not vm.get(vm.HEADER)


@pytest.mark.parametrize("which", [6, 7, 8])
def test_nonzero_tail_and_partial_published_slot_rejected(which):
    s = Scenario()
    s.run()
    raw = s.vm.queue_projection()
    frames = list(raw["frames"])
    data = bytearray(frames[which])
    data[-40 if which == 6 else -8] = 1
    frames[which] = bytes(data)
    raw["frames"] = tuple(frames)
    with pytest.raises(DiagnosticError):
        m.decode(raw, s.vm.scope, current=lambda: s.vm.scope)


def test_new_program_CFGs_and_legacy_optional_program_bytes_unchanged():
    vm = VM()
    for kind in ("queue-memset", "queue-free"):
        assert not unreachable(
            program.instructions(17, (24, 25), (28, 29, 30), vm.scope, TARGETS, kind)
        )
    from test_rm_dispatch_completion import scope

    s = scope(group_id=1)
    for kind, sha in (
        ("copy-entry", "764ba65fb3394d7bce8aece696c239f28c371dad9e13157a5fc0269c3819ded7"),
        ("copy-return", "3c905d8707ce955135f07c30f93bc7ffa468a5844ccb706d3718e96a8a76b072"),
    ):
        assert (
            hashlib.sha256(
                copies.instructions(
                    17, 18, 19, 20, 21, s, COPY_TARGETS, kind, queue_maps=(24, 25, 26)
                )
            ).hexdigest()
            == sha
        )
    assert (
        hashlib.sha256(
            reply.instructions(17, 18, 19, 22, 23, s, REPLY_TARGETS, queue_maps=(25, 27))
        ).hexdigest()
        == "a237f7860ba5a10d555efc5226b0a13337dd86676402cbb32092e61ea77e334c"
    )
