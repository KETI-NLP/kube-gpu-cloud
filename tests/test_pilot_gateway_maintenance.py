"""Synthetic maintenance transport + actual local immutable journals, not GPU proof."""

import copy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_live_pilot_gateway_recovery import adapter as adapter
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_scope_handoff import case as case

from scripts import pilot_gateway_maintenance as maintenance
from scripts import pilot_gateway_recovery as core
from scripts import prepare_pilot_gateway_recovery as preparation
from scripts import run_pilot_gateway_recovery as live
from scripts.install_release_pilot_bundle import Installer, object_key


@pytest.fixture
def active(adapter, monkeypatch):
    s = adapter.session
    for step in core.ORDER:
        core.cas_step(s, adapter.directory, adapter.plan, step)
    frame = core.fresh_activation(adapter.plan, adapter.case.graph.pods, adapter.case.graph.sets)
    root = adapter.directory
    (root / "activation.private.json").write_bytes(canonical(frame))
    (root / "activation.private.json").chmod(0o600)
    activation = root / "activation-history"
    activation.mkdir(mode=0o700)
    j = Installer(activation, dict(activation_sha256=digest(frame)))
    try:
        objects = [j.create(o, adapter.transport) for o in frame["documents"]]
    finally:
        j.close()
    sealed = dict(
        activation_sha256=digest(frame),
        resources=[dict(key=object_key(o), uid=o["metadata"]["uid"]) for o in objects],
    )
    (root / "sealed.json").write_bytes(canonical(sealed))
    (root / "sealed.json").chmod(0o600)
    directory = adapter.case.prepared.tmp / "maintenance"
    directory.mkdir(mode=0o700)
    p = adapter.plan["current_plan"]
    target = dict(
        namespace=p["namespace"],
        node_uid=p["node"]["uid"],
        boot_id=p["node"]["boot_id"],
        retired_uids=list(frame["Pod_UIDs"].values()),
        retired_addresses=["10.42.1.30", "10.42.1.31"],
    )
    origin = dict(
        gateway_directory=str(root),
        activation_sha256=maintenance.file_sha(root / "activation.private.json"),
        sealed_sha256=maintenance.file_sha(root / "sealed.json"),
        activation_history_sha256=maintenance.file_sha(activation / "install-history.sqlite"),
        guard_directory=str(directory),
        guard_plan_sha256="a" * 64,
    )
    value = maintenance.build(adapter.plan, frame, target, origin, str(uuid4()))
    (directory / maintenance.PLAN).write_bytes(canonical(value))
    (directory / maintenance.PLAN).chmod(0o600)
    s.__class__ = maintenance.Session
    s.maintenance_directory, s.maintenance, s.maintenance_ready = directory, value, True
    s.maintenance_current = s.stack.enter_context(core.journal_guard(directory))
    s.activation, s.activation_current = s.stack.enter_context(
        preparation.original_history(activation, origin["activation_history_sha256"])
    )
    s.admission_journal = s.admission = s.guard_plan = None
    monkeypatch.setattr(
        maintenance.admission,
        "verify",
        lambda *_: maintenance.check(
            not getattr(adapter.state, "guard_revoked", False), "TESTAdmissionGuardGone"
        ),
    )
    monkeypatch.setattr(
        maintenance,
        "_access",
        lambda *_a, **_k: live.check(not adapter.state.revoked, "TESTPermissionRevoked"),
    )
    monkeypatch.setattr(
        s,
        "active_commands",
        lambda: maintenance.check(
            not getattr(adapter.state, "commands", False), "ActiveCommandsRemain"
        ),
    )
    yield SimpleNamespace(adapter=adapter, session=s, directory=directory, value=value, frame=frame)
    s.close()


def step(active, name):
    return core.guarded_cas_step(
        active.session,
        active.directory,
        active.value,
        name,
        order=maintenance.ORDER,
        contract=maintenance.CONTRACT,
        marker=maintenance.MARKER,
    )


def test_original_active_lineage_only_replica_changes_and_two_CAS_restart_replay(active):
    value, previous = active.value, active.adapter.plan
    assert maintenance.validate(value, previous, active.frame) == value
    for name in maintenance.ORDER:
        original = previous["changes"][name.replace("pause", "resume")]
        change = value["changes"][name]
        assert change["original"] == original["desired"]
        assert change["desired"] == previous["changes"][name]["desired"]
        assert step(active, name)["CAS"] == 1
    count = active.adapter.transport.posts
    assert all(step(active, name)["CAS"] == 0 for name in maintenance.ORDER)
    result = active.session.verify()
    assert active.adapter.transport.posts == count
    assert (
        not result["physical_release_fence_or_accounting_authority"]
        and not result["Unknown_released"]
    )
    assert not result["CPU_and_own_role_DB_quiescence"][
        "physical_release_fence_or_accounting_authority"
    ]


