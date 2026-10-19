"""Emitted CPU/map/compiler-frame model only, no live kernel/source authority."""

import struct
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import gsp_reply_recognition as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_program_cfg import unreachable
from test_rm_dispatch_completion import alloc
from test_rm_dispatch_history import ACTOR
from test_rm_gsp_call_copies import VM as JointVM
from test_rm_gsp_rpc_lifetimes import Scenario as RPCScenario

TARGETS = (2**34, 2**35, 2**36)


class VM(JointVM):
    META, RECEIPTS = 0x70000000, 0x71000000
    TIMESTAMP_FP, HELPER_FP = JointVM.KERNEL + 4096, JointVM.KERNEL + 8192

    def __init__(self):
        super().__init__()
        self.extra_arrays.update({22: (self.META, 32, 1), 23: (self.RECEIPTS, 64, m.LIMIT)})
        self.write(self.META, bytes(32))
        self.write(self.RECEIPTS, bytes(64 * m.LIMIT))

    @property
    def meta(self):
        return self.read(self.META, 32)

    @property
    def receipts(self):
        return self.read(self.RECEIPTS, 64 * m.LIMIT)

    def recognize(
        self,
        *,
        worker=ACTOR,
        function=103,
        sequence=1,
        lr=None,
        helper=None,
        parent=None,
        frame=None,
    ):
        frame = self.TIMESTAMP_FP if frame is None else frame
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT + 30 * 8, TARGETS[2] + 24 if lr is None else lr)
        self.put(self.CONTEXT + 29 * 8, frame)
        self.put(self.CONTEXT + 24 * 8, sequence)
        if frame:
            self.put(frame, self.HELPER_FP)
            self.put(frame + 8, TARGETS[0] + 44 if helper is None else helper)
        self.put(self.HELPER_FP + 8, TARGETS[1] + 280 if parent is None else parent)
        self.put(self.HELPER_FP + 24, function)
        return self.run(m.instructions(17, 18, 19, 22, 23, self.scope, TARGETS), worker)

    def recognized_projection(self):
        base = self.projection()
        return dict(
            mode=m.MODE,
            frames=(*base["frames"], self.meta + self.meta + self.receipts),
            status=base["status"],
        )

    def recognized(self, current=None):
        return m.decode(
            self.recognized_projection(), self.scope, current=current or (lambda: self.scope)
        )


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


def test_real_emitted_frames_match_expected_RPC_inside_same_original_call_not_prior_history(
    observed,
):
    result = observed.recognized()
    assert len(result.receipts) == len(result.matched_pairs) == 12 and not result.unresolved
    assert all(r.poll_parent and r.flags == 0 and r.invocation for r in result.receipts)
    assert all(r.before_clock == r.after_clock for r in result.receipts)
    assert all(
        token[0] == "recognition" and token != reply for token, reply in result.matched_pairs
    )
    assert not any(getattr(result, f.name) for f in fields(result) if not f.init)
    assert type(result).__repr__ is object.__repr__
    pointers = {*TARGETS, observed.TIMESTAMP_FP, observed.HELPER_FP}
    # Decode typed slots: cross-field byte substrings can coincidentally look
    # like a fake address; only actual schema values represent retained data.
    for at in range(0, 12 * 64, 64):
        assert pointers.isdisjoint(struct.unpack_from("<5Q4IQ", observed.receipts, at))
    own = [
        (address, size)
        for address, size in observed.reads
        if address
        in {
            observed.TIMESTAMP_FP,
            observed.TIMESTAMP_FP + 8,
            observed.HELPER_FP + 8,
            observed.HELPER_FP + 24,
        }
    ]
    assert len(own) == 48 and {size for _, size in own} == {8}
    assert not unreachable(m.instructions(17, 18, 19, 22, 23, observed.scope, TARGETS))


@pytest.mark.parametrize("change", ["lr", "helper", "group", "disarmed", "sealed"])
def test_other_callers_cgroup_or_armed_state_never_claim_matching_completion(change):
    vm = VM()
    if change == "group":
        vm.group += 1
    if change == "disarmed":
        vm.put(vm.STATE + 8, 0)
    if change == "sealed":
        assert vm.seal() == 1
    vm.recognize(**{change: 0} if change in {"lr", "helper"} else {})
    assert vm.meta == bytes(32) and not vm.get(vm.STATE + 32)
    assert not vm.receipts.strip(b"\0")


def test_unclassified_parent_never_reads_or_exports_potential_pointer_as_expected_function():
    vm = VM()
    vm.recognize(parent=0xBADF00D, function=2**63 + 123)
    assert vm.seal() == 1
    result = vm.recognized()
    (receipt,) = result.receipts
    assert receipt.flags == 3 and not receipt.poll_parent and receipt.invocation is None
    assert receipt.function == receipt.rpc_sequence == 0 and result.unresolved == (receipt.token,)
    assert (vm.HELPER_FP + 24, 8) not in vm.reads


