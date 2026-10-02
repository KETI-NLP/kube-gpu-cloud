"""Optional archive read-back and durable monotonic witnesses; never local raw GC."""

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid
from gpu_platform_evidence.observation import check, verify

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.strict_json import decode_retained_json

SCHEMA = """
        CREATE TABLE IF NOT EXISTS archive_witnesses(session TEXT,seq INTEGER,state INTEGER CHECK(state IN (1,2)),body TEXT NOT NULL,
         PRIMARY KEY(session,seq,state),FOREIGN KEY(session,seq) REFERENCES batches(session,seq));
        CREATE TRIGGER IF NOT EXISTS archive_witness_update BEFORE UPDATE ON archive_witnesses BEGIN SELECT RAISE(ABORT,'immutable archive witness'); END;
        CREATE TRIGGER IF NOT EXISTS archive_witness_delete BEFORE DELETE ON archive_witnesses BEGIN SELECT RAISE(ABORT,'retained archive witness'); END;
    """


def initialize(connection):
    connection.executescript(SCHEMA)


def negotiate(remote):
    check(
        callable(getattr(remote, "archive_protocol", None))
        and callable(getattr(remote, "get_archive", None)),
        "ArchiveProtocolUnavailable",
    )
    p = remote.archive_protocol()
    check(
        p is not None
        and p.get("protocol") == "observation-archive-v1"
        and p.get("enabled") is True
        and p.get("receipt_contract") == "unchanged-v1"
        and p.get("local_gc") is False
        and p.get("accounting_eligible") is False
        and p.get("execution_enabled") is False,
        "ArchiveProtocolUnavailable",
    )


def _retain(box, sid, seq, state, witness):
    """Serialize witness comparison and insertion; never wait on the remote here."""
    box.c.execute("BEGIN IMMEDIATE")
    try:
        check(not box.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
        previous = box.c.execute(
            "SELECT state,body FROM archive_witnesses WHERE session=? AND seq=? ORDER BY state DESC LIMIT 1",
            (sid, seq),
        ).fetchone()
        check(not previous or state >= previous[0], "CentralArchiveRollback")
        if state:
            check(
                not previous or decode_retained_json(previous[1]) == witness,
                "CentralArchiveRollback",
            )
            box.c.execute(
                "INSERT OR IGNORE INTO archive_witnesses VALUES (?,?,?,?)",
                (sid, seq, state, canonical(witness).decode()),
            )
        box.c.commit()
    except BaseException:
        box.c.rollback()
        raise


def inspect(box, remote, sid, seq, receipt):
    response = remote.get_archive(sid, seq)
    try:
        check(isinstance(response, dict), "ArchiveResponseMissing")
        d = response["descriptor"]
        check(
            d["protocol"] == "observation-archive-v1"
            and d["session_id"] == sid
            and d["sequence"] == seq
            and d["receipt"] == receipt
            and d["accounting_eligible"] is False
            and d["execution_enabled"] is False,
            "ArchiveReceiptMismatch",
        )
        state = {"Hot": 0, "ArchiveIntent": 0, "ArchiveVerified": 1, "RawPurged": 2}[d["state"]]
        if not state:
            _retain(box, sid, seq, state, None)
            return
        uuid(d["archive_id"])
        uuid(d["store_id"])
        bundle = response["bundle"]
        check(
            set(bundle) == {"schema", "registration", "raw", "envelope", "receipt"},
            "ArchiveBundleShape",
        )
        check(
            bundle["schema"] == "observation-archive-v1"
            and bundle["registration"] == box.registered
            and bundle["receipt"] == receipt,
            "ArchiveBundleBinding",
        )
        body = verify(bundle["envelope"], box.registered)
        local = decode_retained_json(
            box.c.execute(
                "SELECT envelope FROM batches WHERE session=? AND seq=?", (sid, seq)
            ).fetchone()[0]
        )
        check(
            body == bundle["raw"]
            and bundle["envelope"] == local
            and digest(bundle) == d["object_hash"]
            and len(canonical(bundle)) == d["object_bytes"],
            "ArchiveBundleDigest",
        )
        witness = {k: d[k] for k in ("archive_id", "store_id", "object_hash", "object_bytes")}
        _retain(box, sid, seq, state, witness)
    except (ValueError, KeyError, TypeError, ProtocolError) as error:
        if str(error) == "OutboxQuarantined":
            raise
        box.quarantine(
            "CentralArchiveRollback"
            if str(error) == "CentralArchiveRollback"
            else "ArchiveReceiptConflict"
        )
