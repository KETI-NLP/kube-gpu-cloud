"""Synthetic node journals exercise central accounting; no physical GPU release is asserted."""

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.domain.serving_metering import ZERO, context
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence.serving import sign
from test_credit_corrections import approver
from test_credit_management import headers
from test_quota_accounting import query
from test_serving_deployments import PATH, stop
from test_serving_groups import group_row, prepared_group, worker


def mutate(h, row, suffix, body, revision=0, key=None, credential=None):
    return h.client.post(
        f"{PATH}/{row['id']}/{suffix}",
        json=body,
        headers={
            **headers(h, key or str(uuid4()), revision),
            "Authorization": "Bearer " + (credential or h.operator),
        },
    )


def observer(h, row, kind):
    private, public = generate()
    owner = uuid4()
    credential = "fixture-observer-" + str(owner)
    query(
        h,
        "INSERT INTO control.principals(id,tenant_id,subject,token_hash) VALUES (%s,%s,%s,%s)",
        (owner, TENANT, credential, hashlib.sha256(credential.encode()).hexdigest()),
    )
    values = {
        "id": str(uuid4()),
        "owner_id": str(owner),
        "kind": kind,
        "public_key": public,
        "contract": "serving-node-journal-v1",
        "reason": "synthetic node journal fixture",
    }
    response = mutate(h, row, "meter-sources", values)
    assert response.status_code == 200, response.text
    return response.json(), private, credential


def metered(h, monkeypatch):
    row, b, _ = prepared_group(h)
    usage_source, key, credential = observer(h, row, "usage")
    release_source, release_key, release_credential = observer(h, row, "release")
    w, api = worker(h, b)
    assert w.once()
    group = group_row(h, row)
    pods = [str(uuid4()), str(uuid4())]
    w.runtime.observe = lambda g: {
        "lws_uid": str(g["lws_uid"]),
        "state": "GroupReady",
        "pod_uids": pods,
        "endpoint_ready": False,
    }
    w.observe(group)
    start = datetime.now(UTC) + timedelta(seconds=1)
    now = start + timedelta(seconds=4)
    monkeypatch.setattr(CreditManagement, "now", lambda _: now)
    body = {
        "schema_version": 1,
        "kind": "serving-usage",
        "group_id": str(group["id"]),
        "source_id": usage_source["id"],
        "source_revision": 1,
        "sequence": 1,
        "previous_hash": ZERO,
        "context_hash": context(group),
        "observed_at": now.isoformat(),
        "ranks": [
            {
                "rank": i,
                "node_uid": r["node_uid"],
                "pod_uid": pods[i],
                "container_id": "containerd://" + str(i) * 64,
                "gpu": 1,
                "cpu": 2000,
                "memory": 8589934592,
                "started_at": start.isoformat(),
                "ended_at": None,
            }
            for i, r in enumerate(b["ranks"])
        ],
    }
    return {
        "row": row,
        "binding": b,
        "group": group,
        "worker": w,
        "api": api,
        "usage": usage_source,
        "key": key,
        "credential": credential,
        "release": release_source,
        "release_key": release_key,
        "release_credential": release_credential,
        "body": body,
        "now": now,
    }


def report(h, f, body=None, key=None, credential=None):
    body = body or f["body"]
    return mutate(
        h,
        f["row"],
        "usage-reports",
        {
            "body": body,
            "signature": sign(f["key"], "usage", body),
            "reason": "synthetic allocation report",
        },
        body["sequence"] - 1,
        key,
        credential or f["credential"],
    )


def closed(h, f, monkeypatch):
    assert report(h, f).status_code == 200
    body = copy.deepcopy(f["body"])
    body.update(
        sequence=2,
        previous_hash=digest(f["body"]),
        observed_at=(f["now"] + timedelta(seconds=1)).isoformat(),
    )
    for r in body["ranks"]:
        r["ended_at"] = f["now"].isoformat()
    f["now"] += timedelta(seconds=1)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    response = report(h, f, body)
    assert response.status_code == 200, response.text
    f["closed"] = body


