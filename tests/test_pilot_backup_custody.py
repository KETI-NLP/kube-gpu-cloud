"""Pilot backup custody binds existing restore inputs without granting activation."""

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.entrypoints.deployment_backup import (
    SPEC_CONTRACT,
    backup_custody_bundle,
    backup_custody_plan,
    verify_backup_custody_bundle,
)
from gpu_platform.entrypoints.restore_database_audit import (
    database_snapshot,
    verify_restored_database,
)
from gpu_platform.entrypoints.restore_quarantine import restore_quarantine_plan
from psycopg import sql
from test_restore_database_audit import drop, pg_bin
from test_restore_quarantine import inputs as quarantine_inputs


def private(path, value):
    path.write_bytes(value if isinstance(value, bytes) else value.encode())
    path.chmod(0o600)
    return path


def fixture(tmp_path, h):
    backup, current, backup_value, _ = quarantine_inputs(tmp_path)
    credential = private(tmp_path / "source.dsn", h.dsn)
    snapshot = tmp_path / "snapshot.json"
    result = database_snapshot(credential, snapshot)
    recovery = datetime.now(UTC) - timedelta(seconds=10)
    completed = recovery + timedelta(seconds=8)
    spec_value = {
        "contract": SPEC_CONTRACT,
        "responsibilities": {
            "managed_database_provider": "fixture-db-provider",
            "database_backup_operator": "fixture-backup-operator",
            "external_artifact_custodian": "fixture-artifact-owner",
            "signing_key_custodian": "fixture-key-owner",
            "restore_operator": "fixture-restore-operator",
        },
        "objectives": {
            "rpo_seconds": 60,
            "rto_seconds": 600,
            "backup_interval_seconds": 30,
            "retention_seconds": 86400,
            "restore_drill_interval_seconds": 3600,
        },
        "recovery_point_at": recovery.isoformat(),
        "backup_completed_at": completed.isoformat(),
        "database_snapshot": {"file": str(snapshot), "sha256": result["snapshot_sha256"]},
        "backup_manifest": backup_value,
    }
    spec = private(tmp_path / "custody.json", json.dumps(spec_value))
    return spec, spec_value, backup, current, snapshot, credential


def rewrite(path, value):
    private(path, json.dumps(value))


def test_plan_and_bundle_feed_existing_restore_quarantine_without_activation(tmp_path, h):
    spec, _, _, current, _, _ = fixture(tmp_path, h)
    plan = backup_custody_plan(spec)
    assert plan["declared_rpo_within_target"] is True
    assert plan["declared_recovery_lag_seconds"] == 8
    assert plan["actual_rpo_validated"] is False
    assert plan["actual_rto_validated"] is False
    assert plan["off_host_custody_validated"] is False
    assert plan["database_dump_restored"] is False
    assert plan["normal_process_start_allowed"] is False
    assert plan["unknown_state_release_authorized"] is False
    output = tmp_path / "custody-bundle"
    result = backup_custody_bundle(spec, output)
    assert result["contract"] == SPEC_CONTRACT
    assert verify_backup_custody_bundle(output, result["bundle_sha256"])["files_verified"] == 3
    assert (
        restore_quarantine_plan(output / "backup-manifest.json", current)["restore_quarantined"]
        is True
    )
    assert {item.name for item in output.iterdir()} == {
        "backup-manifest.json",
        "custody-plan.json",
        "bundle.json",
    }
    assert all(item.stat().st_mode & 0o777 == 0o600 for item in output.iterdir())


@pytest.mark.parametrize(
    "change,match",
    [
        (lambda value: value["responsibilities"].pop("restore_operator"), "responsibility"),
        (
            lambda value: value["responsibilities"].update({"restore_operator": "Operator Name"}),
            "responsibility",
        ),
        (lambda value: value["objectives"].update({"rpo_seconds": 20}), "backup interval"),
        (lambda value: value["objectives"].update({"rpo_seconds": True}), "positive bounded"),
        (
            lambda value: value.update(
                {"backup_completed_at": (datetime.now(UTC) + timedelta(hours=2)).isoformat()}
            ),
            "exceeds RPO",
        ),
        (
            lambda value: value["backup_manifest"]["artifacts"].pop("observation_archive"),
            "artifacts",
        ),
        (lambda value: value.update({"unreviewed": True}), "exact pilot"),
    ],
)
def test_spec_failure_and_missing_artifact_fail_closed(tmp_path, h, change, match):
    spec, value, _, _, _, _ = fixture(tmp_path, h)
    change(value)
    rewrite(spec, value)
    with pytest.raises(ValueError, match=match):
        backup_custody_plan(spec)


