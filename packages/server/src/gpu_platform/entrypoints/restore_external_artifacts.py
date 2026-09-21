"""Verify staged external restore artifacts without replay or activation."""

from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION, _private_bytes
from gpu_platform.entrypoints.restore_disposition import _private_directory, _write_bundle
from gpu_platform.entrypoints.restore_execution_observation import (
    BUNDLE_CONTRACT as OBSERVATION_BUNDLE_CONTRACT,
)
from gpu_platform.entrypoints.restore_execution_observation import (
    verify_restore_execution_observation_bundle,
)
from gpu_platform.entrypoints.restore_quarantine import (
    ANCHORS,
    ARTIFACTS,
    MAX_DOCUMENT,
    SHA256,
    _canonical,
    _digest,
    _file,
    _json,
    _reference,
    _sha,
)

CATALOG_CONTRACT = "gpu-platform-external-artifact-restore-catalog/v1"
RECEIPT_CONTRACT = "gpu-platform-external-artifact-restore-receipt/v1"
BUNDLE_CONTRACT = "gpu-platform-external-artifact-restore-bundle/v1"

ANCHOR_BINDINGS = {
    "immutable_objects": (),
    "invocation_request_journal": ("invocation_request_head",),
    "observation_archive": ("observation_source_head",),
    "policy_runtime_revisions": (
        "cluster_dispatch_epoch",
        "runtime_inventory_head",
        "serving_backend_epoch",
    ),
    "revocation_tombstone_journal": ("revocation_tombstone_head",),
    "signing_key_references": (
        "access_credential_epoch",
        "cluster_credential_epoch",
    ),
}


def _uuid(value, label):
    try:
        if str(UUID(value)) != value:
            raise ValueError
    except (TypeError, ValueError, AttributeError):
        raise ValueError(f"canonical {label} UUID required") from None
    return value


def _timestamp(value, label):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"aware {label} timestamp required") from None
    if parsed.tzinfo is None or parsed > datetime.now(UTC):
        raise ValueError(f"current aware {label} timestamp required")
    return parsed


def _quarantine_sources(directory: Path):
    directory = _private_directory(directory, "restore quarantine bundle")
    _, backup_raw = _file(directory / "backup-manifest.json")
    _, current_raw = _file(directory / "current-state.json")
    backup = _json(backup_raw)
    current = _json(current_raw)
    if (
        not isinstance(backup, dict)
        or set(backup.get("artifacts", {})) != set(ARTIFACTS)
        or not isinstance(current, dict)
        or set(current.get("anchors", {})) != set(ANCHORS)
    ):
        raise ValueError("invalid external artifact restore source")
    return backup, current


def _observation_source(directory: Path, expected_sha256: str):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected restore observation bundle SHA-256 required")
    directory = _private_directory(directory, "restore observation bundle")
    _, raw = _file(directory / "bundle.json")
    value = _json(raw)
    if (
        _sha(raw) != expected_sha256
        or not isinstance(value, dict)
        or value.get("contract") != OBSERVATION_BUNDLE_CONTRACT
        or value.get("restore_quarantined") is not True
        or value.get("normal_process_start_allowed") is not False
    ):
        raise ValueError("invalid restore observation source bundle")
    return value


def _catalog(path: Path, expected_sha256: str, backup, current):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected restored artifact catalog SHA-256 required")
    raw = _private_bytes(path, MAX_DOCUMENT)
    if _sha(raw) != expected_sha256:
        raise ValueError("restored artifact catalog changed")
    value = _json(raw)
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "restoration_id",
        "staged_at",
        "items",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != CATALOG_CONTRACT
        or value.get("backup_id") != backup["backup_id"]
        or value.get("deployment_id") != backup["deployment_id"]
        or not isinstance(value.get("items"), dict)
        or set(value["items"]) != set(ARTIFACTS)
        or _canonical(value) != raw
    ):
        raise ValueError("exact restored artifact catalog required")
    _uuid(value["restoration_id"], "artifact restoration")
    _timestamp(value["staged_at"], "artifact staging")

    original_identities = set()
    for name in ARTIFACTS:
        info = Path(backup["artifacts"][name]["file"]).stat(follow_symlinks=False)
        original_identities.add((info.st_dev, info.st_ino))
    restored_identities = set()
    normalized = {}
    for name in ARTIFACTS:
        restored = _reference(value["items"][name], f"restored {name}")
        original = backup["artifacts"][name]
        if restored["sha256"] != original["sha256"] or restored["bytes"] != original["bytes"]:
            raise ValueError(f"restored {name} does not match backup artifact")
        original_path = Path(original["file"])
        restored_path = Path(restored["file"])
        if original_path == restored_path:
            raise ValueError(f"independent staged copy required for {name}")
        _private_directory(restored_path.parent, "restored artifact staging")
        restored_info = restored_path.stat(follow_symlinks=False)
        restored_identity = (restored_info.st_dev, restored_info.st_ino)
        if (
            restored_info.st_mode & 0o077
            or restored_identity in original_identities
            or restored_identity in restored_identities
        ):
            raise ValueError(f"independent staged copy required for {name}")
        restored_identities.add(restored_identity)
        normalized[name] = restored

    anchors = {
        name: {
            "generation": current["anchors"][name]["generation"],
            "digest": current["anchors"][name]["digest"],
        }
        for name in ANCHORS
    }
    return raw, value, normalized, anchors