def request_release(h, f, monkeypatch):
    closed(h, f, monkeypatch)
    assert stop(h, f["row"], revision=4).status_code == 200
    assert f["worker"].once()
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    result = mutate(h, f["row"], "settlements", {"reason": "independent review"}, 6)
    assert result.status_code == 200, result.text
    challenge = result.json()
    f["challenge"] = challenge
    now = f["now"] + timedelta(seconds=1)
    f["now"] = now
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    body = {
        "schema_version": 1,
        "kind": "serving-release",
        "challenge_hash": challenge["body_hash"],
        "source_id": f["release"]["id"],
        "source_revision": 1,
        "observed_at": now.isoformat(),
        "controller": {
            "cluster_uid": f["binding"]["cluster_uid"],
            "namespace_uid": f["binding"]["namespace_uid"],
            "lws_uid": str(f["group"]["lws_uid"]),
            "api_absent": True,
            "checked_at": now.isoformat(),
            "snapshot_sha256": "a" * 64,
        },
        "ranks": [
            {
                **{k: r[k] for k in ("rank", "node_uid", "pod_uid", "container_id")},
                "released_at": r["ended_at"],
                "checked_at": now.isoformat(),
                "journal_epoch": str(uuid4()),
                "journal_sequence": 8,
                "journal_sha256": "b" * 64,
                "allocation_absent": True,
                "process_absent": True,
                "future_launch_fenced": True,
                "all_allocations_enumerated": True,
            }
            for r in f["closed"]["ranks"]
        ],
    }
    f["release_body"] = body
    return challenge


def attest(h, f, body=None):
    body = body or f["release_body"]
    return mutate(
        h,
        f["row"],
        f"settlements/{f['challenge']['id']}/evidence",
        {
            "body": body,
            "signature": sign(f["release_key"], "release", body),
            "reason": "synthetic independent fencing journal",
        },
        1,
        credential=f["release_credential"],
    )


def decide(h, f, credential=None, key="approve", decision="Approved", revision=2):
    return mutate(
        h,
        f["row"],
        f"settlements/{f['challenge']['id']}:decide",
        {"decision": decision, "reason": "review preserved signed evidence"},
        revision,
        key,
        credential or h.bob,
    )


def test_open_closed_usage_is_exactly_once_and_never_releases_without_independent_review(
    h, monkeypatch
):
    f = metered(h, monkeypatch)
    assert report(h, f, key="open").status_code == 200
    assert report(h, f, key="open").status_code == 200
    assert len(query(h, "SELECT * FROM control.usage_intervals")) == 2
    assert not query(h, "SELECT * FROM control.ledger")
    closed(h, f, monkeypatch)
    assert report(h, f, f["closed"]).status_code == 200
    rows = query(h, "SELECT * FROM control.ledger")
    assert len(rows) == 2 and sum(int(r["gpu_ms"]) for r in rows) == 8000
    assert sum(int(r["cpu_millicore_ms"]) for r in rows) == 16000000
    assert sum(int(r["memory_byte_ms"]) for r in rows) == 68719476736000
    assert (
        query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")[0]["state"]
        == "Unknown"
    )
    assert (
        query(h, "SELECT count(*) n FROM control.credit_postings WHERE kind='Charge'")[0]["n"] > 0
    )
    assert (
        h.client.get(f"{PATH}/{f['row']['id']}/metering", headers=h.headers).json()[
            "release_verified"
        ]
        is False
    )


