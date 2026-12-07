"""Central candidate adapter tests; fixture allocation profiles are never live authority."""

# ruff: noqa: F811

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.allocation_authority import (
    PostgresAllocationSnapshotProvider,
)
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.serving_usage_candidates import ServingUsageCandidateAdapter
from gpu_platform.domain.models import Problem
from gpu_platform_evidence import digest
from gpu_platform_evidence.serving import sign
from test_allocation_authority_provider import (
    append as append_allocation,
)
from test_allocation_authority_provider import (
    source_registration as allocation_registration,
)
from test_observation_ingest import admin, append, batches, registration
from test_quota_accounting import query
from test_user_serving_metering import metered_user  # noqa: F401
from test_user_serving_observations import create_link, observed  # noqa: F401


class StaticAllocations:
    def __init__(self, rows):
        self.rows = copy.deepcopy(rows)

    def current(self, group):
        assert str(group["id"]) == self.rows[0]["group_id"]
        return copy.deepcopy(self.rows)


def add_rank_one_link(h, f):
    key, reg = registration()
    reg["registration"]["principal"] = "dedicated-rank-one-observer"
    reg["registration"]["scope"].update(
        cluster_uid=f["binding"]["cluster_uid"],
        node_uid=f["binding"]["ranks"][1]["node_uid"],
    )
    reg["pod_uids"] = [f["pods"][1]]
    token = "serving-rank-one-" + uuid4().hex
    response = h.client.post(
        "/api/v1/observation-sources",
        json={
            "project_id": h.project,
            "registration": reg,
            "token_hash": hashlib.sha256(token.encode()).hexdigest(),
            "reason": "rank one current source",
        },
        headers=admin(h, "rank-one-source"),
    )
    assert response.status_code == 200, response.text

    stream = batches(reg)
    item = {
        "pod": {
            "id": "c" * 64,
            "uid": f["pods"][1],
            "namespace": f["binding"]["namespace"],
            "name": "user-serving-rank-1",
            "runtime_handler": "runc",
        },
        "container": {
            "id": "d" * 64,
            "pod_sandbox_id": "c" * 64,
            "name": "model",
            "state": 2,
            "created_at": 1,
            "started_at": 2,
            "finished_at": None,
        },
    }
    stream[1]["projection"] = [{**copy.deepcopy(item), "assessment": "RecoveredUnproven"}]
    stream[2]["projection"] = [copy.deepcopy(item)]
    for index, batch in enumerate(stream):
        if index:
            batch["previous_hash"] = digest(stream[index - 1])
    source = key, reg, token, {}
    for batch in stream[:3]:
        response = append(h, source, batch)
        assert response.status_code == 200, response.text
    values = {
        "source_id": reg["registration"]["source_id"],
        "session_id": stream[0]["session_id"],
        "sequence": 2,
        "rank": 1,
        "pod_uid": f["pods"][1],
        "container_id": "d" * 64,
        "reason": "pin retained rank one observation",
    }
    linked = create_link(h, f, values, "rank-one-link")
    assert linked.status_code == 200, linked.text
    return linked.json()


def candidate_case(h, observed):
    f = observed
    links = [create_link(h, f, key="candidate-rank-zero").json(), add_rank_one_link(h, f)]
    assert [link["body"]["rank"] for link in links] == [0, 1]
    body = copy.deepcopy(f["body"])
    for rank, link in enumerate(links):
        body["ranks"][rank]["container_id"] = "containerd://" + link["body"]["container_id"]
    f["body"] = body
    started = datetime.fromisoformat(body["ranks"][0]["started_at"])
    allocations = []
    for rank, link in enumerate(links):
        marker = str(rank + 3)
        source_id = str(uuid4())
        epoch = str(uuid4())
        allocations.append(
            {
                "rank": rank,
                "allocation_id": str(uuid4()),
                "generation": 1,
                "group_id": str(f["group"]["id"]),
                "attempt_id": str(f["group"]["attempt_id"]),
                "node_uid": link["body"]["node_uid"],
                "boot_id": link["body"]["boot_id"],
                "pod_uid": link["body"]["pod_uid"],
                "container_id": link["body"]["container_id"],
                "device_uuids": ["GPU-" + str(uuid4())],
                **f["resources"],
                "started_at": body["ranks"][rank]["started_at"],
                "ended_at": body["ranks"][rank]["ended_at"],
                "source": {
                    "source_id": source_id,
                    "epoch": epoch,
                    "revision": 1,
                    "profile": "fixture-authority-v2",
                    "principal": f"fixture-allocation-authority-{rank}",
                    "public_key": marker * 64,
                    "authority_binding": "b" * 64,
                    "capabilities": ["allocation_authority"],
                    "current": True,
                    "revoked": False,
                    "scope": {
                        "cluster_uid": f["binding"]["cluster_uid"],
                        "node_uid": link["body"]["node_uid"],
                        "boot_id": link["body"]["boot_id"],
                    },
                    "created_at": (started - timedelta(seconds=1)).isoformat(),
                },
                "raw": {
                    "source_id": source_id,
                    "source_epoch": epoch,
                    "source_revision": 1,
                    "registration_digest": "9" * 64,
                    "session_id": str(uuid4()),
                    "sequence": 1,
                    "raw_hash": marker * 64,
                    "envelope_hash": str(rank + 5) * 64,
                    "head_hash": str(rank + 7) * 64,
                    "receipt_hash": str(rank + 1) * 64,
                    "decision": "Accepted",
                    "signature_verified": True,
                    "current_head": True,
                },
            }
        )
    adapter = ServingUsageCandidateAdapter(
        StaticAllocations(allocations), frozenset({"fixture-authority-v2"})
    )
    with h.db.uow() as u:
        publisher = u.serving_metering.source(f["group"]["id"], f["usage"]["id"], lock=True)
        assessment = adapter.assess(
            u, f["group"], f["deployment"], publisher, f["body"], None, f["now"]
        )
    assert assessment["state"] == "EligibleForMeteringValidation", assessment["reason_codes"]
    return f, adapter


