"""Read-only handoff tests; fixture equality is not dump provenance or activation."""

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.entrypoints.deployment_backup import backup_custody_bundle
from gpu_platform.entrypoints.deployment_restore_drill import (
    restore_drill_handoff_bundle,
    restore_drill_handoff_plan,
    verify_restore_drill_handoff_bundle,
)
from gpu_platform.entrypoints.restore_quarantine import restore_quarantine_bundle
from psycopg import sql
from test_pilot_backup_custody import fixture as custody_fixture
from test_pilot_backup_custody import private, rewrite
from test_restore_database_audit import drop, pg_bin


def chain(tmp_path, h):
    spec, value, _, current, snapshot, credential = custody_fixture(tmp_path, h)
    custody_directory = tmp_path / "custody-bundle"
    custody = backup_custody_bundle(spec, custody_directory)
    quarantine_directory = tmp_path / "quarantine-bundle"
    quarantine = restore_quarantine_bundle(
        custody_directory / "backup-manifest.json", current, quarantine_directory
    )
    inputs = (
        custody_directory,
        custody["bundle_sha256"],
        quarantine_directory,
        quarantine["bundle_sha256"],
        credential,
    )
    return inputs, spec, value, current, snapshot


def test_handoff_keeps_source_database_equivalence_separate_from_dump_provenance(tmp_path, h):
    inputs, _, _, _, _ = chain(tmp_path, h)
    plan = restore_drill_handoff_plan(*inputs)
    assert plan["candidate_database_equals_snapshot"] is True
    assert plan["candidate_database_read_only"] is True
    assert plan["ledger_balance_recomputed"] is True
    assert plan["declared_anchor_match"] is True
    assert plan["database_dump_restored_provenance_validated"] is False
    assert plan["current_authority_validated"] is False
    assert plan["actual_rpo_validated"] is False
    assert plan["actual_rto_validated"] is False
    assert plan["unknown_state_release_authorized"] is False
    assert plan["gpu_physical_return_validated"] is False
    assert plan["normal_process_start_allowed"] is False
    assert plan["accounting_mutations"] == 0
    assert "dump-restore-provenance-unverified" in plan["unresolved_blockers"]
    output = tmp_path / "handoff"
    created = restore_drill_handoff_bundle(*inputs, output)
    verified = verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])
    assert verified["files_verified"] == 3
    assert verified["candidate_database_equals_snapshot"] is True
    assert {path.name for path in output.iterdir()} == {
        "candidate-verification.json",
        "handoff-plan.json",
        "bundle.json",
    }
    assert output.stat().st_mode & 0o777 == 0o700
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in output.iterdir())
    assert h.dsn not in "".join(path.read_text() for path in output.iterdir())


def test_custody_and_quarantine_must_share_exact_backup_source(tmp_path, h):
    inputs, spec, _, _, _ = chain(tmp_path / "first", h)
    same_backup_different_path = tmp_path / "same-backup-different-path"
    second_copy = backup_custody_bundle(spec, same_backup_different_path)
    with pytest.raises(ValueError, match="backup source differ"):
        restore_drill_handoff_plan(
            same_backup_different_path,
            second_copy["bundle_sha256"],
            inputs[2],
            inputs[3],
            inputs[4],
        )
    other, _, _, _, _ = chain(tmp_path / "second", h)
    with pytest.raises(ValueError, match="backup source differ"):
        restore_drill_handoff_plan(other[0], other[1], inputs[2], inputs[3], inputs[4])


def test_current_anchor_and_source_artifact_drift_fail_reverification(tmp_path, h):
    inputs, _, value, current, _ = chain(tmp_path, h)
    output = tmp_path / "handoff"
    created = restore_drill_handoff_bundle(*inputs, output)
    artifact = Path(value["backup_manifest"]["artifacts"]["observation_archive"]["file"])
    private(artifact, artifact.read_bytes() + b"tamper")
    with pytest.raises(ValueError):
        verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])

    inputs, _, _, current, _ = chain(tmp_path / "second", h)
    output = tmp_path / "second-handoff"
    created = restore_drill_handoff_bundle(*inputs, output)
    current_value = json.loads(current.read_text())
    anchor = Path(current_value["anchors"]["runtime_inventory_head"]["evidence_file"])
    private(anchor, anchor.read_bytes() + b"tamper")
    with pytest.raises(ValueError):
        verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])


def test_candidate_state_or_credential_drift_fails_after_bundle(tmp_path, h, submit):
    inputs, _, _, _, _ = chain(tmp_path, h)
    output = tmp_path / "handoff"
    created = restore_drill_handoff_bundle(*inputs, output)
    private(inputs[4], inputs[4].read_bytes() + b"\n")
    with pytest.raises(ValueError, match="credential changed"):
        verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])
    private(inputs[4], h.dsn)
    assert submit().status_code == 202
    with pytest.raises(ValueError, match="state differs"):
        verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])


