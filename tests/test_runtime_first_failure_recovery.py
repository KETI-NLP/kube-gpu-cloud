"""Real fresh DB/API/CAS/accounting; ports/Kubernetes/native positives are TEST."""

# ruff: noqa: F811
import copy
import json
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from gpu_platform_client.client import ApiError
from test_admit_user_serving import admission_case, journey  # noqa: F401
from test_quota_accounting import query
from test_runtime_first_serving import scenario  # noqa: F401
from test_runtime_submitted_members import submitted  # noqa: F401

from scripts import runtime_first_serving as module


def controls(s):
    deployment = dict(id=s.group["deployment_id"], revision=4, state="ExecutionPending")
    calls = []

    def stop(*args):
        calls.append(args)
        return deployment | dict(revision=5, state="ExecutionUnknown")

    owner = SimpleNamespace(
        serving_group=lambda _: copy.deepcopy(s.group),
        serving_deployment=lambda _: copy.deepcopy(deployment),
        stop_serving=stop,
    )
    return owner, deployment, calls


def test_original_poll_loss_denies_native_but_current_central_stop_is_independent(scenario):
    s = scenario
    s.admission()
    assert s.sequence.observe_originals_once()
    s.failures.add("current")
    assert not s.sequence.observe_originals_once() and s.sequence.phase == "uncertain"
    owner, _, calls = controls(s)
    result = s.sequence.stop_group_once(owner, 4, str(uuid4()))
    assert result["state"] == "ExecutionUnknown" and len(calls) == 1
    with pytest.raises(ValueError):
        s.sequence.launch_once()
    with pytest.raises(ValueError):
        s.sequence.stop_group_once(owner, 5, str(uuid4()))
    observed = s.sequence.observe_stop_once(owner)
    assert not observed["stop_reissued"] and not observed["physical_or_accounting_authority"]
    assert len(calls) == 1 and not any(p.closed for p in s.originals.values())
    raw = b"\n".join(p.read_bytes() for p in s.path.glob("*.json"))
    assert b"fixture-secret" not in raw


@pytest.mark.parametrize(
    "failure", ["revision", "group", "deployment", "receipt", "unissued", "invalid-key"]
)
def test_stop_binding_denied_before_intent_without_guess_or_host_adoption(scenario, failure):
    s = scenario
    if failure != "unissued":
        s.admission()
    owner, deployment, calls = controls(s)
    if failure == "revision":
        deployment["revision"] = 5
    if failure == "group":
        s.group["id"] = str(uuid4())
    if failure == "deployment":
        deployment["id"] = str(uuid4())
    if failure == "receipt":
        s.sequence.admission["group_id"] = str(uuid4())
    key = "invalid" if failure == "invalid-key" else str(uuid4())
    with pytest.raises(ValueError):
        s.sequence.stop_group_once(owner, 4, key)
    assert calls == [] and not s.sequence.stop_attempted
    assert not list(s.path.glob("*-central-stop-intent.json"))


@pytest.mark.parametrize("failure", ["lost", "denied", "interrupt"])
def test_stop_response_loss_or_denial_never_resends_or_discloses_error(scenario, failure):
    s = scenario
    s.admission()
    owner, _, calls = controls(s)

    def stop(*args):
        calls.append(args)
        error = KeyboardInterrupt if failure == "interrupt" else OSError
        raise error("TEST-private-stop-error")

    owner.stop_serving = stop
    with pytest.raises((OSError, KeyboardInterrupt)):
        s.sequence.stop_group_once(owner, 4, str(uuid4()))
    assert s.sequence.phase == "central-stop-uncertain"
    for _ in range(2):
        assert not s.sequence.observe_stop_once(owner)["stop_reissued"]
    with pytest.raises(ValueError):
        s.sequence.stop_group_once(owner, 4, str(uuid4()))
    assert len(calls) == 1
    assert b"TEST-private-stop-error" not in b"".join(p.read_bytes() for p in s.path.glob("*.json"))


def test_central_stop_does_not_block_same_original_minimal_rollback(scenario):
    s = scenario
    s.admission()
    s.sequence.observe_members_once(s.owner, s.read_pods)
    s.observer.available = True
    assert s.sequence.launch_once()
    owner, _, _ = controls(s)
    s.sequence.stop_group_once(owner, 4, str(uuid4()))
    s.failures.add("current")
    s.sequence.rollback()
    assert s.sequence.phase == "restored"
    assert len(s.sequence.restored) == 2


