"""Offline custody and recovery-objective contract for a supplied pilot backup."""

import os
import re
import stat
from datetime import datetime
from pathlib import Path

from gpu_platform.entrypoints.deployment import _safe_path, _write_new
from gpu_platform.entrypoints.restore_database_audit import _validate_snapshot
from gpu_platform.entrypoints.restore_quarantine import (
    BACKUP_CONTRACT,
    _canonical,
    _file,
    _json,
    _normalize_backup,
    _sha,
)

SPEC_CONTRACT = "gpu-platform-pilot-backup-custody/v1"
BUNDLE_CONTRACT = "gpu-platform-pilot-backup-custody-bundle/v1"
OWNERS = (
    "managed_database_provider",
    "database_backup_operator",
    "external_artifact_custodian",
    "signing_key_custodian",
    "restore_operator",
)
OBJECTIVES = (
    "rpo_seconds",
    "rto_seconds",
    "backup_interval_seconds",
    "retention_seconds",
    "restore_drill_interval_seconds",
)
SAFE_OWNER = re.compile(r"[a-z][a-z0-9._-]{1,63}")
SHA256 = re.compile(r"[0-9a-f]{64}")


def _time(value, label):
    if not isinstance(value, str):
        raise ValueError(f"aware {label} timestamp required")
    try:
        result = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(f"aware {label} timestamp required") from None
    if result.utcoffset() is None:
        raise ValueError(f"aware {label} timestamp required")
    return result


def _private_regular(path: Path, label: str):
    path = _safe_path(path)
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or stat.S_IMODE(info.st_mode) != 0o600
        or info.st_nlink != 1
    ):
        raise ValueError(f"owner-private {label} required")
    return path


def _compile(spec: Path):
    _private_regular(spec, "backup custody specification")
    spec_path, spec_raw = _file(spec)
    value = _json(spec_raw)
    fields = {
        "contract",
        "responsibilities",
        "objectives",
        "recovery_point_at",
        "backup_completed_at",
        "database_snapshot",
        "backup_manifest",
    }
    if not isinstance(value, dict) or set(value) != fields or value["contract"] != SPEC_CONTRACT:
        raise ValueError("exact pilot backup custody specification required")
    owners = value["responsibilities"]
    if (
        not isinstance(owners, dict)
        or set(owners) != set(OWNERS)
        or any(
            not isinstance(item, str) or SAFE_OWNER.fullmatch(item) is None
            for item in owners.values()
        )
    ):
        raise ValueError("explicit safe backup responsibility owners required")
    objectives = value["objectives"]
    if not isinstance(objectives, dict) or set(objectives) != set(OBJECTIVES):
        raise ValueError("exact backup recovery objectives required")
    for name in OBJECTIVES:
        item = objectives[name]
        if isinstance(item, bool) or not isinstance(item, int) or not 1 <= item <= 10**12:
            raise ValueError("positive bounded backup recovery objective required")
    if objectives["backup_interval_seconds"] > objectives["rpo_seconds"]:
        raise ValueError("backup interval exceeds declared RPO")
    recovery = _time(value["recovery_point_at"], "recovery point")
    completed = _time(value["backup_completed_at"], "backup completion")
    elapsed = (completed - recovery).total_seconds()
    if not 0 <= elapsed <= objectives["rpo_seconds"]:
        raise ValueError("declared backup recovery point exceeds RPO")
    snapshot = value["database_snapshot"]
    if (
        not isinstance(snapshot, dict)
        or set(snapshot) != {"file", "sha256"}
        or not isinstance(snapshot["sha256"], str)
        or SHA256.fullmatch(snapshot["sha256"]) is None
    ):
        raise ValueError("exact database snapshot reference required")
    _private_regular(Path(snapshot["file"]), "database snapshot")
    snapshot_path, snapshot_raw = _file(Path(snapshot["file"]))
    if _sha(snapshot_raw) != snapshot["sha256"]:
        raise ValueError("database snapshot changed")
    snapshot_body = _validate_snapshot(_json(snapshot_raw))
    if (
        snapshot_body["integrity_blockers"]
        or snapshot_body["ledger"]["ledger_recomputed"] is not True
        or snapshot_body["credit"]["credit_recomputed"] is not True
        or snapshot_body["credit"]["balance_recomputed"] is not True
    ):
        raise ValueError("reconciled database snapshot required")
    backup = _normalize_backup(value["backup_manifest"])
    if (
        backup["contract"] != BACKUP_CONTRACT
        or backup["schema_version"] != snapshot_body["schema_version"]
    ):
        raise ValueError("database snapshot and backup schema differ")
    _private_regular(Path(backup["database"]["dump_file"]), "database dump")
    for name, reference in backup["artifacts"].items():
        _private_regular(Path(reference["file"]), name)
    summary = {
        "contract": SPEC_CONTRACT,
        "backup_id": backup["backup_id"],
        "deployment_id": backup["deployment_id"],
        "schema_version": backup["schema_version"],
        "responsibilities": dict(sorted(owners.items())),
        "objectives": dict(sorted(objectives.items())),
        "declared_recovery_lag_seconds": elapsed,
        "declared_rpo_within_target": True,
        "actual_rpo_validated": False,
        "actual_rto_validated": False,
        "managed_database_provider_contacted": False,
        "off_host_custody_validated": False,
        "database_dump_restored": False,
        "database_dump_matches_snapshot": False,
        "external_artifact_semantics_validated": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "gpu_physical_return_validated": False,
        "support_accepted": False,
    }
    return spec_path, spec_raw, snapshot_path, snapshot_raw, backup, summary


