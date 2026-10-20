"""Synthetic original calls only; never cached ProcID, recipients or fence."""

import struct
from copy import deepcopy
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_allocation_inventory as allocation
from gpu_platform_agent import rm_inherited_policy as m
from gpu_platform_agent import rm_policy_copy_decode as copied
from gpu_platform_agent import rm_resource_ownership as ownership
from gpu_platform_agent import rm_task_generations_decode as tasks
from test_rm_policy_copy_decode import material
from test_rm_resource_ownership import EPOCH, Scenario
from test_rm_task_page_origins import tracescope


def context(s, policies):
    batch = s.batch()
    old = ownership.replay(batch, EPOCH, _capacity=1024)
    a = allocation.Inventory(batch, old, (), ())
    workers = sorted({c.worker for c in batch.calls})
    ts = tuple(tasks.Task((EPOCH, i), w, 1000 + i) for i, w in enumerate(workers, 1))
    ids = {t.worker: t.generation for t in ts}
    bindings = tuple(tasks.Invocation(c.token, ids[c.worker]) for c in batch.calls)
    return m._Replay(batch, tuple(policies), tasks.Inventory(a, ts, bindings))


def policy(s, root=101, *, target=999, mask=1, kind=4, action=0, status=0, copy_status=0):
    seq = s.add(6, root, root, 0xD04, 0, 12, status=status)
    s.calls[-1] = replace(s.calls[-1], command=0x2A, parameter_bytes=32)
    return copied.Policy(
        (EPOCH, seq),
        None if copy_status else (target, mask, kind, action),
        copy_status,
        status,
        ("policy-recipients-and-delegation-history-unresolved",),
    )


def replay(s, policies):
    c = context(s, policies)
    result = ownership.replay(c.batch, EPOCH, _capacity=1024, _inherited=c)
    return result, c.finish()


@pytest.mark.parametrize("action", range(8))
@pytest.mark.parametrize("initial", [None, (), ((False, 3), (True, 6))])
def test_replace_compose_revoke_require_exact_PID_list_semantics(action, initial):
    state = m.State(initial)
    before = deepcopy(state)
    a = m.update(state, (123, 1, 4, action))
    b = m.update(state, (987654321, 1, 4, action))
    assert a == b and state == before  # target isn't a recipient PID/key
    if action & 4 and initial is None:
        assert a.entries is None
        return
    expected = dict(initial or ()) if action & 4 else {}
    require = bool(action & 2)
    if action & 1:
        if require in expected:
            expected[require] &= ~1
            if not expected[require] & 15:
                del expected[require]
    else:
        expected[require] = expected.get(require, 0) | 1
    assert a.entries == tuple(sorted(expected.items()))


@pytest.mark.parametrize("mask", [0, 1, 4, 15, 16, 0xFFFFFFFF])
def test_rights_zero_and_undefined_high_bits_match_public_empty_test(mask):
    a = m.update(m.State(None), (0, mask, 4, 0))
    assert a.entries == ((False, mask),)  # insertion retains zero/high limbs
    b = m.update(a, (0, 15, 4, 5))
    assert b.entries == ()  # emptiness checks only defined rights0..3


@pytest.mark.parametrize(
    "payload",
    [(0, 1, 3, 0), (0, 1, 4, 8), (True, 1, 4, 0), (0, -1, 4, 0), (0, 2**32, 4, 0)],
)
def test_unknown_type_action_or_noncanonical_input_never_normalized(payload):
    with pytest.raises(ValueError):
        m.update(m.State(()), payload)


def test_known_policy_preserves_native_duplicate_retirement_but_not_external_closure():
    s = Scenario()
    root = s.root(101)
    p = policy(s)
    origin = s.add(4, 101, 101, 1001, 0x71)
    s.root(202)
    alias = s.dup(202, 2001, 101, 1001)
    retired = s.free(101)
    s.free(202)
    old = s.result()
    before = deepcopy(s.calls)
    refs, h = replay(s, [p])
    assert not old["references"] and s.calls == before
    assert [(r[0], r[3]) for r in refs.references] == [(origin, origin), (alias, origin)]
    assert refs.references[0][6] == retired * 2 and refs.references[1][6] == 14
    assert (p.invocation[1], "share-recipient-unresolved") in refs.unresolved
    assert (origin, "import-backing-unresolved") in refs.unresolved
    assert len(h.changes) == 1 and h.changes[0].client_generation == (EPOCH, root)
    assert h.changes[0].before.entries is None
    assert h.changes[0].after.entries == ((False, 1),)
    assert h.client_origins[0].invoking_task_generation == (EPOCH, 1)
    assert all(getattr(h, f.name) is False for f in fields(h) if not f.init)
    assert all(
        getattr(h.client_origins[0], f.name) is False for f in fields(m.ClientOrigin) if not f.init
    )
    assert not refs.physical_authority and not refs.accounting_eligible


def test_composition_merges_PID_allow_masks_but_keeps_require_separate():
    s = Scenario()
    s.root(101)
    ps = [policy(s), policy(s, mask=4, action=4), policy(s, mask=2, action=6)]
    _, h = replay(s, ps)
    assert [c.after.entries for c in h.changes] == [
        ((False, 1),),
        ((False, 5),),
        ((False, 5), (True, 2)),
    ]
    assert not h.cached_client_process_identity_verified
    assert h.changes[-1].after.conditional_PID_allow_mask == 5


