"""Fresh PG/API and real process restart; synthetic Kubernetes, no GPU rights."""

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform_client.client import ApiError
from gpu_platform_contracts.planning import canonical
from test_admit_user_serving import admission_case as admission_case  # noqa: F401
from test_admit_user_serving import journey as journey  # noqa: F401
from test_quota_accounting import query

from scripts import inspect_user_serving_admission as module


def inspect(journey):
    return module.inspect_admission(
        journey.owner, journey.operator, journey.output, journey.case[0]["id"]
    )


def preserved(journey):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in journey.output.iterdir()}


def accounting(h):
    return {
        name: query(
            h,
            "SELECT row_to_json(t) AS row FROM control."
            + name
            + " AS t ORDER BY row_to_json(t)::text",
        )
        for name in (
            "reservations",
            "credit_holds",
            "quota_buckets",
            "ledger",
            "credit_postings",
            "idempotency",
            "audit",
            "serving_group_events",
        )
    }


@pytest.mark.parametrize("lost", [None, ":reserve", ":prepare", "/route", ":start"])
def test_restart_observation_keeps_uncertain_intent_without_replay_or_accounting(h, journey, lost):
    journey.lose = lost
    if lost:
        with pytest.raises(httpx.ReadError):
            journey.run()
    else:
        journey.run()
    baseline, files = accounting(h), preserved(journey)
    before = len(journey.calls), list(journey.network_calls)
    report = inspect(journey)
    assert report["contract"] == module.CONTRACT
    assert report["equal_read_observations"] and not report["atomic_snapshot"]
    assert not any(
        report[key]
        for key in (
            "missing_response_commit_confirmed",
            "automatic_retry",
            "automatic_release",
            "execution_authorized",
            "physical_return_verified",
            "accounting_authority",
        )
    )
    if lost:
        index = [":reserve", ":prepare", "/route", ":start"].index(lost)
        assert report["steps"][index]["local_record"] == "intent-only-outcome-unknown"
        assert all(s["local_record"] == "no-intent-recorded" for s in report["steps"][index + 1 :])
    else:
        assert all(s["local_record"] == "response-recorded" for s in report["steps"])
    assert all(method == "GET" for method, _ in journey.calls[before[0] :])
    assert len(journey.calls[before[0] :]) == 6
    assert journey.network_calls == before[1]
    assert preserved(journey) == files and accounting(h) == baseline
    raw = canonical(report)
    assert h.token.encode() not in raw and h.operator.encode() not in raw
    assert b"first-reserve" not in raw and b"binding" not in raw
    assert inspect(journey) == report


def test_first_get_failure_has_durable_identity_before_any_remote_mutation(journey):
    def fail(_request):
        raise httpx.ReadError("TEST first GET loss")

    journey.before = fail
    with pytest.raises(httpx.ReadError):
        journey.run()
    context = json.loads((journey.output / "admission-input.json").read_bytes())
    assert context["deployment_id"] == journey.case[0]["id"] and context["revision"] == 1
    assert not (journey.output / "preflight.json").exists()
    journey.before = None
    result = inspect(journey)
    assert all(s["local_record"] == "no-intent-recorded" for s in result["steps"])
    assert result["observations"]["group"] is None
    assert result["observations"]["route"] is None
    assert not result["automatic_release"]


def test_historical_transcript_without_new_header_is_read_only_compatible(journey):
    journey.run()
    (journey.output / "admission-input.json").unlink()  # TEST older format only.
    assert inspect(journey)["observations"]["route"]["start_requested"]


def test_network_patch_response_loss_remains_uncertain_without_resend_or_release(h, journey):
    journey.network_fault = "lost"
    with pytest.raises(httpx.ReadError):
        journey.run()
    baseline, files = accounting(h), preserved(journey)
    calls = list(journey.network_calls)
    report = inspect(journey)
    assert report["network_steps"] == [
        {"step": "network_policy", "local_record": "intent-only-outcome-unknown"}
    ]
    assert not report["current_network_policies_observed"]
    assert report["observations"]["route"] is None
    assert journey.network_calls == calls
    assert accounting(h) == baseline and preserved(journey) == files


def test_new_context_write_failure_stops_before_first_http(journey, monkeypatch):
    from scripts import admit_user_serving as admission

    original = admission._write_new

    def fail(path, raw, mode):
        if path.name == "admission-input.json":
            raise OSError("TEST disk full before identity persisted")
        return original(path, raw, mode)

    monkeypatch.setattr(admission, "_write_new", fail)
    with pytest.raises(OSError):
        journey.run()
    assert journey.calls == [] and journey.network_calls == []
    assert not (journey.output / "reserve-intent.json").exists()


