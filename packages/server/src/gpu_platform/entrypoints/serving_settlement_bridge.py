"""Read-only binding of authority relay evidence to existing serving settlement state.

The command never reports usage, settles a group, releases quota/Credit, or changes
source state.  It only seals an exact snapshot produced by the existing metering UoW.
"""

import argparse
import hashlib
import json
import os
import stat
from pathlib import Path
from uuid import UUID

import psycopg
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.authority_acceptance import (
    RELEASE_CAPABILITIES,
    authority_binding_scope,
    validate_authority_acceptance_receipt,
)
from psycopg.rows import dict_row

from gpu_platform.adapters.postgres.database import verify_schema_connection
from gpu_platform.adapters.postgres.serving_metering import ServingMetering
from gpu_platform.adapters.postgres.serving_observations import ServingObservations
from gpu_platform.domain.accounting import month_segments
from gpu_platform.entrypoints.deployment import _safe_path
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION, _private_bytes
from gpu_platform.entrypoints.restore_database_audit import _credit, _ledger

SPEC_CONTRACT = "gpu-platform-serving-settlement-bridge-spec/v1"
RECEIPT_CONTRACT = "gpu-platform-serving-settlement-bridge/v1"
MAX_DOCUMENT = 1024 * 1024
ZERO = hashlib.sha256(b"").hexdigest()


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _uuid(value, reason):
    try:
        _require(type(value) is str and str(UUID(value)) == value, reason)
    except (ValueError, TypeError, AttributeError):
        raise ValueError(reason) from None
    return value


def _sha(value):
    return (
        type(value) is str
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _json(raw, reason):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, reason)
            result[key] = value
        return result

    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        raise ValueError(reason) from None


def _private_json(path, reason):
    path = _safe_path(path)
    raw = _private_bytes(path, MAX_DOCUMENT)
    value = _json(raw, reason)
    _require(canonical(value) == raw, reason)
    return path, raw, value


def _spec(path):
    _, raw, value = _private_json(path, "InvalidServingSettlementBridgeSpec")
    fields = {
        "contract",
        "run_id",
        "tenant_id",
        "project_id",
        "group_id",
        "attempt_id",
        "settlement_id",
        "authority_receipt_file",
        "authority_receipt_sha256",
    }
    _require(
        type(value) is dict and set(value) == fields and value["contract"] == SPEC_CONTRACT,
        "InvalidServingSettlementBridgeSpec",
    )
    for field in (
        "run_id",
        "tenant_id",
        "project_id",
        "group_id",
        "attempt_id",
        "settlement_id",
    ):
        _uuid(value[field], "InvalidServingSettlementBridgeSpec")
    _safe_path(value["authority_receipt_file"])
    _require(_sha(value["authority_receipt_sha256"]), "InvalidServingSettlementBridgeSpec")
    return value, hashlib.sha256(raw).hexdigest()


def _authority(spec):
    _, raw, value = _private_json(
        spec["authority_receipt_file"], "InvalidAuthorityAcceptanceReceipt"
    )
    _require(
        hashlib.sha256(raw).hexdigest() == spec["authority_receipt_sha256"],
        "AuthorityAcceptanceReceiptHashMismatch",
    )
    validate_authority_acceptance_receipt(value)
    _require(value["run_id"] == spec["run_id"], "AuthorityAcceptanceRunMismatch")
    return value


def _database_credential(path):
    path = _safe_path(path)
    try:
        value = _private_bytes(path, 8192).decode().strip()
        psycopg.conninfo.conninfo_to_dict(value)
    except (UnicodeDecodeError, ValueError):
        raise ValueError("InvalidServingSettlementDatabaseCredential") from None
    _require(value, "InvalidServingSettlementDatabaseCredential")
    return value


def _one(connection, statement, values, reason):
    rows = connection.execute(statement, values).fetchall()
    _require(len(rows) == 1, reason)
    return rows[0]


