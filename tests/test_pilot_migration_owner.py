"""Pilot owner authorization must precede DDL, using only new tmp databases."""

import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres import database
from gpu_platform.adapters.postgres.database import (
    migrate_pilot,
    provision_pilot_roles,
    verify_pilot_role,
)
from gpu_platform.entrypoints import main as entrypoint
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION
from gpu_platform.entrypoints.restore_database_upgrade import (
    historical_database_snapshot,
    verify_upgraded_database,
)
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from test_pilot_deployment import deployment
from test_restore_database_audit import private
from test_restore_database_upgrade import apply_migration, migrate_to_053

from scripts.serving_composition_db_tls import DatabaseTLS


@pytest.fixture
def pilot062(postgres, request):
    suffix = uuid4().hex[:10]
    principals = {role: f"migration_{i}_{suffix}" for i, role in enumerate(PROCESS_ROLES)}
    name = "migration_" + suffix
    with psycopg.connect(postgres, autocommit=True) as con:
        for role in principals.values():
            con.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(role)))
        con.execute(
            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(name), sql.Identifier(principals["migration"])
            )
        )
    admin = make_conninfo(postgres, dbname=name)
    owner = make_conninfo(admin, user=principals["migration"])
    try:
        version = getattr(request, "param", 62)
        if version:
            migrate_to_053(owner)
            for migration in range(54, version + 1):
                apply_migration(owner, migration)
            provision_pilot_roles(owner, principals)
        yield SimpleNamespace(admin=admin, owner=owner, principals=principals, name=name)
    finally:
        with psycopg.connect(postgres, autocommit=True) as con:
            con.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            for role in principals.values():
                con.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))


def journal(dsn):
    with psycopg.connect(dsn) as con:
        return con.execute(
            "SELECT name,checksum FROM public.schema_migrations ORDER BY name"
        ).fetchall()


def test_cli_wrong_owner_rejected_before_any_ddl(pilot062, monkeypatch, capsys):
    before = journal(pilot062.admin)
    assert len(before) == 62
    config = dict(
        profile="pilot",
        database_url=pilot062.admin,
        database_principals=pilot062.principals,
        deployment_id=str(uuid4()),
        schema_version=SCHEMA_VERSION,
    )
    monkeypatch.setattr(entrypoint, "load", lambda *args: config)
    monkeypatch.setattr(sys, "argv", ["gpu-platform-server", "migrate"])
    with pytest.raises(SystemExit) as error:
        entrypoint.main()
    assert error.value.code == 2
    assert "pilot migration failed" in capsys.readouterr().err
    assert journal(pilot062.admin) == before


@pytest.mark.parametrize("fault", ["superuser-login", "runtime-role-superuser", "unknown-journal"])
def test_real_config_and_cli_tls_reject_before_ddl(pilot062, tmp_path, fault):
    config, value = deployment(tmp_path)
    if fault == "runtime-role-superuser":
        with psycopg.connect(pilot062.admin, autocommit=True) as con:
            con.execute(
                sql.SQL("ALTER ROLE {} SUPERUSER").format(
                    sql.Identifier(pilot062.principals["api"])
                )
            )
    elif fault == "unknown-journal":
        with psycopg.connect(pilot062.admin, autocommit=True) as con:
            con.execute(
                "INSERT INTO public.schema_migrations VALUES ('999_future.sql',%s)", ("f" * 64,)
            )
    before = journal(pilot062.admin)
    password = "LOCAL-TLS-private-" + uuid4().hex
    socket = Path(conninfo_to_dict(pilot062.owner)["host"]) / ".s.PGSQL.5432"
    proxy = DatabaseTLS(
        "127.0.0.1",
        socket,
        value["api_tls"]["certificate_file"],
        value["api_tls"]["private_key_file"],
        {"127.0.0.1"},
    )
    try:
        for role, path in value["database"]["dsn_files"].items():
            user = (
                "postgres"
                if fault == "superuser-login" and role == "migration"
                else pilot062.principals[role]
            )
            private(
                Path(path),
                make_conninfo(
                    host="localhost",
                    hostaddr="127.0.0.1",
                    port=proxy.port,
                    dbname=pilot062.name,
                    user=user,
                    password=password,
                    sslmode="verify-full",
                    sslrootcert=value["database"]["ca_file"],
                    gssencmode="disable",
                ),
            )
        private(config, json.dumps(value))
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "gpu_platform.entrypoints.main",
                "migrate",
                "--config",
                str(config),
            ],
            capture_output=True,
            timeout=30,
        )
        assert result.returncode == 2
        assert b"pilot migration failed" in result.stderr
        assert password.encode() not in result.stdout + result.stderr
        assert journal(pilot062.admin) == before
        lock_available(pilot062.admin)
    finally:
        proxy.close()