def test_classified_poll_without_original_native_entry_stays_explicit_unmatched():
    vm = VM()
    vm.recognize(function=10, sequence=27)
    assert vm.seal() == 1
    (receipt,) = vm.recognized().receipts
    assert receipt.poll_parent and receipt.flags == 2 and receipt.invocation is None
    assert receipt.function == 10 and receipt.rpc_sequence == 27


@pytest.mark.parametrize("at", ["selection", "helper-FP", "parent", "function", "binding", "scope"])
def test_partial_read_binding_or_scope_loss_leaves_sticky_gap_not_empty_success(at):
    vm = VM()
    vm.begin(alloc(obj=0))

    def fault(memory, address, size):
        expected = {
            "selection": vm.TIMESTAMP_FP + 8,
            "helper-FP": vm.TIMESTAMP_FP,
            "parent": vm.HELPER_FP + 8,
            "function": vm.HELPER_FP + 24,
        }
        if address == expected.get(at):
            memory.read_failure = True
        if address == vm.HELPER_FP + 24 and at == "binding":
            memory.put(memory.hash[ACTOR], 99)
        if address == vm.HELPER_FP + 24 and at == "scope":
            memory.group = 0

    vm.before_read = fault
    vm.recognize()
    vm.before_read = None
    vm.read_failure = False
    vm.group = vm.scope.group_id
    assert vm.get(vm.STATE + 32) == 0
    assert vm.seal() == 1
    with pytest.raises(DiagnosticError):
        vm.recognized()


@pytest.mark.parametrize("count", [m.LIMIT, 2**64 - 1])
def test_capacity_or_counter_wrap_cannot_overwrite_or_reuse_receipt(count):
    vm = VM()
    vm.put(vm.META, count)
    before = vm.receipts
    vm.recognize()
    assert vm.receipts == before and vm.get(vm.META) == count
    assert vm.get(vm.STATE + 48) != 0
    assert vm.seal() == 1
    with pytest.raises(DiagnosticError):
        vm.recognized()


def test_existing_slot_is_never_replaced_or_phase_reset():
    vm = VM()
    vm.put(vm.RECEIPTS + 56, 1)
    before = vm.receipts
    vm.recognize()
    assert vm.receipts == before and vm.get(vm.STATE + 48)


@pytest.mark.parametrize(
    "offset,value", [(0, 0), (8, 999), (16, 0), (24, 0), (32, 2**63), (48, 2), (52, 7), (56, 0)]
)
def test_receipt_hole_identity_anchor_or_flags_corruption_rejected(observed, offset, value):
    projection = observed.recognized_projection()
    raw = bytearray(projection["frames"][3])
    struct.pack_into("<I" if offset in {48, 52} else "<Q", raw, 64 + offset, value)
    projection["frames"] = (*projection["frames"][:3], bytes(raw))
    with pytest.raises(DiagnosticError):
        m.decode(projection, observed.scope, current=lambda: observed.scope)


@pytest.mark.parametrize("offset,value", [(40, 999), (44, 999)])
def test_wrong_expected_function_or_sequence_is_unresolved_not_handle_or_time_join(
    observed, offset, value
):
    projection = observed.recognized_projection()
    raw = bytearray(projection["frames"][3])
    struct.pack_into("<I", raw, 64 + offset, value)
    projection["frames"] = (*projection["frames"][:3], bytes(raw))
    result = m.decode(projection, observed.scope, current=lambda: observed.scope)
    assert result.unresolved and len(result.matched_pairs) == 11


def test_valid_RPC_pairs_with_no_recognition_do_not_imply_history_catchup_or_completion(observed):
    projection = observed.recognized_projection()
    projection["frames"] = (*projection["frames"][:3], bytes(64 + m.LIMIT * 64))
    result = m.decode(projection, observed.scope, current=lambda: observed.scope)
    assert not result.receipts and not result.matched_pairs and len(result.unresolved) == 12
    assert all(token[0] == "missing-recognition" for token in result.unresolved)


@pytest.mark.parametrize("stage", [1, 4])
def test_current_rechecked_and_private_reader_error_is_redacted(observed, stage):
    calls = []

    def current():
        calls.append(1)
        if len(calls) == stage:
            raise RuntimeError("TEST private kernel pointer")
        return observed.scope

    with pytest.raises(DiagnosticError, match="current"):
        m.decode(observed.recognized_projection(), observed.scope, current=current)


def test_same_source_frame_replay_is_pure_and_fresh_decoder_never_invents_new_receipts(observed):
    a, b = observed.recognized(), observed.recognized()
    assert a == b and a is not b
    assert not replace(a).queue_lifetime_proven
