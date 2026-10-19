"""CPU emitted-frame model only; no actual allocation/fence/source authority."""

import hashlib
import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import gsp_receipt_queue as m
from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_program_cfg import unreachable
from test_gsp_queue_custody import VM as PriorVM
from test_gsp_queue_custody import Scenario as PriorScenario
from test_gsp_reply_recognition import TARGETS
from test_rm_dispatch_history import ACTOR
from test_rm_gsp_rpc_lifetimes import ROOT, allocation, packet


class VM(PriorVM):
    RPC, RECEIPT_QUEUES = 2**40 + 65536, 0x75000000
    SOURCE, DEST = 2**42, 2**43  # Fixed frame/object words are below payload region.

    def __init__(self):
        super().__init__()
        self.extra_arrays[27] = (self.RECEIPT_QUEUES, 8, 128)
        self.write(self.RECEIPT_QUEUES, bytes(1024))
        self.rpc_pointer = self.RPC

    def run(self, code, worker=ACTOR):
        old = reply.instructions(17, 18, 19, 22, 23, self.scope, TARGETS)
        if code == old:
            self.put(self.CONTEXT + 22 * 8, 40)  # helper clobbered live x22
            self.put(self.HELPER_FP + 40, self.rpc_pointer)
            self.put(self.RPC + 1296, self.queue)
            code = reply.instructions(17, 18, 19, 22, 23, self.scope, TARGETS, queue_maps=(25, 27))
        return super().run(code, worker)

    def queue_projection(self):
        base = super().queue_projection()
        return dict(
            mode=m.MODE,
            frames=(*base["frames"], self.read(self.RECEIPT_QUEUES, 1024)),
            status=base["status"],
        )

    def queues(self):
        return m.decode(self.queue_projection(), self.scope, current=lambda: self.scope)


class Scenario(PriorScenario):
    def __init__(self):
        super().__init__()
        self.vm = VM()


def test_original_receipt_slots_get_private_queue_not_live_clobbered_x22_or_addresses():
    s = Scenario()
    s.run()
    result = s.vm.queues()
    assert len(result.recognition.matched_pairs) == 12 and not result.recognition.unresolved
    assert all(r.queue == (s.vm.scope.capture_epoch, 1) for r in result.recognition.receipts)
    assert not any(getattr(result, f.name) for f in fields(result) if not f.init)
    assert len([r for r in s.vm.reads if r == (s.vm.HELPER_FP + 40, 8)]) == 12
    assert len([r for r in s.vm.reads if r == (s.vm.RPC + 1296, 8)]) == 12
    assert not any(address == s.vm.queue for address, _ in s.vm.reads)
    assert not unreachable(
        reply.instructions(17, 18, 19, 22, 23, s.vm.scope, TARGETS, queue_maps=(25, 27))
    )


def fanout():
    s = Scenario()
    s.create()
    s.vm.begin(allocation(ROOT, ROOT, 1001, 0x80, 56))
    for q in (2**40, 2**40 + 8):
        s.vm.queue = q
        for direction in ("tx", "rx"):
            raw = packet(103, direction, 1, 1, ROOT, 0, 0, size=120)
            for kind in ("entry", "return"):
                s.vm.copy(kind, direction=direction, raw=raw)
    # Reverse recognition order: neither event order nor last-RX may join it.
    for q in (2**40 + 8, 2**40):
        s.vm.queue = q
        s.vm.recognize(function=103, sequence=1)
    s.vm.end(allocation(ROOT, ROOT, 1001, 0x80, 56))
    assert s.vm.seal() == 1
    return s.vm


def test_same_call_same_function_and_sequence_two_MQI_fanout_resolves_by_direct_receipt_only():
    from gpu_platform_agent import gsp_queue_custody as prior

    vm = fanout()
    value = vm.queue_projection()
    old = prior.decode(
        dict(mode=prior.MODE, frames=value["frames"][:5], status=value["status"]),
        vm.scope,
        current=lambda: vm.scope,
    )
    assert len(old.recognition.unresolved) == 4 and not old.recognition.matched_pairs
    result = vm.queues()
    assert not result.recognition.unresolved and len(result.recognition.matched_pairs) == 2
    assert [r.queue[1] for r in result.recognition.receipts] == [2, 1]
    assert [pair[1][1] for pair in result.recognition.matched_pairs] == [4, 2]
    assert not result.queue_lifetime_proven and not result.queue_pointer_reuse_excluded


