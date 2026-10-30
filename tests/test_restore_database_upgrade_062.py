"""Explicit schema062 restore upgrade, without manufacturing a populated drill."""

# ruff: noqa: F811
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import psycopg
import pytest
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.entrypoints import restore_database_upgrade as upgrade
from gpu_platform.entrypoints.restore_quarantine import _canonical, _sha
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import managed  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_restore_database_audit import drop, populate, private, restore
from test_restore_database_upgrade import (
    apply_migration,
    copy_pre_054_data,
    create_database,
    migrate_to_053,
    run_cli,
)
from test_serving_backends import registered  # noqa: F401


@pytest.fixture
def schema062(postgres):
    name, dsn = create_database(postgres, "historical_062_")
    try:
        migrate_to_053(dsn)
        for version in range(54, 63):
            apply_migration(dsn, version)
        yield SimpleNamespace(name=name, dsn=dsn)
    finally:
        drop(postgres, name)


@pytest.mark.parametrize("version", [None, True, False, "62", 62.0, 0, 54, 61, 63, 64])
def test_unsupported_source_profile_rejected_before_credential_read(tmp_path, version):
    with pytest.raises(ValueError, match="source schema must be 053 or 062"):
        upgrade.historical_database_snapshot(
            tmp_path / "absent.dsn", tmp_path / "snapshot.json", source_schema_version=version
        )
    assert not (tmp_path / "snapshot.json").exists()


def test_sparse_schema062_cli_and_idempotent_upgrade_preserve_all_objects(schema062, tmp_path):
    credential = private(tmp_path / "source.dsn", schema062.dsn)
    snapshot = tmp_path / "snapshot.json"
    with pytest.raises(RuntimeError, match="exact schema 053"):
        upgrade.historical_database_snapshot(credential, tmp_path / "wrong-profile.json")
    cli = run_cli(
        "restore-database-upgrade-snapshot",
        "--source-schema-version",
        "62",
        "--database-credential",
        str(credential),
        "--output",
        str(snapshot),
    )
    before = json.loads(cli.stdout)
    raw = json.loads(snapshot.read_bytes())
    assert before["source_schema_version"] == 62
    assert raw["migration_count"] == 62
    assert all(count == 0 for count in raw["graph"].values())
    assert raw["integrity_blockers"] == []
    assert snapshot.stat().st_mode & 0o777 == 0o600
    assert before["snapshot_sha256"] == hashlib.sha256(snapshot.read_bytes()).hexdigest()
    migrate(schema062.dsn)
    verified = upgrade.verify_upgraded_database(credential, snapshot, before["snapshot_sha256"])
    assert verified["migrations_appended"] == 3
    assert verified["new_empty_table_count"] == 0
    assert verified["preserved_object_count"] == len(raw["tables"]) - 1
    assert verified["historical_state_preserved"] and verified["restore_quarantined"]
    for field in (
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "cluster_contacted",
        "host_changed",
        "support_accepted",
    ):
        assert verified[field] is False
    migrate(schema062.dsn)
    cli_verify = run_cli(
        "verify-restored-database-upgrade",
        "--database-credential",
        str(credential),
        "--snapshot",
        str(snapshot),
        "--snapshot-sha256",
        before["snapshot_sha256"],
    )
    assert json.loads(cli_verify.stdout) == verified
    output = cli.stdout + cli.stderr + cli_verify.stdout + cli_verify.stderr
    assert schema062.dsn not in output and str(credential) not in output
    assert str(snapshot) not in output and "dbname=" not in output
    with pytest.raises(RuntimeError, match="exact schema 062"):
        upgrade.historical_database_snapshot(
            credential, tmp_path / "already-upgraded.json", source_schema_version=62
        )


