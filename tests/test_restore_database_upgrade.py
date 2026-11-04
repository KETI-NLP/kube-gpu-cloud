"""Exact schema053 dump/restore and resumable migration to schema066."""

# ruff: noqa: F811
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.entrypoints.restore_database_upgrade import (
    NEW_EMPTY_TABLES,
    NEW_SEQUENCES,
    SOURCE_SCHEMA_VERSION,
    UPGRADE_SNAPSHOT_CONTRACT,
    historical_database_snapshot,
    verify_upgraded_database,
)
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import managed  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_restore_database_audit import drop, pg_bin, populate, private, restore
from test_serving_backends import registered  # noqa: F401

MIGRATIONS = (
    Path(__file__).resolve().parents[1]
    / "packages/server/src/gpu_platform/adapters/postgres/migrations"
)


def create_database(postgres, prefix="historical_"):
    name = prefix + uuid4().hex[:12]
    with psycopg.connect(postgres, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    return name, postgres.replace("dbname=postgres", "dbname=" + name)


def apply_migration(dsn, version):
    paths = list(MIGRATIONS.glob(f"{version:03d}_*.sql"))
    assert len(paths) == 1
    path = paths[0]
    body = path.read_text()
    checksum = hashlib.sha256(body.encode()).hexdigest()
    with psycopg.connect(dsn, autocommit=True) as connection, connection.transaction():
        connection.execute(body)
        connection.execute(
            "INSERT INTO public.schema_migrations VALUES (%s,%s)", (path.name, checksum)
        )


def migrate_to_053(dsn):
    with psycopg.connect(dsn, autocommit=True) as connection:
        connection.execute(
            "CREATE TABLE public.schema_migrations(name text PRIMARY KEY,checksum text NOT NULL)"
        )
    for version in range(1, SOURCE_SCHEMA_VERSION + 1):
        apply_migration(dsn, version)


def copy_pre_054_data(source_dsn, target_dsn, dump, *, exclude_post_053=True):
    excluded = [
        "public.schema_migrations",
        "control.access_leases",
        "control.reader_providers",
        "control.credit_rate_bindings",
        "control.credit_postings",
        *(sorted(NEW_EMPTY_TABLES) if exclude_post_053 else []),
        *(
            [name.removeprefix("sequence:") for name in sorted(NEW_SEQUENCES)]
            if exclude_post_053
            else []
        ),
    ]
    if not exclude_post_053:
        # Construct schema062 TEST data from current fixtures. New 066-only
        # histories must be empty; do not silently discard retained originals.
        with psycopg.connect(source_dsn) as source:
            for table in ("runtime_operating_pins", "runtime_operating_returns"):
                assert (
                    source.execute(
                        sql.SQL("SELECT count(*) FROM control.{}").format(sql.Identifier(table))
                    ).fetchone()[0]
                    == 0
                )
                excluded.append("control." + table)
    command = [
        str(pg_bin() / "pg_dump"),
        "--format=custom",
        "--data-only",
        "--file",
        str(dump),
        *["--exclude-table=" + table for table in excluded],
        source_dsn,
    ]
    subprocess.run(command, check=True, capture_output=True)
    dump.chmod(0o600)
    restored = subprocess.run(
        [
            str(pg_bin() / "pg_restore"),
            "--disable-triggers",
            "--no-owner",
            "--no-privileges",
            "--dbname",
            target_dsn,
            str(dump),
        ],
        capture_output=True,
    )
    assert restored.returncode == 0, restored.stderr.decode()
    # This is constructed historical TEST data, not an old pilot archive. The
    # current tables have new nullable columns absent in schema053/062. Copy only
    # the actual historical column set, never turn a central target into an agent.
    with psycopg.connect(source_dsn) as source, psycopg.connect(target_dsn) as target:
        assert (
            source.execute(
                "SELECT 1 FROM control.access_leases WHERE serving_group_id IS NOT NULL "
                "OR serving_lws_uid IS NOT NULL LIMIT 1"
            ).fetchone()
            is None
        )
        assert (
            source.execute(
                "SELECT 1 FROM control.reader_providers WHERE serving_group_id IS NOT NULL LIMIT 1"
            ).fetchone()
            is None
        )
        assert (
            source.execute(
                "SELECT 1 FROM control.credit_rate_bindings WHERE start_window_ms<>30000 LIMIT 1"
            ).fetchone()
            is None
        )
        assert (
            source.execute(
                "SELECT 1 FROM control.credit_postings WHERE incident_position IS NOT NULL LIMIT 1"
            ).fetchone()
            is None
        )
        for table in (
            "access_leases",
            "reader_providers",
            "credit_rate_bindings",
            "credit_postings",
        ):
            columns = [
                row[0]
                for row in target.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema='control' AND table_name=%s ORDER BY ordinal_position",
                    (table,),
                )
            ]
            names = sql.SQL(",").join(sql.Identifier(name) for name in columns)
            export = sql.SQL("COPY control.{} ({}) TO STDOUT (FORMAT BINARY)").format(
                sql.Identifier(table), names
            )
            restore_rows = sql.SQL("COPY control.{} ({}) FROM STDIN (FORMAT BINARY)").format(
                sql.Identifier(table), names
            )
            with (
                source.cursor().copy(export) as outgoing,
                target.cursor().copy(restore_rows) as incoming,
            ):
                for block in outgoing:
                    incoming.write(block)
        sequence = source.execute(
            "SELECT last_value,is_called FROM control.access_leases_position_seq"
        ).fetchone()
        target.execute("SELECT setval('control.access_leases_position_seq',%s,%s)", sequence)
        assert (
            source.execute(
                "SELECT last_value,is_called FROM control.access_leases_position_seq"
            ).fetchone()
            == target.execute(
                "SELECT last_value,is_called FROM control.access_leases_position_seq"
            ).fetchone()
        )