def candidate_report(h, f, adapter, body=None, key="candidate-report"):
    body = body or f["body"]
    return ServingMeteringService(h.db.uow, adapter).mutate(
        f["credential"],
        f["row"]["id"],
        "report",
        {
            "body": body,
            "signature": sign(f["key"], "usage", body),
            "reason": "server-assembled candidate",
        },
        body["sequence"] - 1,
        key,
    )


def test_candidate_is_pinned_with_existing_accounting_in_one_uow(h, observed):
    f, adapter = candidate_case(h, observed)
    result = candidate_report(h, f, adapter)
    rows = query(h, "SELECT * FROM control.serving_usage_candidate_provenance")
    reports = query(h, "SELECT * FROM control.serving_usage_reports")
    assert result["body_hash"] == digest(f["body"])
    assert len(rows) == len(reports) == 1
    assert rows[0]["body_hash"] == reports[0]["body_hash"]
    assert rows[0]["snapshot"]["accounting_eligible"] is False
    assert rows[0]["snapshot"]["release_verified"] is False
    assert len(rows[0]["snapshot"]["provenance"]) == 4
    assert query(h, "SELECT count(*) AS n FROM control.usage_intervals")[0]["n"] > 0
    assert (
        query(h, "SELECT count(*) AS n FROM control.credit_holds WHERE state='Unknown'")[0]["n"]
        == 1
    )
    event = query(
        h,
        "SELECT body FROM control.serving_group_events WHERE kind='UsageEvidenceAccepted'",
    )[-1]["body"]
    assert event["candidate_digest"] == rows[0]["candidate_digest"]
    assert all(
        row["registered_at"] is not None
        for row in query(
            h, "SELECT registered_at FROM control.observation_source_registration_times"
        )
    )


def test_restart_extends_candidate_hash_chain_without_reopening_allocations(h, observed):
    f, adapter = candidate_case(h, observed)
    candidate_report(h, f, adapter, key="candidate-one")
    second = copy.deepcopy(f["body"])
    second["sequence"] = 2
    second["previous_hash"] = digest(f["body"])
    with h.db.uow() as u:
        publisher = u.serving_metering.source(f["group"]["id"], f["usage"]["id"], lock=True)
        assessment = adapter.assess(
            u,
            f["group"],
            f["deployment"],
            publisher,
            second,
            u.serving_metering.latest(f["group"]["id"]),
            f["now"],
        )
    assert assessment["state"] == "EligibleForMeteringValidation", assessment["reason_codes"]
    candidate_report(h, f, adapter, second, "candidate-two-after-restart")
    rows = query(
        h,
        "SELECT * FROM control.serving_usage_candidate_provenance ORDER BY sequence",
    )
    assert len(rows) == 2
    assert rows[1]["previous_candidate_digest"] == rows[0]["candidate_digest"]
    assert rows[0]["snapshot"]["usage_projection"]["body"]["ranks"] == second["ranks"]
    assert rows[1]["snapshot"]["usage_projection"]["body"]["ranks"] == second["ranks"]


def test_concurrent_idempotent_candidate_report_has_one_provenance_row(h, observed):
    f, adapter = candidate_case(h, observed)

    def submit(_):
        return candidate_report(h, f, adapter, key="same-candidate-report")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(submit, range(8)))
    assert all(result == results[0] for result in results)
    assert (
        query(h, "SELECT count(*) AS n FROM control.serving_usage_candidate_provenance")[0]["n"]
        == 1
    )
    assert query(h, "SELECT count(*) AS n FROM control.serving_usage_reports")[0]["n"] == 1


