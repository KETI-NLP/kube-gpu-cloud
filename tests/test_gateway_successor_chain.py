"""Bounded same-project successor custody; TEST scopes are not live authority."""

import copy
from contextlib import contextmanager
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from gpu_platform_evidence import digest
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_scope_handoff import case as case
from test_pilot_gateway_scope_handoff import scope

from scripts import pilot_gateway_scope_destinations as destinations
from scripts import pilot_gateway_scope_handoff as handoff


def successor(case, predecessor=None):
    previous = predecessor or case.value
    closed = copy.deepcopy(previous["next_scope"])
    closed["state"] = "Absent"
    closed["revision"] += 1
    for obj in closed["objects"]:
        obj["state"] = "Absent"
    values = handoff.scope_input(closed)
    values["expires_at"] = (
        datetime.fromisoformat(previous["captured_at"]) + timedelta(hours=3)
    ).isoformat()
    new, core, pins = scope(closed["project_id"], closed["tenant_id"], values, "Ready")
    return handoff.build(
        case.parent,
        previous["next_owner"][0],
        closed,
        new,
        [core, pins],
        previous["captured_at"],
        predecessor_handoff=previous,
    )


def test_second_handoff_keeps_original_bundle_and_TLS_bytes(case):
    parent, first = copy.deepcopy((case.parent, case.value))
    second = successor(case)
    assert handoff.validate(case.parent, second) == second
    objects = handoff.initial_objects(case.parent, second)
    changes = [(a, b) for a, b in zip(parent["initial"], objects, strict=True) if a != b]
    assert len(changes) == 3
    for original, moved in changes:
        before = copy.deepcopy(moved)
        before["metadata"]["namespace"] = original["metadata"]["namespace"]
        assert before == original
    assert case.parent == parent and case.value == first
    assert second["original_core"] == first["next_owner"][0]
    assert second["predecessor_handoff"] == first
    assert not second["allocation_fence_or_accounting_authority"]


@pytest.mark.parametrize("fault", ["hash", "owner", "namespace", "drop", "expand", "extra"])
def test_rehashed_chain_cannot_replace_predecessor_owner_namespace_or_policy(case, fault):
    changed = successor(case)
    if fault == "hash":
        changed["predecessor_handoff"]["sha256"] = "0" * 64
    elif fault == "owner":
        changed["original_core"]["command_id"] = str(uuid4())
    elif fault == "namespace":
        changed["closed_scope"]["objects"][0]["observed_uid"] = str(uuid4())
    elif fault == "drop":
        del changed["predecessor_handoff"]
    elif fault == "expand":
        changed["next_scope"]["resources"]["gpu"] += 1
    else:
        changed["predecessor_handoff"]["invented"] = True
    changed["sha256"] = digest({k: v for k, v in changed.items() if k != "sha256"})
    with pytest.raises(ValueError):
        handoff.validate(case.parent, changed)


def test_chain_bound_rejects_before_recursing_beyond_supported_history(case):
    current = case.value
    for _ in range(handoff.MAX_HANDOFFS - 1):
        current = successor(case, current)
    assert handoff.validate(case.parent, current) == current
    with pytest.raises(ValueError, match="LineageTooDeep"):
        successor(case, current)


@pytest.mark.parametrize(
    "fault", [None, "ancestor-active", "ancestor-command", "ancestor-group", "ancestor-UID"]
)
def test_live_read_rechecks_all_closed_ancestors_not_saved_Ready_snapshots(
    case, monkeypatch, fault
):
    value = successor(case)
    views = {
        v["scope_id"]: copy.deepcopy(v)
        for v in (case.old, value["closed_scope"], value["next_scope"])
    }
    ancestor_id = UUID(case.old["scope_id"])
    if fault == "ancestor-active":
        views[str(ancestor_id)]["state"] = "Ready"
    if fault == "ancestor-UID":
        views[str(ancestor_id)]["objects"][0]["observed_uid"] = str(uuid4())
    # The immutable root namespace UID also anchors the historical first handoff.
    # Live closed scope validation is paired below with that recorded UID check.
    calls = []

    @contextmanager
    def uow():
        calls.append("READ ONLY TEST")
        yield SimpleNamespace(
            serving_scopes=SimpleNamespace(
                any=lambda sid: dict(
                    id=sid,
                    ownership_token=UUID(
                        case.core["ownership_token"]
                        if sid == ancestor_id
                        else value["original_core"]["ownership_token"]
                    ),
                    view=views[str(sid)],
                ),
                command=lambda sid, _: dict(
                    goal="Apply",
                    state="Failed"
                    if sid == ancestor_id and fault == "ancestor-command"
                    else "Done",
                ),
                active_commands=lambda _: False,
                active_group=lambda row: row["id"] == ancestor_id and fault == "ancestor-group",
            ),
            credit_management=SimpleNamespace(
                now=lambda: datetime.fromisoformat(value["captured_at"])
            ),
        )

    monkeypatch.setattr(destinations, "scope_view", lambda _, row: copy.deepcopy(row["view"]))
    monkeypatch.setattr(
        destinations, "current_owner_snapshot", lambda *_: copy.deepcopy(value["next_owner"])
    )
    db = SimpleNamespace(uow=uow)
    if fault is None:
        assert destinations.current_scope(db, case.parent, value) == value
    else:
        with pytest.raises(ValueError):
            destinations.current_scope(db, case.parent, value)
    assert calls == ["READ ONLY TEST"]


@pytest.mark.parametrize(
    "fault", [None, "Ready", "Unknown", "owner", "uid", "command", "group", "lease"]
)
def test_closed_scope_read_is_not_a_Ready_or_expiry_fallback(case, monkeypatch, fault):
    closed = copy.deepcopy(case.new)
    closed["revision"] += 1
    closed["state"] = "Absent"
    for obj in closed["objects"]:
        obj["state"] = "Absent"
    if fault in {"Ready", "Unknown"}:
        closed["state"] = fault
    if fault == "uid":
        closed["objects"][0]["observed_uid"] = str(uuid4())
    rows = {
        UUID(case.old["scope_id"]): dict(
            id=UUID(case.old["scope_id"]),
            ownership_token=UUID(case.core["ownership_token"]),
            view=case.old,
        ),
        UUID(case.new["scope_id"]): dict(
            id=UUID(case.new["scope_id"]),
            ownership_token=uuid4()
            if fault == "owner"
            else UUID(case.next_owner[0]["ownership_token"]),
            view=closed,
        ),
    }

    @contextmanager
    def uow():
        yield SimpleNamespace(
            serving_scopes=SimpleNamespace(
                any=rows.get,
                command=lambda *_: dict(
                    goal="Apply", state="Failed" if fault == "command" else "Done"
                ),
                active_commands=lambda _: fault == "lease",
                active_group=lambda _: fault == "group",
            )
        )

    monkeypatch.setattr(destinations, "scope_view", lambda _, row: copy.deepcopy(row["view"]))
    db = SimpleNamespace(uow=uow)
    if fault is None:
        assert destinations.current_closed_scope(db, case.parent, case.value) == closed
    else:
        with pytest.raises(ValueError):
            destinations.current_closed_scope(db, case.parent, case.value)
