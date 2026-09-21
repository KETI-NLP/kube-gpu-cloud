"""Combined external-anchor and restored-database reconciliation receipts."""

# ruff: noqa: F811

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.entrypoints.restore_database_audit import database_snapshot
from gpu_platform.entrypoints.restore_database_upgrade import (
    UPGRADE_SNAPSHOT_CONTRACT,
    historical_database_snapshot,
)
from gpu_platform.entrypoints.restore_quarantine import restore_quarantine_bundle
from gpu_platform.entrypoints.restore_reconciliation import (
    RECONCILIATION_CONTRACT,
    RISK_ACTIONS,
    restore_reconciliation_bundle,
    restore_reconciliation_process_gate,
    verify_restore_reconciliation_bundle,
)
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import managed  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_restore_database_audit import populate, private
from test_restore_database_upgrade import historical  # noqa: F401
from test_restore_quarantine import inputs
from test_serving_backends import registered  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


def setup(h, tmp_path, registered, obs, managed, *, external_drift=False):
    populate(h, registered, obs, managed)
    credential = private(tmp_path / "database.dsn", h.dsn)
    snapshot = tmp_path / "database-snapshot.json"
    snapshot_result = database_snapshot(credential, snapshot, require_populated_graph=True)
    backup, current, _, current_value = inputs(tmp_path / "external")
    if external_drift:
        current_value["anchors"]["access_credential_epoch"]["generation"] += 1
        current.write_text(json.dumps(current_value))
        current.chmod(0o600)
    quarantine_directory = tmp_path / "quarantine"
    quarantine = restore_quarantine_bundle(backup, current, quarantine_directory)
    return {
        "credential": credential,
        "snapshot": snapshot,
        "snapshot_sha256": snapshot_result["snapshot_sha256"],
        "quarantine_directory": quarantine_directory,
        "quarantine_sha256": quarantine["bundle_sha256"],
        "current": current,
    }


def arguments(source):
    return (
        source["quarantine_directory"],
        source["quarantine_sha256"],
        source["credential"],
        source["snapshot"],
        source["snapshot_sha256"],
    )


