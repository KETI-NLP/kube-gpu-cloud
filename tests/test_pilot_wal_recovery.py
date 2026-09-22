"""Real local base-backup/WAL replay, never managed-provider RPO/RTO acceptance."""

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT, seed
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.entrypoints.restore_database_audit import (
    database_snapshot,
    verify_restored_database,
)
from test_restore_database_audit import pg_bin, private


def _stop_if_running(local):
    if not (local.data / "PG_VERSION").exists():
        return
    status = subprocess.run(
        [str(local.bin / "pg_ctl"), "-D", str(local.data), "status"], capture_output=True
    )
    if status.returncode == 0:
        local.stop()
    else:
        assert status.returncode == 3


def _wait_for_archive(source, directory: Path, segment: str):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if (directory / segment).is_file() and (
            source.data / "pg_wal" / "archive_status" / (segment + ".done")
        ).is_file():
            return
        time.sleep(0.1)
    raise AssertionError("post-backup WAL segment was not fully archived")


def _wait_for_promotion(dsn: str):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        with psycopg.connect(dsn) as connection:
            if connection.execute("SELECT NOT pg_is_in_recovery()").fetchone()[0]:
                return
        time.sleep(0.1)
    raise AssertionError("recovery target did not promote")


def _copy_backup(backup: Path, target, *, archive: Path | None, target_lsn: str | None = None):
    target.root.mkdir(mode=0o700)
    shutil.copytree(backup, target.data)
    with (target.data / "postgresql.conf").open("a") as config:
        config.write("\narchive_mode = off\n")
        if archive is not None:
            config.write(f"restore_command = 'cp {archive}/%f %p'\n")
            if target_lsn is not None:
                config.write(
                    f"recovery_target_lsn = '{target_lsn}'\n"
                    "recovery_target_inclusive = on\nrecovery_target_action = promote\n"
                )
            (target.data / "recovery.signal").touch(mode=0o600)
    return target.start()


