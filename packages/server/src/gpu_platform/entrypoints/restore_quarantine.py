"""Offline backup binding and fail-closed restore quarantine planning."""

import hashlib
import json
import os
import re
import stat
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment import _safe_path, _write_new
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION

BACKUP_CONTRACT = "gpu-platform-backup-manifest/v1"
CURRENT_CONTRACT = "gpu-platform-restore-current-state/v1"
PLAN_CONTRACT = "gpu-platform-restore-quarantine-plan/v1"
BUNDLE_CONTRACT = "gpu-platform-restore-quarantine-bundle/v1"
MAX_DOCUMENT = 8 * 1024 * 1024
MAX_ARTIFACT = 256 * 1024 * 1024
MAX_DATABASE = 1024**4
MAX_INTEGER = 10**18
SHA256 = re.compile(r"[0-9a-f]{64}")

ARTIFACTS = (
    "immutable_objects",
    "invocation_request_journal",
    "observation_archive",
    "policy_runtime_revisions",
    "revocation_tombstone_journal",
    "signing_key_references",
)
ANCHORS = (
    "access_credential_epoch",
    "cluster_credential_epoch",
    "cluster_dispatch_epoch",
    "invocation_request_head",
    "observation_source_head",
    "revocation_tombstone_head",
    "runtime_inventory_head",
    "serving_backend_epoch",
)
ISOLATION = {
    "api": "read-only",
    "issuer": "issuance-off",
    "worker": "dispatch-off",
}


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate restore JSON key")
            value[key] = item
        return value

    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        raise ValueError("invalid restore JSON") from None


