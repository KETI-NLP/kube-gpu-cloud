"""Signed restore lineage and per-item risk disposition receipts."""

import hashlib
import os
import stat
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import psycopg
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from psycopg.rows import dict_row

from gpu_platform.adapters.postgres.database import verify_schema_connection
from gpu_platform.entrypoints.deployment import _safe_path, _write_new
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION, _private_bytes
from gpu_platform.entrypoints.restore_database_audit import _dsn
from gpu_platform.entrypoints.restore_quarantine import (
    MAX_ARTIFACT,
    MAX_DOCUMENT,
    SHA256,
    _canonical,
    _digest,
    _file,
    _json,
    _sha,
    verify_restore_quarantine_bundle,
)
from gpu_platform.entrypoints.restore_reconciliation import (
    RECONCILIATION_CONTRACT,
    RISK_ACTIONS,
    RISK_REGISTER_CONTRACT,
)

INVENTORY_CONTRACT = "gpu-platform-restore-disposition-inventory/v1"
BUNDLE_CONTRACT = "gpu-platform-restore-disposition-bundle/v1"
RECEIPT_CONTRACT = "gpu-platform-restore-disposition-receipt/v1"
AUTHORITY_CONTRACT = "gpu-platform-restore-current-authority/v1"
BINDING_CONTRACT = "gpu-platform-database-restore-binding/v1"
DISPOSITION_CONTRACT = "gpu-platform-restore-risk-disposition/v1"
BINDING_DOMAIN = b"gpu-platform:database-restore-binding:v1\x00"
DISPOSITION_DOMAIN = b"gpu-platform:restore-risk-disposition:v1\x00"

RISK_NAMES = (
    "restored_access_credentials",
    "restored_invocation_credentials",
    "restored_approved_access_leases",
    "restored_pending_or_issued_commands",
    "restored_unresolved_invocation_slots",
    "restored_unknown_reservations",
    "restored_unknown_credit_holds",
    "restored_unknown_executions",
)
HANDLED = {
    "restored_access_credentials": "Invalidated",
    "restored_invocation_credentials": "Revoked",
    "restored_approved_access_leases": "Revoked",
    "restored_pending_or_issued_commands": "Reconciled",
    "restored_unresolved_invocation_slots": "Terminated",
}
RETAINED = set(RISK_NAMES) - set(HANDLED)


def _private_directory(directory: Path, label: str):
    directory = _safe_path(directory)
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or info.st_mode & 0o077
    ):
        raise ValueError(f"owner-private {label} directory required")
    return directory


def _reconciliation(directory: Path, expected_sha256: str):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected reconciliation bundle SHA-256 required")
    directory = _private_directory(directory, "reconciliation bundle")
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
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest.get("contract") != RECONCILIATION_CONTRACT
        or manifest.get("schema_version") != SCHEMA_VERSION
        or manifest.get("restore_quarantined") is not True
        or any(
            manifest.get(name) is not False
            for name in (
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
            )
        )
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != files
        or {path.name for path in directory.iterdir()} != files | {"bundle.json"}
    ):
        raise ValueError("invalid reconciliation bundle")
    values = {}
    for name in files:
        _, raw = _file(directory / name)
        if _digest(manifest["files"][name], name) != _sha(raw):
            raise ValueError("reconciliation bundle file changed")
        values[name] = _json(raw)
    register = values["risk-register.json"]
    register_fields = {
        "contract",
        "database_snapshot_contract",
        "database_state_sha256",
        "items",
        "pending_risk_count",
        "credential_and_command_handling_validated",
        "unknown_state_release_authorized",
    }
    if (
        not isinstance(register, dict)
        or set(register) != register_fields
        or register.get("contract") != RISK_REGISTER_CONTRACT
        or register.get("database_snapshot_contract") != manifest["database_snapshot_contract"]
        or register.get("database_state_sha256") != manifest["database_state_sha256"]
        or not isinstance(register.get("items"), list)
        or register.get("pending_risk_count") != len(register["items"])
        or register.get("credential_and_command_handling_validated") is not False
        or register.get("unknown_state_release_authorized") is not False
    ):
        raise ValueError("invalid reconciliation risk register")
    counts = {name: 0 for name in RISK_NAMES}
    for item in register["items"]:
        if (
            not isinstance(item, dict)
            or set(item)
            != {
                "risk",
                "count",
                "required_action",
                "state",
                "handling_evidence_validated",
            }
            or item.get("risk") not in counts
            or isinstance(item.get("count"), bool)
            or not isinstance(item.get("count"), int)
            or item["count"] < 1
            or counts[item["risk"]]
            or item.get("required_action") != RISK_ACTIONS[item["risk"]]
            or item.get("state") != "Pending"
            or item.get("handling_evidence_validated") is not False
        ):
            raise ValueError("invalid reconciliation risk register")
        counts[item["risk"]] = item["count"]
    return manifest, values, counts