def test_local_physical_basebackup_replays_post_backup_wal_without_authority(tmp_path):
    path = Path(__file__).resolve().parents[1] / "scripts/local_postgres.py"
    spec = importlib.util.spec_from_file_location("local_pg_wal", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    local_postgres = module.LocalPostgres

    assert tmp_path.is_relative_to(Path("/tmp"))
    archive = tmp_path / "archive"
    archive.mkdir(mode=0o700)
    source = local_postgres(tmp_path / "source")
    base_only = local_postgres(tmp_path / "base-only")
    unbounded = local_postgres(tmp_path / "unbounded")
    replayed = local_postgres(tmp_path / "replayed")
    try:
        source.start()
        source.stop()
        with (source.data / "postgresql.conf").open("a") as config:
            config.write(f"\narchive_mode = on\narchive_command = 'cp %p {archive}/%f'\n")
        source.start()
        migrate(source.dsn)
        seed(
            source.dsn,
            {"alice": "test-alice", "bob": "test-bob", "operator": "test-operator"},
            "local",
        )
        backup = tmp_path / "physical-basebackup"
        subprocess.run(
            [
                str(pg_bin() / "pg_basebackup"),
                "-D",
                str(backup),
                "-F",
                "p",
                "-X",
                "stream",
                "-c",
                "fast",
                "-h",
                str(source.socket),
                "-U",
                "postgres",
            ],
            check=True,
            capture_output=True,
            timeout=90,
        )
        before = {path.name for path in archive.iterdir()}
        marker = "wal-marker-" + uuid4().hex
        with psycopg.connect(source.dsn) as connection:
            connection.execute(
                "INSERT INTO control.external_identities VALUES (%s,%s,%s,%s)",
                ("https://wal-fixture.example", marker, TENANT, ALICE),
            )
        source_credential = private(tmp_path / "source.dsn", source.dsn)
        snapshot = tmp_path / "snapshot.json"
        expected = database_snapshot(source_credential, snapshot)
        with psycopg.connect(source.dsn, autocommit=True) as connection:
            target_lsn = connection.execute("SELECT pg_current_wal_lsn()::text").fetchone()[0]
        later_marker = "after-snapshot-" + uuid4().hex
        with psycopg.connect(source.dsn) as connection:
            connection.execute(
                "INSERT INTO control.external_identities VALUES (%s,%s,%s,%s)",
                ("https://wal-fixture.example", later_marker, TENANT, ALICE),
            )
        with psycopg.connect(source.dsn, autocommit=True) as connection:
            segment = connection.execute("SELECT pg_walfile_name(pg_current_wal_lsn())").fetchone()[
                0
            ]
            connection.execute("SELECT pg_switch_wal()")
        assert segment not in before
        _wait_for_archive(source, archive, segment)
        source.stop()

        base_dsn = _copy_backup(backup, base_only, archive=None)
        with psycopg.connect(base_dsn) as connection:
            assert (
                connection.execute(
                    "SELECT count(*) FROM control.external_identities WHERE subject=%s", (marker,)
                ).fetchone()[0]
                == 0
            )
        base_credential = private(tmp_path / "base-only.dsn", base_dsn)
        with pytest.raises(ValueError, match="state differs"):
            verify_restored_database(base_credential, snapshot, expected["snapshot_sha256"])
        base_only.stop()

        unbounded_dsn = _copy_backup(backup, unbounded, archive=archive)
        with psycopg.connect(unbounded_dsn) as connection:
            assert (
                connection.execute(
                    "SELECT count(*) FROM control.external_identities WHERE subject=%s",
                    (later_marker,),
                ).fetchone()[0]
                == 1
            )
        unbounded_credential = private(tmp_path / "unbounded.dsn", unbounded_dsn)
        with pytest.raises(ValueError, match="state differs"):
            verify_restored_database(unbounded_credential, snapshot, expected["snapshot_sha256"])
        unbounded.stop()

        replayed_dsn = _copy_backup(backup, replayed, archive=archive, target_lsn=target_lsn)
        _wait_for_promotion(replayed_dsn)
        replayed_credential = private(tmp_path / "replayed.dsn", replayed_dsn)
        verified = verify_restored_database(
            replayed_credential, snapshot, expected["snapshot_sha256"]
        )
        assert verified["ledger_recomputed"] and verified["credit_recomputed"]
        assert verified["balance_recomputed"] and verified["restore_quarantined"]
        assert not verified["normal_process_start_allowed"]
        assert not verified["unknown_state_release_authorized"]
        assert not verified["execution_dispatch_allowed"]
        with psycopg.connect(replayed_dsn) as connection:
            assert (
                connection.execute(
                    "SELECT count(*) FROM control.external_identities WHERE subject=%s", (marker,)
                ).fetchone()[0]
                == 1
            )
            assert (
                connection.execute(
                    "SELECT count(*) FROM control.external_identities WHERE subject=%s",
                    (later_marker,),
                ).fetchone()[0]
                == 0
            )
        replayed.stop()
        replayed.start()
        assert (
            verify_restored_database(replayed_credential, snapshot, expected["snapshot_sha256"])[
                "database_state_sha256"
            ]
            == expected["database_state_sha256"]
        )
    finally:
        for local in (replayed, unbounded, base_only, source):
            _stop_if_running(local)


def test_local_wal_cli_receipt_is_private_and_never_claims_operational_acceptance(tmp_path):
    output = tmp_path / "wal-receipt.json"
    script = Path(__file__).resolve().parents[1] / "scripts/isolated_wal_recovery_drill.py"
    command = [sys.executable, str(script), "--output", str(output)]
    temporary_before = set(Path("/tmp").glob("gpuwal-*"))
    process = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert process.returncode == 0, process.stderr
    assert set(Path("/tmp").glob("gpuwal-*")) == temporary_before
    result = json.loads(process.stdout)
    assert output.stat().st_mode & 0o777 == 0o600
    assert hashlib.sha256(output.read_bytes()).hexdigest() == result["receipt_sha256"]
    assert result["post_backup_wal_marker_replayed"] is True
    assert result["post_snapshot_wal_commit_excluded"] is True
    assert result["recovery_target_promoted"] is True
    assert "/" in result["recovery_target_lsn"]
    assert result["post_backup_wal_archive_count"] >= 1
    assert result["local_candidate_equals_snapshot"] is True
    assert result["ledger_recomputed"] and result["credit_recomputed"]
    assert result["balance_recomputed"]
    for claim in (
        "operational_backup_provenance_validated",
        "off_host_custody_validated",
        "actual_rpo_validated",
        "actual_rto_validated",
        "current_authority_validated",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "gpu_physical_return_validated",
        "support_accepted",
        "cluster_contacted",
        "host_changed",
    ):
        assert result[claim] is False
    assert result["accounting_mutations"] == 0
    before = output.read_bytes()
    again = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert again.returncode != 0
    assert output.read_bytes() == before
    assert set(Path("/tmp").glob("gpuwal-*")) == temporary_before