def _file(path, maximum=MAX_DOCUMENT):
    path = _safe_path(path)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("restore input is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("non-writable regular restore input required")
        raw = os.read(descriptor, maximum + 1)
        if len(raw) > maximum:
            raise ValueError("restore input is too large")
        return path, raw
    finally:
        os.close(descriptor)


def _file_sha(path, maximum=MAX_DATABASE):
    path = _safe_path(path)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("restore input is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("non-writable regular restore input required")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    finally:
        os.close(descriptor)


def _uuid(value, name):
    try:
        if str(UUID(value)) != value:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError(f"canonical {name} UUID required") from None
    return value


def _digest(value, name):
    if not isinstance(value, str) or SHA256.fullmatch(value) is None:
        raise ValueError(f"canonical {name} SHA-256 required")
    return value


def _integer(value, name, *, minimum=0):
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value < minimum
        or value > MAX_INTEGER
    ):
        raise ValueError(f"bounded {name} integer required")
    return value


def _reference(value, name, *, maximum=MAX_ARTIFACT):
    fields = {"file", "sha256", "bytes"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError(f"exact {name} file reference required")
    path = _safe_path(Path(value["file"]))
    digest = _digest(value["sha256"], name)
    size = _integer(value["bytes"], f"{name} bytes", minimum=1)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("restore input is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or info.st_size > maximum
            or info.st_size != size
        ):
            raise ValueError(f"{name} file binding mismatch")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
    finally:
        os.close(descriptor)
    if actual != digest:
        raise ValueError(f"{name} file binding mismatch")
    return {"file": str(path), "sha256": digest, "bytes": size}


def _anchor(value, name, *, evidence):
    fields = {"generation", "digest"}
    if evidence:
        fields |= {"evidence_file", "evidence_sha256"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError(f"exact {name} anchor required")
    result = {
        "generation": _integer(value["generation"], f"{name} generation"),
        "digest": _digest(value["digest"], name),
    }
    if evidence:
        path, raw = _file(Path(value["evidence_file"]))
        digest = _digest(value["evidence_sha256"], f"{name} evidence")
        if _sha(raw) != digest:
            raise ValueError(f"{name} evidence hash mismatch")
        result.update({"evidence_file": str(path), "evidence_sha256": digest})
    return result


def _normalize_backup(value):
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "schema_version",
        "database",
        "artifacts",
        "anchors",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != BACKUP_CONTRACT
        or value.get("schema_version") != SCHEMA_VERSION
    ):
        raise ValueError("exact current-schema backup manifest required")
    database = value["database"]
    if not isinstance(database, dict) or set(database) != {
        "dump_file",
        "dump_sha256",
        "dump_bytes",
        "recovery_point",
    }:
        raise ValueError("exact database backup binding required")
    dump = _reference(
        {
            "file": database["dump_file"],
            "sha256": database["dump_sha256"],
            "bytes": database["dump_bytes"],
        },
        "database dump",
        maximum=MAX_DATABASE,
    )
    recovery_point = database["recovery_point"]
    if (
        not isinstance(recovery_point, str)
        or not recovery_point
        or len(recovery_point) > 256
        or any(character.isspace() for character in recovery_point)
    ):
        raise ValueError("canonical database recovery point required")
    artifacts = value["artifacts"]
    anchors = value["anchors"]
    if not isinstance(artifacts, dict) or set(artifacts) != set(ARTIFACTS):
        raise ValueError("exact external backup artifacts required")
    if not isinstance(anchors, dict) or set(anchors) != set(ANCHORS):
        raise ValueError("exact backup anchor snapshot required")
    return {
        "contract": BACKUP_CONTRACT,
        "backup_id": _uuid(value["backup_id"], "backup"),
        "deployment_id": _uuid(value["deployment_id"], "deployment"),
        "schema_version": SCHEMA_VERSION,
        "database": {
            "dump_file": dump["file"],
            "dump_sha256": dump["sha256"],
            "dump_bytes": dump["bytes"],
            "recovery_point": recovery_point,
        },
        "artifacts": {name: _reference(artifacts[name], name) for name in ARTIFACTS},
        "anchors": {name: _anchor(anchors[name], name, evidence=False) for name in ANCHORS},
    }


def _normalize_current(value):
    fields = {"contract", "deployment_id", "recovery_mode", "isolation", "anchors"}
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != CURRENT_CONTRACT
        or value.get("recovery_mode") is not True
        or value.get("isolation") != ISOLATION
    ):
        raise ValueError("exact isolated restore current state required")
    anchors = value["anchors"]
    if not isinstance(anchors, dict) or set(anchors) != set(ANCHORS):
        raise ValueError("exact current external anchors required")
    return {
        "contract": CURRENT_CONTRACT,
        "deployment_id": _uuid(value["deployment_id"], "deployment"),
        "recovery_mode": True,
        "isolation": dict(ISOLATION),
        "anchors": {name: _anchor(anchors[name], name, evidence=True) for name in ANCHORS},
    }


def _load_backup(path):
    path, raw = _file(path)
    return path, raw, _normalize_backup(_json(raw))


def _load_current(path):
    path, raw = _file(path)
    return path, raw, _normalize_current(_json(raw))


def _compile(backup, current):
    blockers = []
    if backup["deployment_id"] != current["deployment_id"]:
        blockers.append("deployment-id-mismatch")
    for name in ANCHORS:
        expected = backup["anchors"][name]
        observed = current["anchors"][name]
        if observed["generation"] < expected["generation"]:
            blockers.append(f"rollback:{name}")
        elif observed["generation"] > expected["generation"]:
            blockers.append(f"newer-external-state:{name}")
        elif observed["digest"] != expected["digest"]:
            blockers.append(f"same-generation-conflict:{name}")
    blockers = sorted(blockers)
    return {
        "contract": PLAN_CONTRACT,
        "backup_id": backup["backup_id"],
        "deployment_id": backup["deployment_id"],
        "schema_version": backup["schema_version"],
        "declared_anchor_match": not blockers,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "ledger_balance_recomputed": False,
        "evidence_semantics_validated": False,
        "support_accepted": False,
        "blockers": blockers,
        "required_manual_reconciliation": [
            "current-cluster-execution-owner-epoch-allocation",
            "credential-key-and-revocation-validity",
            "unresolved-invocation-and-issued-command",
            "ledger-open-interval-provisional-entry-and-balance",
            "unknown-holds-remain-unknown",
        ],
        "cluster_contacted": False,
        "database_restored": False,
        "host_changed": False,
    }


def restore_quarantine_plan(backup_path: Path, current_path: Path):
    _, _, backup = _load_backup(backup_path)
    _, _, current = _load_current(current_path)
    return _compile(backup, current)


def restore_quarantine_bundle(backup_path: Path, current_path: Path, output: Path):
    backup_path, backup_raw, backup = _load_backup(backup_path)
    current_path, current_raw, current = _load_current(current_path)
    plan = _compile(backup, current)
    files = {
        "backup-manifest.json": _canonical(backup),
        "current-state.json": _canonical(current),
        "restore-plan.json": _canonical(plan),
    }
    pinned = {
        "backup_manifest": {"path": str(backup_path), "sha256": _sha(backup_raw)},
        "current_state": {"path": str(current_path), "sha256": _sha(current_raw)},
        "database_dump": {
            "path": backup["database"]["dump_file"],
            "sha256": backup["database"]["dump_sha256"],
        },
    }
    pinned.update(
        {
            f"artifact:{name}": {
                "path": item["file"],
                "sha256": item["sha256"],
            }
            for name, item in backup["artifacts"].items()
        }
    )
    pinned.update(
        {
            f"current-anchor:{name}": {
                "path": item["evidence_file"],
                "sha256": item["evidence_sha256"],
            }
            for name, item in current["anchors"].items()
        }
    )
    manifest = {
        "contract": BUNDLE_CONTRACT,
        "backup_id": backup["backup_id"],
        "deployment_id": backup["deployment_id"],
        "schema_version": backup["schema_version"],
        "declared_anchor_match": plan["declared_anchor_match"],
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "evidence_semantics_validated": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "pinned_inputs": dict(sorted(pinned.items())),
        "cluster_contacted": False,
        "database_restored": False,
        "host_changed": False,
    }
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
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": _sha(manifest_raw),
        "backup_id": backup["backup_id"],
        "declared_anchor_match": plan["declared_anchor_match"],
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "evidence_semantics_validated": False,
        "support_accepted": False,
        "blocker_count": len(plan["blockers"]),
        "cluster_contacted": False,
        "database_restored": False,
        "host_changed": False,
    }