def test_independent_settlement_atomically_releases_once_and_stays_terminal(h, monkeypatch):
    f = metered(h, monkeypatch)
    approver(h)
    request_release(h, f, monkeypatch)
    before = query(h, "SELECT * FROM control.ledger")
    assert attest(h, f).status_code == 200
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert decide(h, f, credential=h.operator).status_code == 403
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: decide(h, f), range(8)))
    assert all(r.status_code == 200 for r in results), [r.text for r in results]
    assert all(r.json()["state"] == "Approved" for r in results)
    assert query(h, "SELECT * FROM control.ledger") == before
    assert group_row(h, f["row"])["state"] == "Settled"
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.reservations"))
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds"))
    assert all(
        r["reserved_gpu"] == 0 for r in query(h, "SELECT reserved_gpu FROM control.quota_buckets")
    )
    assert not f["worker"].once() and f["worker"].reconcile() == 0
    view = h.client.get(f"{PATH}/{f['row']['id']}/group", headers=h.headers).json()
    assert view["release_verified"] and view["reservation_released"] and not view["endpoint_ready"]
    assert h.client.get(f"{PATH}/{f['row']['id']}", headers=h.headers).json()["state"] == "Stopped"
    assert h.client.get(
        "/api/v1/accounting/reconciliation", params={"project_id": h.project}, headers=headers(h)
    ).json()["consistent"]
    with psycopg.connect(h.dsn) as c:
        with pytest.raises(psycopg.errors.RaiseException):
            c.execute("UPDATE control.serving_groups SET state='Unknown' WHERE state='Settled'")


@pytest.mark.parametrize(
    "fault",
    [
        "signature",
        "domain",
        "sequence",
        "previous",
        "group",
        "node",
        "pod",
        "container",
        "resources",
        "timestamp",
        "extra",
        "duplicate",
        "oversize",
    ],
)
def test_invalid_usage_has_no_accounting_or_journal_side_effect(h, monkeypatch, fault):
    f = metered(h, monkeypatch)
    b = copy.deepcopy(f["body"])
    if fault == "sequence":
        b["sequence"] = 2
    elif fault == "previous":
        b["previous_hash"] = "f" * 64
    elif fault == "group":
        b["group_id"] = str(uuid4())
    elif fault == "node":
        b["ranks"][1]["node_uid"] = str(uuid4())
    elif fault == "pod":
        b["ranks"][1]["pod_uid"] = str(uuid4())
    elif fault == "container":
        b["ranks"][1]["container_id"] = "containerd://bad"
    elif fault == "resources":
        b["ranks"][0]["gpu"] = True
    elif fault == "timestamp":
        b["ranks"][0]["started_at"] = "2026-09-01T00:00:00"
    elif fault == "extra":
        b["private"] = "must-not-store"
    elif fault == "duplicate":
        b["ranks"][1] = copy.deepcopy(b["ranks"][0])
    elif fault == "oversize":
        b["large"] = "x" * 32768
    signature = sign(
        generate()[0] if fault == "signature" else f["key"],
        "release" if fault == "domain" else "usage",
        b,
    )
    result = mutate(
        h,
        f["row"],
        "usage-reports",
        {"body": b, "signature": signature, "reason": "invalid test"},
        b["sequence"] - 1,
        credential=f["credential"],
    )
    assert result.status_code in {409, 422}, result.text
    assert not query(h, "SELECT * FROM control.usage_intervals")
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.serving_usage_reports")


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "process",
        "allocation",
        "fence",
        "enumeration",
        "changed-end",
        "different-pod",
        "expired",
        "source-revoked",
        "requester-revoked",
        "source-changed",
    ],
)
def test_release_requires_fresh_complete_independent_fencing_and_current_authority(
    h, monkeypatch, fault
):
    f = metered(h, monkeypatch)
    approver(h)
    request_release(h, f, monkeypatch)
    b = copy.deepcopy(f["release_body"])
    if fault == "missing":
        b["ranks"] = b["ranks"][:1]
    elif fault in {"process", "allocation", "fence", "enumeration"}:
        k = {
            "process": "process_absent",
            "allocation": "allocation_absent",
            "fence": "future_launch_fenced",
            "enumeration": "all_allocations_enumerated",
        }[fault]
        b["ranks"][1][k] = False
    elif fault == "changed-end":
        b["ranks"][0]["released_at"] = b["observed_at"]
    elif fault == "different-pod":
        b["ranks"][0]["pod_uid"] = str(uuid4())
    result = attest(h, f, b)
    if fault in {"expired", "source-revoked", "requester-revoked", "source-changed"}:
        assert result.status_code == 200, result.text
        if fault == "expired":
            f["now"] += timedelta(minutes=11)
        elif fault == "source-revoked":
            assert (
                mutate(
                    h,
                    f["row"],
                    f"meter-sources/{f['release']['id']}:revoke",
                    {"reason": "revoke observer"},
                    1,
                ).status_code
                == 200
            )
        elif fault == "requester-revoked":
            query(
                h,
                "UPDATE control.principals SET disabled=true WHERE token_hash=%s",
                (hashlib.sha256(h.operator.encode()).hexdigest(),),
            )
        else:
            newer = copy.deepcopy(f["closed"])
            newer.update(
                sequence=3, previous_hash=digest(f["closed"]), observed_at=f["now"].isoformat()
            )
            assert report(h, f, newer).status_code == 200
        result = decide(h, f)
    assert result.status_code in {409, 422}, result.text
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert (
        query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")[0]["state"]
        == "Unknown"
    )
    assert not query(h, "SELECT * FROM control.serving_settlement_decisions")


