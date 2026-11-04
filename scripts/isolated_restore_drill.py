"""Execute one supplied dump in a fresh, disposable /tmp PostgreSQL cluster.

This development harness cannot authorize an operational restore or process start.
"""

import argparse
import hashlib
import json
import os
import shutil
import signal
import stat
import subprocess
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from threading import current_thread, main_thread

import psycopg
from gpu_platform.entrypoints.deployment import _safe_path, _write_new
from gpu_platform.entrypoints.deployment_backup import verify_backup_custody_bundle
from gpu_platform.entrypoints.deployment_restore_drill import restore_drill_handoff_plan
from gpu_platform.entrypoints.restore_quarantine import (
    _canonical,
    _file,
    _file_sha,
    _json,
    _sha,
    verify_restore_quarantine_bundle,
)

from scripts.local_postgres import LocalPostgres

CONTRACT = "gpu-platform-local-disposable-restore-execution/v1"
MAX_DUMP_BYTES = 1024**3
MAX_TIMEOUT_SECONDS = 3600
MAX_TEMP_BYTES = 4 * 1024**3


def _positive(value: int, maximum: int, label: str):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"positive bounded {label} required")
    return value


def _output(path: Path):
    path = _safe_path(path)
    parent = path.parent
    info = parent.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o700
        or path.exists()
        or path.is_symlink()
    ):
        raise ValueError("new owner-private local restore output required")
    return path


def _tree_bytes(root: Path):
    """Count a live private fixture; PostgreSQL may unlink files after walk()."""
    total = 0
    for directory, _, files in os.walk(root):
        for name in files:
            try:
                total += (Path(directory) / name).stat().st_size
            except FileNotFoundError:
                # A removed file consumes no bytes at this path. In particular,
                # pg_internal.init.<pid> is renamed/unlinked during startup.
                # Other I/O/permission failures are still unknown, not zero.
                continue
    return total


def _stop_if_running(local: LocalPostgres):
    """Also cover a server that started before start() returned or was interrupted."""
    if not (local.data / "PG_VERSION").exists():
        return
    status = subprocess.run(
        [str(local.bin / "pg_ctl"), "-D", str(local.data), "status"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
        timeout=10,
    )
    if status.returncode == 0:
        local.stop()
    elif status.returncode != 3:
        raise RuntimeError("temporary PostgreSQL state is unknown")


class _TerminationGuard:
    """Turn a CLI SIGTERM into normal stack unwinding and private DB cleanup."""

    def __enter__(self):
        if current_thread() is not main_thread():
            raise ValueError("main-thread local restore required")
        self.previous = signal.getsignal(signal.SIGTERM)

        def terminate(_number, _frame):
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            raise InterruptedError("local restore interrupted")

        signal.signal(signal.SIGTERM, terminate)
        return self

    def __exit__(self, _type, _value, _traceback):
        signal.signal(signal.SIGTERM, self.previous)


def _local_fixture_dump(path: Path):
    path = _safe_path(path)
    if not path.is_relative_to(Path("/tmp")) or path == Path("/tmp"):
        raise ValueError("/tmp local fixture dump required")
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o600
        or info.st_nlink != 1
    ):
        raise ValueError("owner-private local fixture dump required")
    parent = path.parent
    while parent != Path("/tmp"):
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError("private /tmp fixture ancestry required")
        parent = parent.parent
    return path


def _sources(
    custody_directory: Path, custody_sha256: str, quarantine_directory: Path, quarantine_sha256: str
):
    custody_directory = _safe_path(custody_directory)
    quarantine_directory = _safe_path(quarantine_directory)
    custody = verify_backup_custody_bundle(custody_directory, custody_sha256)
    quarantine = verify_restore_quarantine_bundle(quarantine_directory, quarantine_sha256)
    backup_path = custody_directory / "backup-manifest.json"
    _, backup_raw = _file(backup_path)
    _, quarantine_manifest_raw = _file(quarantine_directory / "bundle.json")
    quarantine_manifest = _json(quarantine_manifest_raw)
    if (
        quarantine_manifest["pinned_inputs"]["backup_manifest"]
        != {"path": str(backup_path), "sha256": _sha(backup_raw)}
        or custody["backup_id"] != quarantine["backup_id"]
        or custody["deployment_id"] != quarantine_manifest["deployment_id"]
    ):
        raise ValueError("custody and quarantine backup source differ")
    backup = _json(backup_raw)
    dump = Path(backup["database"]["dump_file"])
    return (
        custody,
        quarantine,
        dump,
        backup["database"]["dump_sha256"],
        backup["database"]["dump_bytes"],
    )