def test_populated_schema062_dump_partial_resume_race_and_sequence_drift(
    h, postgres, schema062, tmp_path, registered, obs, managed
):
    populate(h, registered, obs, managed)
    copy_pre_054_data(
        h.dsn, schema062.dsn, tmp_path / "test-projection.dump", exclude_post_053=False
    )
    credential = private(tmp_path / "source.dsn", schema062.dsn)
    snapshot = tmp_path / "snapshot.json"
    before = upgrade.historical_database_snapshot(credential, snapshot, source_schema_version=62)
    raw = json.loads(snapshot.read_bytes())
    assert all(count > 0 for count in raw["graph"].values())
    assert raw["ledger"]["closed_intervals"] > 0
    assert raw["credit"]["hold_rows"] > 0
    assert before["risk_blocker_count"] >= 6
    name, dsn = restore(postgres, schema062.dsn, tmp_path / "schema062.dump")
    try:
        restored_credential = private(tmp_path / "restored.dsn", dsn)
        restored = upgrade.historical_database_snapshot(
            restored_credential, tmp_path / "restored.json", source_schema_version=62
        )
        assert restored["database_state_sha256"] == before["database_state_sha256"]
        apply_migration(dsn, 63)
        with pytest.raises(RuntimeError, match="exact installed release"):
            upgrade.verify_upgraded_database(
                restored_credential, snapshot, before["snapshot_sha256"]
            )
        with pytest.raises(RuntimeError, match="exact schema 062"):
            upgrade.historical_database_snapshot(
                restored_credential, tmp_path / "partial.json", source_schema_version=62
            )
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert list(pool.map(lambda _: migrate(dsn), range(2))) == [None, None]
        verified = upgrade.verify_upgraded_database(
            restored_credential, snapshot, before["snapshot_sha256"]
        )
        assert verified["migrations_appended"] == 3
        assert verified["historical_state_preserved"]
        assert verified["ledger_recomputed"] and verified["credit_recomputed"]
        assert verified["risk_blocker_count"] == before["risk_blocker_count"]
        migrate(dsn)
        assert (
            upgrade.verify_upgraded_database(
                restored_credential, snapshot, before["snapshot_sha256"]
            )
            == verified
        )
        with psycopg.connect(dsn) as connection:
            original = connection.execute(
                "SELECT last_value,is_called FROM control.access_leases_position_seq"
            ).fetchone()
            connection.execute("SELECT nextval('control.access_leases_position_seq')")
        with pytest.raises(ValueError, match="historical database state changed"):
            upgrade.verify_upgraded_database(
                restored_credential, snapshot, before["snapshot_sha256"]
            )
        with psycopg.connect(dsn) as connection:
            connection.execute(
                "SELECT setval('control.access_leases_position_seq',%s,%s)", original
            )
        assert (
            upgrade.verify_upgraded_database(
                restored_credential, snapshot, before["snapshot_sha256"]
            )
            == verified
        )
    finally:
        drop(postgres, name)


@pytest.mark.parametrize("fault", ["checksum", "missing", "partial"])
def test_schema062_requires_exact_migration_prefix(schema062, tmp_path, fault):
    with psycopg.connect(schema062.dsn) as connection:
        if fault == "checksum":
            connection.execute(
                "UPDATE public.schema_migrations SET checksum=%s WHERE name LIKE '062_%%'",
                ("f" * 64,),
            )
        elif fault == "missing":
            connection.execute("DELETE FROM public.schema_migrations WHERE name LIKE '061_%'")
    if fault == "partial":
        apply_migration(schema062.dsn, 63)
    credential = private(tmp_path / "source.dsn", schema062.dsn)
    with pytest.raises(RuntimeError, match="exact schema 062"):
        upgrade.historical_database_snapshot(
            credential, tmp_path / "snapshot.json", source_schema_version=62
        )
    assert not (tmp_path / "snapshot.json").exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("source_schema_version", True),
        ("source_schema_version", 63),
        ("source_schema_version", 53),
        ("migration_count", 61),
        ("migration_count", True),
        ("unknown_state_release_authorized", True),
        ("normal_process_start_allowed", True),
    ],
)
def test_rehashed_snapshot_cannot_change_profile_or_authority(schema062, tmp_path, field, value):
    credential = private(tmp_path / "source.dsn", schema062.dsn)
    snapshot = tmp_path / "snapshot.json"
    upgrade.historical_database_snapshot(credential, snapshot, source_schema_version=62)
    body = json.loads(snapshot.read_bytes())
    body[field] = value
    altered = private(tmp_path / "altered.json", _canonical(body).decode())
    with pytest.raises(ValueError, match="exact fail-closed historical database snapshot"):
        upgrade.verify_upgraded_database(credential, altered, _sha(altered.read_bytes()))