def test_anchor_conflict_remains_blocked_even_when_candidate_matches(tmp_path, h):
    spec, value, _, current, _, credential = custody_fixture(tmp_path, h)
    current_value = json.loads(current.read_text())
    current_value["anchors"]["serving_backend_epoch"]["generation"] += 1
    rewrite(current, current_value)
    custody_directory = tmp_path / "custody-bundle"
    custody = backup_custody_bundle(spec, custody_directory)
    quarantine_directory = tmp_path / "quarantine-bundle"
    quarantine = restore_quarantine_bundle(
        custody_directory / "backup-manifest.json", current, quarantine_directory
    )
    plan = restore_drill_handoff_plan(
        custody_directory,
        custody["bundle_sha256"],
        quarantine_directory,
        quarantine["bundle_sha256"],
        credential,
    )
    assert plan["declared_anchor_match"] is False
    assert (
        "external-anchor:newer-external-state:serving_backend_epoch" in plan["unresolved_blockers"]
    )
    assert plan["normal_process_start_allowed"] is False


def test_output_tamper_relaxed_mode_and_interrupted_output_fail_closed(tmp_path, h):
    inputs, _, _, _, _ = chain(tmp_path, h)
    output = tmp_path / "handoff"
    created = restore_drill_handoff_bundle(*inputs, output)
    file = output / "handoff-plan.json"
    private(file, file.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="file changed"):
        verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])
    file.chmod(0o644)
    with pytest.raises(ValueError, match="owner-private"):
        verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])
    incomplete = tmp_path / "interrupted"
    incomplete.mkdir(mode=0o700)
    private(incomplete / "handoff-plan.json", b"{}")
    with pytest.raises(ValueError, match="exact owner-private"):
        verify_restore_drill_handoff_bundle(incomplete, "0" * 64)
    with pytest.raises(FileExistsError):
        restore_drill_handoff_bundle(*inputs, incomplete)
    assert (incomplete / "handoff-plan.json").read_bytes() == b"{}"


def test_eight_writers_one_winner_and_cli_redaction(tmp_path, h):
    inputs, _, _, _, _ = chain(tmp_path, h)
    output = tmp_path / "race"

    def attempt(_):
        try:
            return restore_drill_handoff_bundle(*inputs, output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(attempt, range(8)))
    assert len([value for value in values if value is not None]) == 1
    cli_args = [
        "--custody-directory",
        str(inputs[0]),
        "--custody-sha256",
        inputs[1],
        "--quarantine-directory",
        str(inputs[2]),
        "--quarantine-sha256",
        inputs[3],
        "--candidate-credential",
        str(inputs[4]),
    ]
    command = [sys.executable, "-m", "gpu_platform.entrypoints.deployment"]
    plan = subprocess.run(
        command + ["restore-drill-handoff-plan", *cli_args],
        capture_output=True,
        text=True,
        check=False,
    )
    assert plan.returncode == 0, plan.stderr
    cli_output = tmp_path / "cli-handoff"
    bundled = subprocess.run(
        command + ["restore-drill-handoff-bundle", *cli_args, "--output", str(cli_output)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bundled.returncode == 0, bundled.stderr
    digest = json.loads(bundled.stdout)["bundle_sha256"]
    verified = subprocess.run(
        command
        + [
            "verify-restore-drill-handoff-bundle",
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
    stdout = plan.stdout + bundled.stdout + verified.stdout
    assert str(inputs[4]) not in stdout and h.dsn not in stdout


def test_same_custom_dump_restored_to_new_tmp_database_remains_non_authorizing(
    tmp_path, h, postgres
):
    spec, value, _, current, _, _ = custody_fixture(tmp_path, h)
    dump = Path(value["backup_manifest"]["database"]["dump_file"])
    subprocess.run(
        [str(pg_bin() / "pg_dump"), "--format=custom", "--file", str(dump), h.dsn],
        check=True,
        capture_output=True,
    )
    dump.chmod(0o600)
    value["backup_manifest"]["database"]["dump_sha256"] = hashlib.sha256(
        dump.read_bytes()
    ).hexdigest()
    value["backup_manifest"]["database"]["dump_bytes"] = dump.stat().st_size
    rewrite(spec, value)
    custody_directory = tmp_path / "custody-bundle"
    custody = backup_custody_bundle(spec, custody_directory)
    quarantine_directory = tmp_path / "quarantine-bundle"
    quarantine = restore_quarantine_bundle(
        custody_directory / "backup-manifest.json", current, quarantine_directory
    )
    name = "restore_handoff_" + uuid4().hex[:12]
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
        credential = private(tmp_path / "restored.dsn", restored_dsn)
        inputs = (
            custody_directory,
            custody["bundle_sha256"],
            quarantine_directory,
            quarantine["bundle_sha256"],
            credential,
        )
        output = tmp_path / "handoff"
        created = restore_drill_handoff_bundle(*inputs, output)
        verified = verify_restore_drill_handoff_bundle(output, created["bundle_sha256"])
        assert verified["candidate_database_equals_snapshot"] is True
        assert verified["database_dump_restored_provenance_validated"] is False
        assert verified["normal_process_start_allowed"] is False
        assert verified["unknown_state_release_authorized"] is False
    finally:
        drop(postgres, name)
