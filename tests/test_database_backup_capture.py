"""New tmp DB/exported-snapshot dumps; never managed DB or physical authority."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from cli_tls_helpers import tls_files
from gpu_platform.entrypoints import database_backup_capture as backup
from gpu_platform.entrypoints.restore_database_audit import verify_restored_database
from gpu_platform.entrypoints.restore_database_upgrade import historical_database_snapshot
from psycopg import sql
from test_restore_database_audit import cpu as cpu
from test_restore_database_audit import drop, pg_bin, populate, private
from test_restore_database_audit import managed as managed
from test_restore_database_audit import obs as obs
from test_restore_database_audit import registered as registered
from test_restore_database_upgrade_062 import schema062 as schema062

from scripts.release_pilot_recovery_journey import _fixture_backup_tools
from scripts.serving_composition_db_tls import DatabaseTLS


@pytest.fixture(scope="session")
def private_pg_tools(tmp_path_factory):
    return _fixture_backup_tools(tmp_path_factory.mktemp("capture-tools"), pg_bin())


@pytest.fixture(autouse=True)
def use_private_pg_tools(private_pg_tools, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "pg_bin", lambda: private_pg_tools)


def capture(credential, output, **kwargs):
    return backup.capture_database_backup(
        credential, pg_bin(), output, source_schema_version=68, profile="local", **kwargs
    )


def candidate(postgres, output, source_result, tmp_path):
    name = "capture_restore_" + uuid4().hex[:12]
    with psycopg.connect(postgres, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    try:
        process = subprocess.run(
            [
                str(pg_bin() / "pg_restore"),
                "--single-transaction",
                "--exit-on-error",
                "--no-owner",
                "--no-privileges",
                "--dbname",
                dsn,
                str(output / "database.dump"),
            ],
            capture_output=True,
        )
        assert process.returncode == 0, process.stderr
        credential = private(tmp_path / "candidate.dsn", dsn)
        proof = verify_restored_database(
            credential, output / "database-snapshot.json", source_result["snapshot_sha256"]
        )
        assert proof["database_state_sha256"] == source_result["database_state_sha256"]
    finally:
        drop(postgres, name)


def test_current_dump_matches_existing_reconciliation_after_actual_restore(h, postgres, tmp_path):
    credential = private(tmp_path / "source.dsn", h.dsn)
    output = tmp_path / "capture"
    result = capture(credential, output)
    assert backup.verify_database_backup(output, result["bundle_sha256"]) == result
    assert result["exported_MVCC_snapshot_used"] and result["sequence_observations_equal"]
    assert result["ledger_recomputed"] and result["credit_recomputed"]
    assert all(result[name] is False for name in backup.DENIED)
    assert {path.name for path in output.iterdir()} == {
        "intent.json",
        "database.dump",
        "database-snapshot.json",
        "empty.pgpass",
        "bundle.json",
    }
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in output.iterdir())
    candidate(postgres, output, result, tmp_path)


def test_schema062_sparse_snapshot_reuses_exact_historical_profile(schema062, tmp_path):
    credential = private(tmp_path / "source.dsn", schema062.dsn)
    output = tmp_path / "capture"
    result = backup.capture_database_backup(
        credential, pg_bin(), output, source_schema_version=62, profile="local"
    )
    original = historical_database_snapshot(
        credential, tmp_path / "historical.json", source_schema_version=62
    )
    assert result["snapshot_sha256"] == original["snapshot_sha256"]
    assert result["source_schema_version"] == 62
    assert backup.verify_database_backup(output, result["bundle_sha256"]) == result


def test_schema066_backup_restores_and_upgrades_without_changing_original(h, postgres, tmp_path):
    from gpu_platform.adapters.postgres.database import migrate
    from gpu_platform.entrypoints.restore_database_upgrade import verify_upgraded_database
    from test_credit_management import configure
    from test_restore_database_upgrade import create_database

    configure(h)
    # Construct retained schema066 TEST input in this fresh fixture, not the live pilot.
    from schema_legacy_helpers import without_incident_schema

    without_incident_schema(h.dsn)
    with psycopg.connect(h.dsn) as connection:
        connection.execute("ALTER TABLE control.credit_rate_bindings DROP COLUMN start_window_ms")
        connection.execute(
            "DELETE FROM public.schema_migrations WHERE name>='067_funded_start_window.sql'"
        )
    credential = private(tmp_path / "source066.dsn", h.dsn)
    output = tmp_path / "capture066"
    result = backup.capture_database_backup(
        credential, pg_bin(), output, source_schema_version=66, profile="local"
    )
    assert backup.verify_database_backup(output, result["bundle_sha256"]) == result
    # A new connection's session time zone cannot alter the schema066 fingerprint.
    shifted = private(
        tmp_path / "shifted066.dsn",
        psycopg.conninfo.make_conninfo(h.dsn, options="-c TimeZone=Pacific/Honolulu"),
    )
    shifted_receipt = historical_database_snapshot(
        shifted, tmp_path / "shifted066.json", source_schema_version=66
    )
    assert shifted_receipt["snapshot_sha256"] == result["snapshot_sha256"]
    snapshot = tmp_path / "cli066.json"
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform.entrypoints.deployment",
            "restore-database-upgrade-snapshot",
            "--source-schema-version",
            "66",
            "--database-credential",
            str(credential),
            "--output",
            str(snapshot),
        ],
        check=True,
        capture_output=True,
    )
    assert json.loads(snapshot.read_bytes())["source_schema_version"] == 66
    name, target = create_database(postgres, "backup_066_")
    try:
        subprocess.run(
            [
                str(pg_bin() / "pg_restore"),
                "--single-transaction",
                "--exit-on-error",
                "--no-owner",
                "--no-privileges",
                "--dbname",
                target,
                str(output / "database.dump"),
            ],
            check=True,
            capture_output=True,
        )
        migrate(target)
        checked = verify_upgraded_database(
            private(tmp_path / "target.dsn", target),
            output / "database-snapshot.json",
            result["snapshot_sha256"],
        )
        assert checked["historical_state_preserved"] and checked["migrations_appended"] == 2
        assert not checked["unknown_state_release_authorized"]
        with psycopg.connect(h.dsn) as connection:
            assert (
                connection.execute("SELECT count(*) FROM public.schema_migrations").fetchone()[0]
                == 66
            )
    finally:
        drop(postgres, name)


def test_populated_central_ledger_Credit_and_Unknown_preserved_in_captured_restore(
    h, postgres, tmp_path, registered, obs, managed
):
    populate(h, registered, obs, managed)
    output = tmp_path / "capture"
    result = capture(private(tmp_path / "source.dsn", h.dsn), output, require_populated_graph=True)
    snapshot = json.loads((output / "database-snapshot.json").read_bytes())
    assert (
        snapshot["ledger"]["closed_intervals"] > 0 and snapshot["credit"]["priced_usage_rows"] > 0
    )
    assert snapshot["graph"]["unknown_holds"] > 0 and snapshot["restored_risks"]["blockers"]
    candidate(postgres, output, result, tmp_path)
    assert result["unknown_state_release_authorized"] is False


def test_concurrent_row_commit_not_in_shared_snapshot_or_restored_dump(
    h, postgres, tmp_path, monkeypatch
):
    with psycopg.connect(h.dsn) as connection:
        connection.execute("CREATE TABLE public.capture_test(value text)")
        connection.execute("INSERT INTO public.capture_test VALUES ('before')")
    original = backup._dump

    def concurrent_commit(*args):
        with psycopg.connect(h.dsn) as connection:
            connection.execute("UPDATE public.capture_test SET value='after'")
        return original(*args)

    monkeypatch.setattr(backup, "_dump", concurrent_commit)
    output = tmp_path / "capture"
    result = capture(private(tmp_path / "source.dsn", h.dsn), output)
    candidate(postgres, output, result, tmp_path)
    with psycopg.connect(h.dsn) as connection:
        assert connection.execute("SELECT value FROM public.capture_test").fetchone() == ("after",)


def test_non_MVCC_sequence_drift_rejected_without_capture_completion(h, tmp_path, monkeypatch):
    original = backup._dump

    def sequence_change(*args):
        with psycopg.connect(h.dsn) as connection:
            row = connection.execute(
                "SELECT schemaname,sequencename FROM pg_sequences WHERE schemaname='control' ORDER BY sequencename LIMIT 1"
            ).fetchone()
            connection.execute("SELECT nextval(%s)", (".".join(row),))
        return original(*args)

    monkeypatch.setattr(backup, "_dump", sequence_change)
    output = tmp_path / "capture"
    with pytest.raises(ValueError, match="SnapshotOrSequenceChanged"):
        capture(private(tmp_path / "source.dsn", h.dsn), output)
    assert (output / "database.dump").read_bytes()[:5] == b"PGDMP"
    assert not (output / "bundle.json").exists()
    with pytest.raises(ValueError, match="IncompleteBundle"):
        backup.verify_database_backup(output, "0" * 64)


@pytest.mark.parametrize("version", [None, True, 53, 61, 63, "62", 62.0])
def test_unsupported_source_rejected_before_credentials_or_output(tmp_path, version):
    with pytest.raises(ValueError, match="SourceSchemaInvalid"):
        backup.capture_database_backup(
            tmp_path / "absent", tmp_path, tmp_path / "output", source_schema_version=version
        )
    assert not (tmp_path / "output").exists()


@pytest.mark.parametrize(
    "field,value",
    [
        ("max_dump_bytes", True),
        ("max_dump_bytes", 0),
        ("timeout_seconds", 0),
        ("timeout_seconds", 3601),
    ],
)
def test_invalid_budgets_before_source_IO(tmp_path, field, value):
    with pytest.raises(ValueError):
        capture(tmp_path / "absent", tmp_path / "output", **{field: value})
    assert not (tmp_path / "output").exists()


def test_pilot_default_rejects_plaintext_and_implicit_sources(h, tmp_path):
    source = private(tmp_path / "source.dsn", h.dsn)
    with pytest.raises(ValueError, match="TLSRequired"):
        backup.capture_database_backup(
            source, pg_bin(), tmp_path / "output", source_schema_version=68
        )
    assert not (tmp_path / "output").exists()
    for i, dsn in enumerate(
        (
            "dbname=postgres",
            "host=/home/san/backup/gpu_platform/platform/.local/postgres user=postgres dbname=postgres",
            "host=/tmp/db user=postgres dbname=postgres service=ambient",
            "host=/tmp/db user=postgres dbname=postgres options='-c work_mem=1GB'",
        )
    ):
        source = private(tmp_path / f"invalid-{i}.dsn", dsn)
        with pytest.raises(ValueError):
            capture(source, tmp_path / f"bad-{i}")


def test_child_environment_ignores_ambient_PG_identity_and_secret(monkeypatch):
    monkeypatch.setenv("PGPASSWORD", "ambient-private")
    monkeypatch.setenv("PGSERVICE", "ambient-service")
    env = backup._environment(
        dict(
            host="/tmp/explicit",
            port="5432",
            dbname="explicit",
            user="explicit",
            password="supplied",
            sslmode="disable",
            gssencmode="disable",
        ),
        "/tmp/explicit/empty.pgpass",
    )
    assert env["PGPASSWORD"] == "supplied" and "PGSERVICE" not in env and "HOME" not in env
    assert (
        env["PGPASSFILE"] == "/tmp/explicit/empty.pgpass"
        and env["PGSSLCERT"] == env["PGSSLKEY"] == ""
    )


def test_real_bounded_dump_size_failure_retains_partial_and_never_overwrites(h, tmp_path):
    source = private(tmp_path / "source.dsn", h.dsn)
    output = tmp_path / "capture"
    with pytest.raises(ValueError, match="DumpBudgetExceeded|DumpNotAccepted"):
        capture(source, output, max_dump_bytes=1)
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    with pytest.raises(FileExistsError):
        capture(source, output)
    assert before == {p.name: p.read_bytes() for p in output.iterdir()}
    assert not (output / "bundle.json").exists()


@pytest.mark.parametrize("file", ["intent.json", "database.dump", "database-snapshot.json"])
def test_readonly_verification_detects_tamper_after_restart(h, tmp_path, file):
    output = tmp_path / "capture"
    result = capture(private(tmp_path / "source.dsn", h.dsn), output)
    path = output / file
    path.write_bytes(path.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="FileChanged"):
        backup.verify_database_backup(output, result["bundle_sha256"])


def test_concurrent_capture_has_one_complete_winner(h, tmp_path):
    source = private(tmp_path / "source.dsn", h.dsn)
    output = tmp_path / "capture"

    def attempt(_):
        try:
            return capture(source, output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(attempt, range(4)))
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    assert backup.verify_database_backup(output, winners[0]["bundle_sha256"]) == winners[0]


def test_official_CLI_capture_verify_restart_is_redacted(h, tmp_path):
    source = private(tmp_path / "private-source.dsn", h.dsn)
    output = tmp_path / "capture"
    args = [sys.executable, "-m", "gpu_platform.entrypoints.deployment"]
    first = subprocess.run(
        [
            *args,
            "capture-database-backup",
            "--database-credential",
            str(source),
            "--pg-bin",
            str(pg_bin()),
            "--output",
            str(output),
            "--source-schema-version",
            "68",
            "--profile",
            "local",
        ],
        capture_output=True,
        text=True,
    )
    assert first.returncode == 0, first.stderr
    result = json.loads(first.stdout)
    again = subprocess.run(
        [
            *args,
            "verify-database-backup",
            "--directory",
            str(output),
            "--bundle-sha256",
            result["bundle_sha256"],
        ],
        capture_output=True,
        text=True,
    )
    assert again.returncode == 0 and json.loads(again.stdout) == result
    denied = subprocess.run(
        [
            *args,
            "capture-database-backup",
            "--database-credential",
            str(source),
            "--pg-bin",
            str(pg_bin()),
            "--output",
            str(output),
            "--source-schema-version",
            "66",
            "--profile",
            "local",
        ],
        capture_output=True,
        text=True,
    )
    assert denied.returncode != 0
    combined = (
        first.stdout + first.stderr + again.stdout + again.stderr + denied.stdout + denied.stderr
    )
    assert h.dsn not in combined and str(source) not in combined and "dbname=" not in combined


@pytest.mark.parametrize("fault", ["none", "ca", "credential"])
def test_pilot_profile_uses_verified_TLS_for_exporter_and_pg_dump(h, tmp_path, monkeypatch, fault):
    configured = os.environ.get("GPU_PLATFORM_BACKUP_TLS_PG_BIN")
    if not configured:
        pytest.skip("explicit TLS-capable PostgreSQL tools required; bundled pgserver has no TLS")
    files = tls_files(tmp_path / "tls")
    params = psycopg.conninfo.conninfo_to_dict(h.dsn)
    proxy = DatabaseTLS(
        "127.0.0.1",
        Path(params["host"]) / ".s.PGSQL.5432",
        files["cert_file"],
        files["key_file"],
        {"127.0.0.1"},
    )
    source = private(
        tmp_path / "source.dsn",
        psycopg.conninfo.make_conninfo(
            host="localhost",
            hostaddr="127.0.0.1",
            port=proxy.port,
            dbname=params["dbname"],
            user=params["user"],
            password="test-only",
            sslmode="verify-full",
            sslrootcert=files["ca_file"],
            gssencmode="disable",
        ),
    )
    original = backup._dump

    def changed(*args):
        original(*args)
        if fault == "ca":
            ca = Path(files["ca_file"])
            ca.write_bytes(ca.read_bytes() + b"\n")
        elif fault == "credential":
            source.write_text(source.read_text().replace("test-only", "changed-test-only"))

    monkeypatch.setattr(backup, "_dump", changed)
    try:
        if fault != "none":
            with pytest.raises(ValueError, match="TrustChanged|CredentialChanged"):
                backup.capture_database_backup(
                    source, Path(configured), tmp_path / "capture", source_schema_version=68
                )
            assert not (tmp_path / "capture" / "bundle.json").exists()
            return
        result = backup.capture_database_backup(
            source, Path(configured), tmp_path / "capture", source_schema_version=68
        )
        assert result["exported_MVCC_snapshot_used"]
        assert len(proxy.events) == 2 and all(
            e["tls"] in {"TLSv1.2", "TLSv1.3"} for e in proxy.events
        )
    finally:
        proxy.close()


def test_process_exit_before_manifest_is_not_resumed_or_overwritten(h, tmp_path):
    source = private(tmp_path / "source.dsn", h.dsn)
    output = tmp_path / "capture"
    code = """import os,sys