def verify_restore_quarantine_bundle(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected restore bundle SHA-256 required")
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or info.st_mode & 0o077
    ):
        raise ValueError("owner-private restore bundle directory required")
    manifest_path, manifest_raw = _file(directory / "bundle.json")
    if manifest_path.parent != directory or _sha(manifest_raw) != expected_sha256:
        raise ValueError("restore bundle manifest changed")
    manifest = _json(manifest_raw)
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "schema_version",
        "declared_anchor_match",
        "restore_quarantined",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "evidence_semantics_validated",
        "support_accepted",
        "files",
        "pinned_inputs",
        "cluster_contacted",
        "database_restored",
        "host_changed",
    }
    denied = (
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "evidence_semantics_validated",
        "support_accepted",
        "cluster_contacted",
        "database_restored",
        "host_changed",
    )
    expected_files = {"backup-manifest.json", "current-state.json", "restore-plan.json"}
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest.get("contract") != BUNDLE_CONTRACT
        or manifest.get("restore_quarantined") is not True
        or any(manifest.get(name) is not False for name in denied)
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != expected_files
        or not isinstance(manifest.get("pinned_inputs"), dict)
        or {path.name for path in directory.iterdir()} != expected_files | {"bundle.json"}
    ):
        raise ValueError("invalid restore bundle manifest")
    for name, digest in manifest["files"].items():
        _, raw = _file(directory / name)
        if _digest(digest, name) != _sha(raw):
            raise ValueError("restore bundle file changed")
    for item in manifest["pinned_inputs"].values():
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise ValueError("invalid pinned restore input")
        if _digest(item["sha256"], "pinned input") != _file_sha(Path(item["path"])):
            raise ValueError("pinned restore input changed")
    backup = _normalize_backup(_json(_file(directory / "backup-manifest.json")[1]))
    current = _normalize_current(_json(_file(directory / "current-state.json")[1]))
    plan = _json(_file(directory / "restore-plan.json")[1])
    expected_pins = {"backup_manifest", "current_state", "database_dump"}
    expected_pins |= {f"artifact:{name}" for name in ARTIFACTS}
    expected_pins |= {f"current-anchor:{name}" for name in ANCHORS}
    if set(manifest["pinned_inputs"]) != expected_pins:
        raise ValueError("exact pinned restore inputs required")
    _, source_backup_raw = _file(Path(manifest["pinned_inputs"]["backup_manifest"]["path"]))
    _, source_current_raw = _file(Path(manifest["pinned_inputs"]["current_state"]["path"]))
    if (
        _normalize_backup(_json(source_backup_raw)) != backup
        or _normalize_current(_json(source_current_raw)) != current
        or _compile(backup, current) != plan
    ):
        raise ValueError("restore bundle source binding changed")
    if (
        manifest["backup_id"] != backup["backup_id"]
        or manifest["deployment_id"] != backup["deployment_id"]
        or manifest["schema_version"] != backup["schema_version"]
        or manifest["declared_anchor_match"] != plan["declared_anchor_match"]
    ):
        raise ValueError("restore bundle binding changed")
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": expected_sha256,
        "backup_id": backup["backup_id"],
        "declared_anchor_match": plan["declared_anchor_match"],
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "evidence_semantics_validated": False,
        "support_accepted": False,
        "files_verified": len(manifest["files"]) + 1,
        "pinned_inputs_verified": len(manifest["pinned_inputs"]),
        "cluster_contacted": False,
        "database_restored": False,
        "host_changed": False,
    }


def restore_process_gate(directory: Path, expected_sha256: str, process: str):
    if process not in set(PROCESS_ROLES) - {"migration"}:
        raise ValueError("runtime restore process gate required")
    verify_restore_quarantine_bundle(directory, expected_sha256)
    raise ValueError("restored deployment remains quarantined")
