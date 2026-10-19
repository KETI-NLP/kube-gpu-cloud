"""CPU map/register and pure multi-queue replay; not actual queue lifetimes."""

import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import gsp_queue_custody as m
from gpu_platform_agent import rm_gsp_call_copies as copies
from gpu_platform_agent import rm_gsp_rpc_lifetimes as lifetimes
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_program_cfg import unreachable
from test_gsp_reply_recognition import VM as RecognitionVM
from test_rm_gsp_call_copies import ACTOR, TARGETS
from test_rm_gsp_rpc_lifetimes import ROOT, packet
from test_rm_gsp_rpc_lifetimes import Scenario as RPCScenario


class VM(RecognitionVM):
    COUNTER, QUEUE_RECORDS, QUEUE_HASH = 0x72000000, 0x73000000, 0x74000000

    def __init__(self):
        super().__init__()
        self.queue = 2**40
        self.extra_arrays.update({24: (self.COUNTER, 8, 1), 26: (self.QUEUE_RECORDS, 8, 128)})
        self.extra_hashes[25] = ({}, 128, 8, self.QUEUE_HASH, "next_queue")
        self.storage["next_queue"] = 0
        self.write(self.COUNTER, bytes(8))
        self.write(self.QUEUE_RECORDS, bytes(1024))

    def run(self, code, worker=ACTOR):
        for kind in ("copy-entry", "copy-return"):
            old = copies.instructions(17, 18, 19, 20, 21, self.scope, TARGETS, kind)
            if code == old:
                self.put(self.CONTEXT + 20 * 8, self.queue)
                self.put(self.CONTEXT + 21 * 8, self.queue)
                code = copies.instructions(
                    17, 18, 19, 20, 21, self.scope, TARGETS, kind, queue_maps=(24, 25, 26)
                )
                break
        return super().run(code, worker)

    def queue_projection(self):
        base = self.recognized_projection()
        state = self.read(self.COUNTER, 8)
        return dict(
            mode=m.MODE,
            frames=(*base["frames"], state + state + self.read(self.QUEUE_RECORDS, 1024)),
            status=base["status"],
        )

    def queues(self):
        return m.decode(self.queue_projection(), self.scope, current=lambda: self.scope)


class Scenario(RPCScenario):
    def __init__(self):
        super().__init__()
        self.vm = VM()

    def rpc(self, function, parent, obj, klass=0, size=0):
        super().rpc(function, parent, obj, klass, size)
        self.vm.recognize(function=function, sequence=self.seq)


@pytest.fixture(scope="module")
def observed():
    s = Scenario()
    s.run()
    return s.vm


def test_emitted_private_MQI_ids_bind_same_copy_slots_no_pointer_or_extra_payload_reads(observed):
    result = observed.queues()
    assert len(result.bindings) == 24 and len({qid for _, qid in result.bindings}) == 1
    assert len(result.recognition.matched_pairs) == 12 and not result.recognition.unresolved
    assert not result.lifetimes.unresolved and result.lifetimes.observed_rpc_lifetimes_closed
    assert not any(getattr(result, f.name) for f in fields(result) if not f.init)
    assert observed.queue not in struct.unpack("<130Q", observed.queue_projection()["frames"][4])
    assert type(result).__repr__ is object.__repr__
    for kind in ("copy-entry", "copy-return"):
        assert not unreachable(
            copies.instructions(
                17, 18, 19, 20, 21, observed.scope, TARGETS, kind, queue_maps=(24, 25, 26)
            )
        )


@pytest.mark.parametrize("pointer", [0, 8, 2**32 - 8, 2**40 + 1])
def test_invalid_MQI_register_is_sticky_Gap_not_a_silent_unscoped_copy(pointer):
    vm = VM()
    vm.queue = pointer
    vm.copy("entry")
    assert vm.get(vm.STATE + 48) and vm.read(vm.QUEUE_RECORDS, 1024) == bytes(1024)


@pytest.mark.parametrize("count", [128, 2**64 - 1])
def test_queue_counter_capacity_wrap_never_overwrites_or_adopts(count):
    vm = VM()
    vm.put(vm.COUNTER, count)
    vm.copy("entry")
    assert vm.get(vm.STATE + 48) and vm.get(vm.COUNTER) == count
    assert not vm.extra_hashes[25][0]


def test_existing_queue_record_cannot_be_overwritten():
    vm = VM()
    vm.put(vm.QUEUE_RECORDS, 77)
    vm.copy("entry")
    assert vm.get(vm.STATE + 48) and vm.get(vm.QUEUE_RECORDS) == 77


def test_same_key_insert_race_uses_winner_without_overwrite_or_invented_dense_ids():
    vm = VM()
    seen = []

    def race(memory, helper, regs):
        if helper == 2 and regs[1] == 25 and not seen:
            seen.append(1)
            memory.put(memory.COUNTER, 2)
            memory.write(memory.QUEUE_HASH + 8, struct.pack("<Q", 2))
            memory.extra_hashes[25][0][vm.queue] = memory.QUEUE_HASH + 8

    vm.before_helper = race
    vm.copy("entry")
    vm.copy("return")
    assert not vm.get(vm.STATE + 48) and vm.get(vm.QUEUE_RECORDS) == 2
    assert vm.extra_hashes[25][0][vm.queue] == vm.QUEUE_HASH + 8