@pytest.mark.parametrize(
    "fault", ["reopen", "changed-start", "missing-rank", "backward", "sequence-conflict"]
)
def test_cumulative_reports_cannot_change_or_omit_accepted_allocations(h, monkeypatch, fault):
    f = metered(h, monkeypatch)
    closed(h, f, monkeypatch)
    b = copy.deepcopy(f["closed"])
    b.update(sequence=3, previous_hash=digest(f["closed"]))
    if fault == "reopen":
        b["ranks"][0]["ended_at"] = None
    elif fault == "changed-start":
        b["ranks"][0]["started_at"] = b["ranks"][0]["ended_at"]
    elif fault == "missing-rank":
        b["ranks"] = b["ranks"][:1]
    elif fault == "backward":
        b["observed_at"] = f["body"]["observed_at"]
    else:
        b["sequence"] = 2
    before = query(h, "SELECT * FROM control.usage_intervals ORDER BY id")
    assert report(h, f, b).status_code == 409
    assert query(h, "SELECT * FROM control.usage_intervals ORDER BY id") == before
    assert len(query(h, "SELECT * FROM control.serving_usage_reports")) == 2


def test_audit_failure_rolls_back_report_accounting_and_release_decision(h, monkeypatch):
    f = metered(h, monkeypatch)

    def fail(*a, **k):
        raise RuntimeError("audit unavailable")

    with monkeypatch.context() as m:
        m.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            report(h, f)
    assert not query(h, "SELECT * FROM control.usage_intervals")
    approver(h)
    request_release(h, f, monkeypatch)
    assert attest(h, f).status_code == 200
    with monkeypatch.context() as m:
        m.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            decide(h, f)
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert not query(h, "SELECT * FROM control.serving_settlement_decisions")
    assert (
        query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")[0]["state"]
        == "Unknown"
    )


def test_scoped_read_and_observer_upload_require_current_identity(h, monkeypatch):
    f = metered(h, monkeypatch)
    assert (
        h.client.get(
            f"{PATH}/{f['row']['id']}/metering", headers={"Authorization": "Bearer " + h.bob}
        ).status_code
        == 404
    )
    assert report(h, f, credential=h.token).status_code == 403
    assert report(h, f).status_code == 200
    result = mutate(
        h, f["row"], f"meter-sources/{f['usage']['id']}:revoke", {"reason": "revoke"}, 1
    )
    assert result.status_code == 200
    assert report(h, f).status_code == 409
    assert (
        query(h, "SELECT state FROM control.credit_holds WHERE state<>'Released'")[0]["state"]
        == "Unknown"
    )


