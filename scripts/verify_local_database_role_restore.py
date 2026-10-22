"""Restore a verified capture's owners/ACLs only inside a fresh private /tmp DB.

Development verification, not an operational restore or a process activation gate.
The five role names come from the reviewed deployment configuration, not dump SQL.
Source passwords, global roles/memberships and credentials are never imported.
"""

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import psycopg
from gpu_platform.adapters.postgres.database import verify_pilot_role
from gpu_platform.entrypoints.database_backup_capture import verify_database_backup
from gpu_platform.entrypoints.deployment import _write_new
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION
from gpu_platform.entrypoints.restore_database_audit import _audit
from gpu_platform.entrypoints.restore_quarantine import _canonical, _json, _sha
from psycopg import sql
from psycopg.conninfo import make_conninfo

from scripts.isolated_restore_drill import (
    MAX_DUMP_BYTES,
    MAX_TEMP_BYTES,
    MAX_TIMEOUT_SECONDS,
    _local_fixture_dump,
    _output,
    _positive,
    _stop_if_running,
    _TerminationGuard,
    _tree_bytes,
)
from scripts.local_postgres import LocalPostgres

CONTRACT = "gpu-platform-local-database-role-restore/v1"


def _principals(value):
    if (
        not isinstance(value, dict)
        or set(value) != set(PROCESS_ROLES)
        or any(
            not isinstance(name, str)
            or re.fullmatch(r"[a-z][a-z0-9_]{0,62}", name) is None
            or name == "postgres"
            or name.startswith("pg_")
            for name in value.values()
        )
        or len(set(value.values())) != 5
    ):
        raise ValueError("exact five distinct unprivileged local role names required")
    return dict(value)


def verify_local_role_restore(
    capture_directory: Path,
    capture_sha256: str,
    principals: dict[str, str],
    output: Path,
    *,
    max_dump_bytes: int,
    timeout_seconds: int,
    max_temp_bytes: int,
):
    """No target DSN parameter: all writes belong to this newly allocated fixture.

    One durable intent reserves the output. A failed attempt is not a success and
    must use a new output; repeated verification never resumes a half-restored DB.
    """
    if os.geteuid() == 0:
        raise ValueError("non-root local restore required")
    principals = _principals(principals)
    output = _output(output)
    max_dump_bytes = _positive(max_dump_bytes, MAX_DUMP_BYTES, "local dump bytes")
    timeout_seconds = _positive(timeout_seconds, MAX_TIMEOUT_SECONDS, "local restore timeout")
    max_temp_bytes = _positive(max_temp_bytes, MAX_TEMP_BYTES, "local temporary bytes")
    source = verify_database_backup(capture_directory, capture_sha256)
    if source["source_schema_version"] != SCHEMA_VERSION:
        raise ValueError("current installed schema capture required")
    dump = _local_fixture_dump(capture_directory / "database.dump")
    if source["dump_bytes"] > max_dump_bytes:
        raise ValueError("local dump budget exceeded")
    if shutil.disk_usage("/tmp").free < 2 * max_temp_bytes:
        raise ValueError("insufficient temporary free-space safety margin")
    snapshot = _json((capture_directory / "database-snapshot.json").read_bytes())
    intent = {
        "contract": CONTRACT,
        "capture_sha256": capture_sha256,
        "principals_sha256": _sha(_canonical(principals)),
        "max_dump_bytes": max_dump_bytes,
        "timeout_seconds": timeout_seconds,
        "max_temp_bytes": max_temp_bytes,
    }
    _write_new(output.with_name(output.name + ".intent.json"), _canonical(intent), 0o600)
    with (
        _TerminationGuard(),
        tempfile.TemporaryDirectory(prefix="gpacl-", dir="/tmp") as directory,
    ):
        local = LocalPostgres(Path(directory))
        try:
            admin = local.start()
            with psycopg.connect(admin, autocommit=True) as connection:
                for name in principals.values():
                    connection.execute(
                        sql.SQL(
                            "CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                            "INHERIT NOREPLICATION NOBYPASSRLS"
                        ).format(sql.Identifier(name))
                    )
                connection.execute(
                    sql.SQL("CREATE DATABASE drill OWNER {}").format(
                        sql.Identifier(principals["migration"])
                    )
                )
            target = make_conninfo(admin, dbname="drill", options="-c timezone=UTC")
            # Owners, ACL and default ACL must survive. Never add --no-owner/--no-acl.
            process = subprocess.Popen(
                [
                    str(local.bin / "pg_restore"),
                    "--single-transaction",
                    "--exit-on-error",
                    "--no-password",
                    "--dbname",
                    target,
                    str(dump),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
            )
            try:
                deadline = time.monotonic() + timeout_seconds
                while process.poll() is None:
                    if time.monotonic() > deadline:
                        raise ValueError("local owner ACL restore timeout")
                    if _tree_bytes(local.root) > max_temp_bytes:
                        raise ValueError("local temporary storage budget exceeded")
                    try:
                        process.wait(timeout=0.1)
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                if process.poll() is None:
                    process.kill()  # Only this directly owned fixture pg_restore child.
                process.wait()
            if process.returncode != 0:
                raise ValueError("local owner ACL restore failed")
            if _tree_bytes(local.root) > max_temp_bytes:
                raise ValueError("local temporary storage budget exceeded")
            with psycopg.connect(admin, autocommit=True) as connection:
                connection.execute("ALTER DATABASE drill SET default_transaction_read_only=on")

            def check():
                for role, name in principals.items():
                    if (
                        verify_pilot_role(make_conninfo(target, user=name), principals, role)
                        != SCHEMA_VERSION
                    ):
                        raise ValueError("restored local role schema differs")
                if _audit(target, require_populated_graph=False) != snapshot:
                    raise ValueError("restored database differs from captured snapshot")
                if verify_database_backup(capture_directory, capture_sha256) != source:
                    raise ValueError("source capture changed during restore")

            check()
            local.stop()
            local.start()
            check()
        finally:
            _stop_if_running(local)
    receipt = {
        "contract": CONTRACT,
        "capture_sha256": capture_sha256,
        "dump_sha256": source["dump_sha256"],
        "principals_sha256": intent["principals_sha256"],
        "schema_version": SCHEMA_VERSION,
        "snapshot_object_count": source["table_count"],
        "database_state_sha256": source["database_state_sha256"],
        "local_roles_checked": 5,
        "owner_and_ACL_restore_executed": True,
        "planned_local_restart_verified": True,
        "snapshot_equal": True,
        "fixture_stopped": True,
        "source_credentials_imported": False,
        "global_roles_memberships_restored": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "cluster_contacted": False,
        "host_changed": False,
        "actual_RPO_RTO_validated": False,
        "external_artifact_recovery_validated": False,
        "support_accepted": False,
        "accounting_mutations": 0,
    }
    _write_new(output, _canonical(receipt), 0o600)
    return receipt
