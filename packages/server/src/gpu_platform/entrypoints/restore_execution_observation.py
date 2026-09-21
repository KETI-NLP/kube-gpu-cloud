"""Independent, chained restore execution observation without runtime activation."""

from datetime import UTC, datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from gpu_platform.entrypoints.deployment import _safe_path
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION, _private_bytes
from gpu_platform.entrypoints.restore_disposition import (
    BUNDLE_CONTRACT as DISPOSITION_BUNDLE_CONTRACT,
)
from gpu_platform.entrypoints.restore_disposition import (
    _authority,
    _private_directory,
    _write_bundle,
    verify_restore_disposition_bundle,
)
from gpu_platform.entrypoints.restore_quarantine import (
    MAX_DOCUMENT,
    SHA256,
    _canonical,
    _digest,
    _file,
    _json,
    _sha,
    verify_restore_quarantine_bundle,
)

EVENT_CONTRACT = "gpu-platform-database-restore-observation-event/v1"
JOURNAL_CONTRACT = "gpu-platform-database-restore-observation-journal/v1"
ACK_CONTRACT = "gpu-platform-database-restore-observation-ack/v1"
BUNDLE_CONTRACT = "gpu-platform-database-restore-observation-bundle/v1"
EVENT_DOMAIN = b"gpu-platform:database-restore-observation:v1\x00"
ZERO = "0" * 64
KINDS = ("CommandObserved", "DumpReadObserved", "RestoreExited", "TargetObserved")


def _timestamp(value, label):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"aware {label} timestamp required") from None
    if parsed.tzinfo is None:
        raise ValueError(f"aware {label} timestamp required")
    return parsed


def _disposition_sources(directory: Path):
    directory = _private_directory(directory, "restore disposition bundle")
    _, manifest_raw = _file(directory / "bundle.json")
    manifest = _json(manifest_raw)
    _, inventory_raw = _file(directory / "disposition-inventory.json")
    _, binding_raw = _file(directory / "restore-binding.json")
    if (
        not isinstance(manifest, dict)
        or manifest.get("contract") != DISPOSITION_BUNDLE_CONTRACT
        or manifest.get("restore_quarantined") is not True
    ):
        raise ValueError("invalid restore disposition source bundle")
    return manifest, _json(inventory_raw), binding_raw, _json(binding_raw)


def _current_authorities(quarantine_directory, quarantine_sha256, deployment_id):
    verify_restore_quarantine_bundle(quarantine_directory, quarantine_sha256)
    directory = _private_directory(quarantine_directory, "restore quarantine bundle")
    _, current_raw = _file(directory / "current-state.json")
    current = _json(current_raw)
    if current.get("deployment_id") != deployment_id:
        raise ValueError("restore observation deployment changed")
    specifications = (
        ("database-restore-binding", "cluster_credential_epoch"),
        ("risk-disposition", "access_credential_epoch"),
        ("database-restore-observation", "runtime_inventory_head"),
    )
    result = {}
    for purpose, anchor_name in specifications:
        anchor = current["anchors"][anchor_name]
        raw = _private_bytes(_safe_path(Path(anchor["evidence_file"])), MAX_DOCUMENT)
        result[purpose] = _authority(_json(raw), purpose, anchor, deployment_id)
    for field in ("authority_id", "epoch", "public_key"):
        if len({value[field] for value in result.values()}) != len(result):
            raise ValueError("independent restore observation authority required")
    return result