def _target(connection):
    system = connection.execute(
        "SELECT system_identifier::text AS system_identifier FROM pg_control_system()"
    ).fetchone()
    database = connection.execute(
        "SELECT oid::text AS oid,current_database() AS name FROM pg_database WHERE datname=current_database()"
    ).fetchone()
    if system is None or database is None:
        raise RuntimeError("restore target identity unavailable")
    return {
        "system_identifier": system["system_identifier"],
        "database_oid": database["oid"],
        "database_name_sha256": hashlib.sha256(database["name"].encode()).hexdigest(),
    }


def _rows(connection):
    values: dict[str, list[dict]] = {name: [] for name in RISK_NAMES}
    values["restored_access_credentials"] = [
        {
            "token_hash": row["token_hash"],
            "lease_id": str(row["lease_id"]),
            "issuer_id": str(row["issuer_id"]),
            "epoch": str(row["epoch"]),
            "key_id": row["key_id"],
            "lease_revision": row["lease_revision"],
            "revocation_generation": row["revocation_generation"],
        }
        for row in connection.execute(
            "SELECT token_hash,lease_id,issuer_id,epoch,key_id,lease_revision,revocation_generation "
            "FROM control.access_credentials ORDER BY token_hash"
        ).fetchall()
    ]
    values["restored_invocation_credentials"] = [
        {"id": str(row["id"]), "backend_id": str(row["backend_id"])}
        for row in connection.execute(
            "SELECT id,backend_id FROM control.serving_invocation_credentials ORDER BY id"
        ).fetchall()
    ]
    values["restored_approved_access_leases"] = [
        {
            "id": str(row["id"]),
            "revision": row["revision"],
            "revocation_generation": row["revocation_generation"],
        }
        for row in connection.execute(
            "SELECT id,revision,revocation_generation FROM control.access_leases "
            "WHERE state='Approved' ORDER BY id"
        ).fetchall()
    ]
    commands: list[dict] = []
    commands.extend(
        {"kind": "outbox", "id": str(row["id"])}
        for row in connection.execute(
            "SELECT id FROM control.outbox WHERE state<>'Done' ORDER BY id"
        ).fetchall()
    )
    commands.extend(
        {"kind": "serving", "id": str(row["id"])}
        for row in connection.execute(
            "SELECT id FROM control.serving_commands WHERE state NOT IN ('Done','Cancelled') ORDER BY id"
        ).fetchall()
    )
    commands.extend(
        {"kind": "scope", "id": str(row["id"])}
        for row in connection.execute(
            "SELECT id FROM control.user_serving_scope_commands WHERE state IN ('Ready','Claimed') ORDER BY id"
        ).fetchall()
    )
    values["restored_pending_or_issued_commands"] = sorted(
        commands, key=lambda item: (item["kind"], item["id"])
    )
    values["restored_unresolved_invocation_slots"] = [
        {"group_id": str(row["group_id"]), "invocation_id": str(row["invocation_id"])}
        for row in connection.execute(
            "SELECT group_id,invocation_id FROM control.serving_invocation_slots ORDER BY group_id"
        ).fetchall()
    ]
    values["restored_unknown_reservations"] = [
        {"id": str(row["id"])}
        for row in connection.execute(
            "SELECT id FROM control.reservations WHERE state='Unknown' ORDER BY id"
        ).fetchall()
    ]
    values["restored_unknown_credit_holds"] = [
        {"id": str(row["id"])}
        for row in connection.execute(
            "SELECT id FROM control.credit_holds WHERE state='Unknown' ORDER BY id"
        ).fetchall()
    ]
    unknown: list[dict] = []
    for kind, table, where in (
        ("attempt", "control.attempts", "health='Unknown' OR release_state='ReleaseUnknown'"),
        ("group", "control.serving_groups", "state='Unknown'"),
        (
            "deployment",
            "control.serving_deployments",
            "state IN ('ReservationUnknown','ExecutionUnknown')",
        ),
        ("invocation", "control.serving_invocations", "state IN ('Unknown','Withheld')"),
    ):
        unknown.extend(
            {"kind": kind, "id": str(row["id"])}
            for row in connection.execute(
                f"SELECT id FROM {table} WHERE {where} ORDER BY id"  # noqa: S608
            ).fetchall()
        )
    values["restored_unknown_executions"] = sorted(
        unknown, key=lambda item: (item["kind"], item["id"])
    )
    return values


