"""Fresh Unix-socket fixtures only; no operational restore activation."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg
import pytest
from gpu_platform.entrypoints import database_backup_capture as backup
from psycopg import sql
from test_database_backup_capture import private_pg_tools as private_pg_tools
from test_pilot_deployment import pilot_role_database as pilot_role_database
from test_restore_database_audit import private

from scripts import verify_local_database_role_restore as restore


def inputs(tmp_path, pilot_role_database, private_pg_tools, *, stripped=False):
    _, owner, principals = pilot_role_database
    if stripped:
        with psycopg.connect(owner) as connection:
            connection.execute(
                sql.SQL("REVOKE INSERT ON control.tenants FROM {}").format(
                    sql.Identifier(principals["api"])
                )
            )
    bundle = tmp_path / "capture"
    source = backup.capture_database_backup(
        private(tmp_path / "source.dsn", owner),
        private_pg_tools,
        bundle,
        source_schema_version=66,
        profile="local",
    )
    return bundle, source["bundle_sha256"], principals


def run(values, output):
    return restore.verify_local_role_restore(
        *values,
        output,
        max_dump_bytes=16 * 1024**2,
        timeout_seconds=60,
        max_temp_bytes=512 * 1024**2,
    )


def test_owners_ACLs_five_process_roles_and_real_local_restart(
    tmp_path, pilot_role_database, private_pg_tools
):
    values = inputs(tmp_path, pilot_role_database, private_pg_tools)
    output = tmp_path / "receipt.json"
    before = set(Path("/tmp").glob("gpacl-*"))
    receipt = run(values, output)
    assert receipt["local_roles_checked"] == 5
    assert receipt["owner_and_ACL_restore_executed"]
    assert receipt["planned_local_restart_verified"] and receipt["snapshot_equal"]
    assert receipt["restore_quarantined"] and receipt["fixture_stopped"]
    assert not receipt["normal_process_start_allowed"]
    assert not receipt["source_credentials_imported"]
    assert not receipt["unknown_state_release_authorized"]
    assert receipt["accounting_mutations"] == 0
    assert json.loads(output.read_bytes()) == receipt
    assert output.stat().st_mode & 0o777 == 0o600
    assert all(name not in output.read_text() for name in values[2].values())
    assert set(Path("/tmp").glob("gpacl-*")) == before
    with pytest.raises(ValueError, match="new owner-private"):
        run(values, output)


@pytest.mark.parametrize(
    "fault", ["stripped", "names", "data", "interrupted", "after-restart", "source"]
)
def test_failed_restore_never_repairs_or_emits_success_and_stops_owned_fixture(
    tmp_path, pilot_role_database, private_pg_tools, monkeypatch, fault
):
    values = inputs(tmp_path, pilot_role_database, private_pg_tools, stripped=fault == "stripped")
    if fault == "names":
        values = (*values[:2], {key: name + "wrong" for key, name in values[2].items()})
    if fault == "data":
        monkeypatch.setattr(restore, "_audit", lambda *a, **k: {})
    if fault == "interrupted":

        def fail(*args, **kwargs):
            raise InterruptedError("fixture interruption")

        monkeypatch.setattr(restore, "verify_pilot_role", fail)
    if fault == "after-restart":
        original = restore.verify_pilot_role
        calls = []

        def fail_after_restart(*args, **kwargs):
            calls.append(1)
            if len(calls) == 6:
                raise ValueError("second check refused")
            return original(*args, **kwargs)

        monkeypatch.setattr(restore, "verify_pilot_role", fail_after_restart)
    if fault == "source":
        original_audit = restore._audit

        def changed_source(*args, **kwargs):
            state = original_audit(*args, **kwargs)
            path = values[0] / "database-snapshot.json"
            path.write_bytes(path.read_bytes() + b"\n")
            return state

        monkeypatch.setattr(restore, "_audit", changed_source)
    before = set(Path("/tmp").glob("gpacl-*"))
    output = tmp_path / "receipt.json"
    with pytest.raises((ValueError, psycopg.errors.InsufficientPrivilege, InterruptedError)):
        run(values, output)
    assert not output.exists()
    assert output.with_name(output.name + ".intent.json").exists()
    assert set(Path("/tmp").glob("gpacl-*")) == before
    with pytest.raises((FileExistsError, ValueError)):
        run(values, output)


def test_concurrent_writers_reserve_one_intent_before_any_fixture(
    tmp_path, pilot_role_database, private_pg_tools, monkeypatch
):
    values = inputs(tmp_path, pilot_role_database, private_pg_tools)
    calls = []

    def fail(_):
        calls.append(1)
        raise InterruptedError("before fixture start")

    monkeypatch.setattr(restore, "LocalPostgres", fail)

    def attempt(_):
        try:
            run(values, tmp_path / "receipt.json")
        except (FileExistsError, InterruptedError) as error:
            return type(error).__name__

    with ThreadPoolExecutor(max_workers=2) as pool:
        # Signal registration is intentionally main-thread only. Race the same
        # intent primitive directly; the winning CLI alone may create a fixture.
        path = tmp_path / "race.intent.json"

        def reserve(_):
            try:
                restore._write_new(path, b"{}\n", 0o600)
                return "winner"
            except FileExistsError:
                return "loser"

        assert sorted(pool.map(reserve, range(2))) == ["loser", "winner"]
    assert calls == []
    assert attempt(0) == "InterruptedError"
    assert attempt(1) == "FileExistsError" and calls == [1]


@pytest.mark.parametrize("fault", ["missing", "duplicate", "reserved", "SQL", "long", "type"])
def test_invalid_roles_rejected_before_read_or_start(tmp_path, fault):
    names = {key: "role_" + str(n) for n, key in enumerate(restore.PROCESS_ROLES)}
    if fault == "missing":
        names.pop("api")
    elif fault == "duplicate":
        names["api"] = names["worker"]
    else:
        names["api"] = {"reserved": "postgres", "SQL": 'bad";--', "long": "a" * 64, "type": None}[
            fault
        ]
    with pytest.raises(ValueError, match="exact five"):
        run((tmp_path / "absent", "0" * 64, names), tmp_path / "receipt.json")
    assert not (tmp_path / "receipt.json.intent.json").exists()


@pytest.mark.parametrize(
    "field,value",
    [
        ("max_dump_bytes", 0),
        ("max_dump_bytes", True),
        ("timeout_seconds", 3601),
        ("max_temp_bytes", 0),
        ("timeout_seconds", -1),
    ],
)
def test_invalid_budgets_never_read_source_or_reserve_intent(tmp_path, field, value):
    names = {key: "role_" + str(n) for n, key in enumerate(restore.PROCESS_ROLES)}
    kwargs = dict(max_dump_bytes=1024, timeout_seconds=60, max_temp_bytes=512 * 1024**2)
    kwargs[field] = value
    with pytest.raises(ValueError, match="positive bounded"):
        restore.verify_local_role_restore(
            tmp_path / "absent", "0" * 64, names, tmp_path / "receipt.json", **kwargs
        )
    assert not (tmp_path / "receipt.json.intent.json").exists()