def test_poll_timeout_reobserves_same_ports_without_automatic_resume_or_stop(scenario):
    s = scenario
    s.admission()
    port = next(iter(s.originals.values()))
    original = port.current
    port.current = lambda: (_ for _ in ()).throw(TimeoutError("TEST-pending-not-dead"))
    assert not s.sequence.observe_originals_once()
    port.current = original
    assert s.sequence.observe_originals_once()
    assert s.sequence.phase == "uncertain" and not s.sequence.stop_attempted
    with pytest.raises(ValueError):
        s.sequence.launch_once()


@pytest.mark.parametrize(
    "dispatch,fault",
    [(False, None), (True, None), (True, "lost"), (True, "authority"), (True, "CAS")],
)
def test_real_central_Unissued_cancel_or_Issued_Unknown_recovery_with_lost_original(
    h, journey, tmp_path, monkeypatch, dispatch, fault
):
    row, profile, _, _, worker, _, _ = journey.case
    lost = []

    def current():
        if lost:
            raise OSError("TEST-original-lost")

    def node():
        return SimpleNamespace(
            **{
                k: current if k == "current" else lambda *a: None
                for k in (
                    "current",
                    "bind",
                    "activate",
                    "observe_activation",
                    "start",
                    "stop",
                    "restore",
                    "restored_ready",
                    "close",
                )
            }
        )

    boots = {n["uid"]: str(uuid4()) for n in profile["runtime"]["nodes"]}
    sequence = module.OriginalServingSequence(
        {u: node() for u in boots},
        SimpleNamespace(preflight=lambda: None, prepare=lambda *a: None, ready=lambda *a: False),
        boots,
        tmp_path / "recovery",
    )
    monkeypatch.setattr(
        module, "admit", lambda *a, **kw: journey.run(before_effect=kw["before_effect"])
    )
    sequence.request_admission(
        journey.owner,
        journey.operator,
        row["id"],
        profile["profile_id"],
        row["revision"],
        {},
        {},
        {},
        {},
        network=None,
        policy_hashes={},
    )
    if dispatch:
        assert worker.once()
    lost.append(True)
    assert not sequence.observe_originals_once()
    revision = journey.owner.serving_deployment(row["id"])["revision"]
    before = journey.owner.serving_deployment(row["id"])
    holds_before = query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")
    if fault == "lost":
        journey.lose = ":stop"
    if fault in {"authority", "CAS"}:

        def changed(request):
            if request.url.path.endswith(":stop"):
                journey.before = None
                if fault == "authority":
                    request.headers["Authorization"] = "Bearer TEST-revoked"
                else:
                    journey.owner.stop_serving(
                        row["id"], revision, "TEST-competing-stop", str(uuid4())
                    )

        journey.before = changed
        with pytest.raises(ApiError) as denied:
            sequence.stop_group_once(journey.owner, revision, str(uuid4()))
        assert denied.value.status == (401 if fault == "authority" else 412)
    elif fault == "lost":
        with pytest.raises(httpx.ReadError):
            sequence.stop_group_once(journey.owner, revision, str(uuid4()))
    else:
        sequence.stop_group_once(journey.owner, revision, str(uuid4()))
    if dispatch and fault != "authority":
        assert worker.once()
    observed = sequence.observe_stop_once(journey.owner)
    assert observed["state"] == (
        before["state"] if fault == "authority" else "ExecutionUnknown" if dispatch else "Stopped"
    )
    assert observed["group_state"] == (
        "Submitted" if fault == "authority" else "ApiAbsent" if dispatch else "Stopped"
    )
    holds = query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")
    assert holds == (
        holds_before if fault == "authority" else [{"state": "Unknown"}] if dispatch else []
    )
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.usage_intervals")
    assert sum(m == "POST" and p.endswith(":stop") for m, p in journey.calls) == (
        2 if fault == "CAS" else 1
    )
    with pytest.raises(ValueError):
        sequence.stop_group_once(journey.owner, revision, str(uuid4()))
    assert not json.loads(next(sequence.root.glob("*-central-stop-intent.json")).read_bytes())[
        "physical_or_accounting_authority"
    ]
