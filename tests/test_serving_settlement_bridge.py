"""A local durable bridge receipt is not live user-LWS or GPU acceptance."""

# ruff: noqa: F811

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.allocation_authority import (
    PostgresAllocationSnapshotProvider,
)
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.release_authority import PostgresReleaseFactProvider
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.serving_release_candidates import ServingReleaseCandidateAdapter
from gpu_platform.application.serving_usage_candidates import ServingUsageCandidateAdapter
from gpu_platform.entrypoints.serving_settlement_bridge import (
    RECEIPT_CONTRACT,
    SPEC_CONTRACT,
    serving_settlement_bridge,
)
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import signed as allocation_signed
from gpu_platform_evidence.release_authority import signed as release_signed
from gpu_platform_evidence.serving import sign
from test_allocation_authority_provider import source_registration as allocation_registration
from test_authority_source_transport import management_headers, source_headers
from test_credit_corrections import approver
from test_quota_accounting import query
from test_release_authority import release_fact, source_registration
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_serving_metering import mutate
from test_serving_usage_candidate_adapter import candidate_case, candidate_report
from test_user_serving_metering import metered_user  # noqa: F401
from test_user_serving_observations import observed  # noqa: F401

PROFILES = {
    "launch_fence": frozenset({"launch-fence-v1"}),
    "independent_deadline": frozenset({"independent-deadline-v1"}),
    "physical_release": frozenset({"physical-release-v1"}),
}


