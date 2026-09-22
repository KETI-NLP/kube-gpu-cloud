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


def _archive_after_switch(archive: Path, before: set[str]):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        names = {path.name for path in archive.iterdir() if path.is_file()}
        if names - before:
            return names - before
        time.sleep(0.1)
    raise ValueError("post-backup WAL was not archived")


def _candidate(backup: Path, archive: Path, local: LocalPostgres):
    local.root.mkdir(mode=0o700)
    # Both trees were produced within this process's owner-private TemporaryDirectory.
    shutil.copytree(backup, local.data)
    with (local.data / "postgresql.conf").open("a") as config:
        config.write(f"\narchive_mode = off\nrestore_command = 'cp {archive}/%f %p'\n")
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
                connection.execute("SELECT pg_switch_wal()")
            archived = _archive_after_switch(archive, before)
            source.stop()

            candidate_dsn = _candidate(backup, archive, candidate)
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
            if not marker_present:
                raise ValueError("post-backup WAL marker missing")
            receipt = {
                "contract": CONTRACT,
                "schema_version": result["schema_version"],
                "database_state_sha256": result["database_state_sha256"],
                "snapshot_sha256": expected["snapshot_sha256"],
                "post_backup_wal_archive_count": len(archived),
                "post_backup_wal_marker_replayed": True,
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
