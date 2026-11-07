"""Closed-scope CPU withdrawal with TEST native/cluster, no GPU authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_live_pilot_gateway_recovery import adapter as adapter
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_maintenance import active as active
from test_pilot_gateway_maintenance import step
from test_pilot_gateway_scope_handoff import case as case

from scripts import pilot_gateway_maintenance as maintenance
from scripts import pilot_gateway_recovery as core


@pytest.fixture
def closed(active, monkeypatch):
    s = active.session
    v = active.value
    changed = maintenance.build(
        active.adapter.plan,
        active.frame,
        v["CPU_target"],
        v["origin"],
        v["generation"],
        closed_scope=True,
    )
    active.value = s.maintenance = changed
    s.closed_scope = True
    del s.guard_scope_handoff  # Exercise the real closed-scope branch, not TEST's old lambda.
    (active.directory / maintenance.PLAN).write_bytes(canonical(changed))
    state = active.adapter.state
    calls = []

    def current_closed(*_):
        calls.append("live closed custody")
        maintenance.check(not getattr(state, "scope_reopened", False), "TESTScopeNotClosed")
        return dict(state="Absent")

    def removed(*_):
        calls.append("original removed receipt")
        maintenance.check(not getattr(state, "exit_changed", False), "TESTRemovalChanged")

    monkeypatch.setattr(maintenance.live.destinations, "current_closed_scope", current_closed)
    monkeypatch.setattr(maintenance.admission, "verify_removed", removed)
    monkeypatch.setattr(
        maintenance.admission,
        "verify",
        lambda *_: pytest.fail("closed withdrawal must not demand or reinstall a global guard"),
    )
    namespace = s.plan["current_plan"]["execution_namespace"]["name"]
    for key in list(active.adapter.transport.objects):
        if key[1] == namespace:
            del active.adapter.transport.objects[key]  # TEST original scope cleanup.
    active.closed_checks = calls
    return active


def test_only_original_CPU_replicas_stop_without_recreating_scope_or_global_guard(closed):
    s = closed.session
    assert maintenance.validate(closed.value, closed.adapter.plan, closed.frame) == closed.value
    for name in maintenance.ORDER:
        before, after = (
            closed.value["changes"][name]["original"],
            closed.value["changes"][name]["desired"],
        )
        assert before["replicas"] == 1 and after["replicas"] == 0
        assert {k: v for k, v in before.items() if k != "replicas"} == {
            k: v for k, v in after.items() if k != "replicas"
        }
        assert step(closed, name)["CAS"] == 1
    posts = closed.adapter.transport.posts
    assert all(step(closed, name)["CAS"] == 0 for name in maintenance.ORDER)
    assert closed.adapter.transport.posts == posts
    result = s.verify()
    assert result["physical_release_fence_or_accounting_authority"] is False
    assert result["Unknown_released"] is False
    assert "live closed custody" in closed.closed_checks
    assert "original removed receipt" in closed.closed_checks


@pytest.mark.parametrize(
    "fault", ["scope_reopened", "exit_changed", "permission", "configuration", "foreign-Pod"]
)
def test_current_closed_custody_removed_guard_UID_and_CPU_configuration_before_every_effect(
    closed, fault
):
    step(closed, "pause-api")
    a = closed.adapter
    if fault in {"scope_reopened", "exit_changed"}:
        setattr(a.state, fault, True)
    elif fault == "permission":
        a.state.revoked = True
    elif fault == "configuration":
        key = tuple(maintenance.object_key(closed.frame["documents"][0]))
        a.transport.objects[key]["metadata"]["uid"] = str(uuid4())
    else:
        a.case.graph.pods[0]["metadata"]["uid"] = str(uuid4())
    before = a.transport.posts
    with pytest.raises(ValueError):
        step(closed, "pause-worker")
    assert a.transport.posts == before


@pytest.mark.parametrize("loss", ["before", "after"])
def test_closed_stop_response_loss_preserves_original_intent_and_never_resends(closed, loss):
    a = closed.adapter
    before = a.transport.posts
    a.transport.failure = loss
    with pytest.raises(TimeoutError):
        step(closed, "pause-api")
    a.transport.failure = None
    if loss == "after":
        assert step(closed, "pause-api")["CAS"] == 0
    else:
        with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
            step(closed, "pause-api")
    assert a.transport.posts == before + 1


@pytest.mark.parametrize("fault", ["CPU", "DB", "incomplete", "writer"])
def test_closed_scope_or_Pod_absence_does_not_replace_positive_CPU_DB_quiescence(closed, fault):
    if fault == "writer":
        with core._lock(closed.directory), pytest.raises(ValueError, match="AlreadyRunning"):
            step(closed, "pause-api")
        return
    step(closed, "pause-api")
    if fault != "incomplete":
        step(closed, "pause-worker")
    closed.adapter.state.bad_CPU = fault == "CPU"
    closed.adapter.state.busy = fault == "DB"
    with pytest.raises(ValueError):
        closed.session.verify()
    assert not (closed.directory / "maintenance-complete.json").exists()


def test_closed_mode_cannot_be_rehashed_into_resume_or_unknown_parameter(closed):
    changed = copy.deepcopy(closed.value)
    changed["changes"]["pause-api"]["desired"]["replicas"] = 1
    changed["plan_sha256"] = digest({k: v for k, v in changed.items() if k != "plan_sha256"})
    with pytest.raises(ValueError):
        maintenance.validate(changed, closed.adapter.plan, closed.frame)
    for invalid in (1, "true", None):
        with pytest.raises(ValueError, match="ClosedScopeModeInvalid"):
            maintenance.build(
                closed.adapter.plan,
                closed.frame,
                closed.value["CPU_target"],
                closed.value["origin"],
                str(uuid4()),
                closed_scope=invalid,
            )


def test_historical_anchor_exception_never_applies_to_gateway_Secret_or_other_kind(closed):
    s, p = closed.session, closed.adapter.plan
    ns = p["current_plan"]["execution_namespace"]["name"]
    assert s.historical_anchor(p, ["Secret", ns, "original-engine"])
    assert not s.historical_anchor(p, ["Secret", p["current_plan"]["namespace"], "gateway-config"])
    assert not s.historical_anchor(p, ["Deployment", ns, "user-engine"])
    assert not s.historical_anchor(p, ["Secret", "unrelated-namespace", "engine"])