@pytest.mark.parametrize(
    "fault", ["generation", "GPU", "namespace", "uid", "replicas", "extra", "guard"]
)
def test_self_rehashed_plan_cannot_expand_canonical_transition(active, fault):
    v = copy.deepcopy(active.value)
    if fault == "generation":
        v["generation"] = "TEST-not-UUID"
    elif fault == "GPU":
        v["changes"]["pause-worker"]["desired"]["template"]["spec"]["containers"][0]["resources"][
            "limits"
        ]["nvidia.com/gpu"] = "1"
    elif fault == "namespace":
        v["CPU_target"]["namespace"] = "gpu-platform-serving-gateway-foreign"
    elif fault == "uid":
        v["CPU_target"]["retired_uids"][0] = str(uuid4())
    elif fault == "replicas":
        v["changes"]["pause-api"]["desired"]["replicas"] = 1
    elif fault == "guard":
        v["origin"]["extra_guard"] = "TEST-bypass"
    else:
        v["extra"] = True
    v["plan_sha256"] = digest({k: x for k, x in v.items() if k != "plan_sha256"})
    with pytest.raises(ValueError):
        maintenance.validate(v, active.adapter.plan, active.frame)


@pytest.mark.parametrize(
    "fault",
    [
        "guard",
        "approval",
        "configuration",
        "activation",
        "foreign-Pod",
        "completed-resume",
        "commands",
        "directory",
    ],
)
def test_current_ownership_and_withdrawal_are_rechecked_before_next_effect(active, fault):
    step(active, "pause-api")
    a = active.adapter
    if fault == "guard":
        a.state.guard_revoked = True
    elif fault == "approval":
        a.state.revoked = True
    elif fault == "configuration":
        key = tuple(object_key(active.frame["documents"][0]))
        a.transport.objects[key]["metadata"]["uid"] = str(uuid4())
    elif fault == "activation":
        (a.directory / "activation.private.json").write_bytes(b"{}")
    elif fault == "foreign-Pod":
        a.case.graph.pods[0]["metadata"]["uid"] = str(uuid4())
    elif fault == "completed-resume":
        change = active.value["changes"]["pause-api"]
        a.transport.objects[tuple(change["key"])]["spec"] = copy.deepcopy(change["original"])
    elif fault == "commands":
        a.state.commands = True
    else:
        old = active.directory.with_name("moved-maintenance")
        active.directory.rename(old)
        active.directory.mkdir(mode=0o700)
    count = a.transport.posts
    with pytest.raises((ValueError, OSError)):
        step(active, "pause-worker")
    assert a.transport.posts == count


@pytest.mark.parametrize("loss", ["before", "after"])
def test_maintenance_CAS_response_loss_reuses_original_intent_never_resends(active, loss):
    a = active.adapter
    before = a.transport.posts
    a.transport.failure = loss
    with pytest.raises(TimeoutError):
        step(active, "pause-api")
    a.transport.failure = None
    if loss == "before":
        with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
            step(active, "pause-api")
    else:
        assert step(active, "pause-api")["CAS"] == 0
    assert a.transport.posts == before + 1


@pytest.mark.parametrize("fault", ["CPU", "DB", "incomplete"])
def test_quiescence_requires_both_trusted_CPU_and_own_role_DB_not_Pod_absence(active, fault):
    step(active, "pause-api")
    if fault != "incomplete":
        step(active, "pause-worker")
    active.adapter.state.bad_CPU = fault == "CPU"
    active.adapter.state.busy = fault == "DB"
    with pytest.raises(ValueError):
        active.session.verify()
    assert not (active.directory / "maintenance-complete.json").exists()


def test_unrelated_first_generation_resume_cannot_claim_paused_success(active):
    step(active, "pause-api")
    with pytest.raises(ValueError, match="CompletedStateChanged"):
        core.cas_step(active.session, active.adapter.directory, active.adapter.plan, "resume-api")


def test_same_journal_writer_competition_is_denied_before_effect(active):
    before = active.adapter.transport.posts
    with core._lock(active.directory), pytest.raises(ValueError, match="AlreadyRunning"):
        step(active, "pause-api")
    assert active.adapter.transport.posts == before


def test_read_only_preparation_session_can_never_invoke_original_resume_mutation():
    session = maintenance.ReadSession.__new__(maintenance.ReadSession)
    with pytest.raises(ValueError, match="ReadOnlySession"):
        session._replace({}, False)


def test_post_launch_policy_is_not_recovery_or_launch_authority_but_allows_CPU_withdrawal(active):
    s, a = active.session, active.adapter
    key = tuple(a.plan["changes"]["policy"]["key"])
    a.transport.objects[key]["spec"]["podSelector"] = {
        "matchLabels": {"TEST-post-launch": "changed"}
    }
    original = copy.copy(s)
    original.__class__ = live.Session
    with pytest.raises(ValueError, match="ConsumerCASLineageChanged"):
        original.guard(a.plan)
    s.guard(active.value)
    assert step(active, "pause-api")["CAS"] == 1
    a.transport.objects[key]["metadata"]["uid"] = str(uuid4())
    before = a.transport.posts
    with pytest.raises(ValueError, match="AnchorChanged"):
        step(active, "pause-worker")
    assert a.transport.posts == before