@pytest.mark.parametrize(
    "fault", ["wrong-deployment", "response-without-intent", "wrong-key", "wrong-group"]
)
def test_malformed_local_identity_rejected_before_http(journey, fault):
    journey.run()
    if fault == "wrong-deployment":
        path = journey.output / "admission-input.json"
        row = json.loads(path.read_bytes())
        row["deployment_id"] = str(uuid4())
    elif fault == "response-without-intent":
        (journey.output / "start-intent.json").unlink()
        path, row = None, None
    elif fault == "wrong-key":
        path = journey.output / "start-intent.json"
        row = json.loads(path.read_bytes())
        row["idempotency_key"] = "TEST-other-request"
    else:
        path = journey.output / "actual-group.json"
        row = json.loads(path.read_bytes())
        row["id"] = str(uuid4())
    if path:
        path.write_bytes(canonical(row))
    before = list(journey.calls)
    with pytest.raises(ValueError):
        inspect(journey)
    assert journey.calls == before


@pytest.mark.parametrize(
    "fault",
    [
        "public",
        "symlink",
        "hardlink",
        "duplicate-json",
        "nonfinite",
        "oversize",
        "directory",
        "too-many",
    ],
)
def test_untrusted_transcript_cannot_be_adopted_or_repaired(journey, tmp_path, fault):
    journey.run()
    path = journey.output / "admission-input.json"
    if fault == "public":
        path.chmod(0o644)
    elif fault == "symlink":
        target = tmp_path / "preserved.json"
        path.rename(target)
        path.symlink_to(target)
    elif fault == "hardlink":
        os.link(path, tmp_path / "extra-link.json")
    elif fault == "duplicate-json":
        path.write_bytes(b'{"deployment_id":"TEST","deployment_id":"TEST"}')
    elif fault == "nonfinite":
        path.write_bytes(b'{"TEST":NaN}')
    elif fault == "oversize":
        path.write_bytes(b" " * 1_048_577)
    elif fault == "directory":
        path.unlink()
        path.mkdir(mode=0o700)
    else:
        for i in range(module.MAX_FILES):
            p = journey.output / ("TEST-extra-" + str(i) + ".json")
            p.write_bytes(b"{}")
            p.chmod(0o600)
    before = list(journey.calls)
    with pytest.raises((ValueError, OSError)):
        inspect(journey)
    assert journey.calls == before


@pytest.mark.parametrize("fault", ["append", "replace", "content", "public"])
def test_transcript_change_during_current_reads_stops_without_mutation(journey, tmp_path, fault):
    journey.run()
    first = True

    def change(_request):
        nonlocal first
        if not first:
            return
        first = False
        if fault == "append":
            p = journey.output / "TEST-later.json"
            p.write_bytes(b"{}")
            p.chmod(0o600)
        elif fault == "replace":
            journey.output.rename(tmp_path / "preserved")
            journey.output.mkdir(mode=0o700)
        elif fault == "public":
            journey.output.chmod(0o755)
        else:
            (journey.output / "stopped.json").write_bytes(b"{}")
            (journey.output / "stopped.json").chmod(0o600)

    journey.before = change
    count = len(journey.calls)
    with pytest.raises((ValueError, OSError)):
        inspect(journey)
    assert all(m == "GET" for m, _ in journey.calls[count:])


def test_current_state_race_is_not_reported_as_stable(journey, monkeypatch):
    journey.run()
    original = journey.owner.serving_deployment
    seen = 0

    def changed(target):
        nonlocal seen
        seen += 1
        row = original(target)
        if seen == 2:
            row["revision"] += 1  # TEST concurrent mutation between transactions.
        return row

    monkeypatch.setattr(journey.owner, "serving_deployment", changed)
    with pytest.raises(ValueError):
        inspect(journey)
    assert seen == 2


@pytest.mark.parametrize("request_number", [1, 4])
def test_actual_current_permission_revocation_prevents_a_successful_report(
    h, journey, request_number
):
    journey.run()
    before = accounting(h)
    seen = 0

    def revoke(_request):
        nonlocal seen
        seen += 1
        if seen == request_number:
            query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))

    journey.before = revoke
    with pytest.raises(ApiError) as denied:
        inspect(journey)
    # Existing project visibility intentionally hides revoked membership as404.
    # Deployment GET denial propagates; it is not a successful absence report.
    assert denied.value.status == 404
    assert seen == request_number and accounting(h) == before


@pytest.mark.parametrize("target", ["group", "route"])
def test_current_different_group_is_not_original_execution(journey, monkeypatch, target):
    journey.run()
    client, method = (
        (journey.owner, "serving_group")
        if target == "group"
        else (journey.operator, "user_serving_route")
    )
    original = getattr(client, method)

    def changed(deployment):
        row = copy.deepcopy(original(deployment))
        row["id" if target == "group" else "group_id"] = str(uuid4())
        return row

    monkeypatch.setattr(client, method, changed)
    with pytest.raises(ValueError):
        inspect(journey)


@pytest.mark.parametrize("status", [401, 403, 409, 503])
def test_remote_denial_is_not_treated_as_absence_or_retried(journey, monkeypatch, status):
    journey.run()
    calls = []

    def denied(_target):
        calls.append(1)
        raise ApiError(status, "TEST", "TEST private remote message")

    monkeypatch.setattr(journey.operator, "user_serving_route", denied)
    with pytest.raises(ApiError):
        inspect(journey)
    assert calls == [1]


