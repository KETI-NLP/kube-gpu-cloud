"""Read-only PostgreSQL restore snapshot and accounting reconciliation."""

import hashlib
from fractions import Fraction
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from gpu_platform.adapters.postgres.database import verify_schema_connection
from gpu_platform.domain.accounting import month_segments
from gpu_platform.domain.credits import Rate, price_usage, rate_digest, rounded, selected_rates
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.deployment import _safe_path, _write_new
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION, _private_bytes
from gpu_platform.entrypoints.restore_quarantine import _canonical, _file, _json, _sha

SNAPSHOT_CONTRACT = "gpu-platform-restore-database-snapshot/v1"
DATABASE_SCHEMAS = ("control", "fake_runtime", "public")
ZERO = hashlib.sha256(b"").hexdigest()


def _dsn(path: Path):
    path = _safe_path(path)
    try:
        value = _private_bytes(path, 8192).decode().strip()
        psycopg.conninfo.conninfo_to_dict(value)
    except (UnicodeDecodeError, ValueError):
        raise ValueError("invalid private restore database credential") from None
    if not value:
        raise ValueError("invalid private restore database credential")
    return value


def _table_state(
    connection,
    *,
    legacy_access_targets=False,
    legacy_rate_window=False,
    legacy_incident_posting=False,
):
    tables = connection.execute(
        """SELECT n.nspname AS schema_name,c.relname AS table_name
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE c.relkind='r' AND n.nspname=ANY(%s)
        ORDER BY n.nspname,c.relname""",
        (list(DATABASE_SCHEMAS),),
    ).fetchall()
    result = {}
    for item in tables:
        name = f"{item['schema_name']}.{item['table_name']}"
        projection = "to_jsonb(t)"
        if legacy_access_targets and name == "control.access_leases":
            if connection.execute(
                "SELECT 1 FROM control.access_leases WHERE serving_group_id IS NOT NULL "
                "OR serving_lws_uid IS NOT NULL LIMIT 1"
            ).fetchone():
                raise ValueError("new access targets were created during legacy restore upgrade")
            projection = "(to_jsonb(t)-'serving_group_id'-'serving_lws_uid')"
        elif legacy_access_targets and name == "control.reader_providers":
            if connection.execute(
                "SELECT 1 FROM control.reader_providers WHERE serving_group_id IS NOT NULL LIMIT 1"
            ).fetchone():
                raise ValueError("new reader targets were created during legacy restore upgrade")
            projection = "(to_jsonb(t)-'serving_group_id')"
        if legacy_rate_window and name == "control.credit_rate_bindings":
            if connection.execute(
                "SELECT 1 FROM control.credit_rate_bindings WHERE start_window_ms<>30000 LIMIT 1"
            ).fetchone():
                raise ValueError("new launch allowance was changed during legacy restore upgrade")
            projection = "(to_jsonb(t)-'start_window_ms')"
        if legacy_incident_posting and name == "control.credit_postings":
            if connection.execute(
                "SELECT 1 FROM control.credit_postings WHERE incident_position IS NOT NULL LIMIT 1"
            ).fetchone():
                raise ValueError(
                    "incident disposition was created during historical restore upgrade"
                )
            projection = "(to_jsonb(t)-'incident_position')"
        rows = connection.execute(
            sql.SQL(
                "SELECT {projection}::text AS body FROM {schema}.{table} AS t ORDER BY {projection}::text"
            ).format(
                projection=sql.SQL(projection),
                schema=sql.Identifier(item["schema_name"]),
                table=sql.Identifier(item["table_name"]),
            )
        ).fetchall()
        digest = hashlib.sha256()
        for row in rows:
            digest.update(row["body"].encode())
            digest.update(b"\n")
        result[name] = {"rows": len(rows), "sha256": digest.hexdigest()}
    sequences = connection.execute(
        """SELECT schemaname,sequencename,last_value,start_value,increment_by,
        max_value,cycle,cache_size FROM pg_sequences
        WHERE schemaname=ANY(%s) ORDER BY schemaname,sequencename""",
        (list(DATABASE_SCHEMAS),),
    ).fetchall()
    for item in sequences:
        name = f"sequence:{item['schemaname']}.{item['sequencename']}"
        result[name] = {"rows": 1, "sha256": _safe_digest((item,))}
    return result