def _source_current(connection, source, spec, authority):
    allocation = source["kind"] == "allocation"
    prefix = "allocation" if allocation else "release"
    row = _one(
        connection,
        f"SELECT * FROM control.{prefix}_authority_sources WHERE id=%s",
        (source["source_id"],),
        "AuthoritySourceNotCurrent",
    )
    registration = row["body"]["registration"]
    binding, boot_id = authority_binding_scope(authority, source["node_uid"])
    expected_capabilities = ["allocation_authority"] if allocation else source["capabilities"]
    _require(
        not row["revoked"]
        and str(row["epoch"]) == source["epoch"]
        and row["revision"] == source["registration_revision"]
        and str(row["tenant_id"]) == spec["tenant_id"]
        and str(row["project_id"]) == spec["project_id"]
        and digest(row["body"]) == source["registration_digest"]
        and registration["source_id"] == source["source_id"]
        and registration["epoch"] == source["epoch"]
        and registration["revision"] == source["registration_revision"]
        and registration["capabilities"] == expected_capabilities
        and registration["scope"]["cluster_uid"] == authority["cluster_uid"]
        and registration["scope"]["node_uid"] == source["node_uid"]
        and registration["authority_binding"] == binding
        and (boot_id is None or registration["scope"]["boot_id"] == boot_id),
        "AuthoritySourceNotCurrent",
    )
    sessions = {}
    for expected in source["sessions"]:
        current = _one(
            connection,
            f"SELECT * FROM control.{prefix}_authority_sessions WHERE id=%s AND source_id=%s",
            (expected["session_id"], source["source_id"]),
            "AuthoritySessionNotCurrent",
        )
        _require(
            str(current["epoch"]) == source["epoch"]
            and current["conflict"] is False
            and current["head_sequence"] == expected["head_sequence"]
            and current["maximum_sequence"] == expected["head_sequence"]
            and current["head_hash"] == expected["head_hash"],
            "AuthoritySessionNotCurrent",
        )
        sessions[expected["session_id"]] = expected
    return sessions


def _authority_provenance(authority, release_snapshot, *, operating=False):
    capabilities = ("operational_release",) if operating else RELEASE_CAPABILITIES
    count = 4 if operating else 8
    rows = [
        row
        for row in release_snapshot.get("provenance", ())
        if type(row) is dict and row.get("kind") in {"allocation", *capabilities}
    ]
    _require(
        len(rows) == count and len({row.get("source_id") for row in rows}) == count,
        "ExactAuthorityProvenanceRequired",
    )
    expected = {source["source_id"]: source for source in authority["sources"]}
    _require(set(expected) == {row.get("source_id") for row in rows}, "AuthoritySourceSetChanged")
    for row in rows:
        source = expected[row["source_id"]]
        capability = "allocation_authority" if row["kind"] == "allocation" else row["kind"]
        sessions = {item["session_id"]: item for item in source["sessions"]}
        session = sessions.get(row.get("session_id"))
        _require(
            source["capabilities"] == [capability]
            and row.get("source_epoch") == source["epoch"]
            and row.get("source_revision") == source["registration_revision"]
            and row.get("registration_digest") == source["registration_digest"]
            and session is not None
            and row.get("sequence") == session["head_sequence"]
            and row.get("head_hash") == session["head_hash"],
            "AuthorityProvenanceChanged",
        )
    return rows


def _identity_current(connection, group, settlement, sources):
    owners = {str(source["owner_id"]) for source in sources}
    principals = owners | {
        str(settlement["requester_id"]),
        str(settlement["decider_id"]),
    }
    rows = connection.execute(
        "SELECT id,disabled,policy_admin FROM control.principals WHERE tenant_id=%s AND id=ANY(%s)",
        (group["tenant_id"], list(principals)),
    ).fetchall()
    current = {str(row["id"]): row for row in rows}
    _require(
        set(current) == principals and all(not row["disabled"] for row in current.values()),
        "ServingSettlementAuthorityRevoked",
    )
    for principal in (str(settlement["requester_id"]), str(settlement["decider_id"])):
        _require(current[principal]["policy_admin"], "ServingSettlementAuthorityRevoked")
    _require(
        len(principals) == len(owners) + 2
        and str(settlement["requester_id"]) != str(settlement["decider_id"]),
        "ServingSettlementSeparationChanged",
    )