def test_source_and_bundle_tampering_fail_on_restart_verification(tmp_path, h):
    spec, value, _, _, snapshot, _ = fixture(tmp_path, h)
    output = tmp_path / "bundle"
    created = backup_custody_bundle(spec, output)
    assert verify_backup_custody_bundle(output, created["bundle_sha256"])
    artifact = Path(value["backup_manifest"]["artifacts"]["observation_archive"]["file"])
    private(artifact, artifact.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="file binding mismatch"):
        verify_backup_custody_bundle(output, created["bundle_sha256"])

    spec, value, _, _, snapshot, _ = fixture(tmp_path / "second", h)
    output = tmp_path / "second-bundle"
    created = backup_custody_bundle(spec, output)
    private(snapshot, snapshot.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="snapshot changed"):
        verify_backup_custody_bundle(output, created["bundle_sha256"])

    spec, _, _, _, _, _ = fixture(tmp_path / "third", h)
    output = tmp_path / "third-bundle"
    created = backup_custody_bundle(spec, output)
    private(output / "custody-plan.json", (output / "custody-plan.json").read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="file changed"):
        verify_backup_custody_bundle(output, created["bundle_sha256"])

    spec, value, _, _, _, _ = fixture(tmp_path / "fourth", h)
    output = tmp_path / "fourth-bundle"
    created = backup_custody_bundle(spec, output)
    value["objectives"]["rto_seconds"] += 1
    rewrite(spec, value)
    with pytest.raises(ValueError, match="source changed"):
        verify_backup_custody_bundle(output, created["bundle_sha256"])


def test_private_mode_and_existing_output_are_preserved(tmp_path, h):
    spec, value, _, _, _, _ = fixture(tmp_path, h)
    source = Path(value["backup_manifest"]["database"]["dump_file"])
    source.chmod(0o644)
    with pytest.raises(ValueError, match="owner-private database dump"):
        backup_custody_plan(spec)
    source.chmod(0o600)
    output = tmp_path / "existing"
    output.mkdir(mode=0o700)
    with pytest.raises(FileExistsError):
        backup_custody_bundle(spec, output)
    assert output.is_dir()


def test_interrupted_bundle_is_rejected_and_new_destination_succeeds(tmp_path, h):
    spec, _, _, _, _, _ = fixture(tmp_path, h)
    incomplete = tmp_path / "incomplete"
    incomplete.mkdir(mode=0o700)
    private(incomplete / "backup-manifest.json", b"{}")
    with pytest.raises(ValueError, match="exact owner-private"):
        verify_backup_custody_bundle(incomplete, "0" * 64)
    with pytest.raises(FileExistsError):
        backup_custody_bundle(spec, incomplete)
    assert (incomplete / "backup-manifest.json").read_bytes() == b"{}"
    fresh = tmp_path / "new-bundle"
    result = backup_custody_bundle(spec, fresh)
    assert verify_backup_custody_bundle(fresh, result["bundle_sha256"])


def test_concurrent_creation_has_one_winner_and_cli_is_redacted(tmp_path, h):
    spec, _, _, _, _, _ = fixture(tmp_path, h)
    output = tmp_path / "race"

    def attempt(_):
        try:
            return backup_custody_bundle(spec, output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(attempt, range(8)))
    assert len([item for item in values if item is not None]) == 1
    command = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "backup-custody-plan",
            "--spec",
            str(spec),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert command.returncode == 0, command.stderr
    assert json.loads(command.stdout)["actual_rto_validated"] is False
    assert str(spec) not in command.stdout
    assert h.dsn not in command.stdout
    cli_output = tmp_path / "cli-bundle"
    bundled = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "backup-custody-bundle",
            "--spec",
            str(spec),
            "--output",
            str(cli_output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bundled.returncode == 0, bundled.stderr
    digest = json.loads(bundled.stdout)["bundle_sha256"]
    verified = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "verify-backup-custody-bundle",
            "--directory",
            str(cli_output),
            "--bundle-sha256",
            digest,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert verified.returncode == 0, verified.stderr
    assert json.loads(verified.stdout)["files_verified"] == 3
    assert str(spec) not in bundled.stdout + verified.stdout
    assert h.dsn not in bundled.stdout + verified.stdout


def test_new_tmp_postgresql_dump_restore_uses_existing_snapshot_verifier(tmp_path, h, postgres):
    spec, value, _, current, snapshot, _ = fixture(tmp_path, h)
    dump = Path(value["backup_manifest"]["database"]["dump_file"])
    subprocess.run(
        [
            str(pg_bin() / "pg_dump"),
            "--format=custom",
            "--file",
            str(dump),
            h.dsn,
        ],
        check=True,
        capture_output=True,
    )
    dump.chmod(0o600)
    value["backup_manifest"]["database"]["dump_sha256"] = hashlib.sha256(
        dump.read_bytes()
    ).hexdigest()
    value["backup_manifest"]["database"]["dump_bytes"] = dump.stat().st_size
    rewrite(spec, value)
    output = tmp_path / "real-dump-custody"
    result = backup_custody_bundle(spec, output)
    assert verify_backup_custody_bundle(output, result["bundle_sha256"])
    name = "backup_custody_" + uuid4().hex[:12]
    with psycopg.connect(postgres, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    restored_dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    try:
        subprocess.run(
            [
                str(pg_bin() / "pg_restore"),
                "--no-owner",
                "--no-privileges",
                "--dbname",
                restored_dsn,
                str(dump),
            ],
            check=True,
            capture_output=True,
        )
        restored_credential = private(tmp_path / "restored.dsn", restored_dsn)
        checked = verify_restored_database(
            restored_credential,
            snapshot,
            value["database_snapshot"]["sha256"],
        )
        assert checked["restore_quarantined"] is True
        assert (
            restore_quarantine_plan(output / "backup-manifest.json", current)[
                "normal_process_start_allowed"
            ]
            is False
        )
    finally:
        drop(postgres, name)