def test_bundle_combines_live_verification_and_keeps_every_risk_pending(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "reconciliation"
    created = restore_reconciliation_bundle(*arguments(source), output)
    assert created["contract"] == RECONCILIATION_CONTRACT
    assert created["declared_anchor_match"] is True
    assert created["database_snapshot_verified"] is True
    assert created["ledger_balance_recomputed"] is True
    assert created["pending_risk_count"] >= 6
    assert created["unresolved_blocker_count"] == created["pending_risk_count"]
    for field in (
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "credential_and_command_handling_validated",
        "database_backup_binding_semantics_validated",
        "external_evidence_semantics_validated",
        "support_accepted",
        "cluster_contacted",
        "database_changed",
        "host_changed",
    ):
        assert created[field] is False

    register = json.loads((output / "risk-register.json").read_text())
    assert register["pending_risk_count"] == len(register["items"])
    assert {item["risk"] for item in register["items"]} <= set(RISK_ACTIONS)
    assert all(item["state"] == "Pending" for item in register["items"])
    assert all(item["required_action"] == RISK_ACTIONS[item["risk"]] for item in register["items"])
    receipt = json.loads((output / "reconciliation-receipt.json").read_text())
    assert all(blocker.startswith("database-risk:") for blocker in receipt["unresolved_blockers"])

    verified = verify_restore_reconciliation_bundle(
        *arguments(source), output, created["bundle_sha256"]
    )
    assert verified["files_verified"] == 6
    assert verified["pending_risk_count"] == created["pending_risk_count"]


def test_external_drift_is_preserved_as_an_additional_blocker(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed, external_drift=True)
    output = tmp_path / "reconciliation"
    created = restore_reconciliation_bundle(*arguments(source), output)
    assert created["declared_anchor_match"] is False
    receipt = json.loads((output / "reconciliation-receipt.json").read_text())
    assert "external:newer-external-state:access_credential_epoch" in receipt["unresolved_blockers"]
    current = source["current"]
    current.write_bytes(current.read_bytes() + b"changed")
    current.chmod(0o600)
    with pytest.raises(ValueError, match="pinned restore input changed"):
        verify_restore_reconciliation_bundle(*arguments(source), output, created["bundle_sha256"])


def test_snapshot_database_and_receipt_tamper_fail_closed(h, tmp_path, registered, obs, managed):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "reconciliation"
    created = restore_reconciliation_bundle(*arguments(source), output)
    risk = output / "risk-register.json"
    original_risk = risk.read_bytes()
    risk.write_bytes(original_risk + b"changed")
    risk.chmod(0o600)
    with pytest.raises(ValueError, match="bundle file changed"):
        verify_restore_reconciliation_bundle(*arguments(source), output, created["bundle_sha256"])
    risk.write_bytes(original_risk)
    risk.chmod(0o600)
    with psycopg.connect(h.dsn) as connection:
        connection.execute(
            "INSERT INTO control.external_identities VALUES (%s,%s,%s,%s)",
            ("https://reconciliation-change.example", "subject", TENANT, ALICE),
        )
    with pytest.raises(ValueError, match="state differs"):
        verify_restore_reconciliation_bundle(*arguments(source), output, created["bundle_sha256"])


def test_empty_snapshot_is_not_accepted_as_a_restore_reconciliation_drill(h, tmp_path):
    credential = private(tmp_path / "database.dsn", h.dsn)
    snapshot = tmp_path / "database-snapshot.json"
    snapshot_result = database_snapshot(credential, snapshot)
    backup, current, _, _ = inputs(tmp_path / "external")
    quarantine_directory = tmp_path / "quarantine"
    quarantine = restore_quarantine_bundle(backup, current, quarantine_directory)
    with pytest.raises(ValueError, match="populated restore database snapshot"):
        restore_reconciliation_bundle(
            quarantine_directory,
            quarantine["bundle_sha256"],
            credential,
            snapshot,
            snapshot_result["snapshot_sha256"],
            tmp_path / "reconciliation",
        )


def test_historical_upgrade_snapshot_is_supported_without_manufacturing_state(historical, tmp_path):
    credential = private(tmp_path / "historical.dsn", historical.dsn)
    snapshot = tmp_path / "historical-snapshot.json"
    snapshot_result = historical_database_snapshot(credential, snapshot)
    migrate(historical.dsn)
    backup, current, _, _ = inputs(tmp_path / "external")
    quarantine_directory = tmp_path / "quarantine"
    quarantine = restore_quarantine_bundle(backup, current, quarantine_directory)
    output = tmp_path / "reconciliation"
    created = restore_reconciliation_bundle(
        quarantine_directory,
        quarantine["bundle_sha256"],
        credential,
        snapshot,
        snapshot_result["snapshot_sha256"],
        output,
    )
    assert created["database_snapshot_verified"] is True
    manifest = json.loads((output / "bundle.json").read_text())
    assert manifest["database_snapshot_contract"] == UPGRADE_SNAPSHOT_CONTRACT
    assert created["database_changed"] is False


def test_concurrent_creation_has_one_winner_and_process_gate_never_activates(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "reconciliation"

    def create(_):
        try:
            return restore_reconciliation_bundle(*arguments(source), output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(create, range(8)))
    winners = [result for result in results if result is not None]
    assert len(winners) == 1
    digest = winners[0]["bundle_sha256"]
    with pytest.raises(ValueError, match="reconciliation remains pending"):
        restore_reconciliation_process_gate(*arguments(source), output, digest, process="api")
    with pytest.raises(ValueError, match="runtime restore reconciliation"):
        restore_reconciliation_process_gate(*arguments(source), output, digest, process="migration")


def test_cli_redacts_paths_credentials_and_never_reports_activation(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "reconciliation"

    def command(name, *extra):
        common = (
            "--quarantine-directory",
            str(source["quarantine_directory"]),
            "--quarantine-sha256",
            source["quarantine_sha256"],
            "--database-credential",
            str(source["credential"]),
            "--database-snapshot",
            str(source["snapshot"]),
            "--database-snapshot-sha256",
            source["snapshot_sha256"],
        )
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform.entrypoints.deployment",
                name,
                *common,
                *extra,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )

    create = command("restore-reconciliation-bundle", "--output", str(output))
    assert create.returncode == 0, create.stderr
    digest = json.loads(create.stdout)["bundle_sha256"]
    verify = command(
        "verify-restore-reconciliation-bundle",
        "--directory",
        str(output),
        "--bundle-sha256",
        digest,
    )
    assert verify.returncode == 0, verify.stderr
    gate = command(
        "restore-reconciliation-process-gate",
        "--directory",
        str(output),
        "--bundle-sha256",
        digest,
        "--process",
        "worker",
    )
    assert gate.returncode != 0
    combined = (
        create.stdout + create.stderr + verify.stdout + verify.stderr + gate.stdout + gate.stderr
    )
    assert str(tmp_path) not in combined
    assert h.dsn not in combined
    assert '"normal_process_start_allowed": true' not in combined
    assert '"credential_and_command_handling_validated": true' not in combined