def _event(path: Path, authority):
    raw = _private_bytes(_safe_path(path), MAX_DOCUMENT)
    value = _json(raw)
    if not isinstance(value, dict) or set(value) != {"body", "signature"}:
        raise ValueError("exact signed restore observation event required")
    body, signature = value["body"], value["signature"]
    fields = {
        "contract",
        "source_id",
        "epoch",
        "sequence",
        "previous_sha256",
        "kind",
        "operation_id",
        "deployment_id",
        "backup_id",
        "reconciliation_bundle_sha256",
        "inventory_sha256",
        "restore_binding_sha256",
        "observed_at",
        "fact",
    }
    if (
        not isinstance(body, dict)
        or set(body) != fields
        or body.get("contract") != EVENT_CONTRACT
        or body.get("source_id") != authority["authority_id"]
        or body.get("epoch") != authority["epoch"]
        or isinstance(body.get("sequence"), bool)
        or not isinstance(body.get("sequence"), int)
        or body["sequence"] < 1
        or not isinstance(signature, str)
        or len(signature) != 128
        or _canonical(value) != raw
    ):
        raise ValueError("exact signed restore observation event required")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(authority["public_key"])).verify(
            bytes.fromhex(signature), EVENT_DOMAIN + _canonical(body).rstrip(b"\n")
        )
    except (InvalidSignature, TypeError, ValueError):
        raise ValueError("invalid restore observation signature") from None
    return raw, body


def _journal(
    directory: Path,
    expected_sha256: str,
    authority,
    disposition_manifest,
    inventory,
    binding_raw,
    binding,
    backup,
):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected restore observation journal SHA-256 required")
    directory = _private_directory(directory, "restore observation journal")
    _, manifest_raw = _file(directory / "journal.json")
    if _sha(manifest_raw) != expected_sha256:
        raise ValueError("restore observation journal manifest changed")
    manifest = _json(manifest_raw)
    names = tuple(f"event-{sequence:04d}.json" for sequence in range(1, len(KINDS) + 1))
    fields = {
        "contract",
        "deployment_id",
        "source_id",
        "epoch",
        "authority_generation",
        "authority_state_digest",
        "first_sequence",
        "last_sequence",
        "head_sha256",
        "events",
        "raw_durable",
        "ack_required",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest.get("contract") != JOURNAL_CONTRACT
        or manifest.get("deployment_id") != disposition_manifest["deployment_id"]
        or manifest.get("source_id") != authority["authority_id"]
        or manifest.get("epoch") != authority["epoch"]
        or manifest.get("authority_generation") != authority["generation"]
        or manifest.get("authority_state_digest") != authority["state_digest"]
        or manifest.get("first_sequence") != 1
        or manifest.get("last_sequence") != len(KINDS)
        or manifest.get("raw_durable") is not True
        or manifest.get("ack_required") is not True
        or not isinstance(manifest.get("events"), list)
        or len(manifest["events"]) != len(names)
        or {path.name for path in directory.iterdir()} != {"journal.json", *names}
    ):
        raise ValueError("invalid restore observation journal")

    event_raw = {}
    bodies = []
    previous = ZERO
    previous_time = None
    references = {
        "operation_id": binding["body"]["operation_id"],
        "deployment_id": disposition_manifest["deployment_id"],
        "backup_id": disposition_manifest["backup_id"],
        "reconciliation_bundle_sha256": disposition_manifest["reconciliation_bundle_sha256"],
        "inventory_sha256": disposition_manifest["inventory_sha256"],
        "restore_binding_sha256": _sha(binding_raw),
    }
    valid_from = _timestamp(authority["valid_from"], "authority")
    valid_until = _timestamp(authority["valid_until"], "authority")
    now = datetime.now(UTC)
    for index, (name, kind, descriptor) in enumerate(
        zip(names, KINDS, manifest["events"], strict=True), start=1
    ):
        if (
            not isinstance(descriptor, dict)
            or set(descriptor) != {"name", "sha256", "bytes"}
            or descriptor.get("name") != name
            or isinstance(descriptor.get("bytes"), bool)
            or not isinstance(descriptor.get("bytes"), int)
            or descriptor["bytes"] < 1
        ):
            raise ValueError("invalid restore observation event descriptor")
        raw, body = _event(directory / name, authority)
        if (
            _digest(descriptor["sha256"], name) != _sha(raw)
            or descriptor["bytes"] != len(raw)
            or body["sequence"] != index
            or body["previous_sha256"] != previous
            or body["kind"] != kind
            or any(body[key] != value for key, value in references.items())
        ):
            raise ValueError("restore observation chain or source changed")
        observed = _timestamp(body["observed_at"], "restore observation")
        if (
            not valid_from <= observed <= valid_until
            or observed > now
            or (previous_time is not None and observed < previous_time)
        ):
            raise ValueError("restore observation chronology changed")
        previous = _sha(_canonical(body))
        previous_time = observed
        bodies.append(body)
        event_raw[name] = raw
    if manifest.get("head_sha256") != previous:
        raise ValueError("restore observation head changed")

    binding_body = binding["body"]
    started = _timestamp(binding_body["started_at"], "restore binding")
    completed = _timestamp(binding_body["completed_at"], "restore binding")
    expected_facts = (
        {"command_sha256": binding_body["command_sha256"]},
        {
            "database_dump_sha256": binding_body["database_dump_sha256"],
            "database_dump_bytes": backup["database"]["dump_bytes"],
        },
        {
            "exit_code": 0,
            "log_sha256": binding_body["log_sha256"],
            "started_at": binding_body["started_at"],
            "completed_at": binding_body["completed_at"],
        },
        {"target": inventory["target"]},
    )
    if [body["fact"] for body in bodies] != list(expected_facts):
        raise ValueError("restore observation facts changed")
    observed = [_timestamp(body["observed_at"], "restore observation") for body in bodies]
    if not observed[0] <= started <= observed[1] <= completed <= observed[2] <= observed[3]:
        raise ValueError("restore observation does not span execution")
    return manifest_raw, event_raw, manifest