def _ledger(connection):
    intervals = connection.execute("SELECT * FROM control.usage_intervals ORDER BY id").fetchall()
    rows = connection.execute("SELECT * FROM control.ledger ORDER BY id").fetchall()
    expected = {}
    open_intervals = 0
    for interval in intervals:
        if interval["ended_at"] is None:
            open_intervals += 1
            continue
        for start, end, elapsed in month_segments(interval["started_at"], interval["ended_at"]):
            expected[(interval["id"], start)] = {
                "segment_end": end,
                "event_key": f"{interval['id']}:{start.isoformat()}",
                "gpu_ms": int(interval["gpu"]) * elapsed,
                "cpu_millicore_ms": int(interval["cpu"]) * elapsed,
                "memory_byte_ms": int(interval["memory"]) * elapsed,
            }
    actual = {}
    legacy = 0
    duplicate = 0
    for row in rows:
        if row["interval_id"] is None or row["segment_start"] is None:
            legacy += 1
            continue
        key = (row["interval_id"], row["segment_start"])
        if key in actual:
            duplicate += 1
        actual[key] = {
            "segment_end": row["segment_end"],
            "event_key": row["event_key"],
            "gpu_ms": int(row["gpu_ms"]),
            "cpu_millicore_ms": int(row["cpu_millicore_ms"]),
            "memory_byte_ms": int(row["memory_byte_ms"]),
        }
    mismatch = legacy + duplicate
    mismatch += len(set(expected) ^ set(actual))
    mismatch += sum(expected[key] != actual[key] for key in set(expected) & set(actual))
    return {
        "intervals": len(intervals),
        "closed_intervals": len(intervals) - open_intervals,
        "open_intervals": open_intervals,
        "expected_segments": len(expected),
        "stored_segments": len(rows),
        "legacy_segments": legacy,
        "mismatch_count": mismatch,
        "ledger_recomputed": mismatch == 0,
    }


def _rates(connection):
    headers = {
        row["id"]: row
        for row in connection.execute(
            "SELECT * FROM control.rate_versions WHERE state='Published' ORDER BY id"
        ).fetchall()
    }
    result = {}
    invalid = 0
    for version, header in headers.items():
        rows = connection.execute(
            "SELECT * FROM control.rate_rows WHERE version_id=%s ORDER BY tier,resource_class,meter",
            (version,),
        ).fetchall()
        values = tuple(
            Rate(
                row["tier"],
                row["resource_class"],
                row["meter"],
                int(row["basis_quantity"]),
                int(row["basis_ms"]),
                int(row["price_microcredits"]),
            )
            for row in rows
        )
        if rate_digest(values) != header["content_hash"]:
            invalid += 1
        result[version] = values
    return result, invalid


def _balance_rows(connection):
    return connection.execute(
        """SELECT a.id AS account_id,p.id AS period_id,p.starts_at,p.ends_at,
        coalesce((SELECT sum(g.amount_microcredits) FROM control.credit_grants g
          WHERE g.account_id=a.id AND g.period_id=p.id),0) AS granted,
        coalesce((SELECT sum(c.cost_microcredits) FROM control.credit_costs c
          JOIN control.credit_rounding_groups r ON r.id=c.group_id
          WHERE r.account_id=a.id AND r.period_id=p.id),0) AS charged,
        coalesce((SELECT sum(h.unconsumed_microcredits) FROM control.credit_holds h
          WHERE h.account_id=a.id AND h.period_id=p.id AND h.state<>'Released'),0) AS held,
        coalesce((SELECT sum(h.provisional_microcredits) FROM control.credit_holds h
          WHERE h.account_id=a.id AND h.period_id=p.id AND h.state<>'Released'),0) AS provisional,
        (SELECT count(*) FROM control.credit_holds h WHERE h.account_id=a.id
          AND h.period_id=p.id AND h.state='Unknown') AS unknown_holds
        FROM control.billing_accounts a JOIN control.credit_periods p ON p.account_id=a.id
        ORDER BY a.id,p.starts_at,p.id"""
    ).fetchall()


def _safe_digest(rows):
    values = []
    for row in rows:
        values.append(
            {
                key: value.isoformat()
                if hasattr(value, "isoformat")
                else str(value)
                if not isinstance(value, (str, int, bool, type(None)))
                else value
                for key, value in row.items()
            }
        )
    return _sha(_canonical(values)) if values else ZERO


