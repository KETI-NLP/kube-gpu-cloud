"""Immutable, non-activating restore reconciliation receipts."""

import os
import stat
from pathlib import Path

from gpu_platform.entrypoints.deployment import _safe_path, _write_new
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION
from gpu_platform.entrypoints.restore_database_audit import (
    SNAPSHOT_CONTRACT,
    verify_restored_database,
)
from gpu_platform.entrypoints.restore_database_audit import (
    _validate_snapshot as _validate_current_snapshot,
)
from gpu_platform.entrypoints.restore_database_upgrade import (
    TARGET_SCHEMA_VERSION,
    UPGRADE_SNAPSHOT_CONTRACT,
    verify_upgraded_database,
)
from gpu_platform.entrypoints.restore_database_upgrade import (
    _validate_snapshot as _validate_upgrade_snapshot,
)
from gpu_platform.entrypoints.restore_quarantine import (
    SHA256,
    _canonical,
    _digest,
    _file,
    _json,
    _sha,
    verify_restore_quarantine_bundle,
)

RECONCILIATION_CONTRACT = "gpu-platform-restore-reconciliation-bundle/v1"
RECEIPT_CONTRACT = "gpu-platform-restore-reconciliation-receipt/v1"
RISK_REGISTER_CONTRACT = "gpu-platform-restore-risk-register/v1"

RISK_ACTIONS = {
    "restored_access_credentials": "rotate-access-credential-epoch",
    "restored_invocation_credentials": "revoke-invocation-credentials",
    "restored_approved_access_leases": "revoke-or-reapprove-current-lease",
    "restored_pending_or_issued_commands": "reconcile-command-effect",
    "restored_unresolved_invocation_slots": "reconcile-invocation-termination",
    "restored_unknown_reservations": "retain-unknown-until-allocation-proof",
    "restored_unknown_credit_holds": "retain-unknown-until-accounting-proof",
    "restored_unknown_executions": "retain-unknown-until-runtime-proof",
}


def _database_snapshot(path: Path, expected_sha256: str):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected restore database snapshot SHA-256 required")
    _, raw = _file(path)
    if _sha(raw) != expected_sha256:
        raise ValueError("restore database snapshot changed")
    value = _json(raw)
    contract = value.get("contract") if isinstance(value, dict) else None
    if contract == SNAPSHOT_CONTRACT:
        value = _validate_current_snapshot(value)
        if value["populated_graph_required"] is not True:
            raise ValueError("populated restore database snapshot required")
    elif contract == UPGRADE_SNAPSHOT_CONTRACT:
        value = _validate_upgrade_snapshot(value)
    else:
        raise ValueError("supported restore database snapshot required")
    risks = value.get("restored_risks")
    if not isinstance(risks, dict) or set(risks) != {"counts", "blockers"}:
        raise ValueError("exact restored database risk inventory required")
    counts = risks["counts"]
    blockers = risks["blockers"]
    if (
        not isinstance(counts, dict)
        or set(counts) != set(RISK_ACTIONS)
        or any(
            isinstance(count, bool) or not isinstance(count, int) or count < 0
            for count in counts.values()
        )
        or blockers != sorted(name for name, count in counts.items() if count)
    ):
        raise ValueError("exact restored database risk inventory required")
    integrity = value.get("integrity_blockers")
    integrity_order = [
        "ledger-reconciliation-mismatch",
        "credit-reconciliation-mismatch",
    ]
    if not isinstance(integrity, list) or integrity != [
        item for item in integrity_order if item in integrity
    ]:
        raise ValueError("exact restored database integrity blockers required")
    return raw, value


def _verify_database(credential: Path, snapshot: Path, expected_sha256: str, contract: str):
    if contract == SNAPSHOT_CONTRACT:
        return verify_restored_database(credential, snapshot, expected_sha256)
    return verify_upgraded_database(credential, snapshot, expected_sha256)


def _sources(
    quarantine_directory: Path,
    quarantine_sha256: str,
    database_credential: Path,
    database_snapshot: Path,
    database_snapshot_sha256: str,
):
    quarantine = verify_restore_quarantine_bundle(quarantine_directory, quarantine_sha256)
    _, plan_raw = _file(_safe_path(quarantine_directory) / "restore-plan.json")
    plan = _json(plan_raw)
    snapshot_raw, snapshot = _database_snapshot(database_snapshot, database_snapshot_sha256)
    database = _verify_database(
        database_credential,
        database_snapshot,
        database_snapshot_sha256,
        snapshot["contract"],
    )
    if database.get("schema_version", database.get("target_schema_version")) != SCHEMA_VERSION:
        raise ValueError("restore database target schema changed")
    return quarantine, plan, snapshot_raw, snapshot, database