def _audit_inventory(credential: Path):
    with psycopg.connect(_dsn(credential), row_factory=dict_row, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        verify_schema_connection(connection)
        return _target(connection), _rows(connection)


def restore_disposition_inventory(
    reconciliation_directory: Path,
    reconciliation_sha256: str,
    database_credential: Path,
    output: Path,
):
    manifest, values, counts = _reconciliation(reconciliation_directory, reconciliation_sha256)
    target, items = _audit_inventory(database_credential)
    if any(len(items[name]) != counts[name] for name in RISK_NAMES):
        raise ValueError("restored database risk inventory changed")
    snapshot = values["database-snapshot.json"]
    body = {
        "contract": INVENTORY_CONTRACT,
        "backup_id": manifest["backup_id"],
        "deployment_id": manifest["deployment_id"],
        "reconciliation_bundle_sha256": reconciliation_sha256,
        "database_snapshot_sha256": manifest["database_snapshot_sha256"],
        "database_state_sha256": snapshot["database_state_sha256"],
        "target": target,
        "items": items,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "database_read_only": True,
        "cluster_contacted": False,
        "host_changed": False,
    }
    raw = _canonical(body)
    _write_new(_safe_path(output), raw, 0o600)
    return {
        "contract": INVENTORY_CONTRACT,
        "inventory_sha256": _sha(raw),
        "risk_item_count": sum(map(len, items.values())),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "database_read_only": True,
        "cluster_contacted": False,
        "host_changed": False,
    }


def _inventory(path: Path, expected_sha256: str, reconciliation_sha256: str):
    _, raw = _file(path)
    if _digest(expected_sha256, "disposition inventory") != _sha(raw):
        raise ValueError("restore disposition inventory changed")
    value = _json(raw)
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "reconciliation_bundle_sha256",
        "database_snapshot_sha256",
        "database_state_sha256",
        "target",
        "items",
        "restore_quarantined",
        "normal_process_start_allowed",
        "database_read_only",
        "cluster_contacted",
        "host_changed",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != INVENTORY_CONTRACT
        or value.get("reconciliation_bundle_sha256") != reconciliation_sha256
        or value.get("restore_quarantined") is not True
        or value.get("database_read_only") is not True
        or any(
            value.get(name) is not False
            for name in ("normal_process_start_allowed", "cluster_contacted", "host_changed")
        )
        or not isinstance(value.get("items"), dict)
        or set(value["items"]) != set(RISK_NAMES)
    ):
        raise ValueError("invalid restore disposition inventory")
    return raw, value


