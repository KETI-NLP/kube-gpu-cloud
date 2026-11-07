"""Closed withdrawal is not a launch grant; require the exact current successor."""

import copy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical
from test_gateway_maintenance_resume import paused as paused
from test_gateway_successor_chain import successor
from test_live_pilot_gateway_recovery import adapter as adapter
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_maintenance import active as active
from test_pilot_gateway_scope_handoff import case as case

from scripts import pilot_gateway_maintenance as maintenance
from scripts import pilot_gateway_recovery as core
from scripts import resume_pilot_gateway as resume


def test_closed_stop_cannot_resume_in_expired_scope_or_unrelated_branch(paused):
    prior = paused.previous
    stopped = maintenance.build(
        prior,
        paused.plan["maintenance_resume"]["activation"],
        paused.plan["maintenance_resume"]["maintenance"]["CPU_target"],
        paused.plan["maintenance_resume"]["maintenance"]["origin"],
        str(uuid4()),
        closed_scope=True,
    )
    record = dict(paused.plan["maintenance_resume"], maintenance=stopped)
    with pytest.raises(ValueError, match="ClosedScopeSuccessorRequired"):
        core.build(
            prior["parent"],
            paused.plan["current_plan"],
            paused.plan["originals"],
            stopped["CPU_target"]["retired_uids"],
            str(uuid4()),
            scope_handoff=prior["scope_handoff"],
            maintenance_resume=record,
            runtime_update=paused.update,
        )
    proposal = successor(paused.a.case)
    p = copy.deepcopy(paused.plan["current_plan"])
    p["execution_namespace"] = proposal["execution_namespace"]
    originals = copy.deepcopy(paused.plan["originals"])
    for row in originals:
        if row["metadata"].get("namespace") == prior["current_plan"]["execution_namespace"]["name"]:
            row["metadata"]["namespace"] = p["execution_namespace"]["name"]
    value = core.build(
        prior["parent"],
        p,
        originals,
        stopped["CPU_target"]["retired_uids"],
        str(uuid4()),
        scope_handoff=proposal,
        maintenance_resume=record,
        runtime_update=paused.update,
    )
    assert core.validate(value) == value
    assert resume.guard_was_removed(value) is True
    assert resume.guard_was_removed(paused.plan) is False
    assert value["parent"] == prior["parent"]
    assert value["scope_handoff"]["predecessor_handoff"] == prior["scope_handoff"]


@pytest.mark.parametrize(
    "fault", [None, "missing", "bundle", "lineage", "parent", "closed", "Ready", "renewal"]
)
def test_prepare_selects_only_pinned_destinations_and_live_closed_and_Ready_custody(
    case, monkeypatch, fault
):
    directory = case.prepared.tmp / "successor-destinations"
    directory.mkdir(mode=0o700)
    proposal = successor(case)
    origin = {
        k: k + "-TEST"
        for k in ("bundle", "bundle_sha256", "history", "history_sha256", "target", "target_sha256")
    }
    value = dict(origin, handoff=proposal, subject="TEST")
    if fault == "bundle":
        value["bundle"] += "-other"
    if fault == "lineage":
        value["handoff"] = case.value
    (directory / resume.live.destinations.PLAN).write_bytes(canonical(value))
    (directory / resume.live.destinations.PLAN).chmod(0o600)
    (directory / "install-history.sqlite").write_bytes(b"TEST-original-completed-CREATE-history")
    (directory / "install-history.sqlite").chmod(0o600)
    calls = []

    def closed(*_):
        calls.append("closed")
        resume.check(fault != "closed", "TESTNotClosed")

    def current(*_):
        calls.append("Ready")
        resume.check(fault != "Ready", "TESTNotReady")
        return proposal

    def compatible(*_):
        calls.append("compatible")
        resume.check(fault != "renewal", "TESTApprovalRevoked")

    monkeypatch.setattr(
        resume.live.destinations, "validate", lambda _: {} if fault == "parent" else case.parent
    )
    monkeypatch.setattr(resume.live.destinations, "current_closed_scope", closed)
    monkeypatch.setattr(resume.live.destinations, "current_scope", current)
    monkeypatch.setattr(resume.live.destinations, "compatible", compatible)
    before = copy.deepcopy(origin)
    args = (None, case.parent, dict(scope_handoff=case.value), dict(closed_scope=True), origin)
    if fault is not None:
        with pytest.raises(ValueError):
            resume.resume_scope(*args, None if fault == "missing" else directory)
    else:
        chosen, after = resume.resume_scope(*args, directory)
        assert chosen == proposal and calls == ["closed", "Ready", "compatible"]
        assert after["destinations_directory"] == str(directory)
        assert after["destinations_history_sha256"] == resume.sha(
            directory / "install-history.sqlite"
        )
    assert origin == before


def test_legacy_Ready_resume_cannot_silently_switch_destinations(case):
    with pytest.raises(ValueError, match="UnexpectedSuccessorDestinations"):
        resume.resume_scope(
            None, case.parent, dict(scope_handoff=case.value), {}, {}, case.prepared.tmp
        )