def _accounting(connection, attempt_id):
    intervals = connection.execute(
        "SELECT * FROM control.usage_intervals WHERE attempt_id=%s ORDER BY id", (attempt_id,)
    ).fetchall()
    _require(intervals and all(row["ended_at"] is not None for row in intervals), "UsageOpen")
    expected = {}
    for interval in intervals:
        for start, end, elapsed in month_segments(interval["started_at"], interval["ended_at"]):
            expected[(interval["id"], start)] = {
                "segment_end": end,
                "event_key": f"{interval['id']}:{start.isoformat()}",
                "gpu_ms": int(interval["gpu"]) * elapsed,
                "cpu_millicore_ms": int(interval["cpu"]) * elapsed,
                "memory_byte_ms": int(interval["memory"]) * elapsed,
            }
    ledger = connection.execute(
        "SELECT * FROM control.ledger WHERE attempt_id=%s ORDER BY interval_id,segment_start,id",
        (attempt_id,),
    ).fetchall()
    actual = {
        (row["interval_id"], row["segment_start"]): {
            "segment_end": row["segment_end"],
            "event_key": row["event_key"],
            "gpu_ms": int(row["gpu_ms"]),
            "cpu_millicore_ms": int(row["cpu_millicore_ms"]),
            "memory_byte_ms": int(row["memory_byte_ms"]),
        }
        for row in ledger
        if row["interval_id"] is not None and row["segment_start"] is not None
    }
    _require(len(actual) == len(ledger) and actual == expected, "ServingLedgerMismatch")
    hold = _one(
        connection,
        "SELECT * FROM control.credit_holds WHERE attempt_id=%s",
        (attempt_id,),
        "ServingCreditHoldMismatch",
    )
    charge = connection.execute(
        """SELECT coalesce(sum(p.amount_microcredits),0) AS amount
        FROM control.credit_postings p JOIN control.priced_usage u ON u.id=p.priced_usage_id
        JOIN control.ledger l ON l.id=u.ledger_id
        WHERE p.kind='Charge' AND l.attempt_id=%s""",
        (attempt_id,),
    ).fetchone()
    charged = int(charge["amount"])
    _require(
        hold["state"] == "Released"
        and int(hold["unconsumed_microcredits"]) == 0
        and int(hold["provisional_microcredits"]) == 0
        and int(hold["finalized_microcredits"]) == charged,
        "ServingCreditHoldMismatch",
    )
    return {
        "usage_interval_count": len(intervals),
        "ledger_segment_count": len(ledger),
        "ledger_sha256": digest(
            [
                {
                    "event_key": row["event_key"],
                    "gpu_ms": int(row["gpu_ms"]),
                    "cpu_millicore_ms": int(row["cpu_millicore_ms"]),
                    "memory_byte_ms": int(row["memory_byte_ms"]),
                }
                for row in ledger
            ]
        )
        if ledger
        else ZERO,
        "credit_charge_microcredits": charged,
        "credit_finalized_microcredits": int(hold["finalized_microcredits"]),
    }


def _snapshot(dsn, spec, authority):
    with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE READ ONLY")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        readonly = connection.execute("SHOW transaction_read_only").fetchone()
        _require(readonly and readonly["transaction_read_only"] == "on", "ReadOnlyDatabaseRequired")
        return snapshot_connection(connection, spec, authority)