def _compile(quarantine, plan, snapshot, database):
    counts = snapshot["restored_risks"]["counts"]
    items = [
        {
            "risk": name,
            "count": counts[name],
            "required_action": RISK_ACTIONS[name],
            "state": "Pending",
            "handling_evidence_validated": False,
        }
        for name in sorted(RISK_ACTIONS)
        if counts[name]
    ]
    register = {
        "contract": RISK_REGISTER_CONTRACT,
        "database_snapshot_contract": snapshot["contract"],
        "database_state_sha256": snapshot["database_state_sha256"],
        "items": items,
        "pending_risk_count": len(items),
        "credential_and_command_handling_validated": False,
        "unknown_state_release_authorized": False,
    }
    external = [f"external:{item}" for item in plan["blockers"]]
    integrity = [f"database-integrity:{item}" for item in snapshot["integrity_blockers"]]
    risks = [f"database-risk:{item['risk']}" for item in items]
    blockers = sorted(external + integrity + risks)
    ledger_balance_recomputed = all(
        database.get(name) is True
        for name in ("ledger_recomputed", "credit_recomputed", "balance_recomputed")
    )
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "backup_id": quarantine["backup_id"],
        "deployment_id": plan["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "database_snapshot_contract": snapshot["contract"],
        "database_state_sha256": snapshot["database_state_sha256"],
        "declared_anchor_match": quarantine["declared_anchor_match"],
        "database_snapshot_verified": True,
        "ledger_balance_recomputed": ledger_balance_recomputed,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "credential_and_command_handling_validated": False,
        "database_backup_binding_semantics_validated": False,
        "external_evidence_semantics_validated": False,
        "support_accepted": False,
        "unresolved_blockers": blockers,
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }
    return register, receipt


def _write_bundle(output: Path, files, manifest):
    manifest_raw = _canonical(manifest)
    output = _safe_path(output)
    created = []
    directory_created = False
    try:
        output.mkdir(mode=0o700)
        directory_created = True
        for name, raw in sorted(files.items()):
            _write_new(output / name, raw, 0o600)
            created.append(output / name)
        _write_new(output / "bundle.json", manifest_raw, 0o600)
        created.append(output / "bundle.json")
        descriptor = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except Exception:
        if directory_created:
            for path in reversed(created):
                path.unlink(missing_ok=True)
            try:
                output.rmdir()
            except OSError:
                pass
        raise
    return manifest_raw


