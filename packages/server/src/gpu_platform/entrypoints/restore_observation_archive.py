"""Read-only DB/archive closure verification; never replay or activate evidence."""

from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform.adapters.postgres.observation_archive import ObservationArchive
from gpu_platform.entrypoints.restore_database_audit import _dsn, _read, _validate_snapshot
from gpu_platform.entrypoints.restore_quarantine import _digest, _file, _json, _sha

CONTRACT = "gpu-platform-restore-observation-archive-audit/v1"


def verify_restored_observation_archive(
    credential: Path,
    snapshot: Path,
    snapshot_sha256: str,
    archive_root: Path,
    store_id: str,
    *,
    max_objects: int = 10000,
):
    """Bind existing signature/registration/receipt verification to one RO DB view.

    Empty stores and pending intents are reported, not manufactured into positive
    populated restore evidence. Historical signatures cannot authorize live access.
    """
    if type(max_objects) is not int or not 1 <= max_objects <= 100000:
        raise ValueError("bounded archive object limit required")
    _digest(snapshot_sha256, "restore snapshot")
    _, raw = _file(snapshot)
    if _sha(raw) != snapshot_sha256:
        raise ValueError("restore snapshot changed")
    expected = _validate_snapshot(_json(raw))
    store = LocalObservationArchive(archive_root, store_id, read_only=True)
    with psycopg.connect(_dsn(credential), row_factory=dict_row, connect_timeout=3) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL TimeZone='UTC'")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        state = _read(connection, require_populated_graph=expected["populated_graph_required"])
        if state != expected:
            raise ValueError("restored database differs from captured snapshot")
        rows = connection.execute(
            "SELECT a.session_id,a.sequence FROM control.observation_archives a "
            "ORDER BY a.session_id,a.sequence LIMIT %s",
            (max_objects + 1,),
        ).fetchall()
        if len(rows) > max_objects:
            raise ValueError("archive object limit exceeded")
        repo = ObservationArchive(connection, store)
        verified = purged = pending = 0
        for item in rows:
            descriptor = repo.descriptor(item["session_id"], item["sequence"])
            if descriptor is None:
                raise ValueError("archive descriptor missing from restore snapshot")
            repo.require_store(descriptor)
            if descriptor["verified_at"] is None:
                pending += 1
                continue
            row = repo.row(item["session_id"], item["sequence"])
            # Use stored(), not material(): hot bytes cannot hide a lost archive.
            material = repo.stored(descriptor, row)
            if row["raw"] is not None and repo.bundle(item["session_id"], row) != material:
                raise ValueError("archive differs from retained hot material")
            verified += 1
            purged += descriptor["purged_at"] is not None
        hot_row = connection.execute(
            "SELECT count(*) AS n FROM control.observation_batches WHERE raw IS NOT NULL"
        ).fetchone()
        if hot_row is None:
            raise ValueError("restore hot batch count unavailable")
        hot = hot_row["n"]
        # The adapter validates registration, signature, batch hash and receipt.
        # It does not mutate head/ACK, current source revocation, keys or epochs.
        if _file(snapshot)[1] != raw:
            raise ValueError("restore snapshot changed during archive verification")
        if store._read("store-id", 36) != store.store_id.encode():
            raise ValueError("ArchiveStoreIdentityMismatch")
    return {
        "contract": CONTRACT,
        "snapshot_sha256": snapshot_sha256,
        "database_state_sha256": state["database_state_sha256"],
        "store_id": store.store_id,
        "archive_descriptors": len(rows),
        "verified_archive_objects": verified,
        "verified_purged_objects": purged,
        "pending_archive_intents": pending,
        "hot_batches": hot,
        "populated_archive_bytes_verified": verified > 0,
        "all_committed_archive_bytes_verified": verified > 0 and pending == 0,
        "unreferenced_store_objects_checked": False,
        "database_read_only": True,
        "archive_read_only": True,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "current_source_authority_validated": False,
        "private_signing_key_recovery_validated": False,
        "external_joint_recovery_accepted": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "host_changed": False,
        "accounting_mutations": 0,
    }