def register_source(h, kind, registered, private, body, key):
    token = f"bridge-{kind}-" + uuid4().hex
    created = h.client.post(
        f"/api/v1/{kind}-authority-sources",
        json={
            "project_id": h.project,
            "registration": registered,
            "token_hash": hashlib.sha256(token.encode()).hexdigest(),
            "reason": "durable settlement bridge fixture",
        },
        headers=management_headers(h, key),
    )
    assert created.status_code == 200, created.text
    signed = (
        allocation_signed(private, registered, body)
        if kind == "allocation"
        else release_signed(private, registered, body)
    )
    accepted = h.client.post(
        f"/internal/v1/{kind}-authority-{'snapshots' if kind == 'allocation' else 'facts'}",
        json=signed,
        headers=source_headers(token),
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["decision"] == "Accepted"
    return token


def durable_settlement(h, observed, monkeypatch, *, native_bindings=None):
    f, fixture_adapter = candidate_case(h, observed)
    started = datetime.now(UTC) + timedelta(seconds=1)
    f["now"] = started + timedelta(seconds=4)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    for row in f["body"]["ranks"]:
        row["started_at"] = started.isoformat()

    allocation_sources = []
    for allocation in fixture_adapter.allocations.rows:
        rank = allocation["rank"]
        private, registered = allocation_registration(
            allocation["node_uid"], allocation["boot_id"], allocation["device_uuids"][0]
        )
        registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
        registered["registration"]["principal"] += f"-bridge-rank-{rank}"
        if native_bindings is not None:
            registered["registration"]["authority_binding"] = native_bindings[rank]
        body = {
            "schema": "allocation-authority-snapshot-v1",
            "session_id": str(uuid4()),
            "sequence": 1,
            "previous_hash": "0" * 64,
            "observed_at": f["now"].isoformat(),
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
        token = register_source(
            h, "allocation", registered, private, body, f"bridge-allocation-{rank}"
        )
        allocation_sources.append((private, registered, token, body))

    usage_adapter = ServingUsageCandidateAdapter(
        PostgresAllocationSnapshotProvider(h.db.uow),
        frozenset({"allocation-authority-v1"}),
    )
    candidate_report(h, f, usage_adapter, key="bridge-open-report")
    closed_at = f["now"]
    f["now"] += timedelta(seconds=1)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    closed = copy.deepcopy(f["body"])
    closed.update(
        sequence=2,
        previous_hash=digest(f["body"]),
        observed_at=f["now"].isoformat(),
    )
    for row in closed["ranks"]:
        row["ended_at"] = closed_at.isoformat()
    for rank, (private, registered, token, first) in enumerate(allocation_sources):
        second = copy.deepcopy(first)
        second.update(
            sequence=2,
            previous_hash=digest(first),
            observed_at=f["now"].isoformat(),
        )
        second["allocation"]["ended_at"] = closed_at.isoformat()
        accepted = h.client.post(
            "/internal/v1/allocation-authority-snapshots",
            json=allocation_signed(private, registered, second),
            headers=source_headers(token),
        )
        assert accepted.status_code == 200 and accepted.json()["decision"] == "Accepted"
        allocation_sources[rank] = (private, registered, token, second)
    candidate_report(h, f, usage_adapter, closed, "bridge-closed-report")
    f["closed"] = closed
    assert stop(h, f["row"], revision=4).status_code == 200
    assert f["worker"].once()
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    challenge = mutate(h, f["row"], "settlements", {"reason": "bridge review"}, 6)
    assert challenge.status_code == 200, challenge.text
    f["challenge"] = challenge.json()
    f["now"] += timedelta(seconds=1)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    with h.db.uow() as unit:
        current_group = unit.serving_groups.get(f["group"]["tenant_id"], f["row"]["id"], lock=True)
        allocations = usage_adapter.current_allocations(unit, current_group)
    f["deadline"] = current_group["deadline"]

    facts = {}
    for capability in PROFILES:
        for rank, allocation in enumerate(allocations):
            private, registered = source_registration(
                f,
                capability,
                rank,
                allocation_row=allocation,
                binding=native_bindings[rank] if native_bindings is not None else "b" * 64,
            )
            exact_allocation = {
                key: copy.deepcopy(value)
                for key, value in allocation.items()
                if key not in {"source", "raw"}
            }
            item = release_fact(f, registered, exact_allocation)
            token = register_source(
                h,
                "release",
                registered,
                private,
                item,
                f"bridge-release-{capability}-{rank}",
            )
            facts[capability, rank] = (registered, token, item)

    release_body = {
        "schema_version": 1,
        "kind": "serving-release",
        "challenge_hash": f["challenge"]["body_hash"],
        "source_id": f["release"]["id"],
        "source_revision": 1,
        "observed_at": f["now"].isoformat(),
        "controller": {
            "cluster_uid": f["binding"]["cluster_uid"],
            "namespace_uid": f["binding"]["namespace_uid"],
            "lws_uid": str(f["group"]["lws_uid"]),
            "api_absent": True,
            "checked_at": f["now"].isoformat(),
            "snapshot_sha256": "a" * 64,
        },
        "ranks": [],
    }
    for rank, row in enumerate(closed["ranks"]):
        physical = facts["physical_release", rank][2]
        release_body["ranks"].append(
            {
                **{key: row[key] for key in ("rank", "node_uid", "pod_uid", "container_id")},
                "released_at": row["ended_at"],
                "checked_at": f["now"].isoformat(),
                "journal_epoch": physical["session_id"],
                "journal_sequence": physical["sequence"],
                "journal_sha256": digest(physical),
                "allocation_absent": True,
                "process_absent": True,
                "future_launch_fenced": True,
                "all_allocations_enumerated": True,
            }
        )
    release_adapter = ServingReleaseCandidateAdapter(
        usage_adapter, PostgresReleaseFactProvider(h.db.uow), PROFILES
    )
    service = ServingMeteringService(h.db.uow, usage_adapter, release_adapter)
    attested = service.mutate(
        f["release_credential"],
        f["row"]["id"],
        "attest",
        {
            "body": release_body,
            "signature": sign(f["release_key"], "release", release_body),
            "reason": "durable bridge evidence",
        },
        1,
        "bridge-attest",
        f["challenge"]["id"],
    )
    assert attested["state"] == "EvidenceReady"
    approver(h)
    decided = service.mutate(
        h.bob,
        f["row"]["id"],
        "decide",
        {"decision": "Approved", "reason": "independent durable bridge review"},
        2,
        "bridge-decide",
        f["challenge"]["id"],
    )
    assert decided["state"] == "Approved"
    f["allocation_sources"] = allocation_sources
    f["facts"] = facts
    f["native_bindings"] = native_bindings
    return f


def bridge_files(h, f, tmp_path):
    tmp_path.mkdir(mode=0o700, parents=True, exist_ok=True)
    candidate = query(
        h,
        "SELECT snapshot FROM control.serving_release_candidate_provenance WHERE settlement_id=%s",
        (f["challenge"]["id"],),
    )[0]["snapshot"]
    provenance = {
        row["source_id"]: row
        for row in candidate["provenance"]
        if row["kind"] in {"allocation", *PROFILES}
    }
    sources = []
    registrations = []
    for source_id, item in provenance.items():
        kind = "allocation" if item["kind"] == "allocation" else "release"
        source = query(
            h, f"SELECT * FROM control.{kind}_authority_sources WHERE id=%s", (source_id,)
        )[0]
        session = query(
            h,
            f"SELECT * FROM control.{kind}_authority_sessions WHERE id=%s",
            (item["session_id"],),
        )[0]
        registration = source["body"]["registration"]
        registrations.append(source["body"])
        sources.append(
            {
                "kind": kind,
                "source_id": source_id,
                "epoch": str(source["epoch"]),
                "registration_revision": source["revision"],
                "registration_digest": digest(source["body"]),
                "node_uid": registration["scope"]["node_uid"],
                "capabilities": registration["capabilities"],
                "sessions": [
                    {
                        "session_id": str(session["id"]),
                        "head_sequence": session["head_sequence"],
                        "head_hash": session["head_hash"],
                        "retained": session["head_sequence"],
                        "acknowledged": session["head_sequence"],
                        "fully_acknowledged": True,
                    }
                ],
            }
        )
    run_id = str(uuid4())
    authority = {
        "contract": "gpu-platform-authority-relay-acceptance/v1",
        "run_id": run_id,
        "spec_sha256": "a" * 64,
        "cluster_uid": f["binding"]["cluster_uid"],
        "authority_binding": "b" * 64,
        "source_count": 8,
        "first_pass_delivered": 8,
        "restart_pass_delivered": 0,
        "sources": sorted(
            sources, key=lambda row: (row["node_uid"], row["kind"], row["source_id"])
        ),
        "central_currentness_verified": True,
        "raw_head_ack_verified": True,
        "restart_lookup_before_retry_verified": True,
        "user_lws_execution_verified": False,
        "accounting_eligible": False,
        "release_verified": False,
        "settlement_authorized": False,
        "physical_gpu_release_claimed": False,
        "p1_o3_live_accepted": False,
    }
    if f.get("native_bindings") is not None:
        from gpu_platform_evidence.authority_acceptance import (
            NODE_RECEIPT_CONTRACT,
            node_authority_bindings,
        )

        authority["contract"] = NODE_RECEIPT_CONTRACT
        del authority["authority_binding"]
        authority["node_authority_bindings"] = node_authority_bindings(registrations)
    authority_file = tmp_path / "authority.json"
    authority_file.write_bytes(canonical(authority))
    authority_file.chmod(0o600)
    authority_sha256 = hashlib.sha256(authority_file.read_bytes()).hexdigest()
    spec = {
        "contract": SPEC_CONTRACT,
        "run_id": run_id,
        "tenant_id": str(f["group"]["tenant_id"]),
        "project_id": str(f["group"]["project_id"]),
        "group_id": str(f["group"]["id"]),
        "attempt_id": str(f["group"]["attempt_id"]),
        "settlement_id": f["challenge"]["id"],
        "authority_receipt_file": str(authority_file),
        "authority_receipt_sha256": authority_sha256,
    }
    spec_file = tmp_path / "bridge-spec.json"
    spec_file.write_bytes(canonical(spec))
    spec_file.chmod(0o600)
    credential = tmp_path / "database.credential"
    credential.write_text(h.dsn)
    credential.chmod(0o600)
    output = tmp_path / "receipts"
    output.mkdir(mode=0o700)
    return spec_file, credential, output, spec, authority


def test_read_only_bridge_binds_exact_sources_existing_ledger_credit_and_restart(
    h, observed, monkeypatch, tmp_path
):
    f = durable_settlement(h, observed, monkeypatch)
    spec, credential, directory, values, _ = bridge_files(h, f, tmp_path)
    ledger = query(h, "SELECT * FROM control.ledger ORDER BY id")
    holds = query(h, "SELECT * FROM control.credit_holds ORDER BY id")
    first = serving_settlement_bridge(spec, credential, directory / "first.json")
    second = serving_settlement_bridge(spec, credential, directory / "second.json")
    assert first["contract"] == RECEIPT_CONTRACT
    assert first["run_id"] == values["run_id"]
    assert first["group_id"] == str(f["group"]["id"])
    assert first["settlement_id"] == f["challenge"]["id"]
    assert first["current_authority_sources_verified"] is True
    assert first["current_runtime_sources_verified"] is True
    assert first["current_reviewer_authority_verified"] is True
    assert first["central_ledger_recomputed"] is True
    assert first["central_credit_recomputed"] is True
    assert first["database_read_only"] is True
    assert first["existing_metering_uow_reused"] is True
    assert first["new_accounting_path_created"] is False
    assert first["user_lws_execution_verified"] is False
    assert first["physical_gpu_release_claimed"] is False
    assert first["p1_o3_live_accepted"] is False
    assert first["p1_v1_live_accepted"] is False
    for field in (
        "usage_candidate_digest",
        "release_candidate_digest",
        "authority_provenance_digest",
        "ledger_sha256",
        "credit_finalized_microcredits",
    ):
        assert first[field] == second[field]
    assert query(h, "SELECT * FROM control.ledger ORDER BY id") == ledger
    assert query(h, "SELECT * FROM control.credit_holds ORDER BY id") == holds
    raw = (directory / "first.json").read_bytes()
    assert canonical(json.loads(raw)) == raw
    assert h.dsn.encode() not in raw and str(tmp_path).encode() not in raw


def test_revoked_source_after_settlement_blocks_receipt(h, observed, monkeypatch, tmp_path):
    f = durable_settlement(h, observed, monkeypatch)
    spec, credential, directory, _, authority = bridge_files(h, f, tmp_path)
    source = authority["sources"][0]
    table = (
        "allocation_authority_sources"
        if source["kind"] == "allocation"
        else "release_authority_sources"
    )
    query(h, f"UPDATE control.{table} SET revoked=true WHERE id=%s", (source["source_id"],))
    with pytest.raises(ValueError, match="AuthoritySourceNotCurrent"):
        serving_settlement_bridge(spec, credential, directory / "blocked.json")
    assert not (directory / "blocked.json").exists()
    assert query(h, "SELECT state FROM control.credit_holds")[0]["state"] == "Released"


def test_head_drift_and_concurrent_writer_fail_closed(h, observed, monkeypatch, tmp_path):
    f = durable_settlement(h, observed, monkeypatch)
    spec_file, credential, directory, spec, authority = bridge_files(h, f, tmp_path)
    authority["sources"][0]["sessions"][0]["head_hash"] = "f" * 64
    authority_path = Path(spec["authority_receipt_file"])
    authority_path.write_bytes(canonical(authority))
    spec["authority_receipt_sha256"] = hashlib.sha256(authority_path.read_bytes()).hexdigest()
    spec_file.write_bytes(canonical(spec))
    with pytest.raises(ValueError, match="ProvenanceChanged|SessionNotCurrent"):
        serving_settlement_bridge(spec_file, credential, directory / "head-changed.json")
    assert not (directory / "head-changed.json").exists()

    # Restore the exact receipt and prove O_EXCL leaves one immutable winner.
    spec_file, credential, directory, _, _ = bridge_files(h, f, tmp_path / "retry")
    target = directory / "one.json"
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(serving_settlement_bridge, spec_file, credential, target) for _ in range(2)
        ]
    outcomes = []
    for future in futures:
        try:
            outcomes.append(future.result())
        except ValueError as error:
            assert "ReceiptExists" in str(error)
            outcomes.append(None)
    assert sum(row is not None for row in outcomes) == 1
    assert target.stat().st_mode & 0o777 == 0o600