def _credit(connection):
    rates, rate_mismatches = _rates(connection)
    usage = connection.execute(
        """SELECT u.*,l.gpu_ms,l.cpu_millicore_ms,l.memory_byte_ms,
        s.version_id,s.tier,s.classes FROM control.priced_usage u
        JOIN control.ledger l ON l.id=u.ledger_id
        JOIN control.attempts a ON a.id=l.attempt_id
        JOIN control.credit_snapshots s ON s.workload_id=a.workload_id
        ORDER BY u.created_at,u.id"""
    ).fetchall()
    usage_mismatches = 0
    exact_by_group: dict[object, Fraction] = {}
    for row in usage:
        version_rates = rates.get(row["version_id"])
        if version_rates is None:
            usage_mismatches += 1
            continue
        try:
            exact = price_usage(
                selected_rates(version_rates, row["tier"], row["classes"]),
                {
                    "gpu": int(row["gpu_ms"]),
                    "cpu": int(row["cpu_millicore_ms"]),
                    "memory": int(row["memory_byte_ms"]),
                },
            )
        except (Problem, ValueError):
            usage_mismatches += 1
            continue
        stored = Fraction(int(row["exact_numerator"]), int(row["exact_denominator"]))
        if exact != stored:
            usage_mismatches += 1
        exact_by_group[row["group_id"]] = exact_by_group.get(row["group_id"], Fraction()) + stored
    charge_rows = connection.execute(
        """SELECT group_id,coalesce(sum(amount_microcredits),0) AS amount
        FROM control.credit_postings WHERE kind='Charge' GROUP BY group_id"""
    ).fetchall()
    charges = {row["group_id"]: int(row["amount"]) for row in charge_rows}
    groups = connection.execute(
        "SELECT * FROM control.credit_rounding_groups ORDER BY id"
    ).fetchall()
    group_mismatches = 0
    for group in groups:
        exact = exact_by_group.get(group["id"], Fraction())
        stored = Fraction(int(group["exact_numerator"]), int(group["exact_denominator"]))
        posted = int(group["posted_microcredits"])
        if stored != exact or posted != rounded(exact) or charges.get(group["id"], 0) != posted:
            group_mismatches += 1
    grant_mismatches = connection.execute(
        """SELECT
        (SELECT count(*) FROM control.credit_grants g LEFT JOIN control.credit_postings p
          ON p.grant_id=g.id AND p.kind='Grant'
          WHERE p.id IS NULL OR p.amount_microcredits<>g.amount_microcredits)
        +(SELECT count(*) FROM control.credit_postings p LEFT JOIN control.credit_grants g
          ON g.id=p.grant_id WHERE p.kind='Grant' AND g.id IS NULL) AS n"""
    ).fetchone()["n"]
    hold_rows = connection.execute(
        """SELECT h.id,h.finalized_microcredits,
        coalesce((SELECT sum(p.amount_microcredits) FROM control.credit_postings p
          JOIN control.priced_usage u ON u.id=p.priced_usage_id
          JOIN control.ledger l ON l.id=u.ledger_id
          WHERE p.kind='Charge' AND l.attempt_id=h.attempt_id),0) AS charged
        FROM control.credit_holds h ORDER BY h.id"""
    ).fetchall()
    hold_mismatches = sum(
        int(row["finalized_microcredits"]) != int(row["charged"]) for row in hold_rows
    )
    balances = _balance_rows(connection)
    mismatches = (
        rate_mismatches
        + usage_mismatches
        + group_mismatches
        + int(grant_mismatches)
        + hold_mismatches
    )
    return {
        "published_rate_versions": len(rates),
        "priced_usage_rows": len(usage),
        "rounding_groups": len(groups),
        "hold_rows": len(hold_rows),
        "balance_periods": len(balances),
        "balance_sha256": _safe_digest(balances),
        "mismatch_count": mismatches,
        "credit_recomputed": mismatches == 0,
        "balance_recomputed": mismatches == 0,
    }


def _count(connection, statement):
    return int(connection.execute(statement).fetchone()["n"])