def backup_custody_plan(spec: Path):
    return _compile(spec)[-1]


def backup_custody_bundle(spec: Path, output: Path):
    output = _safe_path(output)
    spec_path, spec_raw, snapshot_path, snapshot_raw, backup, summary = _compile(spec)
    files = {
        "backup-manifest.json": _canonical(backup),
        "custody-plan.json": _canonical(summary),
    }
    manifest = {
        "contract": BUNDLE_CONTRACT,
        "backup_id": backup["backup_id"],
        "deployment_id": backup["deployment_id"],
        "source_spec_file": str(spec_path),
        "source_spec_sha256": _sha(spec_raw),
        "source_snapshot_file": str(snapshot_path),
        "source_snapshot_sha256": _sha(snapshot_raw),
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "restore_quarantined": True,
    }
    manifest_raw = _canonical(manifest)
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
    return {**summary, "bundle_sha256": _sha(manifest_raw)}


def verify_backup_custody_bundle(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("backup custody bundle SHA-256 required")
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or stat.S_IMODE(info.st_mode) != 0o700
        or {path.name for path in directory.iterdir()}
        != {"backup-manifest.json", "custody-plan.json", "bundle.json"}
    ):
        raise ValueError("exact owner-private backup custody bundle required")
    _private_regular(directory / "bundle.json", "backup custody manifest")
    manifest_path, manifest_raw = _file(directory / "bundle.json")
    if manifest_path.parent != directory or _sha(manifest_raw) != expected_sha256:
        raise ValueError("backup custody manifest changed")
    manifest = _json(manifest_raw)
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "source_spec_file",
        "source_spec_sha256",
        "source_snapshot_file",
        "source_snapshot_sha256",
        "files",
        "restore_quarantined",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest["contract"] != BUNDLE_CONTRACT
        or manifest["restore_quarantined"] is not True
        or not isinstance(manifest["files"], dict)
        or set(manifest["files"]) != {"backup-manifest.json", "custody-plan.json"}
    ):
        raise ValueError("invalid backup custody manifest")
    spec_path, spec_raw, snapshot_path, snapshot_raw, backup, summary = _compile(
        Path(manifest["source_spec_file"])
    )
    if (
        str(spec_path) != manifest["source_spec_file"]
        or _sha(spec_raw) != manifest["source_spec_sha256"]
        or str(snapshot_path) != manifest["source_snapshot_file"]
        or _sha(snapshot_raw) != manifest["source_snapshot_sha256"]
        or backup["backup_id"] != manifest["backup_id"]
        or backup["deployment_id"] != manifest["deployment_id"]
    ):
        raise ValueError("backup custody source changed")
    expected = {
        "backup-manifest.json": _canonical(backup),
        "custody-plan.json": _canonical(summary),
    }
    for name, raw in expected.items():
        _private_regular(directory / name, "backup custody file")
        _, actual = _file(directory / name)
        if _sha(actual) != manifest["files"][name] or actual != raw:
            raise ValueError("backup custody file changed")
    return {**summary, "bundle_sha256": expected_sha256, "files_verified": 3}