def snapshot_connection(connection, spec, authority, *, operating=False):
    """Same existing reconciliation on a caller-owned snapshot; never commits."""
    snapshot_at = _one(
        connection, "SELECT clock_timestamp() AS now", (), "DatabaseClockUnavailable"
    )["now"]
    migrations = verify_schema_connection(connection)
    group = _one(
        connection,
        "SELECT * FROM control.serving_groups WHERE id=%s",
        (spec["group_id"],),
        "ServingGroupMismatch",
    )
    _require(
        str(group["tenant_id"]) == spec["tenant_id"]
        and str(group["project_id"]) == spec["project_id"]
        and str(group["attempt_id"]) == spec["attempt_id"]
        and group["state"] == "Settled"
        and group["lws_uid"] is not None
        and group["binding"].get("cluster_uid") == authority["cluster_uid"],
        "ServingGroupMismatch",
    )
    settlement = _one(
        connection,
        ServingMetering.SELECT + " WHERE s.group_id=%s AND s.id=%s",
        (group["id"], spec["settlement_id"]),
        "ServingSettlementMismatch",
    )
    _require(settlement["state"] == "Approved", "ServingSettlementMismatch")
    repository = ServingMetering(connection)
    latest = _one(
        connection,
        "SELECT sequence FROM control.serving_usage_candidate_provenance WHERE group_id=%s ORDER BY sequence DESC LIMIT 1",
        (group["id"],),
        "ServingUsageCandidateMissing",
    )
    usage_candidate = repository.candidate(group["id"], latest["sequence"])
    release_candidate = repository.release_candidate(settlement["id"])
    if usage_candidate is None:
        raise ValueError("ServingUsageCandidateMissing")
    if release_candidate is None:
        raise ValueError("ServingReleaseCandidateMissing")
    release_snapshot = release_candidate["snapshot"]
    usage_snapshot = usage_candidate["snapshot"]
    _require(
        release_snapshot["provenance"][:4] == usage_snapshot["provenance"]
        and release_snapshot["release_projection"]["body"]["challenge_hash"]
        == settlement["body_hash"]
        and usage_candidate["body_hash"] == settlement["body"]["report_hash"],
        "ServingCandidateChainChanged",
    )
    body = release_snapshot["release_projection"]["body"]
    if operating:
        from gpu_platform_evidence.operational_release import BASIS

        from gpu_platform.adapters.postgres.runtime_operating_review import current
        from gpu_platform.domain.serving_operating_release import KIND

        _require(
            body["kind"] == KIND
            and release_snapshot.get("basis") == body["basis"] == BASIS
            and release_snapshot.get("physical_backing_verified")
            is body["physical_backing_verified"]
            is False,
            "OperatingBasisChanged",
        )
        histories = current(connection, group)
        pinned_histories = [
            {
                k: h[k]
                for k in (
                    "rank",
                    "target_sha256",
                    "pin_sha256",
                    "operating_policy_sha256",
                    "operating_journal_sha256",
                    "journal_key",
                )
            }
            for h in histories
        ]
        _require(
            pinned_histories == release_snapshot.get("operating_history"), "OperatingHistoryChanged"
        )
    else:
        _require(body.get("kind") == "serving-release", "ServingReleaseBasisMismatch")
    authority_rows = _authority_provenance(authority, release_snapshot, operating=operating)
    for source in authority["sources"]:
        _source_current(connection, source, spec, authority)
    runtime = ServingObservations(connection).release_candidate_sources_current(
        group, release_snapshot, lock=False
    )
    _require(not runtime["reasons"] and len(runtime["sources"]) == 2, "RuntimeSourceNotCurrent")
    sources = connection.execute(
        "SELECT * FROM control.serving_meter_sources WHERE group_id=%s ORDER BY kind",
        (group["id"],),
    ).fetchall()
    _require(
        len(sources) == 2
        and {row["kind"] for row in sources} == {"usage", "release"}
        and all(not row["disabled"] for row in sources),
        "ServingMeterSourceRevoked",
    )
    _identity_current(connection, group, settlement, sources)
    execution = _one(
        connection,
        """SELECT a.phase,a.health,a.release_state,w.desired,w.coordinator,w.credit_enforced,
        r.state AS reservation_state FROM control.attempts a
        JOIN control.workloads w ON w.id=a.workload_id
        JOIN control.reservations r ON r.attempt_id=a.id WHERE a.id=%s""",
        (group["attempt_id"],),
        "ServingExecutionStateMismatch",
    )
    _require(
        execution["phase"] == "Finished"
        and execution["health"] == "Healthy"
        and execution["release_state"] == "ReleaseVerified"
        and execution["desired"] == "Cancel"
        and execution["coordinator"] == "serving-lws"
        and execution["credit_enforced"] is True
        and execution["reservation_state"] == "Released",
        "ServingExecutionStateMismatch",
    )
    accounting = _accounting(connection, group["attempt_id"])
    ledger_check = _ledger(connection)
    credit_check = _credit(connection)
    _require(
        ledger_check["ledger_recomputed"] and credit_check["credit_recomputed"],
        "CentralAccountingReconciliationFailed",
    )
    audits = {
        row["action"]
        for row in connection.execute(
            "SELECT action FROM control.audit WHERE project_id=%s AND detail->>'group_id'=%s",
            (group["project_id"], str(group["id"])),
        ).fetchall()
    }
    _require(
        {
            "serving-metering.report",
            "serving-metering.challenge",
            "serving-metering.attest",
            "serving-metering.decide",
        }
        <= audits,
        "ServingSettlementAuditMissing",
    )
    return {
        **(
            {
                "basis": BASIS,
                "physical_backing_verified": False,
                "operating_history_sha256": digest(pinned_histories),
            }
            if operating
            else {}
        ),
        "schema_version": SCHEMA_VERSION,
        "migration_count": migrations,
        "database_snapshot_at": snapshot_at.isoformat(),
        "tenant_id": spec["tenant_id"],
        "project_id": spec["project_id"],
        "group_id": spec["group_id"],
        "attempt_id": spec["attempt_id"],
        "settlement_id": spec["settlement_id"],
        "lws_uid": str(group["lws_uid"]),
        "usage_candidate_digest": usage_candidate["candidate_digest"],
        "release_candidate_digest": release_candidate["candidate_digest"],
        "authority_provenance_digest": digest(authority_rows),
        **accounting,
        "central_ledger_recomputed": True,
        "central_credit_recomputed": True,
        "current_runtime_sources_verified": True,
        "current_authority_sources_verified": True,
        "current_reviewer_authority_verified": True,
        "audit_chain_present": True,
    }