def _authority(value, purpose: str, anchor, deployment_id: str):
    fields = {
        "contract",
        "deployment_id",
        "purpose",
        "generation",
        "state_digest",
        "authority_id",
        "epoch",
        "public_key",
        "valid_from",
        "valid_until",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != AUTHORITY_CONTRACT
        or value.get("deployment_id") != deployment_id
        or value.get("purpose") != purpose
        or value.get("generation") != anchor["generation"]
        or value.get("state_digest") != anchor["digest"]
        or not isinstance(value.get("public_key"), str)
        or SHA256.fullmatch(value["public_key"]) is None
    ):
        raise ValueError("exact current restore authority required")
    for name in ("authority_id", "epoch"):
        try:
            if str(UUID(value[name])) != value[name]:
                raise ValueError
        except (ValueError, TypeError, AttributeError):
            raise ValueError("canonical current restore authority UUID required") from None
    try:
        valid_from = datetime.fromisoformat(value["valid_from"])
        valid_until = datetime.fromisoformat(value["valid_until"])
    except (ValueError, TypeError):
        raise ValueError("current restore authority timestamps required") from None
    now = datetime.now(UTC)
    if (
        valid_from.tzinfo is None
        or valid_until.tzinfo is None
        or not valid_from <= now < valid_until
        or valid_until <= valid_from
    ):
        raise ValueError("current restore authority is not valid")
    return value


def _authorities(quarantine_directory: Path, quarantine_sha256: str, deployment_id: str):
    verify_restore_quarantine_bundle(quarantine_directory, quarantine_sha256)
    _, current_raw = _file(_safe_path(quarantine_directory) / "current-state.json")
    current = _json(current_raw)
    if current.get("deployment_id") != deployment_id:
        raise ValueError("restore authority deployment changed")
    result = {}
    for purpose, anchor_name in (
        ("database-restore-binding", "cluster_credential_epoch"),
        ("risk-disposition", "access_credential_epoch"),
    ):
        anchor = current["anchors"][anchor_name]
        raw = _private_bytes(_safe_path(Path(anchor["evidence_file"])), MAX_DOCUMENT)
        result[purpose] = _authority(_json(raw), purpose, anchor, deployment_id)
    return result


def _signed(path: Path, contract: str, domain: bytes, authority, references=()):
    raw = _private_bytes(_safe_path(path), MAX_DOCUMENT)
    value = _json(raw)
    if not isinstance(value, dict) or set(value) != {"body", "signature", *references}:
        raise ValueError("exact signed restore evidence required")
    body = value["body"]
    signature = value["signature"]
    if (
        not isinstance(body, dict)
        or body.get("contract") != contract
        or not isinstance(signature, str)
        or len(signature) != 128
    ):
        raise ValueError("exact signed restore evidence required")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(authority["public_key"])).verify(
            bytes.fromhex(signature), domain + _canonical(body).rstrip(b"\n")
        )
    except (InvalidSignature, ValueError, TypeError):
        raise ValueError("invalid current restore authority signature") from None
    if (
        body.get("authority_id") != authority["authority_id"]
        or body.get("epoch") != authority["epoch"]
    ):
        raise ValueError("restore evidence authority changed")
    return value, body