def test_api_absence_and_unclosed_reports_cannot_create_settlement(h, monkeypatch):
    f = metered(h, monkeypatch)
    assert report(h, f).status_code == 200
    assert stop(h, f["row"], revision=4).status_code == 200
    assert f["worker"].once()
    result = mutate(h, f["row"], "settlements", {"reason": "absence is insufficient"}, 6)
    assert result.status_code == 409
    assert not query(h, "SELECT * FROM control.serving_settlements")
    assert not query(h, "SELECT * FROM control.ledger")


def test_cannot_close_before_previous_positive_allocation_observation(h, monkeypatch):
    f = metered(h, monkeypatch)
    assert report(h, f).status_code == 200
    body = copy.deepcopy(f["body"])
    body.update(sequence=2, previous_hash=digest(f["body"]))
    for r in body["ranks"]:
        r["ended_at"] = (f["now"] - timedelta(seconds=1)).isoformat()
    result = report(h, f, body)
    assert (
        result.status_code == 409
        and result.json()["error"]["code"] == "ServingReleaseBeforeObservation"
    )
    assert not query(h, "SELECT * FROM control.ledger")


def test_signed_overrun_is_charged_without_truncating_to_time_budget(h, monkeypatch):
    f = metered(h, monkeypatch)
    assert report(h, f).status_code == 200
    body = copy.deepcopy(f["body"])
    end = datetime.fromisoformat(body["ranks"][0]["started_at"]) + timedelta(seconds=900)
    body.update(sequence=2, previous_hash=digest(f["body"]), observed_at=end.isoformat())
    for rank in body["ranks"]:
        rank["ended_at"] = end.isoformat()
    monkeypatch.setattr(CreditManagement, "now", lambda _: end)
    result = report(h, f, body)
    assert result.status_code == 200, result.text
    assert sum(int(r["gpu_ms"]) for r in query(h, "SELECT gpu_ms FROM control.ledger")) == 1800000
    held = query(h, "SELECT * FROM control.credit_holds WHERE state<>'Released'")[0]
    assert (
        held["state"] == "Unknown" and held["finalized_microcredits"] > held["initial_microcredits"]
    )
    assert group_row(h, f["row"])["state"] == "Submitted"


def test_partial_rank_history_is_cumulative_and_restart_blocks_release(h, monkeypatch):
    f = metered(h, monkeypatch)
    first = copy.deepcopy(f["body"])
    first["ranks"] = first["ranks"][:1]
    assert report(h, f, first).status_code == 200
    second = copy.deepcopy(f["body"])
    second.update(sequence=2, previous_hash=digest(first))
    assert report(h, f, second).status_code == 200
    changed = list(r["pod_uid"] for r in second["ranks"])
    changed[1] = str(uuid4())
    f["worker"].runtime.observe = lambda g: {
        "lws_uid": str(g["lws_uid"]),
        "state": "GroupReady",
        "pod_uids": changed,
        "endpoint_ready": False,
    }
    f["worker"].observe(f["group"])
    assert group_row(h, f["row"])["state"] == "Stopping"
    third = copy.deepcopy(second)
    third.update(sequence=3, previous_hash=digest(second))
    assert report(h, f, third).status_code == 409
    assert not query(h, "SELECT * FROM control.ledger")


def test_same_sequence_competing_reports_have_one_effect(h, monkeypatch):
    f = metered(h, monkeypatch)
    other = copy.deepcopy(f["body"])
    other["ranks"] = other["ranks"][:1]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda b: report(h, f, b), [f["body"], other]))
    assert sorted(r.status_code for r in results) == [200, 409]
    assert len(query(h, "SELECT * FROM control.serving_usage_reports")) == 1
    assert not query(h, "SELECT * FROM control.ledger")