def _compile(
    disposition_args,
    disposition_directory,
    disposition_sha256,
    observation_directory,
    observation_sha256,
):
    verified = verify_restore_disposition_bundle(
        *disposition_args,
        directory=disposition_directory,
        expected_sha256=disposition_sha256,
    )
    disposition_manifest, inventory, binding_raw, binding = _disposition_sources(
        disposition_directory
    )
    if verified["bundle_sha256"] != disposition_sha256:
        raise ValueError("restore disposition verification changed")
    quarantine_directory, quarantine_sha256 = disposition_args[:2]
    authorities = _current_authorities(
        quarantine_directory, quarantine_sha256, disposition_manifest["deployment_id"]
    )
    _, backup_raw = _file(
        _private_directory(quarantine_directory, "restore quarantine bundle")
        / "backup-manifest.json"
    )
    journal_raw, events, journal = _journal(
        observation_directory,
        observation_sha256,
        authorities["database-restore-observation"],
        disposition_manifest,
        inventory,
        binding_raw,
        binding,
        _json(backup_raw),
    )
    ack = {
        "contract": ACK_CONTRACT,
        "deployment_id": disposition_manifest["deployment_id"],
        "backup_id": disposition_manifest["backup_id"],
        "disposition_bundle_sha256": disposition_sha256,
        "restore_binding_sha256": _sha(binding_raw),
        "source_id": journal["source_id"],
        "epoch": journal["epoch"],
        "ack_sequence": journal["last_sequence"],
        "ack_head_sha256": journal["head_sha256"],
        "journal_sha256": observation_sha256,
        "raw_event_count": len(events),
        "observer_identity_current": True,
        "signature_chain_validated": True,
        "database_restore_execution_independently_observed": True,
        "evidence_semantics_validated": False,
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
    return journal_raw, events, ack


def restore_execution_observation_bundle(
    *disposition_args,
    disposition_directory: Path,
    disposition_sha256: str,
    observation_directory: Path,
    observation_sha256: str,
    output: Path,
):
    journal_raw, events, ack = _compile(
        disposition_args,
        disposition_directory,
        disposition_sha256,
        observation_directory,
        observation_sha256,
    )
    files = {
        "observation-journal.json": journal_raw,
        **events,
        "observation-ack.json": _canonical(ack),
    }
    manifest = {
        "contract": BUNDLE_CONTRACT,
        "deployment_id": ack["deployment_id"],
        "backup_id": ack["backup_id"],
        "schema_version": SCHEMA_VERSION,
        "disposition_bundle_sha256": disposition_sha256,
        "journal_sha256": observation_sha256,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }
    manifest_raw = _write_bundle(output, files, manifest)
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": _sha(manifest_raw),
        "ack_sequence": ack["ack_sequence"],
        "ack_head_sha256": ack["ack_head_sha256"],
        "database_restore_execution_independently_observed": True,
        "evidence_semantics_validated": False,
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


def verify_restore_execution_observation_bundle(
    *disposition_args,
    disposition_directory: Path,
    disposition_sha256: str,
    observation_directory: Path,
    observation_sha256: str,
    directory: Path,
    expected_sha256: str,
):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected restore observation bundle SHA-256 required")
    directory = _private_directory(directory, "restore observation bundle")
    _, manifest_raw = _file(directory / "bundle.json")
    if _sha(manifest_raw) != expected_sha256:
        raise ValueError("restore observation bundle manifest changed")
    manifest = _json(manifest_raw)
    event_names = {f"event-{sequence:04d}.json" for sequence in range(1, len(KINDS) + 1)}
    file_names = {"observation-journal.json", "observation-ack.json", *event_names}
    fields = {
        "contract",
        "deployment_id",
        "backup_id",
        "schema_version",
        "disposition_bundle_sha256",
        "journal_sha256",
        "restore_quarantined",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "support_accepted",
        "files",
        "cluster_contacted",
        "database_changed",
        "host_changed",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest.get("contract") != BUNDLE_CONTRACT
        or manifest.get("schema_version") != SCHEMA_VERSION
        or manifest.get("disposition_bundle_sha256") != disposition_sha256
        or manifest.get("journal_sha256") != observation_sha256
        or manifest.get("restore_quarantined") is not True
        or any(
            manifest.get(name) is not False
            for name in (
                "normal_process_start_allowed",
                "credential_issuance_allowed",
                "execution_dispatch_allowed",
                "unknown_state_release_authorized",
                "support_accepted",
                "cluster_contacted",
                "database_changed",
                "host_changed",
            )
        )
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != file_names
        or {path.name for path in directory.iterdir()} != {"bundle.json", *file_names}
    ):
        raise ValueError("invalid restore observation bundle")
    actual = {}
    for name in file_names:
        _, raw = _file(directory / name)
        if _digest(manifest["files"][name], name) != _sha(raw):
            raise ValueError("restore observation bundle file changed")
        actual[name] = raw
    journal_raw, events, ack = _compile(
        disposition_args,
        disposition_directory,
        disposition_sha256,
        observation_directory,
        observation_sha256,
    )
    expected = {
        "observation-journal.json": journal_raw,
        **events,
        "observation-ack.json": _canonical(ack),
    }
    expected_manifest = {
        "contract": BUNDLE_CONTRACT,
        "deployment_id": ack["deployment_id"],
        "backup_id": ack["backup_id"],
        "schema_version": SCHEMA_VERSION,
        "disposition_bundle_sha256": disposition_sha256,
        "journal_sha256": observation_sha256,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(expected.items())},
        "cluster_contacted": False,
        "database_changed": False,
        "host_changed": False,
    }
    if actual != expected or manifest != expected_manifest:
        raise ValueError("restore observation bundle source binding changed")
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": expected_sha256,
        "files_verified": len(file_names) + 1,
        "ack_sequence": ack["ack_sequence"],
        "ack_head_sha256": ack["ack_head_sha256"],
        "database_restore_execution_independently_observed": True,
        "evidence_semantics_validated": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
    }


def restore_execution_observation_process_gate(
    *disposition_args,
    disposition_directory: Path,
    disposition_sha256: str,
    observation_directory: Path,
    observation_sha256: str,
    process: str,
    directory: Path,
    expected_sha256: str,
):
    if process not in set(PROCESS_ROLES) - {"migration"}:
        raise ValueError("runtime restore observation process gate required")
    verify_restore_execution_observation_bundle(
        *disposition_args,
        disposition_directory=disposition_directory,
        disposition_sha256=disposition_sha256,
        observation_directory=observation_directory,
        observation_sha256=observation_sha256,
        directory=directory,
        expected_sha256=expected_sha256,
    )
    raise ValueError("restore execution observation remains quarantined")
