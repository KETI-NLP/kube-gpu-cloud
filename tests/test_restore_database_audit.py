"""Actual disposable PostgreSQL backup/restore reconciliation and quarantine proof."""

# ruff: noqa: F811
import importlib.util
import json
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT
from gpu_platform.domain.models import Actor, AllocationEvidence, RuntimeResult
from gpu_platform.entrypoints.restore_database_audit import (
    SNAPSHOT_CONTRACT,
    _populated_operational_graph,
    database_snapshot,
    verify_restored_database,
)
from psycopg import sql
from test_access_leases import change as lease_change
from test_access_leases import create as lease_create
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import managed  # noqa: F401
from test_observation_ingest import (
    append,
    batches,
    obs,  # noqa: F401
)
from test_serving_backends import (
    complete,
    issue,
    register,
    registered,  # noqa: F401
)
from test_serving_groups import group_row


def private(path: Path, value: str):
    path.write_text(value)
    path.chmod(0o600)
    return path


def test_populated_requirement_needs_user_accounting_not_manufactured_risks():
    graph = {
        "external_identities": 0,
        "user_specs": 1,
        "pending_or_issued_commands": 0,
        "open_intervals": 0,
        "closed_intervals": 1,
        "unknown_holds": 0,
        "placement_or_backend_generations": 0,
        "unresolved_invocations": 0,
        "access_leases": 0,
        "observer_raw_batches": 0,
        "checkpoint_lineage": 0,
    }
    ledger = {"closed_intervals": 1, "stored_segments": 1}
    credit = {
        "published_rate_versions": 1,
        "priced_usage_rows": 1,
        "hold_rows": 1,
        "balance_periods": 1,
    }
    assert _populated_operational_graph(graph, ledger, credit)
    graph["unknown_holds"] = 1
    assert _populated_operational_graph(graph, ledger, credit)
    for collection, field in (
        (graph, "user_specs"),
        (graph, "closed_intervals"),
        (ledger, "closed_intervals"),
        (ledger, "stored_segments"),
        (credit, "published_rate_versions"),
        (credit, "priced_usage_rows"),
        (credit, "hold_rows"),
        (credit, "balance_periods"),
    ):
        original = collection[field]
        collection[field] = 0
        assert not _populated_operational_graph(graph, ledger, credit)
        collection[field] = original


def pg_bin():
    package = importlib.util.find_spec("pgserver")
    assert package is not None and package.origin is not None
    return Path(package.origin).parent / "pginstall/bin"


def populate(h, registered, obs, managed):
    assert append(h, obs, batches(obs[1])[0]).status_code == 200
    lease = lease_create(h, managed).json()
    approved = lease_change(h, lease, "approve")
    assert approved.status_code == 200, approved.text

    registration = register(h, registered)
    assert registration.status_code == 200, registration.text
    invocation_token = issue(h, registered).json()["token"]
    registered.engine.fault = True
    invocation = complete(h, registered, invocation_token)
    assert invocation.status_code == 200 and invocation.json()["state"] == "Unknown"

    group = group_row(h, registered.row)
    observed = datetime.now(UTC)
    closed = AllocationEvidence(
        uuid4(), 2, 1000, 1024, observed - timedelta(seconds=8), observed - timedelta(seconds=5)
    )
    opened = AllocationEvidence(uuid4(), 2, 1000, 1024, observed - timedelta(seconds=4), None)
    actor = Actor(TENANT, ALICE, "alice")
    with h.db.uow() as u:
        workload = u.workloads.get(actor, group["workload_id"], lock=True)
        reservation = u.policy.lock_reservation(workload["attempt_id"])
        assert reservation is not None
        assert not u.accounting.record(
            workload,
            RuntimeResult(
                workload["generation"],
                "Running",
                False,
                "signed-independent-observer",
                (closed, opened),
                observed,
            ),
            reservation,
        )
        u.credit_execution.sync(workload, unknown=True)
        u.policy.unknown(workload["attempt_id"])
        u.commit()

    with psycopg.connect(h.dsn) as connection:
        connection.execute(
            "INSERT INTO control.external_identities VALUES (%s,%s,%s,%s)",
            ("https://issuer.example", "restore-subject", TENANT, ALICE),
        )
        connection.execute(
            "INSERT INTO control.serving_commands(id,group_id,action) VALUES (%s,%s,'Delete')",
            (uuid4(), group["id"]),
        )
        connection.execute(
            "INSERT INTO control.checkpoints(id,workload_id) VALUES (%s,%s)",
            (group["attempt_id"], group["workload_id"]),
        )
    return group


