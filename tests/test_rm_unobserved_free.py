"""Synthetic Free windows: native retirement is never physical return."""

# ruff: noqa: F401,F811

import struct
from copy import deepcopy
from dataclasses import FrozenInstanceError, fields, replace

import pytest
import test_policy_copy_s1 as prior_s1
from gpu_platform_agent import rm_policy_copy_decode as copied
from gpu_platform_agent import rm_resource_ownership as owned
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence import runtime_gpu_driver as physical
from test_policy_copy_s1 import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    sensor,
    setup,
    target,
)
from test_rm_inherited_policy import context, policy, replay
from test_rm_os_descriptor_routes import material as route_material
from test_rm_resource_ownership import EPOCH, Scenario
from test_rm_root_class_normalization import RootVM
from test_rm_task_page_origins import tracescope
from test_runtime_rm_history_capture import start


def free(s, root=101, obj=999, **kw):
    seq = s.free(root, obj, **kw)
    s.calls[-1] = replace(s.calls[-1], command=0x29, parameter_bytes=16)
    return seq


@pytest.mark.parametrize("parent", [0, 101, 999, 2**32 - 1])
@pytest.mark.parametrize("count", [1, 2, 5])
def test_missing_Free_keeps_every_obligation_but_not_unrelated_reference_poison(parent, count):
    s = Scenario()
    root = s.root(101)
    origin = s.obj(101, 1001)
    for _ in range(count):
        free(s)
        c = s.calls[-1]
        s.calls[-1] = replace(
            c, before=(101, parent, *c.before[2:]), after=(101, parent, *c.after[2:])
        )
    retired = s.free(101)
    before = deepcopy(s.calls)
    v, h = replay(s, [])
    assert len(v.references) == 1 and v.references[0][0] == origin
    assert v.references[0][6] == retired * 2 and v.clients[0][2] == retired * 2
    assert v.unresolved == tuple((n, "missing-object") for n in range(3, 3 + count))
    assert len(h.unobserved_frees) == count and s.calls == before
    for item in h.unobserved_frees:
        assert item.client_generation == (EPOCH, root)
        assert not item.earlier_retired_generations and item.unresolved
        assert all(
            getattr(item, f.name) is False
            for f in fields(item)
            if not f.init and f.name != "unresolved"
        )
        with pytest.raises(FrozenInstanceError):
            item.native_object_absence_verified = True
    assert not h.physical_authority and not v.accounting_eligible
    with pytest.raises(ValueError):
        physical.inventory(v.record())
    legacy = owned.replay(s.batch(), EPOCH, _capacity=1024)
    assert legacy.references[0][6] is None


def test_duplicate_Free_is_candidate_not_second_retirement_or_external_closure():
    s = Scenario()
    s.root(101)
    origin = s.obj(101, 1001)
    s.root(202)
    alias = s.dup(202, 2001, 101, 1001)
    retired = free(s, obj=1001)
    repeated = free(s, obj=1001)
    s.obj(101, 1002)
    s.free(101)
    v, h = replay(s, [])
    a, b, c = v.references
    assert a[6] == retired * 2 and b[0] == alias and b[3] == origin and b[6] is None
    assert c[6] is not None and (repeated, "missing-object") in v.unresolved
    (item,) = h.unobserved_frees
    assert item.earlier_retired_generations == ((EPOCH, origin),)
    assert not item.native_object_absence_verified and item.unresolved


def test_parent_subtree_repeated_child_and_new_handle_generation_never_merge():
    s = Scenario()
    s.root(101)
    parent = s.obj(101, 1001)
    child = s.add(1, 101, 1001, 1002, 0x2080)
    end = free(s, obj=1001)
    free(s, obj=1002)
    newer = s.obj(101, 1002)
    newer_end = free(s, obj=1002)
    free(s, obj=1002)
    v, h = replay(s, [])
    assert [(r[0], r[6]) for r in v.references] == [
        (parent, end * 2),
        (child, end * 2),
        (newer, newer_end * 2),
    ]
    assert [i.earlier_retired_generations for i in h.unobserved_frees] == [
        ((EPOCH, child),),
        ((EPOCH, child), (EPOCH, newer)),
    ]
    assert all(i.unresolved and not i.native_object_absence_verified for i in h.unobserved_frees)