def restore_reconciliation_bundle(
    quarantine_directory: Path,
    quarantine_sha256: str,
    database_credential: Path,
    database_snapshot: Path,
    database_snapshot_sha256: str,
    output: Path,
):
    quarantine, plan, snapshot_raw, snapshot, database = _sources(
        quarantine_directory,
        quarantine_sha256,
        database_credential,
        database_snapshot,
        database_snapshot_sha256,
    )
    register, receipt = _compile(quarantine, plan, snapshot, database)
    files = {
        "database-snapshot.json": _canonical(snapshot),
        "database-verification.json": _canonical(database),
        "quarantine-verification.json": _canonical(quarantine),
        "reconciliation-receipt.json": _canonical(receipt),
        "risk-register.json": _canonical(register),
    }
    if files["database-snapshot.json"] != _canonical(_json(snapshot_raw)):
        raise ValueError("canonical restore database snapshot required")
    manifest = {
        "contract": RECONCILIATION_CONTRACT,
        "backup_id": quarantine["backup_id"],
        "deployment_id": plan["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "quarantine_bundle_sha256": quarantine_sha256,
        "database_snapshot_sha256": database_snapshot_sha256,
        "database_snapshot_contract": snapshot["contract"],
        "database_state_sha256": snapshot["database_state_sha256"],
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "credential_and_command_handling_validated": False,
        "database_backup_binding_semantics_validated": False,
        "external_evidence_semantics_validated": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }
    manifest_raw = _write_bundle(output, files, manifest)
    return {
        "contract": RECONCILIATION_CONTRACT,
        "bundle_sha256": _sha(manifest_raw),
        "backup_id": quarantine["backup_id"],
        "declared_anchor_match": quarantine["declared_anchor_match"],
        "database_snapshot_verified": True,
        "ledger_balance_recomputed": receipt["ledger_balance_recomputed"],
        "pending_risk_count": register["pending_risk_count"],
        "unresolved_blocker_count": len(receipt["unresolved_blockers"]),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "credential_and_command_handling_validated": False,
        "database_backup_binding_semantics_validated": False,
        "external_evidence_semantics_validated": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }


def verify_restore_reconciliation_bundle(
    quarantine_directory: Path,
    quarantine_sha256: str,
    database_credential: Path,
    database_snapshot: Path,
    database_snapshot_sha256: str,
    directory: Path,
    expected_sha256: str,
):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected reconciliation bundle SHA-256 required")
    directory = _safe_path(directory)
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or info.st_mode & 0o077
    ):
        raise ValueError("owner-private reconciliation bundle directory required")
    _, manifest_raw = _file(directory / "bundle.json")
    if _sha(manifest_raw) != expected_sha256:
        raise ValueError("reconciliation bundle manifest changed")
    manifest = _json(manifest_raw)
    files = {
        "database-snapshot.json",
        "database-verification.json",
        "quarantine-verification.json",
        "reconciliation-receipt.json",
        "risk-register.json",
    }
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "schema_version",
        "quarantine_bundle_sha256",
        "database_snapshot_sha256",
        "database_snapshot_contract",
        "database_state_sha256",
        "restore_quarantined",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "credential_and_command_handling_validated",
        "database_backup_binding_semantics_validated",
        "external_evidence_semantics_validated",
        "support_accepted",
        "files",
        "cluster_contacted",
        "database_changed",
        "host_changed",
    }
    denied = {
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
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest.get("contract") != RECONCILIATION_CONTRACT
        or manifest.get("schema_version") != TARGET_SCHEMA_VERSION
        or manifest.get("restore_quarantined") is not True
        or any(manifest.get(name) is not False for name in denied)
        or manifest.get("quarantine_bundle_sha256") != quarantine_sha256
        or manifest.get("database_snapshot_sha256") != database_snapshot_sha256
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != files
        or {path.name for path in directory.iterdir()} != files | {"bundle.json"}
    ):
        raise ValueError("invalid reconciliation bundle manifest")
    actual_files = {}
    for name in sorted(files):
        _, raw = _file(directory / name)
        if _digest(manifest["files"][name], name) != _sha(raw):
            raise ValueError("reconciliation bundle file changed")
        actual_files[name] = raw
    quarantine, plan, _, snapshot, database = _sources(
        quarantine_directory,
        quarantine_sha256,
        database_credential,
        database_snapshot,
        database_snapshot_sha256,
    )
    register, receipt = _compile(quarantine, plan, snapshot, database)
    expected_files = {
        "database-snapshot.json": _canonical(snapshot),
        "database-verification.json": _canonical(database),
        "quarantine-verification.json": _canonical(quarantine),
        "reconciliation-receipt.json": _canonical(receipt),
        "risk-register.json": _canonical(register),
    }
    if actual_files != expected_files:
        raise ValueError("reconciliation bundle source binding changed")
    if (
        manifest["backup_id"] != quarantine["backup_id"]
        or manifest["deployment_id"] != plan["deployment_id"]
        or manifest["database_snapshot_contract"] != snapshot["contract"]
        or manifest["database_state_sha256"] != snapshot["database_state_sha256"]
    ):
        raise ValueError("reconciliation bundle binding changed")
    return {
        "contract": RECONCILIATION_CONTRACT,
        "bundle_sha256": expected_sha256,
        "backup_id": quarantine["backup_id"],
        "declared_anchor_match": quarantine["declared_anchor_match"],
        "database_snapshot_verified": True,
        "ledger_balance_recomputed": receipt["ledger_balance_recomputed"],
        "pending_risk_count": register["pending_risk_count"],
        "unresolved_blocker_count": len(receipt["unresolved_blockers"]),
        "files_verified": len(files) + 1,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "credential_and_command_handling_validated": False,
        "database_backup_binding_semantics_validated": False,
        "external_evidence_semantics_validated": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }


def restore_reconciliation_process_gate(*args, process: str):
    if process not in set(PROCESS_ROLES) - {"migration"}:
        raise ValueError("runtime restore reconciliation process gate required")
    verify_restore_reconciliation_bundle(*args)
    raise ValueError("restore reconciliation remains pending")