def test_source_revocation_and_rotation_never_leave_candidate_or_accounting(
    h, observed, monkeypatch
):
    f, adapter = candidate_case(h, observed)
    source_id = f["observer"][1]["registration"]["source_id"]
    response = h.client.post(
        f"/api/v1/observation-sources/{source_id}:revoke",
        json={"reason": "source no longer current"},
        headers=admin(h, "candidate-source-revoke", 1),
    )
    assert response.status_code == 200, response.text
    with pytest.raises(Problem, match="ServingUsageCandidateIneligible"):
        candidate_report(h, f, adapter, key="revoked-candidate")
    assert query(h, "SELECT * FROM control.serving_usage_candidate_provenance") == []
    assert query(h, "SELECT * FROM control.serving_usage_reports") == []

    # A fresh fixture is not possible inside the same test transaction, so restore only
    # the application fault path with a new current epoch through the public authority API.
    key, reg = registration()
    reg["registration"].update(source_id=source_id, revision=3)
    reg["registration"]["scope"].update(
        cluster_uid=f["binding"]["cluster_uid"],
        node_uid=f["binding"]["ranks"][0]["node_uid"],
    )
    reg["pod_uids"] = [f["pods"][0]]
    token = "candidate-rotated-" + uuid4().hex
    rotated = h.client.post(
        "/api/v1/observation-sources",
        json={
            "project_id": h.project,
            "registration": reg,
            "token_hash": hashlib.sha256(token.encode()).hexdigest(),
            "reason": "rotate after revocation",
        },
        headers=admin(h, "candidate-source-rotate", 2),
    )
    assert rotated.status_code == 200, rotated.text
    # The old immutable link remains superseded, so even an audit fault cannot be reached.
    monkeypatch.setattr(
        Operations, "audit", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("audit"))
    )
    with pytest.raises(Problem, match="ServingUsageCandidateIneligible"):
        candidate_report(h, f, adapter, key="superseded-candidate")
    assert query(h, "SELECT * FROM control.serving_usage_candidate_provenance") == []


def test_audit_rollback_and_stale_candidate_cas_are_fail_closed(h, observed, monkeypatch):
    f, adapter = candidate_case(h, observed)
    before = {
        table: query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"]
        for table in (
            "serving_usage_candidate_provenance",
            "serving_usage_reports",
            "usage_intervals",
            "ledger",
            "credit_postings",
        )
    }

    def fail(*args, **kwargs):
        raise RuntimeError("injected candidate audit failure")

    original_audit = Operations.audit
    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="candidate audit failure"):
        candidate_report(h, f, adapter, key="candidate-audit-failure")
    after = {
        table: query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"] for table in before
    }
    assert after == before

    monkeypatch.setattr(Operations, "audit", original_audit)
    candidate_report(h, f, adapter, key="candidate-after-audit-retry")
    row = query(h, "SELECT * FROM control.serving_usage_candidate_provenance")[0]
    with h.db.pool.connection() as connection:
        with pytest.raises(psycopg.errors.RaiseException, match="append-only history"):
            connection.execute(
                "UPDATE control.serving_usage_candidate_provenance SET body_hash=%s",
                ("0" * 64,),
            )
        connection.rollback()
    with h.db.uow() as u:
        group = u.serving_groups.get(f["group"]["tenant_id"], f["row"]["id"], lock=True)
        source = u.serving_metering.source(group["id"], f["usage"]["id"], lock=True)
        with pytest.raises(Problem, match="ServingUsageCandidateCASChanged"):
            u.serving_metering.pin_candidate(group, source, row["snapshot"], "0" * 64)