def execute_local_restore(
    custody_directory: Path,
    custody_sha256: str,
    quarantine_directory: Path,
    quarantine_sha256: str,
    output: Path,
    *,
    max_dump_bytes: int,
    timeout_seconds: int,
    max_temp_bytes: int,
):
    """Run only against an automatically created private Unix-socket /tmp cluster."""
    if os.geteuid() == 0:
        raise ValueError("non-root local restore required")
    output = _output(output)
    max_dump_bytes = _positive(max_dump_bytes, MAX_DUMP_BYTES, "local dump bytes")
    timeout_seconds = _positive(timeout_seconds, MAX_TIMEOUT_SECONDS, "local restore timeout")
    max_temp_bytes = _positive(max_temp_bytes, MAX_TEMP_BYTES, "local temporary bytes")
    if shutil.disk_usage("/tmp").free < 2 * max_temp_bytes:
        raise ValueError("insufficient temporary free-space safety margin")
    custody, _, dump, dump_sha256, dump_bytes = _sources(
        custody_directory, custody_sha256, quarantine_directory, quarantine_sha256
    )
    dump = _local_fixture_dump(dump)
    if dump_bytes > max_dump_bytes or _file_sha(dump) != dump_sha256:
        raise ValueError("local dump budget or binding mismatch")
    started_at = datetime.now(UTC)
    started = time.monotonic()
    with (
        _TerminationGuard(),
        tempfile.TemporaryDirectory(prefix="gpurestore-", dir="/tmp") as directory,
    ):
        local = LocalPostgres(Path(directory))
        try:
            admin_dsn = local.start()
            with psycopg.connect(admin_dsn, autocommit=True) as connection:
                connection.execute("CREATE DATABASE drill")
            candidate_dsn = admin_dsn.replace("dbname=postgres", "dbname=drill")
            credential = Path(directory) / "candidate.dsn"
            _write_new(credential, candidate_dsn.encode(), 0o600)
            restore_binary = local.bin / "pg_restore"
            restore_binary_sha256 = hashlib.sha256(restore_binary.read_bytes()).hexdigest()
            if _tree_bytes(Path(directory)) > max_temp_bytes:
                raise ValueError("local temporary storage budget exceeded")
            process = subprocess.Popen(
                [
                    str(restore_binary),
                    "--no-owner",
                    "--no-privileges",
                    "--dbname",
                    candidate_dsn,
                    str(dump),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env={"LANG": "C", "LC_ALL": "C", "PATH": "/usr/bin:/bin"},
            )
            try:
                deadline = time.monotonic() + timeout_seconds
                while process.poll() is None:
                    if _tree_bytes(Path(directory)) > max_temp_bytes:
                        raise ValueError("local temporary storage budget exceeded")
                    if time.monotonic() > deadline:
                        raise ValueError("local pg_restore timeout")
                    time.sleep(0.1)
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=5)
            if process.returncode != 0:
                raise ValueError("local pg_restore failed")
            if _tree_bytes(Path(directory)) > max_temp_bytes:
                raise ValueError("local temporary storage budget exceeded")
            if _file_sha(dump) != dump_sha256:
                raise ValueError("local dump changed during restore")
            handoff = restore_drill_handoff_plan(
                custody_directory,
                custody_sha256,
                quarantine_directory,
                quarantine_sha256,
                credential,
            )
            if handoff["candidate_database_equals_snapshot"] is not True:
                raise ValueError("local restored database differs from snapshot")
            finished_at = datetime.now(UTC)
            elapsed = time.monotonic() - started
            receipt = {
                "contract": CONTRACT,
                "backup_id": custody["backup_id"],
                "deployment_id": custody["deployment_id"],
                "custody_sha256": custody_sha256,
                "quarantine_sha256": quarantine_sha256,
                "dump_sha256": dump_sha256,
                "pg_restore_sha256": restore_binary_sha256,
                "pg_restore_returncode": 0,
                "started_at": started_at.isoformat(),
                "finished_at": finished_at.isoformat(),
                "local_elapsed_seconds": elapsed,
                "local_target": "fresh-private-unix-socket-tmp-postgresql",
                "local_disposable_restore_executed": True,
                "local_candidate_equals_snapshot": True,
                "database_state_sha256": handoff["database_state_sha256"],
                "declared_anchor_match": handoff["declared_anchor_match"],
                "unresolved_blockers": handoff["unresolved_blockers"],
                "operational_dump_provenance_validated": False,
                "actual_rpo_validated": False,
                "actual_rto_validated": False,
                "external_artifact_semantics_validated": False,
                "current_authority_validated": False,
                "evidence_semantics_validated": False,
                "restore_quarantined": True,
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
            _stop_if_running(local)
    raw = _canonical(receipt)
    _write_new(output, raw, 0o600)
    return {**receipt, "receipt_sha256": _sha(raw)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--custody-directory", type=Path, required=True)
    parser.add_argument("--custody-sha256", required=True)
    parser.add_argument("--quarantine-directory", type=Path, required=True)
    parser.add_argument("--quarantine-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-dump-bytes", type=int, required=True)
    parser.add_argument("--timeout-seconds", type=int, required=True)
    parser.add_argument("--max-temp-bytes", type=int, required=True)
    args = parser.parse_args()
    try:
        result = execute_local_restore(
            args.custody_directory,
            args.custody_sha256,
            args.quarantine_directory,
            args.quarantine_sha256,
            args.output,
            max_dump_bytes=args.max_dump_bytes,
            timeout_seconds=args.timeout_seconds,
            max_temp_bytes=args.max_temp_bytes,
        )
    except Exception as error:
        parser.error(type(error).__name__ + ": isolated local restore failed")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