def _compile(
    disposition_args,
    disposition_directory,
    disposition_sha256,
    observation_directory,
    observation_sha256,
    observation_bundle_directory,
    observation_bundle_sha256,
    restored_catalog,
    restored_catalog_sha256,
):
    verified = verify_restore_execution_observation_bundle(
        *disposition_args,
        disposition_directory=disposition_directory,
        disposition_sha256=disposition_sha256,
        observation_directory=observation_directory,
        observation_sha256=observation_sha256,
        directory=observation_bundle_directory,
        expected_sha256=observation_bundle_sha256,
    )
    observation = _observation_source(observation_bundle_directory, observation_bundle_sha256)
    quarantine_directory = disposition_args[0]
    backup, current = _quarantine_sources(quarantine_directory)
    if (
        verified["bundle_sha256"] != observation_bundle_sha256
        or observation.get("backup_id") != backup["backup_id"]
        or observation.get("deployment_id") != backup["deployment_id"]
    ):
        raise ValueError("external artifact restore lineage changed")
    catalog_raw, catalog, restored, anchors = _catalog(
        restored_catalog, restored_catalog_sha256, backup, current
    )
    items = {
        name: {
            "backup_sha256": backup["artifacts"][name]["sha256"],
            "restored_sha256": restored[name]["sha256"],
            "bytes": restored[name]["bytes"],
            "state": "StagedArchive",
            "replay_allowed": False,
            "activation_allowed": False,
            "current_anchor_bindings": {
                anchor: anchors[anchor] for anchor in ANCHOR_BINDINGS[name]
            },
        }
        for name in ARTIFACTS
    }
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "backup_id": backup["backup_id"],
        "deployment_id": backup["deployment_id"],
        "restoration_id": catalog["restoration_id"],
        "staged_at": catalog["staged_at"],
        "observation_bundle_sha256": observation_bundle_sha256,
        "catalog_sha256": restored_catalog_sha256,
        "items": items,
        "current_anchors": anchors,
        "external_artifact_staging_bytes_verified": True,
        "current_anchor_evidence_reverified": True,
        "signing_key_reference_only": True,
        "journal_replay_allowed": False,
        "external_artifact_activation_allowed": False,
        "external_artifact_restore_independently_observed": False,
        "external_evidence_semantics_validated": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }
    return catalog_raw, restored, receipt


def restore_external_artifact_bundle(
    *disposition_args,
    disposition_directory: Path,
    disposition_sha256: str,
    observation_directory: Path,
    observation_sha256: str,
    observation_bundle_directory: Path,
    observation_bundle_sha256: str,
    restored_catalog: Path,
    restored_catalog_sha256: str,
    output: Path,
):
    catalog_raw, restored, receipt = _compile(
        disposition_args,
        disposition_directory,
        disposition_sha256,
        observation_directory,
        observation_sha256,
        observation_bundle_directory,
        observation_bundle_sha256,
        restored_catalog,
        restored_catalog_sha256,
    )
    files = {
        "restored-artifact-catalog.json": catalog_raw,
        "external-artifact-receipt.json": _canonical(receipt),
    }
    manifest = {
        "contract": BUNDLE_CONTRACT,
        "backup_id": receipt["backup_id"],
        "deployment_id": receipt["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "observation_bundle_sha256": observation_bundle_sha256,
        "catalog_sha256": restored_catalog_sha256,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "external_artifact_activation_allowed": False,
        "external_evidence_semantics_validated": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "pinned_restored_artifacts": {
            name: {
                "path": restored[name]["file"],
                "sha256": restored[name]["sha256"],
                "bytes": restored[name]["bytes"],
            }
            for name in ARTIFACTS
        },
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }
    manifest_raw = _write_bundle(output, files, manifest)
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": _sha(manifest_raw),
        "artifact_count": len(ARTIFACTS),
        "external_artifact_staging_bytes_verified": True,
        "external_artifact_restore_independently_observed": False,
        "external_evidence_semantics_validated": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "external_artifact_activation_allowed": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }


def verify_restore_external_artifact_bundle(
    *disposition_args,
    disposition_directory: Path,
    disposition_sha256: str,
    observation_directory: Path,
    observation_sha256: str,
    observation_bundle_directory: Path,
    observation_bundle_sha256: str,
    restored_catalog: Path,
    restored_catalog_sha256: str,
    directory: Path,
    expected_sha256: str,
):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected external artifact restore bundle SHA-256 required")
    directory = _private_directory(directory, "external artifact restore bundle")
    _, manifest_raw = _file(directory / "bundle.json")
    if _sha(manifest_raw) != expected_sha256:
        raise ValueError("external artifact restore bundle manifest changed")
    manifest = _json(manifest_raw)
    file_names = {"restored-artifact-catalog.json", "external-artifact-receipt.json"}
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "schema_version",
        "observation_bundle_sha256",
        "catalog_sha256",
        "restore_quarantined",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "external_artifact_activation_allowed",
        "external_evidence_semantics_validated",
        "support_accepted",
        "files",
        "pinned_restored_artifacts",
        "cluster_contacted",
        "database_changed",
        "host_changed",
    }
    denied = (
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "external_artifact_activation_allowed",
        "external_evidence_semantics_validated",
        "support_accepted",
        "cluster_contacted",
        "database_changed",
        "host_changed",
    )
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest.get("contract") != BUNDLE_CONTRACT
        or manifest.get("schema_version") != SCHEMA_VERSION
        or manifest.get("observation_bundle_sha256") != observation_bundle_sha256
        or manifest.get("catalog_sha256") != restored_catalog_sha256
        or manifest.get("restore_quarantined") is not True
        or any(manifest.get(name) is not False for name in denied)
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != file_names
        or not isinstance(manifest.get("pinned_restored_artifacts"), dict)
        or set(manifest["pinned_restored_artifacts"]) != set(ARTIFACTS)
        or {path.name for path in directory.iterdir()} != {"bundle.json", *file_names}
    ):
        raise ValueError("invalid external artifact restore bundle")
    actual = {}
    for name in file_names:
        _, raw = _file(directory / name)
        if _digest(manifest["files"][name], name) != _sha(raw):
            raise ValueError("external artifact restore bundle file changed")
        actual[name] = raw

    catalog_raw, restored, receipt = _compile(
        disposition_args,
        disposition_directory,
        disposition_sha256,
        observation_directory,
        observation_sha256,
        observation_bundle_directory,
        observation_bundle_sha256,
        restored_catalog,
        restored_catalog_sha256,
    )
    expected = {
        "restored-artifact-catalog.json": catalog_raw,
        "external-artifact-receipt.json": _canonical(receipt),
    }
    expected_manifest = {
        "contract": BUNDLE_CONTRACT,
        "backup_id": receipt["backup_id"],
        "deployment_id": receipt["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "observation_bundle_sha256": observation_bundle_sha256,
        "catalog_sha256": restored_catalog_sha256,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "external_artifact_activation_allowed": False,
        "external_evidence_semantics_validated": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(expected.items())},
        "pinned_restored_artifacts": {
            name: {
                "path": restored[name]["file"],
                "sha256": restored[name]["sha256"],
                "bytes": restored[name]["bytes"],
            }
            for name in ARTIFACTS
        },
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }
    if actual != expected or manifest != expected_manifest:
        raise ValueError("external artifact restore source binding changed")
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": expected_sha256,
        "files_verified": len(file_names) + 1,
        "pinned_restored_artifacts_verified": len(restored),
        "external_artifact_staging_bytes_verified": True,
        "external_artifact_restore_independently_observed": False,
        "external_evidence_semantics_validated": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "external_artifact_activation_allowed": False,
        "support_accepted": False,
    }


def restore_external_artifact_process_gate(
    *disposition_args,
    disposition_directory: Path,
    disposition_sha256: str,
    observation_directory: Path,
    observation_sha256: str,
    observation_bundle_directory: Path,
    observation_bundle_sha256: str,
    restored_catalog: Path,
    restored_catalog_sha256: str,
    process: str,
    directory: Path,
    expected_sha256: str,
):
    if process not in set(PROCESS_ROLES) - {"migration"}:
        raise ValueError("runtime external artifact restore process gate required")
    verify_restore_external_artifact_bundle(
        *disposition_args,
        disposition_directory=disposition_directory,
        disposition_sha256=disposition_sha256,
        observation_directory=observation_directory,
        observation_sha256=observation_sha256,
        observation_bundle_directory=observation_bundle_directory,
        observation_bundle_sha256=observation_bundle_sha256,
        restored_catalog=restored_catalog,
        restored_catalog_sha256=restored_catalog_sha256,
        directory=directory,
        expected_sha256=expected_sha256,
    )
    raise ValueError("external artifact restore remains quarantined")
