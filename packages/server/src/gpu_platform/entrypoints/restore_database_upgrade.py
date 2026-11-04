"""Fail-closed schema 053, 062 or 066 to current restore-upgrade reconciliation."""

from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from gpu_platform.adapters.postgres.database import expected_migrations, verify_schema_connection
from gpu_platform.entrypoints.deployment import _safe_path, _write_new
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform.entrypoints.restore_database_audit import (
    _credit,
    _dsn,
    _graph,
    _ledger,
    _risks,
    _table_state,
)
from gpu_platform.entrypoints.restore_quarantine import _canonical, _file, _json, _sha

SOURCE_SCHEMA_VERSION = 53
SOURCE_SCHEMA_VERSIONS = frozenset({53, 62, 66, 67})
TARGET_SCHEMA_VERSION = 68
UPGRADE_SNAPSHOT_CONTRACT = "gpu-platform-restore-database-upgrade-snapshot/v1"
NEW_EMPTY_TABLES = frozenset(
    {
        "control.serving_observation_links",
        "control.serving_observation_link_revocations",
        "control.user_serving_engine_profiles",
        "control.user_serving_scopes",
        "control.user_serving_scope_objects",
        "control.user_serving_scope_commands",
        "control.user_serving_scope_events",
        "control.operating_bootstraps",
        "control.observation_source_registration_times",
        "control.serving_usage_candidate_provenance",
        "control.allocation_authority_sources",
        "control.allocation_authority_registrations",
        "control.allocation_authority_sessions",
        "control.allocation_authority_snapshots",
        "control.allocation_authority_conflicts",
        "control.release_authority_sources",
        "control.release_authority_registrations",
        "control.release_authority_sessions",
        "control.release_authority_facts",
        "control.release_authority_conflicts",
        "control.serving_release_candidate_provenance",
        "control.runtime_operating_pins",
        "control.runtime_operating_returns",
    }
)
NEW_SEQUENCES = frozenset({"sequence:control.user_serving_scope_events_position_seq"})


def _check_profile():
    if SCHEMA_VERSION != TARGET_SCHEMA_VERSION:
        raise RuntimeError("restore upgrade profile does not match the installed release")


def _source_version(version):
    if type(version) is not int or version not in SOURCE_SCHEMA_VERSIONS:
        raise ValueError("supported restore source schema must be 053 or 062 or 066 or 067")
    return version


def _added_objects(version):
    _source_version(version)
    if version in {66, 67}:
        return frozenset(), frozenset()
    return (
        (NEW_EMPTY_TABLES, NEW_SEQUENCES)
        if version == 53
        else (
            frozenset({"control.runtime_operating_pins", "control.runtime_operating_returns"}),
            frozenset(),
        )
    )


def _source_migrations(source_schema_version=SOURCE_SCHEMA_VERSION):
    _check_profile()
    version = _source_version(source_schema_version)
    selected = {
        name: digest
        for name, digest in expected_migrations().items()
        if name[:3].isdigit() and int(name[:3]) <= version
    }
    versions = sorted(int(name[:3]) for name in selected)
    if versions != list(range(1, version + 1)):
        raise RuntimeError("installed source migration profile is incomplete")
    return selected


def _verify_source_schema(connection, source_schema_version=SOURCE_SCHEMA_VERSION):
    expected = _source_migrations(source_schema_version)
    rows = connection.execute("SELECT name,checksum FROM public.schema_migrations").fetchall()
    actual = {row["name"]: row["checksum"] for row in rows}
    if actual != expected:
        raise RuntimeError(
            f"database is not the exact schema {source_schema_version:03d} restore source"
        )
    return len(actual)


def _read(connection, migrations, source_schema_version=SOURCE_SCHEMA_VERSION):
    tables = _table_state(connection)
    ledger = _ledger(connection)
    credit = _credit(connection)
    graph = _graph(connection, source_schema_version)
    risks = _risks(connection, source_schema_version)
    if source_schema_version == 53 and any(count < 1 for count in graph.values()):
        raise ValueError("historical restore drill graph is incomplete")
    integrity_blockers = []
    if not ledger["ledger_recomputed"]:
        integrity_blockers.append("ledger-reconciliation-mismatch")
    if not credit["credit_recomputed"]:
        integrity_blockers.append("credit-reconciliation-mismatch")
    core = {
        "source_schema_version": source_schema_version,
        "migration_count": migrations,
        "tables": tables,
        "ledger": ledger,
        "credit": credit,
        "graph": graph,
        "restored_risks": risks,
        "integrity_blockers": integrity_blockers,
    }
    return {
        "contract": UPGRADE_SNAPSHOT_CONTRACT,
        **core,
        "database_state_sha256": _sha(_canonical(core)),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "database_read_only": True,
        "cluster_contacted": False,
        "host_changed": False,
        "support_accepted": False,
    }


def _historical_audit(dsn, source_schema_version=SOURCE_SCHEMA_VERSION):
    _source_version(source_schema_version)
    with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        if source_schema_version in {66, 67}:
            # Match the exported backup snapshot, independently of client/server time zones.
            # Older 053/062 snapshot fingerprints keep their original comparison convention.
            connection.execute("SET LOCAL TimeZone='UTC'")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        readonly = connection.execute("SHOW transaction_read_only").fetchone()
        if readonly is None or readonly["transaction_read_only"] != "on":
            raise RuntimeError("historical restore audit transaction is not read-only")
        return _read(
            connection,
            _verify_source_schema(connection, source_schema_version),
            source_schema_version,
        )