def test_root_reuse_does_not_adopt_retired_object_from_prior_client():
    s = Scenario()
    first = s.root(101)
    s.obj(101, 1001)
    s.free(101)
    second = s.root(101)
    free(s, obj=1001)
    s.free(101)
    v, h = replay(s, [])
    (item,) = h.unobserved_frees
    assert first != second and item.client_generation == (EPOCH, second)
    assert not item.earlier_retired_generations and len(v.references) == 1
    assert all(c[2] is not None for c in v.clients)


@pytest.mark.parametrize(
    "fault",
    [
        "missing-client",
        "foreign-pid",
        "retired-client",
        "prior-opaque",
        "prior-failed",
        "prior-policy-copy",
    ],
)
def test_missing_client_or_prior_uncertainty_cannot_be_repaired_by_successful_Free(fault):
    s = Scenario()
    ps = []
    if fault != "missing-client":
        s.root(101)
        s.obj(101, 1001)
    if fault == "retired-client":
        s.free(101)
    elif fault in {"prior-opaque", "prior-failed"}:
        s.add(0 if fault == "prior-opaque" else 3, 101, handle=1001, status=1)
    elif fault == "prior-policy-copy":
        ps = [policy(s, copy_status=1)]
    free(s, pid=52 if fault == "foreign-pid" else 41)
    v, h = replay(s, ps)
    assert not h.unobserved_frees and v.unresolved
    if fault in {"prior-opaque", "prior-failed", "prior-policy-copy"}:
        assert v.references[0][6] is None


@pytest.mark.parametrize(
    "fault",
    [
        "command",
        "size",
        "aux",
        "flags",
        "padding",
        "status",
        "rm-status",
        "changed-parent",
        "changed-root",
        "changed-object",
        "zero-object",
    ],
)
def test_nearby_unsupported_or_failed_Free_is_not_compatibility_exception(fault):
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    seq = free(s)
    c = s.calls[-1]
    if fault in {"command", "size"}:
        c = replace(c, **({"command": 0x2B} if fault == "command" else {"parameter_bytes": 32}))
    else:
        a, b = list(c.before), list(c.after)
        at = {
            "aux": 3,
            "flags": 4,
            "padding": 5,
            "status": 6,
            "rm-status": 7,
            "changed-parent": 1,
            "changed-root": 0,
            "changed-object": 2,
            "zero-object": 2,
        }[fault]
        if fault in {"changed-parent", "changed-root", "changed-object"}:
            b[at] += 1
        elif fault == "zero-object":
            a[at] = b[at] = 0
        else:
            b[at] = 1
            if fault not in {"status", "rm-status"}:
                a[at] = 1
        c = replace(c, before=tuple(a), after=tuple(b))
    s.calls[-1] = c
    s.free(101)
    v, h = replay(s, [])
    assert not h.unobserved_frees and v.references[0][6] is None
    assert any(i == seq for i, _ in v.unresolved)


@pytest.mark.parametrize("other", ["allocation", "free", "policy", "root"])
def test_overlapping_Free_does_not_create_completion_order_or_exception(other):
    s = Scenario()
    s.root(101)
    s.obj(101, 1001)
    seq = free(s)
    ps = []
    if other == "allocation":
        s.obj(101, 1002)
    elif other == "policy":
        ps = [policy(s)]
    else:
        free(s, obj=101 if other == "root" else 1001)
    s.calls[seq - 1] = replace(s.calls[seq - 1], end=2 * len(s.calls) + 1)
    v, h = replay(s, ps)
    assert not h.unobserved_frees and any(r == "overlapping-mutation" for _, r in v.unresolved)
    assert all(r[6] is None for r in v.references)


def test_one_shot_context_does_not_reopen_or_cross_capture_adopt_free_obligation():
    s = Scenario()
    s.root(101)
    free(s)
    c = context(s, [])
    with pytest.raises(ValueError):
        c.unobserved_free(s.calls[-1], 1, ())
    v = owned.replay(c.batch, EPOCH, _capacity=1024, _inherited=c)
    h = c.finish()
    with pytest.raises(ValueError):
        c.unobserved_free(s.calls[-1], 1, ())
    with pytest.raises(ValueError):
        owned.replay(c.batch, EPOCH, _capacity=1024, _inherited=c)
    assert replay(s, []) == (v, h)  # pure same-original replay, not a new source