def _graph(connection, schema_version=SCHEMA_VERSION):
    pending_commands = """SELECT (SELECT count(*) FROM control.outbox WHERE state<>'Done')
        +(SELECT count(*) FROM control.serving_commands WHERE state NOT IN ('Done','Cancelled'))"""
    if schema_version >= 56:
        pending_commands += """
        +(SELECT count(*) FROM control.user_serving_scope_commands
          WHERE state IN ('Ready','Claimed'))"""
    pending_commands += " AS n"
    values = {
        "external_identities": _count(
            connection, "SELECT count(*) AS n FROM control.external_identities"
        ),
        "user_specs": _count(connection, "SELECT count(*) AS n FROM control.workloads"),
        "pending_or_issued_commands": _count(
            connection,
            pending_commands,
        ),
        "open_intervals": _count(
            connection, "SELECT count(*) AS n FROM control.usage_intervals WHERE ended_at IS NULL"
        ),
        "closed_intervals": _count(
            connection,
            "SELECT count(*) AS n FROM control.usage_intervals WHERE ended_at IS NOT NULL",
        ),
        "unknown_holds": _count(
            connection, "SELECT count(*) AS n FROM control.credit_holds WHERE state='Unknown'"
        ),
        "placement_or_backend_generations": _count(
            connection,
            """SELECT (SELECT count(*) FROM control.user_serving_placements)
            +(SELECT count(*) FROM control.serving_backends) AS n""",
        ),
        "unresolved_invocations": _count(
            connection, "SELECT count(*) AS n FROM control.serving_invocation_slots"
        ),
        "access_leases": _count(connection, "SELECT count(*) AS n FROM control.access_leases"),
        "observer_raw_batches": _count(
            connection, "SELECT count(*) AS n FROM control.observation_batches"
        ),
        "checkpoint_lineage": _count(
            connection,
            """SELECT (SELECT count(*) FROM control.checkpoints)
            +(SELECT count(*) FROM control.checkpoint_resumes)
            +(SELECT count(*) FROM control.user_checkpoint_groups)
            +(SELECT count(*) FROM control.user_checkpoint_restores) AS n""",
        ),
    }
    return values


def _risks(connection, schema_version=SCHEMA_VERSION):
    values = {
        "restored_access_credentials": _count(
            connection, "SELECT count(*) AS n FROM control.access_credentials"
        ),
        "restored_invocation_credentials": _count(
            connection, "SELECT count(*) AS n FROM control.serving_invocation_credentials"
        ),
        "restored_approved_access_leases": _count(
            connection, "SELECT count(*) AS n FROM control.access_leases WHERE state='Approved'"
        ),
        "restored_pending_or_issued_commands": _graph(connection, schema_version)[
            "pending_or_issued_commands"
        ],
        "restored_unresolved_invocation_slots": _count(
            connection, "SELECT count(*) AS n FROM control.serving_invocation_slots"
        ),
        "restored_unknown_reservations": _count(
            connection, "SELECT count(*) AS n FROM control.reservations WHERE state='Unknown'"
        ),
        "restored_unknown_credit_holds": _count(
            connection, "SELECT count(*) AS n FROM control.credit_holds WHERE state='Unknown'"
        ),
        "restored_unknown_executions": _count(
            connection,
            """SELECT (SELECT count(*) FROM control.attempts WHERE health='Unknown' OR release_state='ReleaseUnknown')
            +(SELECT count(*) FROM control.serving_groups WHERE state='Unknown')
            +(SELECT count(*) FROM control.serving_deployments WHERE state IN ('ReservationUnknown','ExecutionUnknown'))
            +(SELECT count(*) FROM control.serving_invocations WHERE state IN ('Unknown','Withheld')) AS n""",
        ),
    }
    blockers = sorted(name for name, count in values.items() if count)
    return {"counts": values, "blockers": blockers}


def _populated_operational_graph(graph, ledger, credit):
    """Require real user/accounting history, not manufactured pending risks.

    A healthy deployment can legitimately have no Unknown hold, open interval,
    pending command, access lease, invocation, checkpoint, or serving backend.
    Those categories remain captured as restore risks when present, but are not
    prerequisites for proving that a database contains an operational graph.
    """
    return (
        graph["user_specs"] >= 1
        and graph["closed_intervals"] >= 1
        and ledger["closed_intervals"] >= 1
        and ledger["stored_segments"] >= 1
        and credit["published_rate_versions"] >= 1
        and credit["priced_usage_rows"] >= 1
        and credit["hold_rows"] >= 1
        and credit["balance_periods"] >= 1
    )