def _binding(
    path: Path,
    authority,
    manifest,
    inventory,
    inventory_sha256: str,
    quarantine_directory: Path,
):
    value, body = _signed(
        path,
        BINDING_CONTRACT,
        BINDING_DOMAIN,
        authority,
        ("command_file", "log_file"),
    )
    _, backup_raw = _file(_safe_path(quarantine_directory) / "backup-manifest.json")
    backup = _json(backup_raw)
    fields = {
        "contract",
        "authority_id",
        "epoch",
        "operation_id",
        "deployment_id",
        "backup_id",
        "reconciliation_bundle_sha256",
        "inventory_sha256",
        "database_dump_sha256",
        "database_snapshot_sha256",
        "database_state_sha256",
        "target",
        "started_at",
        "completed_at",
        "command_sha256",
        "log_sha256",
    }
    if (
        set(body) != fields
        or body["deployment_id"] != manifest["deployment_id"]
        or body["backup_id"] != manifest["backup_id"]
        or body["reconciliation_bundle_sha256"] != inventory["reconciliation_bundle_sha256"]
        or body["inventory_sha256"] != inventory_sha256
        or body["database_dump_sha256"] != backup["database"]["dump_sha256"]
        or body["database_snapshot_sha256"] != inventory["database_snapshot_sha256"]
        or body["database_state_sha256"] != inventory["database_state_sha256"]
        or body["target"] != inventory["target"]
    ):
        raise ValueError("restore binding source mismatch")
    try:
        if str(UUID(body["operation_id"])) != body["operation_id"]:
            raise ValueError
        started = datetime.fromisoformat(body["started_at"])
        completed = datetime.fromisoformat(body["completed_at"])
    except (ValueError, TypeError, AttributeError):
        raise ValueError("canonical restore binding operation required") from None
    if (
        started.tzinfo is None
        or completed.tzinfo is None
        or not started <= completed <= datetime.now(UTC)
        or not datetime.fromisoformat(authority["valid_from"])
        <= started
        <= completed
        <= datetime.fromisoformat(authority["valid_until"])
    ):
        raise ValueError("valid restore binding chronology required")
    for name in ("command_sha256", "log_sha256"):
        _digest(body[name], name)
    for name in ("command", "log"):
        artifact = _private_bytes(_safe_path(Path(value[f"{name}_file"])), MAX_ARTIFACT)
        if _sha(artifact) != body[f"{name}_sha256"]:
            raise ValueError("restore binding artifact changed")
    return _canonical({"body": body, "signature": value["signature"]}), body


def _current_outcomes(connection, inventory):
    outcomes: dict[str, list[str]] = {name: [] for name in RISK_NAMES}
    for item in inventory["items"]["restored_access_credentials"]:
        row = connection.execute(
            "SELECT c.token_hash,l.state,l.revision,l.revocation_generation,i.epoch,i.key_id "
            "FROM control.access_credentials c JOIN control.access_leases l ON l.id=c.lease_id "
            "JOIN control.access_issuers i ON i.tenant_id=c.tenant_id AND i.id=c.issuer_id "
            "WHERE c.token_hash=%s",
            (item["token_hash"],),
        ).fetchone()
        invalid = row is not None and (
            row["state"] != "Approved"
            or row["revision"] != item["lease_revision"]
            or row["revocation_generation"] != item["revocation_generation"]
            or str(row["epoch"]) != item["epoch"]
            or row["key_id"] != item["key_id"]
        )
        outcomes["restored_access_credentials"].append("Invalidated" if invalid else "Pending")
    for item in inventory["items"]["restored_invocation_credentials"]:
        row = connection.execute(
            "SELECT revoked_at FROM control.serving_invocation_credentials WHERE id=%s",
            (item["id"],),
        ).fetchone()
        outcomes["restored_invocation_credentials"].append(
            "Revoked" if row is not None and row["revoked_at"] is not None else "Pending"
        )
    for item in inventory["items"]["restored_approved_access_leases"]:
        row = connection.execute(
            "SELECT state,revision,revocation_generation FROM control.access_leases WHERE id=%s",
            (item["id"],),
        ).fetchone()
        revoked = (
            row is not None
            and row["state"] == "Revoked"
            and row["revision"] > item["revision"]
            and row["revocation_generation"] > item["revocation_generation"]
            and connection.execute(
                "SELECT 1 FROM control.access_lease_events WHERE lease_id=%s AND revision=%s AND kind='Revoke'",
                (item["id"], row["revision"]),
            ).fetchone()
            is not None
        )
        outcomes["restored_approved_access_leases"].append("Revoked" if revoked else "Pending")
    command_states = {
        "outbox": ("control.outbox", {"Done"}),
        "serving": ("control.serving_commands", {"Done", "Cancelled"}),
        "scope": ("control.user_serving_scope_commands", {"Done"}),
    }
    for item in inventory["items"]["restored_pending_or_issued_commands"]:
        table, terminal = command_states[item["kind"]]
        row = connection.execute(
            f"SELECT state FROM {table} WHERE id=%s",
            (item["id"],),  # noqa: S608
        ).fetchone()
        outcomes["restored_pending_or_issued_commands"].append(
            "Reconciled" if row is not None and row["state"] in terminal else "Pending"
        )
    for item in inventory["items"]["restored_unresolved_invocation_slots"]:
        slot = connection.execute(
            "SELECT 1 FROM control.serving_invocation_slots WHERE invocation_id=%s",
            (item["invocation_id"],),
        ).fetchone()
        terminal = connection.execute(
            "SELECT 1 FROM control.serving_invocation_terminations WHERE invocation_id=%s "
            "UNION ALL SELECT 1 FROM control.serving_invocations WHERE id=%s AND state='Succeeded'",
            (item["invocation_id"], item["invocation_id"]),
        ).fetchone()
        outcomes["restored_unresolved_invocation_slots"].append(
            "Terminated" if slot is None and terminal is not None else "Pending"
        )
    retained_queries = {
        "restored_unknown_reservations": (
            "SELECT 1 FROM control.reservations WHERE id=%s AND state='Unknown'",
            lambda item: (item["id"],),
        ),
        "restored_unknown_credit_holds": (
            "SELECT 1 FROM control.credit_holds WHERE id=%s AND state='Unknown'",
            lambda item: (item["id"],),
        ),
    }
    for name, (query, parameters) in retained_queries.items():
        for item in inventory["items"][name]:
            retained = connection.execute(query, parameters(item)).fetchone() is not None
            outcomes[name].append("RetainedUnknown" if retained else "InvalidTransition")
    unknown_tables = {
        "attempt": ("control.attempts", "health='Unknown' OR release_state='ReleaseUnknown'"),
        "group": ("control.serving_groups", "state='Unknown'"),
        "deployment": (
            "control.serving_deployments",
            "state IN ('ReservationUnknown','ExecutionUnknown')",
        ),
        "invocation": ("control.serving_invocations", "state IN ('Unknown','Withheld')"),
    }
    for item in inventory["items"]["restored_unknown_executions"]:
        table, predicate = unknown_tables[item["kind"]]
        retained = (
            connection.execute(
                f"SELECT 1 FROM {table} WHERE id=%s AND ({predicate})",  # noqa: S608
                (item["id"],),
            ).fetchone()
            is not None
        )
        outcomes["restored_unknown_executions"].append(
            "RetainedUnknown" if retained else "InvalidTransition"
        )
    return outcomes


