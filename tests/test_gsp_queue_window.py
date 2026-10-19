"""Emitted CPU/map tests; no real queue birth/reset or physical authority."""

import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import gsp_queue_window as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_program_cfg import unreachable
from test_gsp_receipt_queue import VM as PriorVM
from test_gsp_receipt_queue import Scenario as PriorScenario
from test_rm_dispatch_history import ACTOR

TARGETS = (2**34, 2**35, 2**36)
SITES = [("queue-memset", 0, at, 1 << i) for i, at in enumerate(m.SET_RETURNS)] + [
    ("queue-free", index, at, 1 << (i + 3)) for i, (index, at) in enumerate(m.FREE_RETURNS)
]


class VM(PriorVM):
    WINDOW = 0x76000000

    def __init__(self):
        super().__init__()
        self.extra_arrays[28] = (self.WINDOW, 32, 1)
        self.write(self.WINDOW, bytes(32))
        self.trigger_transition = False

    def transition(self, kind="queue-free", index=1, offset=40, worker=ACTOR + 77):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT + 30 * 8, TARGETS[index] + offset)
        return self.run(m.instructions(17, 28, self.scope, TARGETS, kind), worker)

    def seal(self):
        if self.trigger_transition:
            self.transition()
        return super().seal()

    def queue_projection(self):
        base = super().queue_projection()
        guard = self.read(self.WINDOW, 32)
        return dict(mode=m.MODE, frames=(*base["frames"], guard + guard), status=base["status"])

    def queues(self):
        return m.decode(self.queue_projection(), self.scope, current=lambda: self.scope)


class Scenario(PriorScenario):
    def __init__(self):
        super().__init__()
        self.vm = VM()

    def run(self):
        if self.vm.trigger_transition:
            # The reusable CPU scenario decodes at its very end. A transition
            # MUST reject that decode; the S1 fake still returns its raw bytes
            # so the real recorder can prove Raw-before-Gap ordering.
            with pytest.raises(DiagnosticError):
                super().run()
            assert self.vm.get(self.vm.STATE + 48) and self.vm.get(self.vm.WINDOW)
            return None
        return super().run()


@pytest.mark.parametrize("kind,index,offset,bit", SITES)
def test_each_exact_global_site_invalidates_without_PID_pointer_payload_or_clock_read(
    kind, index, offset, bit
):
    vm = VM()
    vm.group += 100  # Another cgroup MUST NOT evade the global invalidator.
    clock = vm.get(vm.STATE + 40)
    vm.transition(kind, index, offset)
    assert vm.get(vm.STATE + 48) and not vm.get(vm.STATE + 32)
    assert vm.get(vm.WINDOW) == 1 and vm.get(vm.WINDOW + 8) == bit
    assert not vm.reads and set(vm.helpers) <= {1}
    assert vm.get(vm.STATE + 40) == clock
    assert not unreachable(m.instructions(17, 28, vm.scope, TARGETS, kind))


@pytest.mark.parametrize("kind,index,offset,bit", SITES)
def test_adjacent_unselected_calls_do_not_invalidate_or_read_parameters(kind, index, offset, bit):
    vm = VM()
    vm.transition(kind, index, offset + 4)
    assert vm.get(vm.STATE + 48) == vm.get(vm.WINDOW) == vm.get(vm.WINDOW + 8) == 0
    assert not vm.reads


@pytest.mark.parametrize("state", [0, 2])
def test_disarmed_or_sealed_window_does_not_claim_later_transitions(state):
    vm = VM()
    vm.put(vm.STATE + 8, state)
    vm.transition()
    assert vm.get(vm.STATE + 48) == vm.get(vm.STATE + 32) == vm.get(vm.WINDOW) == 0


@pytest.mark.parametrize("value", [128, 2**64 - 1])
def test_counter_saturation_cannot_wrap_into_a_quiet_accepted_window(value):
    vm = VM()
    vm.put(vm.WINDOW, value)
    vm.transition()
    assert vm.get(vm.STATE + 48) and vm.get(vm.WINDOW) == value


def test_quiet_borrowed_queue_never_becomes_birth_generation_or_physical_proof():
    s = Scenario()
    s.run()
    result = s.vm.queues()
    assert len(result.recognition.matched_pairs) == 12 and not result.recognition.unresolved
    assert not any(getattr(result, f.name) for f in fields(result) if not f.init)


def test_transition_remains_in_original_raw_and_rejects_interpretation():
    s = Scenario()
    s.vm.trigger_transition = True
    s.run()
    raw = s.vm.queue_projection()
    assert struct.unpack_from("<Q", raw["frames"][6])[0] == 1
    with pytest.raises(DiagnosticError):
        s.vm.queues()


@pytest.mark.parametrize("word,value", [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1)])
def test_nonzero_drift_or_reserved_words_never_reclassify_as_quiet(word, value):
    s = Scenario()
    s.run()
    raw = s.vm.queue_projection()
    frame = bytearray(raw["frames"][6])
    struct.pack_into("<Q", frame, word * 8, value)
    raw["frames"] = (*raw["frames"][:6], bytes(frame))
    with pytest.raises(DiagnosticError):
        m.decode(raw, s.vm.scope, current=lambda: s.vm.scope)