@pytest.fixture
def historical(h, postgres, tmp_path, registered, obs, managed):
    group = populate(h, registered, obs, managed)
    name, dsn = create_database(postgres)
    try:
        migrate_to_053(dsn)
        copy_pre_054_data(h.dsn, dsn, tmp_path / "pre-054-data.dump")
        yield SimpleNamespace(name=name, dsn=dsn, group=group)
    finally:
        drop(postgres, name)


def run_cli(*arguments):
    return subprocess.run(
        [
            str(Path(".venv/bin/python").absolute()),
            "-m",
            "gpu_platform.entrypoints.deployment",
            *arguments,
        ],
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": "packages/server/src"},
    )


def test_actual_historical_restore_resume_concurrency_and_idempotency(
    postgres, tmp_path, historical
):
    source_credential = private(tmp_path / "historical.dsn", historical.dsn)
    snapshot = tmp_path / "historical.json"
    before = historical_database_snapshot(source_credential, snapshot)
    assert before["contract"] == UPGRADE_SNAPSHOT_CONTRACT
    assert before["source_schema_version"] == 53 and before["target_schema_version"] == 68
    assert before["ledger_recomputed"] and before["credit_recomputed"]
    assert before["balance_recomputed"] and before["risk_blocker_count"] >= 6
    assert not before["normal_process_start_allowed"]
    assert not before["credential_issuance_allowed"]
    assert not before["execution_dispatch_allowed"]
    assert not before["unknown_state_release_authorized"]

    cli_snapshot = tmp_path / "historical-cli.json"
    cli = run_cli(
        "restore-database-upgrade-snapshot",
        "--database-credential",
        str(source_credential),
        "--output",
        str(cli_snapshot),
    )
    cli_value = json.loads(cli.stdout)
    assert cli_value["database_state_sha256"] == before["database_state_sha256"]

    restored_name, restored_dsn = restore(
        postgres, historical.dsn, tmp_path / "historical-full.dump"
    )
    try:
        restored_credential = private(tmp_path / "restored.dsn", restored_dsn)
        restored_snapshot = tmp_path / "restored-historical.json"
        restored_before = historical_database_snapshot(restored_credential, restored_snapshot)
        assert restored_before["database_state_sha256"] == before["database_state_sha256"]

        with pytest.raises(RuntimeError, match="exact installed release"):
            verify_upgraded_database(restored_credential, snapshot, before["snapshot_sha256"])

        apply_migration(restored_dsn, 54)
        with pytest.raises(RuntimeError, match="exact installed release"):
            verify_upgraded_database(restored_credential, snapshot, before["snapshot_sha256"])

        with ThreadPoolExecutor(max_workers=2) as pool:
            assert list(pool.map(lambda _: migrate(restored_dsn), range(2))) == [None, None]
        verified = verify_upgraded_database(
            restored_credential, snapshot, before["snapshot_sha256"]
        )
        assert verified["historical_state_preserved"]
        assert verified["migrations_appended"] == 15
        assert verified["new_empty_table_count"] == 23
        assert verified["ledger_recomputed"] and verified["credit_recomputed"]
        assert verified["balance_recomputed"] and verified["risk_blocker_count"] >= 6
        assert verified["restore_quarantined"]
        assert not verified["normal_process_start_allowed"]
        assert not verified["credential_issuance_allowed"]
        assert not verified["execution_dispatch_allowed"]
        assert not verified["unknown_state_release_authorized"]
        assert not verified["cluster_contacted"] and not verified["host_changed"]

        migrate(restored_dsn)
        assert (
            verify_upgraded_database(restored_credential, snapshot, before["snapshot_sha256"])
            == verified
        )

        cli_verify = run_cli(
            "verify-restored-database-upgrade",
            "--database-credential",
            str(restored_credential),
            "--snapshot",
            str(cli_snapshot),
            "--snapshot-sha256",
            cli_value["snapshot_sha256"],
        )
        output = cli.stdout + cli.stderr + cli_verify.stdout + cli_verify.stderr
        assert historical.dsn not in output and restored_dsn not in output
        assert "dbname=" not in output
        assert str(source_credential) not in output and str(restored_credential) not in output
        assert str(cli_snapshot) not in output
        assert json.loads(cli_verify.stdout)["historical_state_preserved"] is True

        immutable = (
            "DELETE FROM control.observation_batches",
            "DELETE FROM control.ledger",
            "DELETE FROM control.external_identities",
            "DELETE FROM control.checkpoints",
        )
        for statement in immutable:
            with (
                psycopg.connect(restored_dsn) as connection,
                pytest.raises(psycopg.errors.RaiseException),
            ):
                connection.execute(statement)

        with psycopg.connect(restored_dsn, row_factory=dict_row) as connection:
            tenant = connection.execute(
                "SELECT id,revision FROM control.tenants LIMIT 1"
            ).fetchone()
            assert tenant is not None
            connection.execute(
                "UPDATE control.tenants SET revision=revision+1 WHERE id=%s", (tenant["id"],)
            )
        with pytest.raises(ValueError, match="historical database state changed"):
            verify_upgraded_database(restored_credential, snapshot, before["snapshot_sha256"])
        with psycopg.connect(restored_dsn) as connection:
            connection.execute(
                "UPDATE control.tenants SET revision=%s WHERE id=%s",
                (tenant["revision"], tenant["id"]),
            )
        assert verify_upgraded_database(restored_credential, snapshot, before["snapshot_sha256"])[
            "historical_state_preserved"
        ]

        with psycopg.connect(restored_dsn) as connection:
            connection.execute(
                """INSERT INTO control.operating_bootstraps
                (bootstrap_id,tenant_id,plan_sha256,contract,actor_id,summary)
                SELECT %s,tenant_id,%s,'operating-bootstrap-v1',id,%s
                FROM control.principals WHERE policy_admin ORDER BY id LIMIT 1""",
                (uuid4(), "a" * 64, Jsonb({"fault": "manufactured"})),
            )
        with pytest.raises(ValueError, match="manufactured runtime state"):
            verify_upgraded_database(restored_credential, snapshot, before["snapshot_sha256"])

        changed = tmp_path / "changed.json"
        changed.write_bytes(snapshot.read_bytes() + b"\n")
        changed.chmod(0o600)
        with pytest.raises(ValueError, match="snapshot changed"):
            verify_upgraded_database(restored_credential, changed, before["snapshot_sha256"])
    finally:
        drop(postgres, restored_name)