def lock_available(dsn):
    with psycopg.connect(dsn, autocommit=True) as con:
        assert con.execute("SELECT pg_try_advisory_lock(73488321)").fetchone() == (True,)
        assert con.execute("SELECT pg_advisory_unlock(73488321)").fetchone() == (True,)


def roles_ready(pilot):
    for role, principal in pilot.principals.items():
        assert (
            verify_pilot_role(make_conninfo(pilot.admin, user=principal), pilot.principals, role)
            == SCHEMA_VERSION
        )


@pytest.mark.parametrize("operation", [migrate_pilot, provision_pilot_roles])
@pytest.mark.parametrize("fault", ["missing", "shared"])
def test_invalid_principals_rejected_without_connect(operation, fault, monkeypatch):
    principals = {role: str(i) for i, role in enumerate(PROCESS_ROLES)}
    if fault == "missing":
        principals.pop("api")
    else:
        principals["api"] = principals["worker"]

    def forbidden(*args, **kwargs):
        raise AssertionError("must reject before database contact")

    monkeypatch.setattr(psycopg, "connect", forbidden)
    with pytest.raises(ValueError, match="distinct pilot database principals"):
        operation("private credential must not be used", principals)


@pytest.mark.parametrize(
    "flag",
    ["SUPERUSER", "NOINHERIT", "CREATEDB", "CREATEROLE", "NOLOGIN", "REPLICATION", "BYPASSRLS"],
)
def test_unsafe_role_rejected_before_ddl(pilot062, flag):
    with psycopg.connect(pilot062.admin, autocommit=True) as con:
        con.execute(
            sql.SQL("ALTER ROLE {} {}").format(
                sql.Identifier(pilot062.principals["api"]), sql.SQL(flag)
            )
        )
    before = journal(pilot062.admin)
    with pytest.raises(ValueError, match="unprivileged login"):
        migrate_pilot(pilot062.owner, pilot062.principals)
    assert journal(pilot062.admin) == before
    lock_available(pilot062.admin)


@pytest.mark.parametrize("fault", ["owner-changed", "assumed-role"])
def test_current_and_session_owner_are_both_required(pilot062, fault):
    owner = pilot062.owner
    if fault == "owner-changed":
        with psycopg.connect(pilot062.admin, autocommit=True) as con:
            con.execute(
                sql.SQL("ALTER DATABASE {} OWNER TO postgres").format(sql.Identifier(pilot062.name))
            )
    else:
        owner = make_conninfo(pilot062.admin, options="-c role=" + pilot062.principals["migration"])
    before = journal(pilot062.admin)
    with pytest.raises(ValueError, match="current database owner"):
        migrate_pilot(owner, pilot062.principals)
    assert journal(pilot062.admin) == before
    lock_available(pilot062.admin)


@pytest.mark.parametrize("fault", ["early-checksum", "late-checksum", "unknown", "gap"])
def test_invalid_journal_rejected_before_later_ddl(pilot062, fault):
    with psycopg.connect(pilot062.owner, autocommit=True) as con:
        if fault in {"early-checksum", "late-checksum"}:
            con.execute(
                "UPDATE public.schema_migrations SET checksum=%s WHERE name LIKE %s",
                ("0" * 64, "001_%" if fault == "early-checksum" else "062_%"),
            )
        elif fault == "unknown":
            con.execute(
                "INSERT INTO public.schema_migrations VALUES ('999_future.sql',%s)", ("f" * 64,)
            )
        else:
            con.execute("DELETE FROM public.schema_migrations WHERE name LIKE '010_%'")
    before = journal(pilot062.admin)
    with pytest.raises(ValueError, match="exact installed prefix"):
        migrate_pilot(pilot062.owner, pilot062.principals)
    assert journal(pilot062.admin) == before
    lock_available(pilot062.admin)