@pytest.mark.parametrize("closed", [False, True])
def test_guard_mode_is_explicit_and_partial_generation_inherits_it(closed):
    source = dict(maintenance_resume=dict(maintenance=dict(closed_scope=closed)))
    partial = dict(partial_resume=dict(predecessor=source))
    assert resume.guard_was_removed(source) is closed
    assert resume.guard_was_removed(partial) is closed


@pytest.mark.parametrize("changed", [False, True])
def test_resuming_after_closed_stop_rechecks_original_removal_not_present_guard(
    paused, monkeypatch, changed
):
    s = paused.session
    # Isolate guard dispatch; canonical closed-stop/successor validation is
    # exercised above. Existing whole-file tests cover the remaining live guard.
    s.plan["maintenance_resume"]["maintenance"]["closed_scope"] = True
    monkeypatch.setattr(resume.live.Session, "guard", lambda *_: None)
    monkeypatch.setattr(s, "_inputs_current", lambda **_: None)
    calls = []

    def removed(*_):
        calls.append("original removal")
        resume.check(not changed, "TESTRetainedRemovalChanged")

    monkeypatch.setattr(resume.admission, "verify_removed", removed)
    monkeypatch.setattr(
        resume.admission, "verify", lambda *_: pytest.fail("must not reinstall the removed guard")
    )
    before = paused.a.transport.posts
    if changed:
        with pytest.raises(ValueError, match="RetainedRemovalChanged"):
            s.guard(s.plan)
    else:
        s.guard(s.plan)
    assert calls == ["original removal"] and paused.a.transport.posts == before


def test_closed_preserved_namespaces_never_treat_absent_execution_namespace_as_present():
    s = maintenance.ReadSession.__new__(maintenance.ReadSession)
    s.closed_scope = True
    s.gh = SimpleNamespace(rows=lambda *_: [dict(uid="TEST-original-gateway-UID")])
    p = dict(
        namespace="gateway",
        product_namespace=dict(name="product", uid="TEST-product-UID"),
        execution_namespace=dict(name="expired", uid="TEST-absent-UID"),
    )
    assert s.preserved_namespaces(p) == {
        "gateway": "TEST-original-gateway-UID",
        "product": "TEST-product-UID",
    }
    s.gh = SimpleNamespace(rows=lambda *_: [])
    with pytest.raises(ValueError, match="OriginalNamespaceMissing"):
        s.preserved_namespaces(p)


def test_maintenance_reuses_durable_gateway_directory_custody():
    assert maintenance._directory is core._directory


@pytest.mark.parametrize("closed", [False, True])
def test_completed_pause_keeps_legacy_hash_set_and_pins_new_closed_ancestry(
    tmp_path, monkeypatch, closed
):
    directory, previous = tmp_path / "stop", tmp_path / "gateway"
    directory.mkdir(mode=0o700)
    previous.mkdir(mode=0o700)
    (previous / "input-history").mkdir(mode=0o700)
    value = dict(plan_sha256="TEST-stop", **({"closed_scope": True} if closed else {}))
    frame = dict(TEST="original activation")
    complete = dict(
        plan_sha256=value["plan_sha256"], physical_release_fence_or_accounting_authority=False
    )
    for name in (
        maintenance.PLAN,
        "maintenance-complete.json",
        "intent-pause-api.json",
        "done-pause-api.json",
        "intent-pause-worker.json",
        "done-pause-worker.json",
    ):
        p = directory / name
        p.write_bytes(
            canonical(
                value
                if name == maintenance.PLAN
                else complete
                if name == "maintenance-complete.json"
                else {}
            )
        )
        p.chmod(0o600)
    for name in (
        resume.live.CONTEXT,
        "recovery-plan.json",
        "activation.private.json",
        "sealed.json",
        "input-receipt.json",
        "input-history/install-history.sqlite",
    ):
        p = previous / name
        p.write_bytes(canonical(frame if name == "activation.private.json" else {}))
        p.chmod(0o600)
    inherited = tmp_path / "original-ancestor.json"
    inherited.write_bytes(b"TEST-original-immutable-ancestor")
    inherited.chmod(0o600)
    monkeypatch.setattr(resume.live, "load", lambda _: (previous, dict(resume_origin={}), {}))
    monkeypatch.setattr(maintenance, "validate", lambda *_: None)
    monkeypatch.setattr(core, "cas_done", lambda *_, **__: True)
    calls = []

    def source(*_):
        calls.append("original ancestor")
        return None, None, {str(inherited): resume.sha(inherited)}

    monkeypatch.setattr(resume, "source_files", source)
    files = resume.maintenance_files(directory, previous)[2]
    assert (str(inherited) in files) is closed
    assert (str(previous / "input-receipt.json") in files) is closed
    assert calls == (["original ancestor"] if closed else [])
