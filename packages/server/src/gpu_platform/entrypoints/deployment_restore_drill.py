"""Fail-closed handoff from backup custody to read-only restore verification."""

import os
import stat
from pathlib import Path

from gpu_platform.entrypoints.deployment import _safe_path
from gpu_platform.entrypoints.deployment_backup import (
    _private_regular,
    verify_backup_custody_bundle,
)
from gpu_platform.entrypoints.restore_database_audit import (
    _validate_snapshot,
    verify_restored_database,
)
from gpu_platform.entrypoints.restore_quarantine import (
    SHA256,
    _canonical,
    _file,
    _json,
    _sha,
    verify_restore_quarantine_bundle,
)
from gpu_platform.entrypoints.restore_reconciliation import _write_bundle

CONTRACT = "gpu-platform-pilot-restore-drill-handoff/v1"
FILES = {"candidate-verification.json", "handoff-plan.json"}
FOLLOWUPS = (
    "actual-rpo-rto-not-validated",
    "current-authority-not-accepted",
    "dump-restore-provenance-unverified",
    "external-artifact-semantics-unverified",
    "operator-two-stage-approval-missing",
)


def _compile(
    custody_directory: Path,
    custody_sha256: str,
    quarantine_directory: Path,
    quarantine_sha256: str,
    candidate_credential: Path,
):
    custody_directory = _safe_path(custody_directory)
    quarantine_directory = _safe_path(quarantine_directory)
    candidate_credential = _private_regular(candidate_credential, "candidate database credential")
    credential_path, credential_raw = _file(candidate_credential)
    custody = verify_backup_custody_bundle(custody_directory, custody_sha256)
    quarantine = verify_restore_quarantine_bundle(quarantine_directory, quarantine_sha256)
    _, custody_manifest_raw = _file(custody_directory / "bundle.json")
    custody_manifest = _json(custody_manifest_raw)
    _, quarantine_manifest_raw = _file(quarantine_directory / "bundle.json")
    quarantine_manifest = _json(quarantine_manifest_raw)
    backup_path = custody_directory / "backup-manifest.json"
    _, backup_raw = _file(backup_path)
    if (
        quarantine_manifest["pinned_inputs"]["backup_manifest"]
        != {"path": str(backup_path), "sha256": _sha(backup_raw)}
        or custody["backup_id"] != quarantine["backup_id"]
        or custody["deployment_id"] != quarantine_manifest["deployment_id"]
    ):
        raise ValueError("custody and quarantine backup source differ")
    snapshot_path = Path(custody_manifest["source_snapshot_file"])
    snapshot_sha256 = custody_manifest["source_snapshot_sha256"]
    _, snapshot_raw = _file(snapshot_path)
    snapshot = _validate_snapshot(_json(snapshot_raw))
    candidate = verify_restored_database(credential_path, snapshot_path, snapshot_sha256)
    _, credential_after = _file(credential_path)
    if credential_raw != credential_after:
        raise ValueError("candidate database credential changed during verification")
    if candidate["database_state_sha256"] != snapshot["database_state_sha256"] or not all(
        candidate[name] is True
        for name in ("ledger_recomputed", "credit_recomputed", "balance_recomputed")
    ):
        raise ValueError("reconciled candidate database required")
    _, plan_raw = _file(quarantine_directory / "restore-plan.json")
    quarantine_plan = _json(plan_raw)
    unresolved = sorted(
        set(FOLLOWUPS)
        | {f"external-anchor:{name}" for name in quarantine_plan["blockers"]}
        | {f"database-risk:{name}" for name in snapshot["restored_risks"]["blockers"]}
    )
    summary = {
        "contract": CONTRACT,
        "backup_id": custody["backup_id"],
        "deployment_id": custody["deployment_id"],
        "schema_version": custody["schema_version"],
        "database_state_sha256": candidate["database_state_sha256"],
        "candidate_database_equals_snapshot": True,
        "candidate_database_read_only": True,
        "ledger_balance_recomputed": True,
        "declared_anchor_match": quarantine["declared_anchor_match"],
        "unresolved_blockers": unresolved,
        "database_dump_restored_provenance_validated": False,
        "external_artifact_semantics_validated": False,
        "current_authority_validated": False,
        "actual_rpo_validated": False,
        "actual_rto_validated": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "gpu_physical_return_validated": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "host_changed": False,
        "accounting_mutations": 0,
    }
    files = {
        "candidate-verification.json": _canonical(candidate),
        "handoff-plan.json": _canonical(summary),
    }
    manifest = {
        "contract": CONTRACT,
        "backup_id": custody["backup_id"],
        "deployment_id": custody["deployment_id"],
        "database_state_sha256": candidate["database_state_sha256"],
        "custody_directory": str(custody_directory),
        "custody_sha256": custody_sha256,
        "quarantine_directory": str(quarantine_directory),
        "quarantine_sha256": quarantine_sha256,
        "candidate_credential_file": str(credential_path),
        "candidate_credential_sha256": _sha(credential_raw),
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "restore_quarantined": True,
    }
    return summary, files, manifest