def test_durable_signed_allocation_provider_reaches_existing_accounting_uow(
    h, observed, monkeypatch, tmp_path
):
    from fastapi.testclient import TestClient
    from gpu_platform.adapters.postgres.credit_management import CreditManagement
    from gpu_platform.application.user_invocations import current_open_allocations
    from gpu_platform.transport.api import create_app
    from gpu_platform_cli.serving_metering import publish_usage
    from gpu_platform_client.client import Client

    f, fixture_adapter = candidate_case(h, observed)
    started = datetime.now(f["now"].tzinfo) + timedelta(seconds=1)
    f["now"] = started + timedelta(seconds=4)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    for row in f["body"]["ranks"]:
        row["started_at"] = started.isoformat()
    originals = []
    for allocation in fixture_adapter.allocations.rows:
        key, registered = allocation_registration(
            allocation["node_uid"], allocation["boot_id"], allocation["device_uuids"][0]
        )
        registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
        registered["registration"]["principal"] += f"-rank-{allocation['rank']}"
        token = "durable-allocation-" + uuid4().hex
        registration_response = h.client.post(
            "/api/v1/allocation-authority-sources",
            json=dict(
                project_id=h.project,
                registration=registered,
                token_hash=hashlib.sha256(token.encode()).hexdigest(),
                reason="signed node source",
            ),
            headers=admin(h, "allocation-source-" + token),
        )
        assert registration_response.status_code == 200, registration_response.text
        body = {
            "schema": "allocation-authority-snapshot-v1",
            "session_id": str(uuid4()),
            "sequence": 1,
            "previous_hash": "0" * 64,
            "observed_at": (f["now"] - timedelta(seconds=allocation["rank"])).isoformat(),
            "allocation": {
                key: value
                for key, value in allocation.items()
                if key not in {"source", "raw", "started_at", "ended_at"}
            }
            | {"started_at": started.isoformat(), "ended_at": None},
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        assert append_allocation(h, registered, token, key, body)["decision"] == "Accepted"
        originals.append((registered, token, key, body))
    adapter = ServingUsageCandidateAdapter(
        PostgresAllocationSnapshotProvider(h.db.uow),
        frozenset({"allocation-authority-v1"}),
    )
    with h.db.uow() as u:
        publisher = u.serving_metering.source(f["group"]["id"], f["usage"]["id"], lock=True)
        assessment = adapter.assess(
            u, f["group"], f["deployment"], publisher, f["body"], None, f["now"]
        )
    assert assessment["state"] == "EligibleForMeteringValidation", assessment["reason_codes"]
    manager = ServingMeteringService(h.db.uow, adapter)
    args = (f["row"]["id"], f["group"]["id"], f["group"]["lws_uid"])
    with pytest.raises(Problem):
        manager.usage_draft(h.token, *args)
    with pytest.raises(Problem):
        manager.usage_draft(f["credential"], args[0], uuid4(), args[2])
    before = query(h, "SELECT count(*) AS n FROM control.serving_usage_reports")
    draft = manager.usage_draft(f["credential"], *args)
    assert draft["reason_codes"] == []
    assert draft["draft"]["body"]["observed_at"] == (f["now"] - timedelta(seconds=1)).isoformat()
    assert manager.usage_draft(f["credential"], *args) == draft
    assert query(h, "SELECT count(*) AS n FROM control.serving_usage_reports") == before
    f["body"] = draft["draft"]["body"]
    source_id = str(f["usage"]["id"])
    with pytest.raises(Problem, match="ServingObserverRequired"):
        manager.usage_draft(h.operator, *args, publisher_id=f["usage"]["id"])
    signing_key = tmp_path / "usage.key"
    signing_key.touch(mode=0o600)
    signing_key.write_text(f["key"])
    app = create_app(
        h.service,
        h.db.run,
        "test-publisher-cursor-secret-of-32-chars",
        serving_usage_candidates=adapter,
    )
    publish_args = (*map(str, args), source_id, signing_key)
    with (
        TestClient(app) as api,
        Client("http://testserver", f["credential"], transport=api._transport) as client,
    ):
        result = publish_usage(client, *publish_args)
        assert publish_usage(client, *publish_args)["reason_codes"] == ["AlreadyReported"]
    candidate = query(h, "SELECT * FROM control.serving_usage_candidate_provenance")[0]
    assert result["body_hash"] == digest(f["body"])
    assert manager.usage_draft(f["credential"], *args)["reason_codes"] == ["AlreadyReported"]
    assert len(candidate["snapshot"]["provenance"]) == 4
    assert all(
        row["source"]["profile"] == "allocation-authority-v1"
        for row in adapter.allocations.current(f["group"])
    )
    assert sum(item["kind"] == "allocation" for item in candidate["snapshot"]["provenance"]) == 2
    assert candidate["snapshot"]["accounting_eligible"] is False
    assert candidate["snapshot"]["release_verified"] is False
    with h.db.uow() as u:
        latest = u.serving_metering.latest(args[1])
        assert current_open_allocations(
            latest, candidate, u.allocation_authority.project_heads(f["group"], lock=True)
        )
    for registered, token, key, first in originals:
        closed = dict(
            first,
            sequence=2,
            previous_hash=digest(first),
            observed_at=f["now"].isoformat(),
            allocation=dict(first["allocation"], ended_at=f["now"].isoformat()),
        )
        assert append_allocation(h, registered, token, key, closed)["decision"] == "Accepted"
    with h.db.uow() as u:
        assert not current_open_allocations(
            latest, candidate, u.allocation_authority.project_heads(f["group"], lock=True)
        )
    with (
        TestClient(app) as api,
        Client("http://testserver", f["credential"], transport=api._transport) as client,
    ):
        assert publish_usage(client, *publish_args)["sequence"] == 2
        assert publish_usage(client, *publish_args)["reason_codes"] == ["AlreadyReported"]