def _write_receipt(path, value):
    path = _safe_path(path)
    try:
        parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        raise ValueError("PrivateServingSettlementReceiptDirectoryRequired") from None
    try:
        info = os.fstat(parent)
        _require(
            stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_mode & 0o077 == 0,
            "PrivateServingSettlementReceiptDirectoryRequired",
        )
        raw = canonical(value)
        try:
            descriptor = os.open(
                path.name,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
                dir_fd=parent,
            )
        except FileExistsError:
            raise ValueError("ServingSettlementBridgeReceiptExists") from None
        try:
            with os.fdopen(descriptor, "wb", closefd=False) as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            created = os.fstat(descriptor)
            _require(
                stat.S_ISREG(created.st_mode)
                and created.st_uid == os.geteuid()
                and created.st_nlink == 1
                and created.st_size == len(raw)
                and created.st_mode & 0o077 == 0,
                "PrivateServingSettlementReceiptRequired",
            )
        finally:
            os.close(descriptor)
        os.fsync(parent)
        return hashlib.sha256(raw).hexdigest()
    finally:
        os.close(parent)


def serving_settlement_bridge(spec_file, database_credential, receipt_file):
    """Create a private receipt from one serializable, read-only DB snapshot."""
    spec, spec_sha256 = _spec(spec_file)
    authority = _authority(spec)
    snapshot = _snapshot(_database_credential(database_credential), spec, authority)
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "run_id": spec["run_id"],
        "spec_sha256": spec_sha256,
        "authority_receipt_sha256": spec["authority_receipt_sha256"],
        **snapshot,
        "database_read_only": True,
        "existing_metering_uow_reused": True,
        "new_accounting_path_created": False,
        "user_lws_execution_verified": False,
        "physical_gpu_release_claimed": False,
        "p1_o3_live_accepted": False,
        "p1_v1_live_accepted": False,
    }
    receipt_sha256 = _write_receipt(receipt_file, receipt)
    return {**receipt, "receipt_sha256": receipt_sha256}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-file", type=Path, required=True)
    parser.add_argument("--database-credential", type=Path, required=True)
    parser.add_argument("--receipt-file", type=Path, required=True)
    args = parser.parse_args(argv)
    result = serving_settlement_bridge(args.spec_file, args.database_credential, args.receipt_file)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