def restore(postgres, source_dsn, dump: Path):
    subprocess.run(
        [str(pg_bin() / "pg_dump"), "--format=custom", "--file", str(dump), source_dsn],
        check=True,
        capture_output=True,
    )
    dump.chmod(0o600)
    name = "restore_audit_" + uuid4().hex[:12]
    with psycopg.connect(postgres, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    subprocess.run(
        [
            str(pg_bin() / "pg_restore"),
            "--no-owner",
            "--no-privileges",
            "--dbname",
            dsn,
            str(dump),
        ],
        check=True,
        capture_output=True,
    )
    return name, dsn


def drop(postgres, name):
    with psycopg.connect(postgres, autocommit=True) as connection:
        connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_empty_database_snapshot_is_private_exact_and_fail_closed(h, tmp_path):
    credential = private(tmp_path / "source.dsn", h.dsn)
    snapshot = tmp_path / "snapshot.json"
    result = database_snapshot(credential, snapshot)
    assert result["contract"] == SNAPSHOT_CONTRACT
    assert result["ledger_recomputed"] and result["credit_recomputed"]
    assert result["balance_recomputed"] and result["database_read_only"]
    assert result["restore_quarantined"] and not result["normal_process_start_allowed"]
    assert snapshot.stat().st_mode & 0o777 == 0o600
    assert verify_restored_database(credential, snapshot, result["snapshot_sha256"])
    with pytest.raises(ValueError, match="graph is incomplete"):
        database_snapshot(credential, tmp_path / "required.json", require_populated_graph=True)


@pytest.mark.parametrize("timezone", ["UTC", "Asia/Seoul", "America/New_York"])
def test_restore_audit_normalizes_session_timezone_without_mutating_data(h, tmp_path, timezone):
    baseline = private(
        tmp_path / "utc.dsn", psycopg.conninfo.make_conninfo(h.dsn, options="-c TimeZone=UTC")
    )
    alternate = private(
        tmp_path / "alternate.dsn",
        psycopg.conninfo.make_conninfo(h.dsn, options=f"-c TimeZone={timezone}"),
    )
    snapshot = tmp_path / "snapshot.json"
    original = database_snapshot(baseline, snapshot)
    verified = verify_restored_database(alternate, snapshot, original["snapshot_sha256"])
    assert verified["database_state_sha256"] == original["database_state_sha256"]
    assert verified["database_read_only"] and verified["restore_quarantined"]
    assert not verified["normal_process_start_allowed"]
    assert not verified["credential_issuance_allowed"]
    assert not verified["execution_dispatch_allowed"]
    assert not verified["unknown_state_release_authorized"]
    # SET LOCAL affects the audit transaction, not the user's session defaults.
    with psycopg.connect(
        psycopg.conninfo.make_conninfo(h.dsn, options=f"-c TimeZone={timezone}")
    ) as connection:
        assert connection.execute("SHOW TimeZone").fetchone()[0] == timezone
    assert database_snapshot(baseline, tmp_path / "after.json") == original


def test_snapshot_rejects_changed_file_and_changed_database(h, tmp_path):
    credential = private(tmp_path / "source.dsn", h.dsn)
    snapshot = tmp_path / "snapshot.json"
    result = database_snapshot(credential, snapshot)
    snapshot.write_bytes(snapshot.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="snapshot changed"):
        verify_restored_database(credential, snapshot, result["snapshot_sha256"])

    snapshot.unlink()
    result = database_snapshot(credential, snapshot)
    with psycopg.connect(h.dsn) as connection:
        connection.execute(
            "INSERT INTO control.external_identities VALUES (%s,%s,%s,%s)",
            ("https://changed.example", "subject", TENANT, ALICE),
        )
    with pytest.raises(ValueError, match="state differs"):
        verify_restored_database(credential, snapshot, result["snapshot_sha256"])


def test_private_credential_is_required(h, tmp_path):
    credential = tmp_path / "source.dsn"
    credential.write_text(h.dsn)
    credential.chmod(0o644)
    with pytest.raises(ValueError, match="private restore database credential"):
        database_snapshot(credential, tmp_path / "snapshot.json")


def test_populated_actual_dump_restore_recomputes_and_stays_quarantined(
    h, postgres, tmp_path, registered, obs, managed
):
    group = populate(h, registered, obs, managed)
    source_credential = private(tmp_path / "source.dsn", h.dsn)
    snapshot = tmp_path / "snapshot.json"
    before = database_snapshot(source_credential, snapshot, require_populated_graph=True)
    name, restored_dsn = restore(postgres, h.dsn, tmp_path / "database.dump")
    try:
        restored_credential = private(tmp_path / "restored.dsn", restored_dsn)
        verified = verify_restored_database(
            restored_credential, snapshot, before["snapshot_sha256"]
        )
        assert verified["ledger_recomputed"] and verified["credit_recomputed"]
        assert verified["balance_recomputed"] and verified["risk_blocker_count"] >= 6
        assert verified["restore_quarantined"] and not verified["normal_process_start_allowed"]
        assert not verified["credential_issuance_allowed"]
        assert not verified["execution_dispatch_allowed"]
        assert not verified["unknown_state_release_authorized"]
        assert not verified["cluster_contacted"] and not verified["host_changed"]

        body = json.loads(snapshot.read_text())
        assert all(value >= 1 for value in body["graph"].values())
        assert body["integrity_blockers"] == []
        assert set(body["restored_risks"]["blockers"]) >= {
            "restored_invocation_credentials",
            "restored_approved_access_leases",
            "restored_pending_or_issued_commands",
            "restored_unresolved_invocation_slots",
            "restored_unknown_reservations",
            "restored_unknown_credit_holds",
        }
        assert any(name.startswith("sequence:") for name in body["tables"])

        immutable = (
            ("DELETE FROM control.observation_batches", ()),
            ("DELETE FROM control.ledger", ()),
            (
                "DELETE FROM control.external_identities WHERE issuer=%s",
                ("https://issuer.example",),
            ),
            ("DELETE FROM control.checkpoints WHERE id=%s", (group["attempt_id"],)),
        )
        for statement, args in immutable:
            with (
                psycopg.connect(restored_dsn) as connection,
                pytest.raises(psycopg.errors.RaiseException),
            ):
                connection.execute(statement, args)
    finally:
        drop(postgres, name)


def test_cli_output_redacts_database_credentials(h, tmp_path):
    credential = private(tmp_path / "source.dsn", h.dsn)
    snapshot = tmp_path / "snapshot.json"
    env = {**os.environ, "PYTHONPATH": "packages/server/src"}
    command = [
        str(Path(".venv/bin/python").absolute()),
        "-m",
        "gpu_platform.entrypoints.deployment",
        "restore-database-snapshot",
        "--database-credential",
        str(credential),
        "--output",
        str(snapshot),
    ]
    first = subprocess.run(command, check=True, capture_output=True, text=True, env=env)
    result = json.loads(first.stdout)
    verify = subprocess.run(
        [
            str(Path(".venv/bin/python").absolute()),
            "-m",
            "gpu_platform.entrypoints.deployment",
            "verify-restored-database",
            "--database-credential",
            str(credential),
            "--snapshot",
            str(snapshot),
            "--snapshot-sha256",
            result["snapshot_sha256"],
        ],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    output = first.stdout + first.stderr + verify.stdout + verify.stderr
    assert h.dsn not in output and "dbname=" not in output
    assert str(credential) not in output and str(snapshot) not in output
    assert json.loads(verify.stdout)["restore_quarantined"] is True


def test_reconciliation_detects_legacy_ledger_corruption(h, tmp_path, submit):
    credential = private(tmp_path / "source.dsn", h.dsn)
    assert submit().status_code == 202
    with psycopg.connect(h.dsn) as connection:
        connection.execute(
            """INSERT INTO control.ledger(id,tenant_id,project_id,attempt_id,event_key,gpu_ms)
            SELECT %s,tenant_id,project_id,id,'legacy-corrupt',1
            FROM control.attempts LIMIT 1""",
            (uuid4(),),
        )
    result = database_snapshot(credential, tmp_path / "corrupt.json")
    assert not result["ledger_recomputed"]
