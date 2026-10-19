"""CPU call-window fixtures; NOT real source, GPU return or backend qualification."""

import json
from dataclasses import FrozenInstanceError, replace

import pytest
from gpu_platform_agent import rm_dispatch_window_decode as native
from gpu_platform_agent import rm_gsp_call_decode as joint
from gpu_platform_agent import rm_resource_ownership as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_evidence import runtime_gpu_driver as physical
from gpu_platform_evidence import runtime_rm_ownership as wire

EPOCH = "00000000-0000-4000-8000-000000000001"


class Scenario:
    def __init__(self):
        self.calls = []

    def add(self, kind, root=0, parent=0, handle=0, klass=0, aux=0, flags=0, *, pid=41, status=0):
        seq = len(self.calls) + 1
        words = root, parent, handle, klass, aux, flags, status, 0
        self.calls.append(
            native.Call(
                (EPOCH, seq),
                pid << 32 | pid,
                2 * seq - 1,
                2 * seq,
                0,
                0,
                kind,
                words[:6] + (0, 0),
                words,
            )
        )
        return seq

    def root(self, handle, **kw):
        return self.add(1, handle=handle, klass=0x41, **kw)

    def obj(self, root, handle, **kw):
        return self.add(1, root, root, handle, klass=0x80, **kw)

    def dup(self, dest, handle, src, src_obj, **kw):
        return self.add(7, dest, dest, handle, src, src_obj, **kw)

    def free(self, root, handle=None, **kw):
        return self.add(3, root, 0, root if handle is None else handle, **kw)

    def batch(self):
        return joint.Batch(tuple(self.calls), (), (), (), ())

    def result(self):
        return m.replay(self.batch(), EPOCH).record()


def test_duplicate_survives_exporter_Root_retirement_and_numeric_handle_reuse():
    s = Scenario()
    a = s.root(101)
    original = s.obj(101, 1001)
    b = s.root(202, pid=52)
    alias = s.dup(202, 2001, 101, 1001, pid=52)
    free_a = s.free(101)
    new_a = s.root(101)
    unrelated = s.obj(101, 1001)
    value = s.result()
    first, copied, reused = value["references"]
    assert first["origin_generation"] == copied["origin_generation"] == original
    assert copied["generation"] == alias and copied["native_retired_at"] is None
    assert first["client_generation"] == a and copied["client_generation"] == b
    assert first["native_retired_at"] == 2 * free_a
    assert reused["client_generation"] == new_a
    assert reused["origin_generation"] == unrelated != original
    assert not value["unresolved"] and not value["backend_qualified"]
    s.free(202, pid=52)
    s.free(101)
    closed = s.result()
    assert all(r["native_retired_at"] for r in closed["references"])
    assert closed["blockers"] == list(wire.BLOCKERS)
    with pytest.raises(ValueError):
        physical.inventory(closed)


def test_transitive_duplicate_and_parent_free_retire_references_not_shared_origin():
    s = Scenario()
    s.root(101)
    origin = s.obj(101, 1001)
    child = s.add(1, 101, 1001, 1002, 0x2080)  # context-less Subdevice retained
    s.root(202)
    alias = s.dup(202, 2001, 101, 1002)
    s.root(303)
    s.dup(303, 3001, 202, 2001)
    retired = s.free(101, 1001)
    value = s.result()
    a, b, c, d = value["references"]
    assert a["generation"] == origin and b["generation"] == child
    assert a["native_retired_at"] == b["native_retired_at"] == 2 * retired
    assert c["generation"] == alias
    assert b["origin_generation"] == c["origin_generation"] == d["origin_generation"] == child
    assert c["native_retired_at"] is d["native_retired_at"] is None