def test_historical_snapshot_rejects_current_schema(h, tmp_path):
    credential = private(tmp_path / "current.dsn", h.dsn)
    with pytest.raises(RuntimeError, match="exact schema 053"):
        historical_database_snapshot(credential, tmp_path / "snapshot.json")


def test_historical_snapshot_rejects_incomplete_graph(postgres, tmp_path):
    name, dsn = create_database(postgres, "empty_053_")
    try:
        migrate_to_053(dsn)
        credential = private(tmp_path / "empty.dsn", dsn)
        with pytest.raises(ValueError, match="graph is incomplete"):
            historical_database_snapshot(credential, tmp_path / "snapshot.json")
    finally:
        drop(postgres, name)


def test_historical_snapshot_rejects_migration_checksum_drift(postgres, tmp_path):
    name, dsn = create_database(postgres, "drift_053_")
    try:
        migrate_to_053(dsn)
        with psycopg.connect(dsn) as connection:
            connection.execute(
                "UPDATE public.schema_migrations SET checksum=%s WHERE name LIKE '053_%%'",
                ("f" * 64,),
            )
        credential = private(tmp_path / "drift.dsn", dsn)
        with pytest.raises(RuntimeError, match="exact schema 053"):
            historical_database_snapshot(credential, tmp_path / "snapshot.json")
    finally:
        drop(postgres, name)