def test_api404_remains_absence_observation_not_physical_return(journey, monkeypatch):
    journey.run()

    def absent(_target):
        raise ApiError(404, "NotFound", "TEST not observed")

    monkeypatch.setattr(journey.owner, "serving_group", absent)
    monkeypatch.setattr(journey.operator, "user_serving_route", absent)
    report = inspect(journey)
    assert report["observations"]["group"] is None and report["observations"]["route"] is None
    assert not report["physical_return_verified"] and not report["automatic_release"]


def test_concurrent_readers_leave_original_records_and_accounting_unchanged(h, journey):
    journey.run()
    before, files = accounting(h), preserved(journey)
    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = list(pool.map(lambda _: inspect(journey), range(4)))
    assert all(r == reports[0] for r in reports)
    assert accounting(h) == before and preserved(journey) == files


def test_real_new_process_reads_original_transcript_without_resubmission(journey, tmp_path):
    journey.lose = ":start"
    with pytest.raises(httpx.ReadError):
        journey.run()
    deployment = journey.case[0]["id"]
    responses = {
        "serving_deployment": journey.owner.serving_deployment(deployment),
        "serving_group": journey.owner.serving_group(deployment),
        "user_serving_route": journey.operator.user_serving_route(deployment),
    }
    path = tmp_path / "TEST-current-api.json"
    path.write_bytes(canonical(responses))
    path.chmod(0o600)
    before = preserved(journey)
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            """
import json,sys
from scripts.inspect_user_serving_admission import inspect_admission
values=json.load(open(sys.argv[1]))
class ReadOnly:
    def __getattr__(self, name):
        assert name in values, 'no mutation method exists'
        return lambda target: values[name]
print(json.dumps(inspect_admission(ReadOnly(), ReadOnly(), sys.argv[2], sys.argv[3])))
""",
            str(path),
            str(journey.output),
            deployment,
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    report = json.loads(result.stdout)
    assert report["steps"][-1]["local_record"] == "intent-only-outcome-unknown"
    assert report["observations"]["route"]["start_requested"]
    assert not report["missing_response_commit_confirmed"]
    assert preserved(journey) == before


def test_durable_records_under_shared_backup_ancestors_keep_private_leaf_and_no_symlinks():
    repo = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix=".admission-inspection-test-", dir=repo) as value:
        directory = Path(value)
        raw = canonical({"TEST": "retained metadata only, never authority"})
        p = directory / "TEST.json"
        p.write_bytes(raw)
        p.chmod(0o600)
        before = module.directory_identity(directory.stat()), module.file_identity(p.stat())
        documents, pin = module.transcript(directory)
        assert documents == {"TEST": {"TEST": "retained metadata only, never authority"}}
        assert module.transcript(directory)[1] == pin
        assert (
            module.directory_identity(directory.stat()),
            module.file_identity(p.stat()),
        ) == before
        alias = directory / "alias"
        alias.symlink_to(directory, target_is_directory=True)
        with pytest.raises(ValueError):
            module.transcript(alias)


def test_cli_existing_tls_clients_and_redacted_report(journey, tmp_path, monkeypatch, capsys):
    import ssl

    from cryptography.hazmat.primitives import serialization

    from scripts.release_pilot_kubernetes_bundle import _certificate

    journey.run()
    _, cert = _certificate("fixture.invalid", ["fixture.invalid"], ca=True)
    argv = [
        "--url",
        "https://fixture.invalid",
        "--deployment-id",
        journey.case[0]["id"],
        "--directory",
        str(journey.output),
    ]
    for name, raw in {
        "ca": cert.public_bytes(serialization.Encoding.PEM),
        "owner-token": journey.h.token.encode(),
        "operator-token": journey.h.operator.encode(),
    }.items():
        p = tmp_path / name
        p.write_bytes(raw)
        p.chmod(0o600)
        argv.extend(("--" + name, str(p)))

    def client(url, token, **kwargs):
        assert url == "https://fixture.invalid"
        context = kwargs["verify"]
        assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
        assert context.minimum_version == ssl.TLSVersion.TLSv1_2
        assert kwargs["strict_response_limit"] == 1_048_576
        return {journey.h.token: journey.owner, journey.h.operator: journey.operator}[token]

    monkeypatch.setattr(module, "Client", client)
    assert module.main(argv) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)["contract"] == module.CONTRACT and not captured.err


@pytest.mark.parametrize(
    "url",
    [
        "http://fixture.invalid",
        "https://secret@fixture.invalid",
        "https://fixture.invalid?secret",
        "https://fixture.invalid/path",
    ],
)
def test_cli_invalid_url_never_reads_credentials_or_opens_network(
    tmp_path, monkeypatch, capsys, url
):
    def forbidden(*args, **kwargs):
        raise AssertionError("must fail before credentials/network")

    monkeypatch.setattr(module, "Client", forbidden)
    monkeypatch.setattr(module, "private_bytes", forbidden)
    argv = ["--url", url, "--deployment-id", str(uuid4())]
    for name in ("ca", "owner-token", "operator-token", "directory"):
        argv.extend(("--" + name, str(tmp_path / name)))
    assert module.main(argv) == 2
    captured = capsys.readouterr()
    assert not captured.out and "secret" not in captured.err
