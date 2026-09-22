"""Exercise physical base-backup and post-backup WAL replay on fresh /tmp databases.

This generates its own disposable fixture. It neither restores a supplied backup nor
validates a managed provider, off-host custody, operational RPO/RTO, or activation.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4

import psycopg
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT, seed
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.entrypoints.deployment import _write_new
from gpu_platform.entrypoints.restore_database_audit import (
    database_snapshot,
    verify_restored_database,
)
from isolated_restore_drill import _output, _stop_if_running, _TerminationGuard
from local_postgres import LocalPostgres

CONTRACT = "gpu-platform-local-disposable-wal-recovery/v1"


def _archive_after_switch(source: LocalPostgres, archive: Path, segment: str):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if (archive / segment).is_file() and (
            source.data / "pg_wal" / "archive_status" / (segment + ".done")
        ).is_file():
            return
        time.sleep(0.1)
    raise ValueError("post-backup WAL segment was not fully archived")


def _wait_for_promotion(dsn: str):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        with psycopg.connect(dsn) as connection:
            if connection.execute("SELECT NOT pg_is_in_recovery()").fetchone()[0]:
                return
        time.sleep(0.1)
    raise ValueError("recovery target was not reached and promoted")


def _candidate(backup: Path, archive: Path, local: LocalPostgres, target_lsn: str):
    local.root.mkdir(mode=0o700)
    # Both trees were produced within this process's owner-private TemporaryDirectory.
    shutil.copytree(backup, local.data)
    with (local.data / "postgresql.conf").open("a") as config:
        config.write(
            f"\narchive_mode = off\nrestore_command = 'cp {archive}/%f %p'\n"
            f"recovery_target_lsn = '{target_lsn}'\n"
            "recovery_target_inclusive = on\nrecovery_target_action = promote\n"
        )
    (local.data / "recovery.signal").touch(mode=0o600)
    return local.start()


def execute_local_wal_drill(output: Path):
    if os.geteuid() == 0:
        raise ValueError("non-root local WAL drill required")
    output = _output(output)
    started = time.monotonic()
    with (
        _TerminationGuard(),
        tempfile.TemporaryDirectory(prefix="gpuwal-", dir="/tmp") as directory,
    ):
        root = Path(directory)
        archive = root / "archive"
        archive.mkdir(mode=0o700)
        source = LocalPostgres(root / "source")
        candidate = LocalPostgres(root / "candidate")
        try:
            source.start()
            source.stop()
            with (source.data / "postgresql.conf").open("a") as config:
                config.write(f"\narchive_mode = on\narchive_command = 'cp %p {archive}/%f'\n")
            source.start()
            migrate(source.dsn)
            seed(
                source.dsn,
                {"alice": "fixture-alice", "bob": "fixture-bob", "operator": "fixture-operator"},
                "local",
            )
            backup = root / "basebackup"
            subprocess.run(
                [
                    str(source.bin / "pg_basebackup"),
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
            marker = "local-wal-" + uuid4().hex
            with psycopg.connect(source.dsn) as connection:
                connection.execute(
                    "INSERT INTO control.external_identities VALUES (%s,%s,%s,%s)",
                    ("https://wal-fixture.example", marker, TENANT, ALICE),
                )
            credential = root / "source.dsn"
            _write_new(credential, source.dsn.encode(), 0o600)
            snapshot = root / "snapshot.json"
            expected = database_snapshot(credential, snapshot)
            with psycopg.connect(source.dsn, autocommit=True) as connection:
                target_lsn = connection.execute("SELECT pg_current_wal_lsn()::text").fetchone()[0]
            later_marker = "after-snapshot-" + uuid4().hex
            with psycopg.connect(source.dsn) as connection:
                connection.execute(
                    "INSERT INTO control.external_identities VALUES (%s,%s,%s,%s)",
                    ("https://wal-fixture.example", later_marker, TENANT, ALICE),
                )
            with psycopg.connect(source.dsn, autocommit=True) as connection:
                segment = connection.execute(
                    "SELECT pg_walfile_name(pg_current_wal_lsn())"
                ).fetchone()[0]
                connection.execute("SELECT pg_switch_wal()")
            if segment in before:
                raise ValueError("post-snapshot WAL segment was already archived")
            _archive_after_switch(source, archive, segment)
            source.stop()

            candidate_dsn = _candidate(backup, archive, candidate, target_lsn)
            _wait_for_promotion(candidate_dsn)
            candidate_credential = root / "candidate.dsn"
            _write_new(candidate_credential, candidate_dsn.encode(), 0o600)
            result = verify_restored_database(
                candidate_credential, snapshot, expected["snapshot_sha256"]
            )
            with psycopg.connect(candidate_dsn) as connection:
                marker_present = (
                    connection.execute(
                        "SELECT count(*) FROM control.external_identities WHERE subject=%s",
                        (marker,),
                    ).fetchone()[0]
                    == 1
                )
                later_marker_absent = (
                    connection.execute(
                        "SELECT count(*) FROM control.external_identities WHERE subject=%s",
                        (later_marker,),
                    ).fetchone()[0]
                    == 0
                )
            if not marker_present or not later_marker_absent:
                raise ValueError("recovery target did not isolate the snapshot point")
            receipt = {
                "contract": CONTRACT,
                "schema_version": result["schema_version"],
                "database_state_sha256": result["database_state_sha256"],
                "snapshot_sha256": expected["snapshot_sha256"],
                "recovery_target_lsn": target_lsn,
                "recovery_target_promoted": True,
                "post_backup_wal_archive_count": 1,
                "post_backup_wal_marker_replayed": True,
                "post_snapshot_wal_commit_excluded": True,
                "ledger_recomputed": result["ledger_recomputed"],
                "credit_recomputed": result["credit_recomputed"],
                "balance_recomputed": result["balance_recomputed"],
                "local_elapsed_seconds": time.monotonic() - started,
                "local_disposable_restore_executed": True,
                "local_candidate_equals_snapshot": True,
                "operational_backup_provenance_validated": False,
                "off_host_custody_validated": False,
                "actual_rpo_validated": False,
                "actual_rto_validated": False,
                "current_authority_validated": False,
                "normal_process_start_allowed": False,
                "credential_issuance_allowed": False,
                "execution_dispatch_allowed": False,
                "unknown_state_release_authorized": False,
                "gpu_physical_return_validated": False,
                "support_accepted": False,
                "cluster_contacted": False,
                "host_changed": False,
                "accounting_mutations": 0,
            }
        finally:
            _stop_if_running(candidate)
            _stop_if_running(source)
    raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
    _write_new(output, raw, 0o600)
    return {**receipt, "receipt_sha256": hashlib.sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = execute_local_wal_drill(args.output)
    except Exception as error:
        parser.error(type(error).__name__ + ": local WAL drill failed")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
