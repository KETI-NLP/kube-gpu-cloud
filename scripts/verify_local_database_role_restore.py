"""Restore a verified capture's owners/ACLs only inside a fresh private /tmp DB.

Development verification, not an operational restore or a process activation gate.
The five role names come from the reviewed deployment configuration, not dump SQL.
Source passwords, global roles/memberships and credentials are never imported.
"""

import argparse
import json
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


def _explicit_pg_routing():
    # libpq can prefer a nonempty hostaddr over even a Unix-socket host. Service
    # files can supply otherwise omitted routing too. Never let an operator's
    # ambient defaults redirect a newly-owned fixture or explicit capture.
    if any(os.environ.get(name) for name in ("PGHOSTADDR", "PGSERVICE")):
        raise ValueError("ambient PostgreSQL routing is not allowed")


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


def _restore_fixture_database_acl(connection, expected, principals):
    """pg_restore without --create omits database ACL; only this owned fixture.

    Never repair object/default ACL. They must already match the custom dump.
    Only the five pre-created principals and PUBLIC, granted by the known owner,
    are representable here. Global roles/passwords/memberships are not replayed.
    """
    owner = principals["migration"]
    rows = expected["objects"]["database"]
    if (
        not isinstance(rows, list)
        or len(rows) != 1
        or not isinstance(rows[0], list)
        or len(rows[0]) != 3
        or rows[0][:2] != ["$database", owner]
        or not isinstance(rows[0][2], list)
    ):
        raise ValueError("unsupported fixture database ACL")
    grants = rows[0][2]
    allowed = set(principals.values())
    seen = set()
    for grant in grants:
        if (
            not isinstance(grant, list)
            or len(grant) != 4
            or grant[0] != owner
            or grant[1] is not None
            and grant[1] not in allowed
            or grant[2] not in {"CONNECT", "CREATE", "TEMPORARY"}
            or type(grant[3]) is not bool
            or tuple(grant) in seen
        ):
            raise ValueError("unsupported fixture database ACL")
        seen.add(tuple(grant))
    identity = connection.execute(
        "SELECT current_database(),current_user,session_user,inet_server_addr() IS NULL"
    ).fetchone()
    if identity != ("drill", "postgres", "postgres", True):
        raise ValueError("owned local fixture required for database ACL restore")
    connection.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(owner)))
    for principal in [None, *sorted(allowed)]:
        grantee = sql.SQL("PUBLIC") if principal is None else sql.Identifier(principal)
        connection.execute(sql.SQL("REVOKE ALL ON DATABASE drill FROM {}").format(grantee))
    for _, principal, privilege, option in grants:
        grantee = sql.SQL("PUBLIC") if principal is None else sql.Identifier(principal)
        connection.execute(
            sql.SQL("GRANT {} ON DATABASE drill TO {}{}").format(
                sql.SQL(privilege), grantee, sql.SQL(" WITH GRANT OPTION" if option else "")
            )
        )


def verify_local_role_restore(
    capture_directory: Path,
    capture_sha256: str,
    principals: dict[str, str],
    output: Path,
    *,
    max_dump_bytes: int,
    timeout_seconds: int,
    max_temp_bytes: int,
    privilege_snapshot: Path | None = None,
    privilege_sha256: str | None = None,
):
    """No target DSN parameter: all writes belong to this newly allocated fixture.

    One durable intent reserves the output. A failed attempt is not a success and
    must use a new output; repeated verification never resumes a half-restored DB.
    """
    if os.geteuid() == 0:
        raise ValueError("non-root local restore required")
    _explicit_pg_routing()
    principals = _principals(principals)
    if (privilege_snapshot is None) != (privilege_sha256 is None):
        raise ValueError("exact privilege snapshot and hash required together")
    expected_privileges = None
    if privilege_snapshot is not None:
        from scripts import pilot_database_privilege_audit as privileges

        expected_privileges = privileges.load(privilege_snapshot, privilege_sha256, principals)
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
        "privilege_snapshot_sha256": privilege_sha256,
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
            if expected_privileges is not None:
                with psycopg.connect(target) as connection:
                    _restore_fixture_database_acl(connection, expected_privileges, principals)
            with psycopg.connect(admin, autocommit=True) as connection:
                connection.execute("ALTER DATABASE drill SET default_transaction_read_only=on")

            def check():
                if expected_privileges is not None:
                    with psycopg.connect(
                        make_conninfo(target, user=principals["migration"])
                    ) as connection:
                        connection.execute(
                            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
                        )
                        connection.execute("SET LOCAL lock_timeout='2s'")
                        connection.execute("SET LOCAL statement_timeout='20s'")
                        if privileges.snapshot(connection, principals) != expected_privileges:
                            raise ValueError(
                                "restored object privileges differ from current snapshot"
                            )
                    if (
                        privileges.load(privilege_snapshot, privilege_sha256, principals)
                        != expected_privileges
                    ):
                        raise ValueError("privilege snapshot changed during restore")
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
        "privilege_snapshot_sha256": privilege_sha256,
        "object_owner_ACL_default_ACL_equal": expected_privileges is not None,
        "database_ACL_restored_in_owned_fixture": expected_privileges is not None,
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", required=True, type=Path)
    parser.add_argument("--capture-sha256", required=True)
    parser.add_argument("--principals", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-dump-bytes", required=True, type=int)
    parser.add_argument("--timeout-seconds", required=True, type=int)
    parser.add_argument("--max-temp-bytes", required=True, type=int)
    parser.add_argument("--privilege-snapshot", type=Path)
    parser.add_argument("--privilege-sha256")
    args = parser.parse_args()
    try:
        from scripts.exact_artifact_files import read_private

        result = verify_local_role_restore(
            args.capture,
            args.capture_sha256,
            _json(read_private(args.principals, maximum=65536)),
            args.output,
            max_dump_bytes=args.max_dump_bytes,
            timeout_seconds=args.timeout_seconds,
            max_temp_bytes=args.max_temp_bytes,
            privilege_snapshot=args.privilege_snapshot,
            privilege_sha256=args.privilege_sha256,
        )
    except Exception as error:
        parser.error(type(error).__name__ + ": local privilege restore failed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