class FreeVM(RootVM):
    def pair(self, before, after=None, **kw):
        if kw.get("command") == 0x27:
            before = struct.pack("<4I", 101, 0, 999, 0)
            after = before
            kw["command"] = 0x29
        return super().pair(before, after, **kw)


def free_material(scope):
    return dict(route_material(scope, _vm=FreeVM), mode=copied.POLICY_COPY_MODE)


def test_fresh_synthetic_Raw_separates_observed_reference_and_unobserved_Free():
    scope = tracescope()
    raw = free_material(scope)
    before = deepcopy(raw)
    value = copied.decode(raw, scope, current=lambda: scope)
    assert value.original.lineage.tasks.allocations.references.references[0][6] is None
    assert value.allocations.references.references[0][6] == 8
    (item,) = value.policy_history.unobserved_frees
    assert item.invocation == (scope.capture_epoch, 3) and item.unresolved
    assert not value.physical_authority and raw == before
    with pytest.raises(DiagnosticError):
        copied.decode(raw, scope, current=lambda: replace(scope, source_revision=2))


@pytest.mark.parametrize("installed", [False, prior_s1.V2], indirect=True)
def test_same_original_COMMIT_retry_and_Planned_end_retain_Free_obligation(sensor, monkeypatch):
    monkeypatch.setattr(prior_s1, "material", free_material)
    s = start(sensor)
    head = s.recorder.journal.state()["head"]
    s.retain(expected_head=head)
    value = s.last_policy_copy
    assert (
        value.policy_history.unobserved_frees and value.allocations.references.references[0][6] == 8
    )
    entry = s.recorder._entry(s.MODE)
    assert entry["raw"]["frames"] and not value.physical_authority
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
    assert (
        s.last_policy_copy.policy_history.unobserved_frees == value.policy_history.unobserved_frees
    )
    assert s.last_user_task_view is None


@pytest.mark.parametrize("installed", [False, prior_s1.V2], indirect=True)
def test_original_Gap_is_not_reopened_by_successful_Free_interpretation(sensor, monkeypatch):
    monkeypatch.setattr(prior_s1, "material", free_material)
    s = start(sensor)
    original = prior_s1.m.policy_copy.decode

    def rejected(*a, **kw):
        raise DiagnosticError("TEST original Free interpretation")

    monkeypatch.setattr(prior_s1.m.policy_copy, "decode", rejected)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(prior_s1.m.policy_copy, "decode", original)
    assert original(
        dict(
            mode=s.MODE,
            frames=tuple(bytes.fromhex(f) for f in entry["raw"]["frames"]),
            status=entry["raw"]["status"],
        ),
        s.scope,
        current=lambda: s.scope,
    ).policy_history.unobserved_frees
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert before == sensor[1] and s.recorder._entry(s.MODE) == entry


@pytest.mark.parametrize("installed", [False, prior_s1.V2], indirect=True)
@pytest.mark.parametrize("failure", ["CAS", "revoked", "fork", "retry"])
def test_Free_uses_existing_S1_failure_and_retry_boundaries(sensor, monkeypatch, failure):
    monkeypatch.setattr(prior_s1, "material", free_material)
    tests = {
        "CAS": prior_s1.test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
        "revoked": prior_s1.test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
        "fork": prior_s1.test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
        "retry": prior_s1.test_complete_Raw_and_both_tables_before_diagnosis_same_retry_no_new_user_view,
    }
    if failure in {"revoked", "retry"}:
        tests[failure](sensor, monkeypatch)
    else:
        tests[failure](sensor)


@pytest.mark.parametrize("installed", [False, prior_s1.V2], indirect=True)
@pytest.mark.parametrize("phase", ["GSPDiagnosticRead", "GSPDiagnosticRaw"])
@pytest.mark.parametrize("committed", [False, True])
def test_Free_ambiguous_commit_does_not_rearm_resample_or_erase_obligation(
    sensor, monkeypatch, phase, committed
):
    monkeypatch.setattr(prior_s1, "material", free_material)
    prior_s1.test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples(
        sensor, monkeypatch, phase, committed
    )