def test_failed_private_hash_insert_is_permanent_Gap_not_an_unscoped_record():
    vm = VM()
    vm.insert_failure = True
    vm.copy("entry")
    assert vm.get(vm.STATE + 48) and vm.get(vm.COUNTER) == 1
    assert vm.get(vm.QUEUE_RECORDS) == 0


def test_legacy_default_emitter_stays_byte_identical_and_does_not_allocate_queue_maps():
    import hashlib

    from test_rm_dispatch_completion import scope

    # Captured from immutable baseline 005e8dc, not the current checkout or
    # this developer host. Portable and still meaningful after integration.
    baseline = {
        "copy-entry": (
            "07e71fb91a003f471d70b5090bcdf0c0b72598bdeab2c6b201490f520d70df81",
            "16db2aa612b712d891b0dd982088eb802ce6966d10806733dc1a860aead6f53d",
            "4b8668f276426a9fe39a928261287d1a05c6555bc3af29f282806c67a45d46c8",
        ),
        "copy-return": (
            "3c905d8707ce955135f07c30f93bc7ffa468a5844ccb706d3718e96a8a76b072",
            "6e8bfcd986bbfdef810198aad7a97df943a1b6b6ee1549db754727ddb5e3c058",
            "dfcbe8bef7cf5096d13f756c4ebdac024a6d7f0d9432f50238cec32ebffe14fe",
        ),
    }
    for kind in ("copy-entry", "copy-return"):
        for group, expected in zip((1, 77, 2**32), baseline[kind], strict=True):
            selected = scope(group_id=group)
            actual = copies.instructions(17, 18, 19, 20, 21, selected, TARGETS, kind)
            assert hashlib.sha256(actual).hexdigest() == expected


@pytest.mark.parametrize("offset,value", [(0, 129), (8, 99), (16, 0), (16, 129), (16 + 24 * 8, 1)])
def test_drift_holes_wrong_ids_and_tail_are_rejected(observed, offset, value):
    projection = observed.queue_projection()
    raw = bytearray(projection["frames"][4])
    struct.pack_into("<Q", raw, offset, value)
    projection["frames"] = (*projection["frames"][:4], bytes(raw))
    with pytest.raises(DiagnosticError):
        m.decode(projection, observed.scope, current=lambda: observed.scope)


def test_missing_or_foreign_queue_mapping_cannot_be_pure_replay_input(observed):
    batch = observed.batch()
    for mapping in ({}, {c.token: ("foreign", 1) for c in batch.copies}):
        with pytest.raises(DiagnosticError):
            lifetimes.replay(batch, queue_bindings=mapping)


def test_two_independent_queues_can_reuse_RPC_and_queue_numbers_without_cross_pairing():
    class TwoQueues(Scenario):
        def rpc(self, function, parent, obj, klass=0, size=0):
            self.seq += 1
            # Two lazy cycles of the SAME native client, different actual
            # MQI labels. Reuse seq1..6 independently; no time/handle grouping.
            domain, number = divmod(self.seq - 1, 6)
            self.vm.queue = 2**40 + domain * 8
            sequence = number + 1
            for direction in ("tx", "rx"):
                raw = packet(
                    function, direction, sequence, sequence, ROOT, parent, obj, klass, size
                )
                for kind in ("entry", "return"):
                    self.vm.copy(kind, direction=direction, raw=raw)
            self.vm.recognize(function=function, sequence=sequence)

    s = TwoQueues()
    s.run()
    legacy = lifetimes.replay(s.vm.batch())
    assert legacy.unresolved and not legacy.observed_rpc_lifetimes_closed
    result = s.vm.queues()
    assert len({qid for _, qid in result.bindings}) == 2
    assert not result.lifetimes.unresolved and result.lifetimes.observed_rpc_lifetimes_closed
    assert len(result.lifetimes.pairs) == 12 and len(result.lifetimes.remote_clients) == 2
    assert not result.recognition.unresolved and len(result.recognition.matched_pairs) == 12


def test_cross_queue_request_reply_is_unresolved_not_paired_by_native_call_or_RPC_number():
    s = Scenario()
    s.create()
    s.vm.begin(bytes.fromhex("4433221144332211e90300008000000000000000000000003800000000000000"))
    for direction in ("tx", "rx"):
        s.vm.queue = 2**40 + (8 if direction == "rx" else 0)
        raw = packet(103, direction, 1, 1, ROOT, 0, 0, size=120)
        for kind in ("entry", "return"):
            s.vm.copy(kind, direction=direction, raw=raw)
    s.vm.end(bytes.fromhex("4433221144332211e90300008000000000000000000000003800000000000000"))
    assert s.vm.seal() == 1
    result = s.vm.queues()
    assert not result.lifetimes.pairs and result.lifetimes.unresolved