def test_require_alone_does_not_grant_and_unknown_defaults_are_not_zero_rights():
    assert m.State(None).conditional_PID_allow_mask is None
    assert m.update(m.State(None), (0, 15, 4, 2)).conditional_PID_allow_mask == 0
    assert m.update(m.State(None), (0, 0xFFFFFFFF, 4, 0)).conditional_PID_allow_mask == 15


def test_first_compose_cannot_adopt_unobserved_default_or_previous_capture():
    s = Scenario()
    s.root(101)
    ps = [policy(s, action=4), policy(s, action=5), policy(s, action=1)]
    _, a = replay(s, ps)
    _, b = replay(s, ps)  # fresh pure replay, not checkpoint adoption
    assert a == b and [c.after.entries for c in a.changes] == [None, None, ()]


@pytest.mark.parametrize(
    "fault",
    ["copy", "control", "unsupported-type", "unsupported-action", "missing-client", "prior-opaque"],
)
def test_missing_failed_or_unmodeled_policy_remains_sticky_native_uncertainty(fault):
    s = Scenario()
    if fault != "missing-client":
        s.root(101)
    if fault == "prior-opaque":
        s.add(0, 101)
    p = policy(
        s,
        status=7 if fault == "control" else 0,
        copy_status=7 if fault == "copy" else 0,
        kind=3 if fault == "unsupported-type" else 4,
        action=8 if fault == "unsupported-action" else 0,
    )
    s.obj(101, 1001)
    s.free(101)
    refs, h = replay(s, [p])
    assert not refs.references and not h.changes and h.unmodeled_invocations == (p.invocation,)
    assert refs.unresolved


@pytest.mark.parametrize("other", ["policy", "read", "allocation", "free"])
def test_overlapping_policy_mutations_are_not_ordered_by_return_or_slot(other):
    s = Scenario()
    s.root(101)
    ps = [policy(s)]
    if other == "policy":
        ps.append(policy(s, mask=4, action=4))
    elif other == "read":
        s.add(6, 101, handle=0x201)
    elif other == "allocation":
        s.obj(101, 1001)
    else:
        s.free(101)
    s.calls[1] = replace(s.calls[1], end=7)
    refs, h = replay(s, ps)
    assert not h.changes and not refs.references
    assert (2, "overlapping-mutation") in refs.unresolved
    assert (3, "overlapping-mutation") in refs.unresolved


def test_retired_client_numeric_reuse_starts_unknown_policy_again():
    s = Scenario()
    first = s.root(101)
    p = policy(s)
    s.free(101)
    second = s.root(101)
    q = policy(s, action=4)
    _, h = replay(s, [p, q])
    assert [c.client_generation for c in h.changes] == [(EPOCH, first), (EPOCH, second)]
    assert [c.before.entries for c in h.changes] == [None, None]
    assert h.changes[1].after.entries is None


@pytest.mark.parametrize(
    "fault", ["duplicate", "missing", "foreign", "status", "header", "bool", "reuse-context"]
)
def test_exact_original_policy_table_and_one_shot_replay_not_arbitrary_grants(fault):
    s = Scenario()
    s.root(101)
    p = policy(s)
    ps = [p]
    if fault == "duplicate":
        ps.append(p)
    elif fault == "missing":
        ps = []
    elif fault == "foreign":
        ps = [replace(p, invocation=("00000000-0000-4000-8000-000000000002", 2))]
    elif fault == "status":
        ps = [replace(p, control_status=1)]
    elif fault == "header":
        s.calls[-1] = replace(s.calls[-1], parameter_bytes=12)
    elif fault == "bool":
        ps = [replace(p, copied_request=(True, 1, 4, 0))]
    with pytest.raises(ValueError):
        c = context(s, ps)
        ownership.replay(c.batch, EPOCH, _capacity=1024, _inherited=c)
        c.finish()
        ownership.replay(c.batch, EPOCH, _capacity=1024, _inherited=c)


def test_same_committed_Raw_exposes_refined_obligations_without_rewriting_legacy_or_Gap():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    result = copied.decode(raw, scope, current=lambda: scope)
    # TEST material has type2 (not PID), so it MUST remain unmodeled.
    assert not result.policy_history.changes
    assert result.allocations.references == result.original.lineage.tasks.allocations.references
    assert result.policy_history.unmodeled_invocations and raw == before
    assert not result.physical_authority and not result.complete_policy_or_delegation_history


def pid_material(scope):
    """Fresh synthetic slot only; NOT alteration of any historical Raw."""
    raw = material(scope)
    frames = list(raw["frames"])
    row = bytearray(frames[2])
    struct.pack_into("<Q", row, 128 + 8, 4)  # TEST copied policy type4/action0
    frames[2] = bytes(row)
    return dict(raw, frames=tuple(frames))


def test_original_root_task_birth_and_native_retirement_are_not_cached_ProcID_or_fence():
    scope = tracescope()
    raw = pid_material(scope)
    before = deepcopy(raw)
    result = copied.decode(raw, scope, current=lambda: scope)
    old = result.original.lineage.tasks.allocations
    assert old.references.references[0][6] is None
    assert result.allocations.references.references[0][6] == 8
    assert result.policy_history.changes[0].after.entries == ((False, 1),)
    assert not result.policy_history.cached_client_process_identity_verified
    assert raw == before