def restore_drill_handoff_plan(
    custody_directory: Path,
    custody_sha256: str,
    quarantine_directory: Path,
    quarantine_sha256: str,
    candidate_credential: Path,
):
    return _compile(
        custody_directory,
        custody_sha256,
        quarantine_directory,
        quarantine_sha256,
        candidate_credential,
    )[0]


def restore_drill_handoff_bundle(
    custody_directory: Path,
    custody_sha256: str,
    quarantine_directory: Path,
    quarantine_sha256: str,
    candidate_credential: Path,
    output: Path,
):
    summary, files, manifest = _compile(
        custody_directory,
        custody_sha256,
        quarantine_directory,
        quarantine_sha256,
        candidate_credential,
    )
    manifest_raw = _write_bundle(output, files, manifest)
    return {**summary, "bundle_sha256": _sha(manifest_raw)}


def verify_restore_drill_handoff_bundle(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("restore drill handoff SHA-256 required")
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or stat.S_IMODE(info.st_mode) != 0o700
        or {path.name for path in directory.iterdir()} != FILES | {"bundle.json"}
    ):
        raise ValueError("exact owner-private restore drill handoff required")
    _private_regular(directory / "bundle.json", "restore drill manifest")
    _, manifest_raw = _file(directory / "bundle.json")
    if _sha(manifest_raw) != expected_sha256:
        raise ValueError("restore drill handoff manifest changed")
    manifest = _json(manifest_raw)
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "database_state_sha256",
        "custody_directory",
        "custody_sha256",
        "quarantine_directory",
        "quarantine_sha256",
        "candidate_credential_file",
        "candidate_credential_sha256",
        "files",
        "restore_quarantined",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest["contract"] != CONTRACT
        or manifest["restore_quarantined"] is not True
        or not isinstance(manifest["files"], dict)
        or set(manifest["files"]) != FILES
    ):
        raise ValueError("invalid restore drill handoff manifest")
    credential = _private_regular(
        Path(manifest["candidate_credential_file"]), "candidate database credential"
    )
    _, credential_raw = _file(credential)
    if _sha(credential_raw) != manifest["candidate_credential_sha256"]:
        raise ValueError("candidate database credential changed")
    summary, expected_files, expected_manifest = _compile(
        Path(manifest["custody_directory"]),
        manifest["custody_sha256"],
        Path(manifest["quarantine_directory"]),
        manifest["quarantine_sha256"],
        credential,
    )
    if manifest != expected_manifest:
        raise ValueError("restore drill handoff source changed")
    for name, raw in expected_files.items():
        _private_regular(directory / name, "restore drill handoff file")
        _, actual = _file(directory / name)
        if actual != raw or _sha(actual) != manifest["files"][name]:
            raise ValueError("restore drill handoff file changed")
    return {**summary, "bundle_sha256": expected_sha256, "files_verified": 3}