@pytest.mark.parametrize("pointer", [0, 8, 2**32 - 8, 2**40 + 1])
def test_bad_saved_OBJRPC_is_sticky_gap_no_fallback(pointer):
    vm = VM()
    vm.rpc_pointer = pointer
    vm.recognize()
    assert vm.get(vm.STATE + 48) and not vm.get(vm.RECEIPT_QUEUES)


def test_unknown_MQI_is_not_allocated_or_inferred_from_last_reply():
    vm = VM()
    vm.recognize()
    assert vm.get(vm.STATE + 48) and not vm.get(vm.COUNTER)
    assert not vm.extra_hashes[25][0] and not vm.get(vm.RECEIPT_QUEUES)


def test_receipt_slot_cannot_overwrite_existing_queue():
    vm = VM()
    vm.copy("entry")
    vm.copy("return")
    vm.put(vm.RECEIPT_QUEUES, 77)
    vm.recognize()
    assert vm.get(vm.STATE + 48) and vm.get(vm.RECEIPT_QUEUES) == 77


@pytest.mark.parametrize("where", ["saved-rpc", "public-field", "scope", "binding"])
def test_partial_fixed_read_or_current_native_binding_loss_keeps_gap(where):
    vm = VM()
    vm.begin(allocation(obj=0))
    vm.copy("entry")
    vm.copy("return")

    def fault(memory, at, size):
        if (where == "saved-rpc" and at == vm.HELPER_FP + 40) or (
            where == "public-field" and at == vm.RPC + 1296
        ):
            memory.read_failure = True
        if at == vm.RPC + 1296 and where == "scope":
            memory.group = 0
        if at == vm.RPC + 1296 and where == "binding":
            memory.put(memory.hash[ACTOR], 99)

    vm.before_read = fault
    vm.recognize()
    assert not vm.get(vm.STATE + 32)
    # Scope loss follows the existing exit path; its reserved/unpublished
    # receipt is a permanent hole, not necessarily a sticky read-error bit.
    assert where == "scope" or vm.get(vm.STATE + 48)
    assert not vm.get(vm.META + 8)  # no published completion after uncertainty


@pytest.mark.parametrize("qid", [0, 129, 2**64 - 1])
def test_corrupt_private_identity_never_publishes_receipt(qid):
    vm = VM()
    vm.copy("entry")
    vm.copy("return")
    vm.put(vm.extra_hashes[25][0][vm.queue], qid)
    vm.recognize()
    assert vm.get(vm.STATE + 48) and not vm.get(vm.RECEIPT_QUEUES)


def test_unclassified_parent_does_not_read_OBJRPC_or_invent_queue():
    vm = VM()
    vm.recognize(parent=TARGETS[1] + 284)
    assert not vm.get(vm.STATE + 48) and not vm.get(vm.RECEIPT_QUEUES)
    assert not any(at in {vm.HELPER_FP + 40, vm.RPC + 1296} for at, _ in vm.reads)
    assert vm.seal() == 1
    assert vm.queues().recognition.unresolved


@pytest.mark.parametrize("index,value", [(0, 0), (0, 129), (2, 1)])
def test_holes_foreign_queue_and_nonzero_tail_reject(index, value):
    vm = fanout()
    raw = vm.queue_projection()
    changed = bytearray(raw["frames"][5])
    struct.pack_into("<Q", changed, index * 8, value)
    raw["frames"] = (*raw["frames"][:5], bytes(changed))
    with pytest.raises(DiagnosticError):
        m.decode(raw, vm.scope, current=lambda: vm.scope)


def test_no_wrong_queue_or_duplicate_receipt_can_consume_another_pair():
    vm = fanout()
    raw = vm.queue_projection()
    raw["frames"] = (*raw["frames"][:5], struct.pack("<128Q", 1, 1, *((0,) * 126)))
    result = m.decode(raw, vm.scope, current=lambda: vm.scope)
    assert result.recognition.unresolved and len(result.recognition.matched_pairs) == 1


def test_legacy_default_program_is_frozen_not_silently_upgraded():
    vm = VM()
    # Immutable v0.767 hash checked separately against baseline below.
    code = reply.instructions(17, 18, 19, 22, 23, vm.scope, TARGETS)
    assert hashlib.sha256(code).hexdigest() == LEGACY_SHA


LEGACY_SHA = "7c11ecb4c405cf599ce3cf12b90f30b6217cdcc2ccf28b20c734a8574f89f9ab"