def _read(connection, *, require_populated_graph=False):
    """Existing reconciliation over a caller-owned read-only snapshot transaction."""
    if connection.execute("SHOW transaction_read_only").fetchone()["transaction_read_only"] != "on":
        raise RuntimeError("restore audit transaction is not read-only")
    migrations = verify_schema_connection(connection)
    tables = _table_state(connection)
    ledger = _ledger(connection)
    credit = _credit(connection)
    graph = _graph(connection)
    risks = _risks(connection)
    if require_populated_graph and not _populated_operational_graph(graph, ledger, credit):
        raise ValueError("restore drill graph is incomplete")
    integrity_blockers = []
    if not ledger["ledger_recomputed"]:
        integrity_blockers.append("ledger-reconciliation-mismatch")
    if not credit["credit_recomputed"]:
        integrity_blockers.append("credit-reconciliation-mismatch")
    core = {
        "schema_version": SCHEMA_VERSION,
        "migration_count": migrations,
        "tables": tables,
        "ledger": ledger,
        "credit": credit,
        "graph": graph,
        "restored_risks": risks,
        "integrity_blockers": integrity_blockers,
        "populated_graph_required": require_populated_graph,
    }
    return {
        "contract": SNAPSHOT_CONTRACT,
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


def _audit(dsn, *, require_populated_graph):
    with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        # Session time zones must not change canonical table/Credit fingerprints.
        connection.execute("SET LOCAL TimeZone='UTC'")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        return _read(connection, require_populated_graph=require_populated_graph)


def _validate_snapshot(value):
    fields = {
        "contract",
        "schema_version",
        "migration_count",
        "tables",
        "ledger",
        "credit",
        "graph",
        "restored_risks",
        "integrity_blockers",
        "populated_graph_required",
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
        or value.get("contract") != SNAPSHOT_CONTRACT
        or value.get("schema_version") != SCHEMA_VERSION
        or value.get("restore_quarantined") is not True
        or value.get("database_read_only") is not True
        or any(value.get(name) is not False for name in denied)
        or not isinstance(value.get("populated_graph_required"), bool)
    ):
        raise ValueError("exact fail-closed restore database snapshot required")
    core = {
        key: value[key]
        for key in (
            "schema_version",
            "migration_count",
            "tables",
            "ledger",
            "credit",
            "graph",
            "restored_risks",
            "integrity_blockers",
            "populated_graph_required",
        )
    }
    if value.get("database_state_sha256") != _sha(_canonical(core)):
        raise ValueError("restore database snapshot digest mismatch")
    return value


def database_snapshot(credential: Path, output: Path, *, require_populated_graph=False):
    value = _audit(_dsn(credential), require_populated_graph=require_populated_graph)
    raw = _canonical(value)
    output = _safe_path(output)
    _write_new(output, raw, 0o600)
    return {
        "contract": SNAPSHOT_CONTRACT,
        "snapshot_sha256": _sha(raw),
        "schema_version": SCHEMA_VERSION,
        "table_count": len(value["tables"]),
        "database_state_sha256": value["database_state_sha256"],
        "ledger_recomputed": value["ledger"]["ledger_recomputed"],
        "credit_recomputed": value["credit"]["credit_recomputed"],
        "balance_recomputed": value["credit"]["balance_recomputed"],
        "risk_blocker_count": len(value["restored_risks"]["blockers"]),
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "database_read_only": True,
        "cluster_contacted": False,
        "host_changed": False,
        "support_accepted": False,
    }


def verify_restored_database(credential: Path, snapshot: Path, expected_sha256: str):
    _, raw = _file(snapshot)
    if _sha(raw) != expected_sha256:
        raise ValueError("restore database snapshot changed")
    expected = _validate_snapshot(_json(raw))
    actual = _audit(_dsn(credential), require_populated_graph=expected["populated_graph_required"])
    if actual != expected:
        raise ValueError("restored database state differs from backup snapshot")
    return {
        "contract": SNAPSHOT_CONTRACT,
        "snapshot_sha256": expected_sha256,
        "schema_version": SCHEMA_VERSION,
        "table_count": len(actual["tables"]),
        "database_state_sha256": actual["database_state_sha256"],
        "ledger_recomputed": actual["ledger"]["ledger_recomputed"],
        "credit_recomputed": actual["credit"]["credit_recomputed"],
        "balance_recomputed": actual["credit"]["balance_recomputed"],
        "risk_blocker_count": len(actual["restored_risks"]["blockers"]),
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
