"""Compile and verify bounded pilot journald evidence without changing a host."""

import json
import os
import re
import stat
from datetime import datetime
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment import (
    SERVICE_COMMANDS,
    _bundle_bytes,
    _safe_path,
    _write_new,
    verify_service_bundle,
)
from gpu_platform.entrypoints.deployment_accounts import CREDENTIAL_SOURCES_CONTRACT
from gpu_platform.entrypoints.deployment_config import MAX_CONFIG, SCHEMA_VERSION, _private_bytes
from gpu_platform.entrypoints.deployment_health import (
    _bindings as _health_bindings,
)
from gpu_platform.entrypoints.deployment_health import (
    _failure as _health_failure,
)
from gpu_platform.entrypoints.deployment_health import (
    _receipt as _health_receipt,
)
from gpu_platform.entrypoints.deployment_host import (
    _json,
    _locked,
    _read,
    _sha,
    _target,
)
from gpu_platform.entrypoints.deployment_services import _failure as _service_failure

SPEC_CONTRACT = "gpu-platform-journal-policy/v1"
FAULT_CONTRACT = "gpu-platform-journal-disk-full-observation/v1"
BUNDLE_CONTRACT = "gpu-platform-journal-acceptance-bundle/v1"
NAMESPACE = "gpu-platform"
MAX_EXPORT = 16 * 1024 * 1024
MAX_INTEGER = 10**12
SHA256 = re.compile(r"[0-9a-f]{64}")
BOOT_ID = re.compile(r"[0-9a-f]{32}")
CURSOR = re.compile(r"[\x21-\x7e]{1,4096}")
HIGH_RISK = (
    re.compile(rb"(?i)(?:authorization|proxy-authorization)\s*[:=]\s*\S{8,}"),
    re.compile(rb"(?i)\bbearer\s+[a-z0-9._~+/=-]{8,}"),
    re.compile(rb"(?i)postgres(?:ql)?://[^\s:@/]+:[^\s@/]+@"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)
SPEC_FIELDS = {
    "contract",
    "policy_id",
    "revision",
    "namespace",
    "storage",
    "system_max_use_bytes",
    "system_keep_free_bytes",
    "system_max_file_size_bytes",
    "max_retention_seconds",
    "max_file_seconds",
    "rate_limit_interval_seconds",
    "rate_limit_burst",
    "max_record_bytes",
}
EXPORT_FIELDS = {
    "_SYSTEMD_UNIT",
    "SYSLOG_IDENTIFIER",
    "MESSAGE",
    "__CURSOR",
    "__REALTIME_TIMESTAMP",
    "_BOOT_ID",
}
FAULT_FIELDS = {
    "contract",
    "evidence_kind",
    "deployment_id",
    "policy_id",
    "namespace",
    "boot_id",
    "observed_at",
    "service_receipt_sha256",
    "health_receipt_sha256",
    "write_failure_errno",
    "journal_write_failed",
    "units_active_before",
    "units_active_after",
    "restart_count_delta",
    "accounting_mutations",
    "unknown_resources_released",
    "gpu_physical_return_claimed",
}


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def _file(path: Path, label: str, maximum: int):
    path = _safe_path(path)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError(f"{label} is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o077
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError(f"owner-private regular {label} required")
        raw = os.read(descriptor, maximum + 1)
        if len(raw) > maximum:
            raise ValueError(f"{label} is too large")
        return path, raw, info.st_uid
    finally:
        os.close(descriptor)


def _positive(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= MAX_INTEGER:
        raise ValueError(f"positive bounded {name} required")
    return value


def _policy(path: Path):
    path, raw, owner = _file(path, "journal policy", MAX_CONFIG)
    value = _json(raw, "journal policy")
    if (
        not isinstance(value, dict)
        or set(value) != SPEC_FIELDS
        or value.get("contract") != SPEC_CONTRACT
        or value.get("namespace") != NAMESPACE
        or value.get("storage") != "persistent"
    ):
        raise ValueError("exact persistent journal policy required")
    try:
        if str(UUID(value["policy_id"])) != value["policy_id"]:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError("canonical journal policy UUID required") from None
    for name in SPEC_FIELDS - {"contract", "policy_id", "namespace", "storage"}:
        _positive(value[name], f"journal policy {name}")
    if value["system_max_file_size_bytes"] > value["system_max_use_bytes"]:
        raise ValueError("journal file size exceeds total use limit")
    if value["max_file_seconds"] > value["max_retention_seconds"]:
        raise ValueError("journal file duration exceeds retention")
    if value["max_record_bytes"] > value["system_max_file_size_bytes"]:
        raise ValueError("journal record limit exceeds file size")
    return path, raw, owner, value


def _render_policy(value):
    return (
        "[Journal]\n"
        "Storage=persistent\n"
        "Compress=yes\n"
        "Seal=yes\n"
        "SplitMode=uid\n"
        f"SystemMaxUse={value['system_max_use_bytes']}\n"
        f"SystemKeepFree={value['system_keep_free_bytes']}\n"
        f"SystemMaxFileSize={value['system_max_file_size_bytes']}\n"
        f"MaxRetentionSec={value['max_retention_seconds']}s\n"
        f"MaxFileSec={value['max_file_seconds']}s\n"
        f"RateLimitIntervalSec={value['rate_limit_interval_seconds']}s\n"
        f"RateLimitBurst={value['rate_limit_burst']}\n"
        "ForwardToSyslog=no\n"
        "ForwardToKMsg=no\n"
        "ForwardToConsole=no\n"
        "ForwardToWall=no\n"
    ).encode()


def _unit_identifiers(directory: Path, bundle_sha256: str):
    verified = verify_service_bundle(directory, bundle_sha256)
    identifiers = {}
    for unit in SERVICE_COMMANDS:
        raw = _bundle_bytes(Path(directory) / unit)
        text = raw.decode("utf-8")
        identifier = unit.removesuffix(".service")
        required = {
            "LogNamespace=gpu-platform",
            f"SyslogIdentifier={identifier}",
            "StandardOutput=journal",
            "StandardError=journal",
        }
        if not required <= set(text.splitlines()):
            raise ValueError("journal-isolated service unit required")
        identifiers[unit] = identifier
    return verified, identifiers


def _credentials(directory: Path):
    document = _json(_bundle_bytes(Path(directory) / "credential-sources.json"), "credentials")
    if document.get("contract") != CREDENTIAL_SOURCES_CONTRACT:
        raise ValueError("credential source manifest required")
    needles = set()
    for source in document["sources"].values():
        if source["kind"] == "external-private-file":
            path = Path(source["path"])
            raw = _private_bytes(path, 1024 * 1024)
            needles.add(str(path).encode())
        else:
            raw = _bundle_bytes(Path(directory) / source["bundle_file"])
        if len(raw) >= 8:
            needles.add(raw.rstrip(b"\r\n"))
    return {item for item in needles if len(item) >= 8}


def _export(path: Path, identifiers: dict, maximum_record: int, needles: set[bytes]):
    path, raw, owner = _file(path, "journal export", MAX_EXPORT)
    for needle in needles:
        if needle and needle in raw:
            raise ValueError("journal export contains private credential material")
    if any(pattern.search(raw) for pattern in HIGH_RISK):
        raise ValueError("journal export contains forbidden credential syntax")
    records = []
    for line in raw.splitlines():
        if not line or len(line) > maximum_record * 2:
            raise ValueError("bounded non-empty journal records required")
        value = _json(line, "journal export record")
        if not isinstance(value, dict) or set(value) != EXPORT_FIELDS:
            raise ValueError("exact journal export fields required")
        unit = value["_SYSTEMD_UNIT"]
        message = value["MESSAGE"]
        if (
            unit not in identifiers
            or value["SYSLOG_IDENTIFIER"] != identifiers[unit]
            or not isinstance(message, str)
            or len(message.encode()) > maximum_record
            or not isinstance(value["__CURSOR"], str)
            or CURSOR.fullmatch(value["__CURSOR"]) is None
            or not isinstance(value["__REALTIME_TIMESTAMP"], str)
            or not value["__REALTIME_TIMESTAMP"].isdigit()
            or not isinstance(value["_BOOT_ID"], str)
            or BOOT_ID.fullmatch(value["_BOOT_ID"]) is None
        ):
            raise ValueError("invalid bounded journal export record")
        records.append(value)
    if not records or {item["_SYSTEMD_UNIT"] for item in records} != set(identifiers):
        raise ValueError("journal export must cover every managed unit")
    boot_ids = {item["_BOOT_ID"] for item in records}
    if len(boot_ids) != 1:
        raise ValueError("single boot journal export required")
    cursors = [item["__CURSOR"] for item in records]
    if len(cursors) != len(set(cursors)):
        raise ValueError("duplicate journal cursor")
    counts = {unit: sum(item["_SYSTEMD_UNIT"] == unit for item in records) for unit in identifiers}
    return path, raw, owner, boot_ids.pop(), counts


def _current(target_root: Path, config: Path):
    target = _target(target_root, mutate=False)
    with _locked(target) as (state, marker):
        values = _health_bindings(state, marker, target, config, require_current=True)
        applied, _, service_sha256, _, _, _, _ = values
        receipt = _health_receipt(state, marker)
        if (
            receipt is None
            or _health_failure(state, marker) is not None
            or _service_failure(state, marker) is not None
            or (state / "health-intent.json").exists()
            or receipt["service_receipt_sha256"] != service_sha256
        ):
            raise ValueError("current successful API health receipt required")
        health_raw = _read(state / "health-receipt.json", "API health receipt", private=True)
        return {
            "deployment_id": marker["deployment_id"],
            "bundle_sha256": applied["bundle_sha256"],
            "service_receipt_sha256": service_sha256,
            "health_receipt_sha256": _sha(health_raw),
        }


def _fault(path: Path, current: dict, policy: dict, boot_id: str, units: set[str]):
    path, raw, owner = _file(path, "journal disk-full observation", MAX_CONFIG)
    value = _json(raw, "journal disk-full observation")
    if not isinstance(value, dict) or set(value) != FAULT_FIELDS:
        raise ValueError("exact journal disk-full observation required")
    try:
        observed = datetime.fromisoformat(value["observed_at"])
    except (TypeError, ValueError):
        raise ValueError("aware journal observation time required") from None
    expected = {
        "contract": FAULT_CONTRACT,
        "deployment_id": current["deployment_id"],
        "policy_id": policy["policy_id"],
        "namespace": NAMESPACE,
        "boot_id": boot_id,
        "service_receipt_sha256": current["service_receipt_sha256"],
        "health_receipt_sha256": current["health_receipt_sha256"],
        "write_failure_errno": "ENOSPC",
        "journal_write_failed": True,
        "units_active_before": sorted(units),
        "units_active_after": sorted(units),
        "restart_count_delta": {unit: 0 for unit in sorted(units)},
        "accounting_mutations": 0,
        "unknown_resources_released": False,
        "gpu_physical_return_claimed": False,
    }
    if (
        observed.utcoffset() is None
        or value.get("evidence_kind") != "synthetic"
        or any(value.get(key) != item for key, item in expected.items())
    ):
        raise ValueError("invalid journal disk-full observation")
    return path, raw, owner, value


def _compile(target_root, config, directory, bundle_sha256, spec, export, fault):
    current = _current(target_root, config)
    verified, identifiers = _unit_identifiers(directory, bundle_sha256)
    if (
        current["bundle_sha256"] != bundle_sha256
        or verified["deployment_id"] != current["deployment_id"]
    ):
        raise ValueError("journal evidence service bundle is not current")
    spec_path, spec_raw, _, policy = _policy(spec)
    export_path, export_raw, _, boot_id, counts = _export(
        export, identifiers, policy["max_record_bytes"], _credentials(directory)
    )
    fault_path, fault_raw, _, _ = _fault(fault, current, policy, boot_id, set(identifiers))
    # A root-owned operator document is not a direct journald observation.  A later
    # real-host collector must use a new contract instead of promoting this fixture.
    real = False
    rendered = _render_policy(policy)
    summary = {
        "contract": BUNDLE_CONTRACT,
        "deployment_id": current["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "policy_id": policy["policy_id"],
        "policy_revision": policy["revision"],
        "namespace": NAMESPACE,
        "service_bundle_sha256": bundle_sha256,
        "service_receipt_sha256": current["service_receipt_sha256"],
        "health_receipt_sha256": current["health_receipt_sha256"],
        "policy_sha256": _sha(spec_raw),
        "rendered_policy_sha256": _sha(rendered),
        "journal_export_sha256": _sha(export_raw),
        "disk_full_observation_sha256": _sha(fault_raw),
        "boot_id": boot_id,
        "records_by_unit": counts,
        "journal_policy_compiled": True,
        "redaction_scan_passed": True,
        "disk_full_evidence_semantics_validated": True,
        "real_host_journal_validated": real,
        "cluster_contacted": False,
        "gpu_physical_return_validated": False,
        "unknown_resources_released": False,
        "accounting_mutations": 0,
    }
    sources = {
        "target_root": str(Path(target_root)),
        "config_file": str(Path(config)),
        "service_bundle_directory": str(Path(directory)),
        "service_bundle_sha256": bundle_sha256,
        "policy_file": str(spec_path),
        "journal_export_file": str(export_path),
        "disk_full_observation_file": str(fault_path),
    }
    return summary, rendered, sources


def journal_acceptance_plan(target_root, config, directory, bundle_sha256, spec, export, fault):
    summary, _, _ = _compile(target_root, config, directory, bundle_sha256, spec, export, fault)
    return summary


def journal_acceptance_bundle(
    target_root, config, directory, bundle_sha256, spec, export, fault, output
):
    output = _safe_path(output)
    summary, rendered, sources = _compile(
        target_root, config, directory, bundle_sha256, spec, export, fault
    )
    files = {
        "journald@gpu-platform.conf": rendered,
        "journal-acceptance.json": _canonical(summary),
    }
    manifest = {
        "contract": BUNDLE_CONTRACT,
        "deployment_id": summary["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "sources": sources,
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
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


def verify_journal_acceptance_bundle(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("journal acceptance bundle SHA-256 required")
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise ValueError("owner-private journal acceptance directory required")
    if {path.name for path in directory.iterdir()} != {
        "journald@gpu-platform.conf",
        "journal-acceptance.json",
        "bundle.json",
    }:
        raise ValueError("exact journal acceptance bundle files required")
    manifest_raw = _bundle_bytes(directory / "bundle.json")
    if _sha(manifest_raw) != expected_sha256:
        raise ValueError("journal acceptance manifest changed")
    manifest = _json(manifest_raw, "journal acceptance manifest")
    if (
        not isinstance(manifest, dict)
        or set(manifest) != {"contract", "deployment_id", "schema_version", "sources", "files"}
        or manifest.get("contract") != BUNDLE_CONTRACT
        or manifest.get("schema_version") != SCHEMA_VERSION
        or set(manifest.get("files", {}))
        != {"journald@gpu-platform.conf", "journal-acceptance.json"}
    ):
        raise ValueError("invalid journal acceptance manifest")
    for name, digest in manifest["files"].items():
        if stat.S_IMODE((directory / name).lstat().st_mode) != 0o600:
            raise ValueError("owner-private journal acceptance file required")
        raw = _bundle_bytes(directory / name)
        if _sha(raw) != digest:
            raise ValueError("journal acceptance file changed")
    if stat.S_IMODE((directory / "bundle.json").lstat().st_mode) != 0o600:
        raise ValueError("owner-private journal acceptance file required")
    sources = manifest["sources"]
    expected_sources = {
        "target_root",
        "config_file",
        "service_bundle_directory",
        "service_bundle_sha256",
        "policy_file",
        "journal_export_file",
        "disk_full_observation_file",
    }
    if not isinstance(sources, dict) or set(sources) != expected_sources:
        raise ValueError("invalid journal acceptance sources")
    summary, rendered, _ = _compile(
        Path(sources["target_root"]),
        Path(sources["config_file"]),
        Path(sources["service_bundle_directory"]),
        sources["service_bundle_sha256"],
        Path(sources["policy_file"]),
        Path(sources["journal_export_file"]),
        Path(sources["disk_full_observation_file"]),
    )
    if _bundle_bytes(directory / "journal-acceptance.json") != _canonical(summary):
        raise ValueError("journal acceptance summary changed")
    if _bundle_bytes(directory / "journald@gpu-platform.conf") != rendered:
        raise ValueError("rendered journal policy changed")
    return {**summary, "bundle_sha256": expected_sha256, "files_verified": 3}
