"""Real fresh /tmp DB/API cancellation; node and Kubernetes ports are TEST only."""

# ruff: noqa: F811
import json
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from gpu_platform_client.client import ApiError
from test_admit_user_serving import admission_case, journey  # noqa: F401
from test_quota_accounting import query
from test_user_serving_unknown_recovery_audit import protected

from scripts import runtime_first_serving as module


def sequence_for(journey, tmp_path, monkeypatch):
    lost = []

    def current():
        if lost:
            raise OSError("TEST-original-owner-lost")

    def node():
        return SimpleNamespace(
            **{
                name: current if name == "current" else lambda *args: None
                for name in (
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

    boots = {node["uid"]: str(uuid4()) for node in journey.case[1]["runtime"]["nodes"]}
    sequence = module.OriginalServingSequence(
        {uid: node() for uid in boots},
        SimpleNamespace(preflight=lambda: None, prepare=lambda *a: None, ready=lambda *a: False),
        boots,
        tmp_path / "original-sequence",
    )
    monkeypatch.setattr(
        module,
        "admit",
        lambda *args, **kwargs: journey.run(
            **{
                name: value
                for name, value in kwargs.items()
                if name in {"before_effect", "on_group_prepared"}
            }
        ),
    )

    def admit():
        row, profile = journey.case[:2]
        return sequence.request_admission(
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

    return sequence, admit, lost


@pytest.mark.parametrize("dispatch", [False, True])
def test_committed_start_response_loss_retains_group_for_explicit_stop(
    h, journey, tmp_path, monkeypatch, dispatch
):
    sequence, admit, lost = sequence_for(journey, tmp_path, monkeypatch)
    start = journey.owner.start_user_serving
    worker = journey.case[4]

    def lost_start(*args):
        start(*args)
        if dispatch:
            assert worker.once()
        raise httpx.ReadError("TEST-start-response-lost-after-commit")

    monkeypatch.setattr(journey.owner, "start_user_serving", lost_start)
    with pytest.raises(httpx.ReadError):
        admit()
    assert sequence.admission is None and sequence.phase == "uncertain"
    lost.append(True)  # Native current loss must not prevent central cancellation.
    row = journey.owner.serving_deployment(journey.case[0]["id"])
    result = sequence.stop_group_once(journey.owner, row["revision"], str(uuid4()))
    if dispatch:
        assert worker.once()
    assert result["state"] == ("Stopping" if dispatch else "Stopped")
    observed = sequence.observe_stop_once(journey.owner)
    assert observed["state"] == ("ExecutionUnknown" if dispatch else "Stopped")
    assert observed["group_state"] == ("ApiAbsent" if dispatch else "Stopped")
    assert query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'") == (
        [{"state": "Unknown"}] if dispatch else []
    )
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.usage_intervals")
    assert not observed["physical_or_accounting_authority"]
    assert sum(m == "POST" and p.endswith(":stop") for m, p in journey.calls) == 1
    with pytest.raises(ValueError):
        admit()
    with pytest.raises(ValueError):
        sequence.launch_once()
    with pytest.raises(ValueError):
        sequence.stop_group_once(journey.owner, result["revision"], str(uuid4()))
    records = b"\n".join(path.read_bytes() for path in sequence.root.glob("*.json"))
    assert b"TEST-start-response-lost" not in records
    target = json.loads(next(sequence.root.glob("*-recovery-target.json")).read_bytes())
    assert (
        target["purpose"] == "central-stop-only" and not target["physical_or_accounting_authority"]
    )


@pytest.mark.parametrize("failure", ["network", "route", "original-before-start"])
def test_partial_prepared_admission_cancels_without_native_or_start_replay(
    h, journey, tmp_path, monkeypatch, failure
):
    sequence, admit, lost = sequence_for(journey, tmp_path, monkeypatch)
    if failure == "network":
        journey.network_fault = "lost"
    elif failure == "route":
        journey.lose = "/route"
    else:

        def lose_original(request):
            if request.method == "POST" and request.url.path.endswith("/route"):
                lost.append(True)

        journey.before = lose_original
    with pytest.raises((httpx.ReadError, OSError)):
        admit()
    assert sequence.admission is None and sequence.recovery_target is not None
    assert sequence.phase == "uncertain"
    current = journey.owner.serving_deployment(journey.case[0]["id"])
    result = sequence.stop_group_once(journey.owner, current["revision"], str(uuid4()))
    assert result["state"] == "Stopped"
    assert not journey.case[4].once()
    assert not any(method == "POST" and path.endswith(":start") for method, path in journey.calls)
    assert not query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")
    assert not query(h, "SELECT state FROM control.reservations WHERE state<>'Released'")
    assert not query(h, "SELECT * FROM control.ledger")


@pytest.mark.parametrize("failure", ["reserve", "prepare"])
def test_no_prepared_group_receipt_never_guesses_a_cancellation_target(
    h, journey, tmp_path, monkeypatch, failure
):
    sequence, admit, _ = sequence_for(journey, tmp_path, monkeypatch)
    journey.lose = ":reserve" if failure == "reserve" else ":prepare"
    with pytest.raises(httpx.ReadError):
        admit()
    assert sequence.recovery_target is None and sequence.admission is None
    before = protected(h)
    with pytest.raises(ValueError):
        sequence.stop_group_once(journey.owner, 3, str(uuid4()))
    assert protected(h) == before
    assert not sequence.stop_attempted
    assert not any(method == "POST" and path.endswith(":stop") for method, path in journey.calls)


@pytest.mark.parametrize("fault", ["authority", "CAS", "lost-stop"])
def test_partial_receipt_still_requires_current_central_authority_CAS_and_no_resend(
    h, journey, tmp_path, monkeypatch, fault
):
    sequence, admit, _ = sequence_for(journey, tmp_path, monkeypatch)
    journey.lose = ":start"
    with pytest.raises(httpx.ReadError):
        admit()
    row = journey.owner.serving_deployment(journey.case[0]["id"])
    before = protected(h)
    if fault == "lost-stop":
        journey.lose = ":stop"
    else:
        journey.lose = None

        def race(request):
            if request.url.path.endswith(":stop"):
                journey.before = None
                if fault == "authority":
                    request.headers["Authorization"] = "Bearer TEST-revoked"
                else:
                    journey.owner.stop_serving(
                        row["id"], row["revision"], "TEST-competing-stop", str(uuid4())
                    )

        journey.before = race
    with pytest.raises((ApiError, httpx.ReadError)) as caught:
        sequence.stop_group_once(journey.owner, row["revision"], str(uuid4()))
    if fault == "authority":
        assert caught.value.status == 401
        assert protected(h) == before
    elif fault == "CAS":
        assert caught.value.status == 412
    else:
        assert isinstance(caught.value, httpx.ReadError)
    count = len(journey.calls)
    observed = sequence.observe_stop_once(journey.owner)
    assert all(method == "GET" for method, _ in journey.calls[count:])
    assert observed["state"] == ("ExecutionPending" if fault == "authority" else "Stopped")
    with pytest.raises(ValueError):
        sequence.stop_group_once(journey.owner, row["revision"], str(uuid4()))


@pytest.mark.parametrize("fault", ["local-target", "central-group", "restarted-owner"])
def test_partial_target_pin_or_central_group_drift_and_restart_never_adopt(
    h, journey, tmp_path, monkeypatch, fault
):
    sequence, admit, _ = sequence_for(journey, tmp_path, monkeypatch)
    journey.lose = ":start"
    with pytest.raises(httpx.ReadError):
        admit()
    row = journey.owner.serving_deployment(journey.case[0]["id"])
    before = protected(h)
    if fault == "local-target":
        sequence.recovery_target["group_id"] = str(uuid4())
    elif fault == "central-group":
        read = journey.owner.serving_group
        monkeypatch.setattr(
            journey.owner, "serving_group", lambda identity: read(identity) | {"id": str(uuid4())}
        )
    else:
        with pytest.raises(FileExistsError):
            module.OriginalServingSequence(
                sequence.originals, sequence.observer, sequence.boot_ids, sequence.root
            )
        sequence = module.OriginalServingSequence(
            sequence.originals, sequence.observer, sequence.boot_ids, tmp_path / "new-owner"
        )
    with pytest.raises(ValueError):
        sequence.stop_group_once(journey.owner, row["revision"], str(uuid4()))
    assert protected(h) == before and not sequence.stop_attempted


def test_failed_receipt_durability_cannot_publish_target_or_continue_admission(
    h, journey, tmp_path, monkeypatch
):
    sequence, admit, _ = sequence_for(journey, tmp_path, monkeypatch)
    save = sequence._save

    def disk_failure(event, value):
        if event == "recovery-target":
            raise OSError("TEST-private-fsync-failure")
        return save(event, value)

    monkeypatch.setattr(sequence, "_save", disk_failure)
    with pytest.raises(OSError):
        admit()
    assert sequence.recovery_target is None and sequence.admission is None
    assert not any(method == "PATCH" for method, _ in journey.network_calls)
    assert not any(method == "POST" and path.endswith(":start") for method, path in journey.calls)
    assert not journey.case[4].once()
    assert query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'") == [
        {"state": "Held"}
    ]
    assert b"TEST-private-fsync-failure" not in b"".join(
        path.read_bytes() for path in sequence.root.glob("*.json")
    )