@pytest.mark.parametrize("pilot062", [0, *range(62, SCHEMA_VERSION + 1)], indirect=True)
def test_fresh_valid_prefix_upgrade_replay_and_concurrency(pilot062):
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [
            pool.submit(migrate_pilot, pilot062.owner, pilot062.principals) for _ in range(3)
        ]
        for future in futures:
            assert future.result(timeout=20) is None
    roles_ready(pilot062)
    after = journal(pilot062.admin)
    assert dict(after) == database.expected_migrations()
    migrate_pilot(pilot062.owner, pilot062.principals)
    assert journal(pilot062.admin) == after
    lock_available(pilot062.admin)


def test_same_session_lock_covers_ddl_and_grants(pilot062, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    original = database._provision_pilot_roles
    first_name = "owner-first-" + uuid4().hex
    second_name = "owner-second-" + uuid4().hex

    def pause(con, principals):
        if con.execute("SELECT current_setting('application_name')").fetchone() == (first_name,):
            entered.set()
            assert release.wait(timeout=10)
        return original(con, principals)

    monkeypatch.setattr(database, "_provision_pilot_roles", pause)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(
            migrate_pilot,
            make_conninfo(pilot062.owner, application_name=first_name),
            pilot062.principals,
        )
        try:
            assert entered.wait(timeout=10)
            # DDL is committed, but the SAME session's existing advisory lock
            # must still exclude standalone GRANT/REVOKE provisioning.
            assert dict(journal(pilot062.admin)) == database.expected_migrations()
            second = pool.submit(
                provision_pilot_roles,
                make_conninfo(pilot062.owner, application_name=second_name),
                pilot062.principals,
            )
            with psycopg.connect(pilot062.admin, autocommit=True) as con:
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    row = con.execute(
                        "SELECT wait_event_type,wait_event FROM pg_stat_activity WHERE application_name=%s",
                        (second_name,),
                    ).fetchone()
                    if row == ("Lock", "advisory"):
                        break
                    assert not second.done()
                    time.sleep(0.01)
                else:
                    raise AssertionError("provisioning did not wait on the held migration lock")
        finally:
            release.set()
        first.result(timeout=10)
        second.result(timeout=10)
    roles_ready(pilot062)
    lock_available(pilot062.admin)


def test_role_change_while_waiting_is_rechecked_before_ddl(pilot062):
    name = "owner-wait-" + uuid4().hex
    before = journal(pilot062.admin)
    with (
        psycopg.connect(pilot062.admin, autocommit=True) as holder,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        holder.execute("SELECT pg_advisory_lock(73488321)")
        waiting = pool.submit(
            migrate_pilot, make_conninfo(pilot062.owner, application_name=name), pilot062.principals
        )
        try:
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                row = holder.execute(
                    "SELECT wait_event_type,wait_event FROM pg_stat_activity WHERE application_name=%s",
                    (name,),
                ).fetchone()
                if row == ("Lock", "advisory"):
                    break
                assert not waiting.done()
                time.sleep(0.01)
            else:
                raise AssertionError("migration did not wait on the held lock")
            holder.execute(
                sql.SQL("ALTER ROLE {} SUPERUSER").format(
                    sql.Identifier(pilot062.principals["api"])
                )
            )
        finally:
            holder.execute("SELECT pg_advisory_unlock(73488321)")
        with pytest.raises(ValueError, match="unprivileged login"):
            waiting.result(timeout=10)
    assert journal(pilot062.admin) == before
    lock_available(pilot062.admin)


def test_owner_rechecked_before_grants_and_explicit_resume(pilot062, monkeypatch):
    original = database._migrate_connection

    def owner_changed(con):
        original(con)
        with psycopg.connect(pilot062.admin, autocommit=True) as admin:
            admin.execute(
                sql.SQL("ALTER DATABASE {} OWNER TO postgres").format(sql.Identifier(pilot062.name))
            )

    with monkeypatch.context() as patch:
        patch.setattr(database, "_migrate_connection", owner_changed)
        with pytest.raises(ValueError, match="current database owner"):
            migrate_pilot(pilot062.owner, pilot062.principals)
    assert dict(journal(pilot062.admin)) == database.expected_migrations()
    lock_available(pilot062.admin)
    with psycopg.connect(pilot062.admin, autocommit=True) as admin:
        admin.execute(
            sql.SQL("ALTER DATABASE {} OWNER TO {}").format(
                sql.Identifier(pilot062.name), sql.Identifier(pilot062.principals["migration"])
            )
        )
    migrate_pilot(pilot062.owner, pilot062.principals)
    roles_ready(pilot062)


def test_sql_file_failure_keeps_completed_prefix_and_can_resume(pilot062, monkeypatch, tmp_path):
    credential = private(tmp_path / "owner.dsn", pilot062.owner)
    snapshot = tmp_path / "before.json"
    before = historical_database_snapshot(credential, snapshot, source_schema_version=62)
    execute = psycopg.Connection.execute

    def fail64(con, query, *args, **kwargs):
        if isinstance(query, str) and query.startswith(
            "-- Reuse provider verification/epoch/history/session"
        ):
            raise RuntimeError("TEST interruption before SQL064")
        return execute(con, query, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(psycopg.Connection, "execute", fail64)
        with pytest.raises(RuntimeError, match="TEST interruption"):
            migrate_pilot(pilot062.owner, pilot062.principals)
    assert len(journal(pilot062.admin)) == 63
    lock_available(pilot062.admin)
    migrate_pilot(pilot062.owner, pilot062.principals)
    assert verify_upgraded_database(credential, snapshot, before["snapshot_sha256"])[
        "historical_state_preserved"
    ]
    roles_ready(pilot062)


def test_actual_child_exit_after_ddl_releases_lock_and_replays_existing_path(pilot062, tmp_path):
    credential = private(tmp_path / "owner.dsn", pilot062.owner)
    snapshot = tmp_path / "before.json"
    before = historical_database_snapshot(credential, snapshot, source_schema_version=62)
    spec = private(tmp_path / "principals.json", json.dumps(pilot062.principals))
    code = """import json,os,sys
from pathlib import Path
from gpu_platform.adapters.postgres import database
database._provision_pilot_roles=lambda *args: os._exit(73)
database.migrate_pilot(Path(sys.argv[1]).read_text(),json.loads(Path(sys.argv[2]).read_text()))
"""
    child = subprocess.run(
        [sys.executable, "-B", "-c", code, str(credential), str(spec)],
        capture_output=True,
        env=os.environ.copy(),
        timeout=30,
    )
    assert child.returncode == 73 and child.stdout == b"" and child.stderr == b""
    assert dict(journal(pilot062.admin)) == database.expected_migrations()
    lock_available(pilot062.admin)
    restarted_code = """import json,sys
from pathlib import Path
from gpu_platform.adapters.postgres.database import migrate_pilot
migrate_pilot(Path(sys.argv[1]).read_text(),json.loads(Path(sys.argv[2]).read_text()))
print('{"ok":true}')
"""
    restarted = subprocess.run(
        [sys.executable, "-B", "-c", restarted_code, str(credential), str(spec)],
        capture_output=True,
        env=os.environ.copy(),
        timeout=30,
    )
    assert (
        restarted.returncode == 0
        and json.loads(restarted.stdout) == {"ok": True}
        and restarted.stderr == b""
    )
    assert verify_upgraded_database(credential, snapshot, before["snapshot_sha256"])[
        "historical_state_preserved"
    ]
    roles_ready(pilot062)