def test_cli_client_metering_and_review_workflow_uses_api(h, monkeypatch, tmp_path):
    import json

    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    f = metered(h, monkeypatch)
    approver(h)
    request_release(h, f, monkeypatch)
    credential = [h.operator]
    app = typer.Typer()
    register_serving_cli(
        app,
        lambda _: Client("http://testserver", credential[0], transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )

    def cli(*args):
        result = CliRunner().invoke(app, ["serving", *args])
        assert result.exit_code == 0, (result.output, result.exception)
        return json.loads(result.output)

    row = f["row"]
    request = f["challenge"]
    assert cli("metering", row["id"])["latest_report"]["sequence"] == 2
    assert cli("settlement-get", row["id"], request["id"])["state"] == "Pending"
    assert cli("settlement-list", row["id"], "--limit", "1")["items"][0]["id"] == request["id"]
    artifact = tmp_path / "signed.json"
    artifact.write_text(
        json.dumps(
            {
                "body": f["release_body"],
                "signature": sign(f["release_key"], "release", f["release_body"]),
                "reason": "synthetic CLI evidence",
            }
        )
    )
    credential[0] = f["release_credential"]
    assert (
        cli(
            "settlement-evidence",
            row["id"],
            request["id"],
            str(artifact),
            "--revision",
            "1",
            "--key",
            "cli-evidence",
        )["state"]
        == "EvidenceReady"
    )
    credential[0] = h.bob
    assert (
        cli(
            "settlement-decide",
            row["id"],
            request["id"],
            "--decision",
            "Approved",
            "--revision",
            "2",
            "--reason",
            "review",
            "--key",
            "cli-decision",
        )["state"]
        == "Approved"
    )
    assert cli("metering", row["id"])["release_verified"]


def test_populated_schema030_group_unknown_and_credit_survive_upgrade(postgres, monkeypatch):
    from types import SimpleNamespace

    import conftest
    from gpu_platform.adapters.postgres import database, serving
    from legacy_reservation_fixture import legacy_binding, legacy_unissued

    migrations = list(
        database.files("gpu_platform.adapters.postgres").joinpath("migrations").iterdir()
    )
    filtered = SimpleNamespace(
        joinpath=lambda _: SimpleNamespace(
            iterdir=lambda: [
                p for p in migrations if p.name.endswith(".sql") and int(p.name[:3]) <= 30
            ]
        )
    )
    harness = conftest.h.__wrapped__(postgres)
    with monkeypatch.context() as m:
        m.setattr(database, "files", lambda _: filtered)
        legacy = next(harness)
    try:
        with monkeypatch.context() as m:
            m.setattr(serving, "unissued", legacy_unissued)
            m.setattr(CreditManagement, "set_binding", legacy_binding)
            row, b, _ = prepared_group(legacy)
            w, _ = worker(legacy, b)
            assert w.once()
        tables = [
            "serving_groups",
            "serving_commands",
            "serving_group_events",
            "serving_reservations",
            "workloads",
            "attempts",
            "reservations",
            "credit_holds",
            "ledger",
            "credit_postings",
        ]
        before = {t: query(legacy, f"SELECT * FROM control.{t}") for t in tables}
        database.migrate(legacy.dsn)
        database.migrate(legacy.dsn)
        after = {t: query(legacy, f"SELECT * FROM control.{t}") for t in tables}
        assert all(r.pop("incident_position") is None for r in after["credit_postings"])
        assert after == before
        assert not query(legacy, "SELECT * FROM control.serving_usage_reports")
        assert not query(legacy, "SELECT * FROM control.serving_settlements")
        assert (
            legacy.client.get(f"{PATH}/{row['id']}/metering", headers=legacy.headers).json()[
                "release_verified"
            ]
            is False
        )
        assert not w.once()
    finally:
        try:
            next(harness)
        except StopIteration:
            pass