@pytest.mark.parametrize("mode", ["preexisting", "retired", "ambiguous", "flags"])
def test_unresolved_duplicate_source_never_adopted_or_cleared_by_later_Free(mode):
    s = Scenario()
    if mode != "preexisting":
        s.root(101)
        s.obj(101, 1001)
    if mode == "retired":
        s.free(101)
    if mode == "ambiguous":
        s.root(101, pid=99)
        s.obj(101, 1001, pid=99)
    s.root(202)
    at = s.dup(202, 2001, 101, 1001, flags=1 if mode == "flags" else 0)
    s.free(202)
    value = s.result()
    reason = "duplicate-flags-unsupported" if mode == "flags" else "duplicate-source-unresolved"
    assert {"sequence": at, "reason": reason} in value["unresolved"]
    assert not any(r["client_generation"] == at - 1 for r in value["references"])
    assert value["clients"][-1]["native_retired_at"] is None


@pytest.mark.parametrize(
    "kind,reason",
    [(0, "failed-or-opaque-call"), (6, "unclassified-control"), (8, "share-recipient-unresolved")],
)
def test_opaque_controls_and_delegation_leave_sticky_uncertainty(kind, reason):
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    seq = s.add(kind, 101, handle=0xDEADBEEF)
    s.free(101)
    value = s.result()
    assert {"sequence": seq, "reason": reason} in value["unresolved"]
    assert value["references"][0]["native_retired_at"] is None


@pytest.mark.parametrize(
    "klass,reason", [(0x71, "import-backing-unresolved"), (0x3E, "allocation-backing-unresolved")]
)
def test_import_is_recorded_but_external_backing_never_assumed_owned_or_complete(klass, reason):
    s = Scenario()
    s.root(101)
    seq = s.add(4, 101, 101, 1001, klass)
    s.free(101)
    value = s.result()
    assert value["references"][0]["generation"] == seq
    assert value["unresolved"] == [dict(sequence=seq, reason=reason)]
    assert not value["backend_qualified"]


def test_overlapping_shared_client_mutations_not_linearized_by_completion_order():
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    s.free(101)
    s.calls[1] = replace(s.calls[1], end=7)
    value = s.result()
    assert [r["sequence"] for r in value["unresolved"]] == [1, 2, 3]
    assert value["unresolved"][0]["reason"] == "uncertain-client-history"
    assert all(r["reason"] == "overlapping-mutation" for r in value["unresolved"][1:])
    assert not value["references"]


def test_failed_allocation_does_not_create_or_retire_a_reference():
    s = Scenario()
    s.root(101)
    seq = s.obj(101, 1001, status=1)
    s.free(101)
    value = s.result()
    assert not value["references"]
    assert dict(sequence=seq, reason="failed-or-opaque-call") in value["unresolved"]
    assert value["clients"][0]["native_retired_at"] is None


@pytest.mark.parametrize("kind", [1, 2, 7, 9])
def test_generated_output_handle_is_not_an_owner_input_change(kind):
    s = Scenario()
    s.root(101)
    origin = s.obj(101, 1001)
    s.root(202)
    seq = s.dup(202, 2001, 101, 1001) if kind == 7 else s.add(kind, 202, 202, 2001, 0x80)
    before = s.calls[-1].before
    s.calls[-1] = replace(s.calls[-1], before=(*before[:2], 0, *before[3:]))
    value = s.result()
    assert not value["unresolved"]
    assert value["references"][-1]["origin_generation"] == (origin if kind == 7 else seq)


@pytest.mark.parametrize("inversion", ["birth", "retirement"])
def test_slot_ordinals_are_not_native_boundary_clocks(inversion):
    s = Scenario()
    if inversion == "birth":
        s.obj(101, 1001)
        s.root(101)
        s.calls[0] = replace(s.calls[0], begin=3, end=4)
        s.calls[1] = replace(s.calls[1], begin=1, end=2)
        value = s.result()
        assert value["clients"][0]["generation"] == 2
        assert value["references"][0]["generation"] == 1
        assert value["references"][0]["created_at"] == 4
    else:
        s.root(101)
        s.free(101)
        s.obj(101, 1001)
        s.calls[1] = replace(s.calls[1], begin=5, end=6)
        s.calls[2] = replace(s.calls[2], begin=3, end=4)
        value = s.result()
        assert value["references"][0]["generation"] == 3
        assert value["references"][0]["created_at"] == 4
        assert value["references"][0]["native_retired_at"] == 6
    assert not value["unresolved"] and not value["backend_qualified"]