def _post_state(credential: Path, inventory):
    with psycopg.connect(_dsn(credential), row_factory=dict_row, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        verify_schema_connection(connection)
        if _target(connection) != inventory["target"]:
            raise ValueError("restore target identity changed")
        return _current_outcomes(connection, inventory)


def _disposition(path: Path, authority, inventory, inventory_sha256, binding_sha256, outcomes):
    value, body = _signed(path, DISPOSITION_CONTRACT, DISPOSITION_DOMAIN, authority)
    fields = {
        "contract",
        "authority_id",
        "epoch",
        "disposition_id",
        "deployment_id",
        "backup_id",
        "reconciliation_bundle_sha256",
        "inventory_sha256",
        "restore_binding_sha256",
        "items",
        "completed_at",
    }
    expected_items = {
        name: [
            {"ordinal": index, "outcome": outcome} for index, outcome in enumerate(outcomes[name])
        ]
        for name in RISK_NAMES
    }
    if (
        set(body) != fields
        or body["deployment_id"] != inventory["deployment_id"]
        or body["backup_id"] != inventory["backup_id"]
        or body["reconciliation_bundle_sha256"] != inventory["reconciliation_bundle_sha256"]
        or body["inventory_sha256"] != inventory_sha256
        or body["restore_binding_sha256"] != binding_sha256
        or body["items"] != expected_items
    ):
        raise ValueError("restore risk disposition source mismatch")
    try:
        if str(UUID(body["disposition_id"])) != body["disposition_id"]:
            raise ValueError
        completed = datetime.fromisoformat(body["completed_at"])
    except (ValueError, TypeError, AttributeError):
        raise ValueError("canonical restore disposition required") from None
    if (
        completed.tzinfo is None
        or completed > datetime.now(UTC)
        or not datetime.fromisoformat(authority["valid_from"])
        <= completed
        <= datetime.fromisoformat(authority["valid_until"])
    ):
        raise ValueError("aware restore disposition timestamp required")
    return _canonical(value), body


def _write_bundle(output: Path, files, manifest):
    raw = _canonical(manifest)
    output = _safe_path(output)
    created = []
    made = False
    try:
        output.mkdir(mode=0o700)
        made = True
        for name, body in sorted(files.items()):
            _write_new(output / name, body, 0o600)
            created.append(output / name)
        _write_new(output / "bundle.json", raw, 0o600)
        created.append(output / "bundle.json")
        descriptor = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except Exception:
        if made:
            for path in reversed(created):
                path.unlink(missing_ok=True)
            try:
                output.rmdir()
            except OSError:
                pass
        raise
    return raw


def _compile(
    quarantine_directory,
    quarantine_sha256,
    reconciliation_directory,
    reconciliation_sha256,
    database_credential,
    inventory_path,
    inventory_sha256,
    binding_path,
    disposition_path,
):
    reconciliation, _, _ = _reconciliation(reconciliation_directory, reconciliation_sha256)
    if reconciliation["quarantine_bundle_sha256"] != quarantine_sha256:
        raise ValueError("quarantine and reconciliation binding changed")
    inventory_raw, inventory = _inventory(inventory_path, inventory_sha256, reconciliation_sha256)
    if any(inventory[name] != reconciliation[name] for name in ("backup_id", "deployment_id")):
        raise ValueError("disposition inventory source changed")
    authorities = _authorities(
        quarantine_directory, quarantine_sha256, reconciliation["deployment_id"]
    )
    binding_raw, binding = _binding(
        binding_path,
        authorities["database-restore-binding"],
        reconciliation,
        inventory,
        inventory_sha256,
        quarantine_directory,
    )
    outcomes = _post_state(database_credential, inventory)
    disposition_raw, disposition = _disposition(
        disposition_path,
        authorities["risk-disposition"],
        inventory,
        inventory_sha256,
        _sha(binding_raw),
        outcomes,
    )
    if datetime.fromisoformat(disposition["completed_at"]) < datetime.fromisoformat(
        binding["completed_at"]
    ):
        raise ValueError("restore disposition predates restore binding")
    handled = all(all(outcome == HANDLED[name] for outcome in outcomes[name]) for name in HANDLED)
    retained = all(
        all(outcome == "RetainedUnknown" for outcome in outcomes[name]) for name in RETAINED
    )
    blockers = []
    for name in RISK_NAMES:
        if any(outcome == "InvalidTransition" for outcome in outcomes[name]):
            blockers.append(f"database-risk:{name}:invalid-transition")
        elif name in RETAINED and outcomes[name]:
            blockers.append(f"database-risk:{name}:retained-unknown")
        elif any(outcome == "Pending" for outcome in outcomes[name]):
            blockers.append(f"database-risk:{name}:pending")
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "backup_id": reconciliation["backup_id"],
        "deployment_id": reconciliation["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "reconciliation_bundle_sha256": reconciliation_sha256,
        "inventory_sha256": inventory_sha256,
        "restore_binding_sha256": _sha(binding_raw),
        "disposition_sha256": _sha(disposition_raw),
        "database_backup_binding_authority_validated": True,
        "database_restore_execution_independently_observed": False,
        "credential_and_command_handling_validated": handled,
        "unknown_retention_validated": retained,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
        "unresolved_blockers": sorted(blockers),
        "cluster_contacted": False,
        "database_changed_by_verifier": False,
        "host_changed": False,
    }
    return inventory_raw, binding_raw, disposition_raw, receipt


def restore_disposition_bundle(*args, output: Path):
    inventory_raw, binding_raw, disposition_raw, receipt = _compile(*args)
    files = {
        "disposition-inventory.json": inventory_raw,
        "restore-binding.json": binding_raw,
        "risk-disposition.json": disposition_raw,
        "disposition-receipt.json": _canonical(receipt),
    }
    manifest = {
        "contract": BUNDLE_CONTRACT,
        "backup_id": receipt["backup_id"],
        "deployment_id": receipt["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "reconciliation_bundle_sha256": receipt["reconciliation_bundle_sha256"],
        "inventory_sha256": receipt["inventory_sha256"],
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "cluster_contacted": False,
        "database_changed_by_verifier": False,
        "host_changed": False,
    }
    manifest_raw = _write_bundle(output, files, manifest)
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": _sha(manifest_raw),
        "database_backup_binding_authority_validated": True,
        "database_restore_execution_independently_observed": False,
        "credential_and_command_handling_validated": receipt[
            "credential_and_command_handling_validated"
        ],
        "unknown_retention_validated": receipt["unknown_retention_validated"],
        "unresolved_blocker_count": len(receipt["unresolved_blockers"]),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "database_changed_by_verifier": False,
        "host_changed": False,
    }


def verify_restore_disposition_bundle(*args, directory: Path, expected_sha256: str):
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected restore disposition bundle SHA-256 required")
    directory = _private_directory(directory, "restore disposition bundle")
    _, manifest_raw = _file(directory / "bundle.json")
    if _sha(manifest_raw) != expected_sha256:
        raise ValueError("restore disposition bundle manifest changed")
    manifest = _json(manifest_raw)
    files = {
        "disposition-inventory.json",
        "restore-binding.json",
        "risk-disposition.json",
        "disposition-receipt.json",
    }
    fields = {
        "contract",
        "backup_id",
        "deployment_id",
        "schema_version",
        "reconciliation_bundle_sha256",
        "inventory_sha256",
        "restore_quarantined",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "support_accepted",
        "files",
        "cluster_contacted",
        "database_changed_by_verifier",
        "host_changed",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest.get("contract") != BUNDLE_CONTRACT
        or manifest.get("schema_version") != SCHEMA_VERSION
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
                "database_changed_by_verifier",
                "host_changed",
            )
        )
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != files
        or {path.name for path in directory.iterdir()} != files | {"bundle.json"}
    ):
        raise ValueError("invalid restore disposition bundle")
    actual = {}
    for name in files:
        _, raw = _file(directory / name)
        if _digest(manifest["files"][name], name) != _sha(raw):
            raise ValueError("restore disposition bundle file changed")
        actual[name] = raw
    inventory_raw, binding_raw, disposition_raw, receipt = _compile(*args)
    expected = {
        "disposition-inventory.json": inventory_raw,
        "restore-binding.json": binding_raw,
        "risk-disposition.json": disposition_raw,
        "disposition-receipt.json": _canonical(receipt),
    }
    if actual != expected:
        raise ValueError("restore disposition bundle source binding changed")
    expected_manifest = {
        "contract": BUNDLE_CONTRACT,
        "backup_id": receipt["backup_id"],
        "deployment_id": receipt["deployment_id"],
        "schema_version": SCHEMA_VERSION,
        "reconciliation_bundle_sha256": receipt["reconciliation_bundle_sha256"],
        "inventory_sha256": receipt["inventory_sha256"],
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "support_accepted": False,
        "files": {name: _sha(raw) for name, raw in sorted(expected.items())},
        "cluster_contacted": False,
        "database_changed_by_verifier": False,
        "host_changed": False,
    }
    if manifest != expected_manifest:
        raise ValueError("restore disposition bundle manifest binding changed")
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": expected_sha256,
        "files_verified": len(files) + 1,
        "database_backup_binding_authority_validated": True,
        "database_restore_execution_independently_observed": False,
        "credential_and_command_handling_validated": receipt[
            "credential_and_command_handling_validated"
        ],
        "unknown_retention_validated": receipt["unknown_retention_validated"],
        "unresolved_blocker_count": len(receipt["unresolved_blockers"]),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "unknown_state_release_authorized": False,
        "database_changed_by_verifier": False,
    }


def restore_disposition_process_gate(*args, process: str, directory: Path, expected_sha256: str):
    if process not in set(PROCESS_ROLES) - {"migration"}:
        raise ValueError("runtime restore disposition process gate required")
    verify_restore_disposition_bundle(*args, directory=directory, expected_sha256=expected_sha256)
    raise ValueError("restore disposition remains quarantined")
