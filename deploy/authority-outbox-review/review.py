"""Read one transaction from an enrolled outbox. Emit counts, never settlement evidence."""

import hashlib
import json
import os
import sqlite3
import stat
from contextlib import closing
from pathlib import Path


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def review(directory, scope, boot, *, relay=None):
    require(boot == scope["boot"], "BootChanged")
    info = directory.lstat()
    pin = dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode, owner=info.st_uid)
    require(pin == scope["pin"], "DirectoryChanged")
    require(scope["kind"] in ("allocation", "release"), "DomainChanged")
    table = "snapshots" if scope["kind"] == "allocation" else "facts"
    declaration = directory / "source.json"
    db = directory / (scope["kind"] + ".sqlite")
    for path in (declaration, db):
        info = path.lstat()
        require(
            stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1
            and info.st_uid == pin["owner"]
            and not info.st_mode & 0o077,
            "FileChanged",
        )
    original = db.stat()
    require(declaration.stat().st_size <= 65536, "DeclarationTooLarge")
    require(sha(declaration.read_bytes()) == scope["declarationSHA"], "DeclarationChanged")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=5)) as conn:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        conn.execute("BEGIN")
        require(conn.execute("PRAGMA journal_mode").fetchone() == ("delete",), "JournalChanged")
        schema = conn.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY name"
        ).fetchall()
        require(
            sha(json.dumps(schema, separators=(",", ":")).encode()) == scope["schemaSHA"],
            "SchemaChanged",
        )
        rows = conn.execute("SELECT body FROM scope").fetchmany(2)
        require(
            len(rows) == 1 and sha(rows[0][0].encode()) == scope["registrationSHA"],
            "RegistrationChanged",
        )
        require(conn.execute("PRAGMA quick_check").fetchone() == ("ok",), "DatabaseDamaged")
        retained = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        query = f"""SELECT count(*), count(a.seq) FROM {table} AS r
                    LEFT JOIN acks AS a USING (session,seq)
                    WHERE json_extract(r.raw,'$.allocation.group_id')=?
                    AND json_extract(r.raw,'$.allocation.attempt_id')=?"""
        matched, acknowledged = conn.execute(query, (scope["group"], scope["attempt"])).fetchone()
        quarantined = bool(conn.execute("SELECT 1 FROM quarantine LIMIT 1").fetchone())
        if relay is not None:
            require(not quarantined, "SourceQuarantined")
            registered = json.loads(rows[0][0])
            records = []
            if matched:
                # A session hash chain cannot be filtered after signing. Include the whole
                # session for validation and reject mixed-attempt chains before transport.
                ids = conn.execute(
                    f"SELECT DISTINCT session FROM {table} "
                    "WHERE json_extract(raw,'$.allocation.group_id')=? "
                    "AND json_extract(raw,'$.allocation.attempt_id')=?",
                    (scope["group"], scope["attempt"]),
                ).fetchmany(2)
                require(len(ids) == 1, "AmbiguousAuthoritySession")
                selected = conn.execute(
                    f"SELECT r.session,r.seq,r.raw,r.envelope,a.receipt FROM {table} AS r "
                    "LEFT JOIN acks AS a USING (session,seq) WHERE r.session=? ORDER BY r.seq",
                    ids[0],
                )
                records = selected.fetchmany(65)
                require(len(records) == matched <= 64, "MixedOrOversizeSession")
    require(os.path.samestat(original, db.lstat()), "DatabaseReplaced")
    transport = relay(scope, registered, records) if relay is not None else {}
    return {
        key: scope[key]
        for key in ("node", "nodeUID", "kind", "group", "attempt", "registrationSHA")
    } | {
        "retained": retained,
        "matching": matched,
        "matchingAcknowledged": acknowledged,
        "sourceQuarantined": quarantined,
        **transport,
    }


if __name__ == "__main__":
    result = review(
        Path("/records"),
        json.loads(os.environ["REVIEW"]),
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        relay=globals().get("stage_originals")
        if os.environ.get("RELAY_MODE") == "stage"
        else globals().get("relay_originals"),
    )
    Path("/dev/termination-log").write_text(json.dumps(result, sort_keys=True))