from pathlib import Path
from gpu_platform.entrypoints import database_backup_capture as b
write=b._write_new
def interrupted(path,raw,mode):
    if path.name=='bundle.json':os._exit(73)
    return write(path,raw,mode)
b._write_new=interrupted
b.capture_database_backup(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),source_schema_version=68,profile='local')
"""
    first = subprocess.run(
        [sys.executable, "-c", code, str(source), str(pg_bin()), str(output)],
        capture_output=True,
        text=True,
    )
    assert first.returncode == 73 and not first.stdout and not first.stderr
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    assert len(before) == 4 and not (output / "bundle.json").exists()
    with pytest.raises(ValueError, match="IncompleteBundle"):
        backup.verify_database_backup(output, "0" * 64)
    with pytest.raises(FileExistsError):
        capture(source, output)
    assert before == {p.name: p.read_bytes() for p in output.iterdir()}


@pytest.mark.parametrize("change", ["extra", "activate", "profile"])
def test_even_rehashed_manifest_cannot_claim_activation_or_change_contract(h, tmp_path, change):
    output = tmp_path / "capture"
    capture(private(tmp_path / "source.dsn", h.dsn), output)
    path = output / "bundle.json"
    manifest = json.loads(path.read_bytes())
    if change == "extra":
        manifest["new_authority"] = True
    elif change == "activate":
        manifest["normal_process_start_allowed"] = True
    else:
        manifest["profile"] = "changed"
    raw = backup._canonical(manifest)
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        backup.verify_database_backup(output, backup._sha(raw))
