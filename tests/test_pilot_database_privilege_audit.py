"""Catalog comparison and restart in new /tmp PostgreSQL; no live activation."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row
from test_database_backup_capture import private_pg_tools as private_pg_tools
from test_local_database_role_restore import inputs
from test_pilot_deployment import pilot_role_database as pilot_role_database
from test_restore_database_audit import private

from scripts import pilot_database_privilege_audit as audit
from scripts import verify_local_database_role_restore as restore


def snapshot(owner, names, **kwargs):
    with psycopg.connect(owner, **kwargs) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return audit.snapshot(connection, names)


def source(tmp_path, owner, names):
    credential = private(tmp_path / "source.dsn", owner)
    output = tmp_path / "privileges.json"
    result = audit.capture(credential, "local", names, output)
    return output, result["snapshot_sha256"]


def run(values, output, policy):
    return restore.verify_local_role_restore(
        *values,
        output,
        max_dump_bytes=16 * 1024**2,
        timeout_seconds=60,
        max_temp_bytes=512 * 1024**2,
        privilege_snapshot=policy[0],
        privilege_sha256=policy[1],
    )


def track_owned_fixtures(monkeypatch):
    original = restore.LocalPostgres
    owned = []

    def create(path):
        owned.append(Path(path))
        return original(path)

    monkeypatch.setattr(restore, "LocalPostgres", create)
    return owned


def test_stable_named_catalog_is_readonly_and_never_contains_OIDs_passwords_or_bodies(
    tmp_path, pilot_role_database
):
    _, owner, names = pilot_role_database
    before = snapshot(owner, names)
    output, sha = source(tmp_path, owner, names)
    value = audit.load(output, sha, names)
    assert value == before == snapshot(owner, names, row_factory=dict_row)
    assert len(value["objects"]["database"]) == 1
    assert value["objects"]["columns"] and value["objects"]["default_acls"]
    assert not value["activation_allowed"]
    raw = output.read_text()
    assert "PASSWORD" not in raw and "BEGIN" not in raw and "oid" not in value
    assert output.stat().st_mode & 0o777 == 0o600
    principal_file = private(tmp_path / "principals.json", json.dumps(names))
    command = [
        sys.executable,
        "-B",
        str(Path(audit.__file__)),
        "--credential",
        str(tmp_path / "source.dsn"),
        "--principals",
        str(principal_file),
        "--profile",
        "local",
        "--output",
        str(tmp_path / "cli.json"),
    ]
    child = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert child.returncode == 0, child.stderr
    assert (
        audit.load(tmp_path / "cli.json", json.loads(child.stdout)["snapshot_sha256"], names)
        == value
    )
    assert all(name not in child.stdout for name in names.values())
    invalid = command[:]
    invalid[invalid.index("--profile") + 1] = "pilot"
    denied = subprocess.run(invalid, capture_output=True, text=True, timeout=30)
    assert denied.returncode == 2 and "ValueError" in denied.stderr
    assert all(name not in denied.stderr for name in names.values())
    with pytest.raises((FileExistsError, ValueError)):
        audit.capture(tmp_path / "source.dsn", "local", names, output)


def test_actual_custom_restore_named_privileges_and_database_ACL_survive_restart(
    tmp_path, pilot_role_database, private_pg_tools
):
    _, owner, names = pilot_role_database
    policy = source(tmp_path, owner, names)
    values = inputs(tmp_path, pilot_role_database, private_pg_tools)
    principal_file = private(tmp_path / "principals.json", json.dumps(names))
    command = cli(values, tmp_path / "receipt.json", policy, principal_file)
    process = subprocess.run(command, capture_output=True, text=True, timeout=60)
    assert process.returncode == 0, process.stderr
    result = json.loads(process.stdout)
    assert result["object_owner_ACL_default_ACL_equal"]
    assert result["database_ACL_restored_in_owned_fixture"]
    assert result["privilege_snapshot_sha256"] == policy[1]
    assert result["planned_local_restart_verified"] and result["fixture_stopped"]
    assert not result["source_credentials_imported"] and result["accounting_mutations"] == 0
    assert snapshot(owner, names) == audit.load(*policy, names)


def cli(values, output, policy, principal_file):
    return [
        sys.executable,
        "-B",
        str(Path(restore.__file__)),
        "--capture",
        str(values[0]),
        "--capture-sha256",
        values[1],
        "--principals",
        str(principal_file),
        "--output",
        str(output),
        "--max-dump-bytes",
        str(16 * 1024**2),
        "--timeout-seconds",
        "60",
        "--max-temp-bytes",
        str(512 * 1024**2),
        "--privilege-snapshot",
        str(policy[0]),
        "--privilege-sha256",
        policy[1],
    ]


@pytest.mark.parametrize(
    "fault", ["database", "schema", "relation", "column", "routine", "default", "type"]
)
def test_catalog_drift_not_hidden_by_unchanged_rows_or_effective_runtime_grants(
    tmp_path, pilot_role_database, fault
):
    admin, owner, names = pilot_role_database
    with psycopg.connect(owner) as connection:
        connection.execute("CREATE TYPE control.audit_test_enum AS ENUM ('one')")
    before = snapshot(owner, names)
    changes = {
        "database": "REVOKE CONNECT ON DATABASE {} FROM {}",
        "schema": "GRANT USAGE ON SCHEMA control TO PUBLIC",
        "relation": "GRANT SELECT ON control.tenants TO PUBLIC",
        "column": "GRANT SELECT (id) ON control.tenants TO PUBLIC",
        "routine": "GRANT EXECUTE ON FUNCTION control.forbid_history_mutation() TO PUBLIC",
        "default": "ALTER DEFAULT PRIVILEGES IN SCHEMA control GRANT SELECT ON TABLES TO PUBLIC",
        "type": "REVOKE USAGE ON TYPE control.audit_test_enum FROM PUBLIC",
    }
    with psycopg.connect(owner) as connection:
        query = sql.SQL(changes[fault])
        if fault == "database":
            database = connection.info.dbname
            query = query.format(sql.Identifier(database), sql.Identifier(names["api"]))
        connection.execute(query)
    assert snapshot(owner, names) != before
    # No audit is allowed to repair source grants. Compare again unchanged.
    assert snapshot(owner, names) == snapshot(owner, names)
    del admin


def test_omitted_default_ACL_is_rejected_even_when_existing_table_grants_still_pass(
    tmp_path, pilot_role_database, private_pg_tools, monkeypatch
):
    _, owner, names = pilot_role_database
    policy = source(tmp_path, owner, names)
    with psycopg.connect(owner) as connection:
        connection.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA control REVOKE INSERT ON TABLES FROM {}"
            ).format(sql.Identifier(names["api"]))
        )
    assert restore.verify_pilot_role(owner + " user=" + names["api"], names, "api") == 67
    values = inputs(tmp_path, pilot_role_database, private_pg_tools)
    owned = track_owned_fixtures(monkeypatch)
    with pytest.raises(ValueError, match="object privileges differ"):
        run(values, tmp_path / "receipt.json", policy)
    assert not (tmp_path / "receipt.json").exists()
    assert (tmp_path / "receipt.json.intent.json").exists()
    assert len(owned) == 1 and not owned[0].exists()


@pytest.mark.parametrize(
    "fault",
    [
        "hash",
        "canonical",
        "duplicate",
        "flag",
        "principals",
        "scope",
        "symlink",
        "hardlink",
        "mode",
    ],
)
def test_changed_or_untrusted_snapshot_never_starts_restore_fixture(
    tmp_path, pilot_role_database, monkeypatch, fault
):
    _, owner, names = pilot_role_database
    path, sha = source(tmp_path, owner, names)
    value = json.loads(path.read_bytes())
    if fault in {"flag", "principals", "scope"}:
        if fault == "flag":
            value["activation_allowed"] = 0
        if fault == "principals":
            value["principals"]["api"] = "other"
        if fault == "scope":
            value["scopes"] = ["control"]
        path.write_bytes(audit._canonical(value))
        sha = audit._sha(path.read_bytes())
    elif fault == "hash":
        sha = "0" * 64
    elif fault == "canonical":
        path.write_bytes(path.read_bytes() + b" ")
        sha = audit._sha(path.read_bytes())
    elif fault == "duplicate":
        path.write_bytes(
            path.read_bytes().replace(
                b'"activation_allowed":false',
                b'"activation_allowed":false,"activation_allowed":false',
            )
        )
        sha = audit._sha(path.read_bytes())
    elif fault == "symlink":
        linked = tmp_path / "link.json"
        linked.symlink_to(path)
        path = linked
    elif fault == "hardlink":
        os.link(path, tmp_path / "hard.json")
    elif fault == "mode":
        path.chmod(0o644)

    def forbidden(*args, **kwargs):
        raise AssertionError("untrusted policy must precede fixture")

    monkeypatch.setattr(restore, "LocalPostgres", forbidden)
    with pytest.raises(ValueError):
        run((tmp_path / "missing-capture", "0" * 64, names), tmp_path / "receipt.json", (path, sha))
    assert not (tmp_path / "receipt.json.intent.json").exists()


@pytest.mark.parametrize("mode", ["write", "isolation", "runtime", "schema"])
def test_wrong_transaction_identity_or_schema_scope_is_never_accepted(pilot_role_database, mode):
    _, owner, names = pilot_role_database
    if mode == "schema":
        with psycopg.connect(owner) as connection:
            connection.execute("CREATE SCHEMA unsupported")
    dsn = owner if mode != "runtime" else owner + " user=" + names["api"]
    with psycopg.connect(dsn) as connection:
        if mode != "write":
            connection.execute("SET TRANSACTION READ ONLY")
        if mode != "isolation":
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        with pytest.raises(ValueError):
            audit.snapshot(connection, names)


def test_competing_readonly_captures_have_one_immutable_output(tmp_path, pilot_role_database):
    _, owner, names = pilot_role_database
    credential = private(tmp_path / "source.dsn", owner)
    output = tmp_path / "privileges.json"

    def attempt(_):
        try:
            return audit.capture(credential, "local", names, output)
        except (FileExistsError, ValueError):
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, range(4)))
    winners = [r for r in results if r]
    assert len(winners) == 1
    assert audit.load(output, winners[0]["snapshot_sha256"], names) == snapshot(owner, names)


@pytest.mark.parametrize(
    "fault", ["role", "privilege", "option", "grantor", "duplicate", "shape", "owner", "identity"]
)
def test_fixture_database_ACL_validation_cannot_issue_arbitrary_SQL(fault):
    names = {key: "audit_" + str(n) for n, key in enumerate(restore.PROCESS_ROLES)}
    owner = names["migration"]
    grant = [owner, names["api"], "CONNECT", False]
    value = {"objects": {"database": [["$database", owner, [grant]]]}}
    if fault == "role":
        grant[1] = 'bad"; DROP DATABASE drill; --'
    elif fault == "privilege":
        grant[2] = "CONNECT; SELECT 1"
    elif fault == "option":
        grant[3] = 0
    elif fault == "grantor":
        grant[0] = "postgres"
    elif fault == "duplicate":
        value["objects"]["database"][0][2].append(grant[:])
    elif fault == "shape":
        value["objects"]["database"] = []
    elif fault == "owner":
        value["objects"]["database"][0][1] = "postgres"

    class Connection:
        def execute(self, query):
            assert fault == "identity" and str(query).startswith("SELECT current_database()")
            return self

        def fetchone(self):
            return ("not_drill", "postgres", "postgres", True)

    with pytest.raises(ValueError):
        restore._restore_fixture_database_acl(Connection(), value, names)


@pytest.mark.parametrize("missing", ["snapshot", "hash"])
def test_policy_and_exact_hash_are_required_together_before_any_fixture(tmp_path, missing):
    names = {key: "audit_" + str(n) for n, key in enumerate(restore.PROCESS_ROLES)}
    kwargs = dict(privilege_snapshot=tmp_path / "absent", privilege_sha256="0" * 64)
    kwargs["privilege_snapshot" if missing == "snapshot" else "privilege_sha256"] = None
    with pytest.raises(ValueError, match="required together"):
        restore.verify_local_role_restore(
            tmp_path / "absent",
            "0" * 64,
            names,
            tmp_path / "result.json",
            max_dump_bytes=1024,
            timeout_seconds=60,
            max_temp_bytes=512 * 1024**2,
            **kwargs,
        )
    assert not (tmp_path / "result.json.intent.json").exists()


@pytest.mark.parametrize("when", [1, 2])
def test_catalog_mismatch_before_or_after_real_restart_never_leaks_fixture_or_success(
    tmp_path, pilot_role_database, private_pg_tools, monkeypatch, when
):
    _, owner, names = pilot_role_database
    policy = source(tmp_path, owner, names)
    values = inputs(tmp_path, pilot_role_database, private_pg_tools)
    original = audit.snapshot
    calls = []

    def changed(*args):
        value = original(*args)
        calls.append(1)
        if len(calls) == when:
            value["objects"]["default_acls"] = []
        return value

    monkeypatch.setattr(audit, "snapshot", changed)
    owned = track_owned_fixtures(monkeypatch)
    with pytest.raises(ValueError, match="object privileges differ"):
        run(values, tmp_path / "result.json", policy)
    assert not (tmp_path / "result.json").exists()
    assert (tmp_path / "result.json.intent.json").exists()
    assert len(calls) == when and len(owned) == 1 and not owned[0].exists()


def test_actual_child_SIGTERM_then_new_CLI_process_preserves_failed_intent(
    tmp_path, pilot_role_database, private_pg_tools
):
    _, owner, names = pilot_role_database
    policy = source(tmp_path, owner, names)
    values = inputs(tmp_path, pilot_role_database, private_pg_tools)
    principal_file = private(tmp_path / "principals.json", json.dumps(names))
    output = tmp_path / "interrupted.json"
    command = cli(values, output, policy, principal_file)
    code = """import os,signal,sys