def test_mutated_native_input_does_not_create_a_different_owners_reference():
    s = Scenario()
    s.root(101)
    seq = s.obj(101, 1001)
    s.calls[-1] = replace(s.calls[-1], before=(202, *s.calls[-1].before[1:]))
    value = s.result()
    assert value["unresolved"] == [dict(sequence=seq, reason="changed-input-scalars")]
    assert not value["references"]


def test_independent_clients_overlap_without_inventing_a_shared_owner():
    s = Scenario()
    s.root(101)
    s.root(202, pid=52)
    s.obj(101, 1001)
    s.obj(202, 1001, pid=52)
    s.calls[-2] = replace(s.calls[-2], end=9)
    value = s.result()
    assert not value["unresolved"] and len(value["references"]) == 2
    assert len({r["origin_generation"] for r in value["references"]}) == 2


@pytest.mark.parametrize(
    "bad",
    [
        "origin",
        "class",
        "parent",
        "client",
        "retired",
        "extra",
        "same-birth",
        "issue",
        "issue-duplicate",
    ],
)
def test_corrupted_ownership_contract_rejected(bad):
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    s.root(202)
    s.dup(202, 2001, 101, 1001)
    value = s.result()
    row = value["references"][-1]
    if bad == "origin":
        row["origin_generation"] = 1
    elif bad == "class":
        row["class_id"] = 0x2080
    elif bad == "parent":
        row["parent_generation"] = 2
    elif bad == "client":
        row["client_generation"] = 4
    elif bad == "retired":
        row["native_retired_at"] = row["generation"]
    elif bad == "extra":
        row["complete_GPU_inventory"] = True
    elif bad == "same-birth":
        row["generation"] = 2
    elif bad == "issue":
        value["unresolved"] = [dict(sequence=1, reason="no-problem")]
    else:
        value["unresolved"] = [dict(sequence=1, reason="missing-client")] * 2
    with pytest.raises(ValueError):
        wire.validate(value)


def test_rebuild_is_deterministic_new_capture_cannot_adopt_prior_clients():
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    value = s.result()
    assert s.result() == value
    lost = Scenario()
    lost.dup(202, 2001, 101, 1001)
    assert lost.result()["unresolved"] == [dict(sequence=1, reason="missing-client")]
    result = m.replay(s.batch(), EPOCH)
    with pytest.raises(FrozenInstanceError):
        result.backend_qualified = True
    assert "1001" not in json.dumps(value) and "101" not in json.dumps(value)
    with pytest.raises(ValueError):
        wire.validate({**value, "backend_qualified": True})


@pytest.mark.parametrize(
    "field,value",
    [("capture_epoch", "bad"), ("blockers", []), ("abi_driver", "615.1"), ("backend_qualified", 0)],
)
def test_contract_is_closed_and_cannot_qualify_by_incoming_flags(field, value):
    s = Scenario()
    with pytest.raises(ValueError):
        wire.validate({**s.result(), field: value})


@pytest.mark.parametrize(
    "change", ["epoch", "sequence", "clock", "duplicate-clock", "shape", "oversized"]
)
def test_malformed_or_different_capture_rejected(change):
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    if change == "epoch":
        s.calls[0] = replace(s.calls[0], token=("another", 1))
    elif change == "sequence":
        s.calls[0] = replace(s.calls[0], token=(EPOCH, 2))
    elif change == "clock":
        s.calls[0] = replace(s.calls[0], end=0)
    elif change == "duplicate-clock":
        s.calls[0] = replace(s.calls[0], end=3)
    elif change == "shape":
        s.calls[0] = replace(s.calls[0], after=(1,))
    else:
        s.calls *= wire.LIMIT
    with pytest.raises((ValueError, DiagnosticError)):
        s.result()