def _validate_snapshot(value):
    fields = {
        "contract",
        "source_schema_version",
        "migration_count",
        "tables",
        "ledger",
        "credit",
        "graph",
        "restored_risks",
        "integrity_blockers",
        "database_state_sha256",
        "restore_quarantined",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "database_read_only",
        "cluster_contacted",
        "host_changed",
        "support_accepted",
    }
    denied = (
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "cluster_contacted",
        "host_changed",
        "support_accepted",
    )
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or value.get("contract") != UPGRADE_SNAPSHOT_CONTRACT
        or type(value.get("source_schema_version")) is not int
        or value.get("source_schema_version") not in SOURCE_SCHEMA_VERSIONS
        or type(value.get("migration_count")) is not int
        or value.get("migration_count") != value.get("source_schema_version")
        or value.get("restore_quarantined") is not True
        or value.get("database_read_only") is not True
        or any(value.get(name) is not False for name in denied)
    ):
        raise ValueError("exact fail-closed historical database snapshot required")
    core = {
        key: value[key]
        for key in (
            "source_schema_version",
            "migration_count",
            "tables",
            "ledger",
            "credit",
            "graph",
            "restored_risks",
            "integrity_blockers",
        )
    }
    if value.get("database_state_sha256") != _sha(_canonical(core)):
        raise ValueError("historical database snapshot digest mismatch")
    return value


def historical_database_snapshot(
    credential: Path, output: Path, *, source_schema_version=SOURCE_SCHEMA_VERSION
):
    _source_version(source_schema_version)
    value = _historical_audit(_dsn(credential), source_schema_version)
    raw = _canonical(value)
    output = _safe_path(output)
    _write_new(output, raw, 0o600)
    return {
        "contract": UPGRADE_SNAPSHOT_CONTRACT,
        "snapshot_sha256": _sha(raw),
        "source_schema_version": source_schema_version,
        "target_schema_version": TARGET_SCHEMA_VERSION,
        "table_count": len(value["tables"]),
        "database_state_sha256": value["database_state_sha256"],
        "ledger_recomputed": value["ledger"]["ledger_recomputed"],
        "credit_recomputed": value["credit"]["credit_recomputed"],
        "balance_recomputed": value["credit"]["balance_recomputed"],
        "risk_blocker_count": len(value["restored_risks"]["blockers"]),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "database_read_only": True,
        "cluster_contacted": False,
        "host_changed": False,
        "support_accepted": False,
    }


def _current_audit(dsn, source_schema_version=SOURCE_SCHEMA_VERSION):
    _check_profile()
    _, new_sequences = _added_objects(source_schema_version)
    with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        if source_schema_version in {66, 67}:
            connection.execute("SET LOCAL TimeZone='UTC'")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        readonly = connection.execute("SHOW transaction_read_only").fetchone()
        if readonly is None or readonly["transaction_read_only"] != "on":
            raise RuntimeError("upgraded restore audit transaction is not read-only")
        migrations = verify_schema_connection(connection)
        tables = _table_state(
            connection,
            legacy_access_targets=source_schema_version < 63,
            legacy_rate_window=source_schema_version < 67,
            legacy_incident_posting=True,
        )
        ledger = _ledger(connection)
        credit = _credit(connection)
        graph = _graph(connection)
        risks = _risks(connection)
        sequence_values = (
            {
                "sequence:" + row["schemaname"] + "." + row["sequencename"]: row["last_value"]
                for row in connection.execute(
                    """SELECT schemaname,sequencename,last_value FROM pg_sequences
                WHERE schemaname='control' AND sequencename='user_serving_scope_events_position_seq'"""
                ).fetchall()
            }
            if new_sequences
            else {}
        )
        return {
            "migration_count": migrations,
            "tables": tables,
            "ledger": ledger,
            "credit": credit,
            "graph": graph,
            "restored_risks": risks,
            "new_sequence_values": sequence_values,
        }


def verify_upgraded_database(credential: Path, snapshot: Path, expected_sha256: str):
    _, raw = _file(snapshot)
    if _sha(raw) != expected_sha256:
        raise ValueError("historical database snapshot changed")
    before = _validate_snapshot(_json(raw))
    version = before["source_schema_version"]
    new_tables, new_sequences = _added_objects(version)
    after = _current_audit(_dsn(credential), version)
    old_tables = before["tables"]
    current_tables = after["tables"]
    preserved = set(old_tables) - {"public.schema_migrations"}
    if any(current_tables.get(name) != old_tables[name] for name in preserved):
        raise ValueError("historical database state changed during upgrade")
    new_objects = set(current_tables) - set(old_tables)
    if new_objects != new_tables | new_sequences:
        raise ValueError("unexpected schema objects after database upgrade")
    if (
        any(current_tables[name]["rows"] != 0 for name in new_tables)
        or set(after["new_sequence_values"]) != new_sequences
        or any(value is not None for value in after["new_sequence_values"].values())
    ):
        raise ValueError("database upgrade manufactured runtime state")
    for field in ("ledger", "credit", "graph", "restored_risks"):
        if after[field] != before[field]:
            raise ValueError("database upgrade changed reconciled state")
    return {
        "contract": UPGRADE_SNAPSHOT_CONTRACT,
        "snapshot_sha256": expected_sha256,
        "source_schema_version": version,
        "target_schema_version": TARGET_SCHEMA_VERSION,
        "migrations_appended": TARGET_SCHEMA_VERSION - version,
        "preserved_object_count": len(preserved),
        "new_empty_table_count": len(new_tables),
        "historical_state_preserved": True,
        "ledger_recomputed": after["ledger"]["ledger_recomputed"],
        "credit_recomputed": after["credit"]["credit_recomputed"],
        "balance_recomputed": after["credit"]["balance_recomputed"],
        "risk_blocker_count": len(after["restored_risks"]["blockers"]),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "database_read_only": True,
        "cluster_contacted": False,
        "host_changed": False,
        "support_accepted": False,
    }