from scripts import pilot_database_privilege_audit as audit
from scripts import verify_local_database_role_restore as restore
mode=sys.argv[1]
original=restore.LocalPostgres
def create(path):
 print('FIXTURE:'+str(path),flush=True)
 return original(path)
restore.LocalPostgres=create
def interrupt(*args):os.kill(os.getpid(),signal.SIGTERM)
if mode=='interrupt':audit.snapshot=interrupt
sys.argv=sys.argv[2:]
restore.main()
"""
    first = subprocess.run(
        [sys.executable, "-B", "-c", code, "interrupt", *command[2:]],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert first.returncode == 2 and "InterruptedError" in first.stderr
    assert not output.exists() and output.with_name(output.name + ".intent.json").exists()
    owned = Path(first.stdout.strip().removeprefix("FIXTURE:"))
    assert owned.parent == Path("/tmp") and owned.name.startswith("gpacl-")
    assert not owned.exists()
    again = subprocess.run(command, capture_output=True, text=True, timeout=60)
    assert again.returncode == 2 and not output.exists()
    fresh = tmp_path / "fresh.json"
    final = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            code,
            "fresh",
            *cli(values, fresh, policy, principal_file)[2:],
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert final.returncode == 0, final.stderr
    lines = final.stdout.strip().splitlines()
    assert json.loads(lines[-1])["object_owner_ACL_default_ACL_equal"]
    fresh_owned = Path(lines[0].removeprefix("FIXTURE:"))
    assert fresh_owned.parent == Path("/tmp") and fresh_owned.name.startswith("gpacl-")
    assert fresh_owned != owned and not fresh_owned.exists()


def test_credential_drift_during_readonly_capture_never_publishes_snapshot(
    tmp_path, pilot_role_database, monkeypatch
):
    _, owner, names = pilot_role_database
    credential = private(tmp_path / "source.dsn", owner)
    original = audit._parameters
    calls = []

    def parameters(*args):
        value = original(*args)
        calls.append(1)
        return value if len(calls) == 1 else value | {"password": "TEST-changed"}

    monkeypatch.setattr(audit, "_parameters", parameters)
    with pytest.raises(ValueError, match="credential changed"):
        audit.capture(credential, "local", names, tmp_path / "output.json")
    assert not (tmp_path / "output.json").exists()


@pytest.mark.parametrize("variable", ["PGHOSTADDR", "PGSERVICE"])
@pytest.mark.parametrize("operation", ["capture", "restore"])
def test_ambient_routing_is_refused_before_any_connection_or_fixture(
    tmp_path, monkeypatch, variable, operation
):
    names = {key: "audit_" + str(n) for n, key in enumerate(restore.PROCESS_ROLES)}
    monkeypatch.setenv(variable, "TEST-untrusted-routing")

    def forbidden(*args, **kwargs):
        raise AssertionError("routing rejection precedes any IO")

    monkeypatch.setattr(audit.psycopg, "connect", forbidden)
    monkeypatch.setattr(restore, "LocalPostgres", forbidden)
    with pytest.raises(ValueError, match="ambient PostgreSQL routing"):
        if operation == "capture":
            audit.capture(tmp_path / "absent.dsn", "local", names, tmp_path / "out.json")
        else:
            restore.verify_local_role_restore(
                tmp_path / "absent",
                "0" * 64,
                names,
                tmp_path / "out.json",
                max_dump_bytes=1024,
                timeout_seconds=60,
                max_temp_bytes=512 * 1024**2,
            )
    assert list(tmp_path.iterdir()) == []
