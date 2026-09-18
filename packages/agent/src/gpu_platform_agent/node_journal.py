"""Atomic retained source projections and signed observations; no execution capability."""

import fcntl
import json
import os
import sqlite3
import stat
from pathlib import Path
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import node_observation as runtime_contract
from gpu_platform_evidence.node_observation import (
    ZERO,
    public_key,
    require,
)

MAX_SPOOL = 64 * 1024 * 1024


def private_read(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        require(
            stat.S_ISREG(info.st_mode) and not info.st_mode & 0o077 and info.st_uid == os.getuid()
        )
        raw = stream.read(limit + 1)
        require(len(raw) <= limit)
        return raw


def write_new(path, value):
    path = Path(path)
    # Export is published by hard-link only after fsync; crash never leaves a partial final file.
    temporary = path.parent / (".node-export-" + uuid4().hex)
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path, follow_symlinks=False)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        temporary.unlink(missing_ok=True)


class NodeJournal:
    def __init__(self, directory, binding, key, *, create=False, contract=runtime_contract):
        self.contract = contract
        contract.scope(binding)
        self.directory, self.binding, self.key = Path(directory), binding, key
        if create:
            self.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        mode = self.directory.lstat()
        require(
            stat.S_ISDIR(mode.st_mode) and not mode.st_mode & 0o077 and mode.st_uid == os.getuid()
        )
        self.lock = os.fdopen(
            os.open(self.directory / "writer.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600),
            "w",
        )
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            path = self.directory / "observations.sqlite3"
            if create:
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                os.close(fd)
            else:
                private_read(path, MAX_SPOOL + 4 * 1024 * 1024)
            self.db = sqlite3.connect(path, isolation_level=None)
            self.db.execute("PRAGMA journal_mode=DELETE")
            self.db.execute("PRAGMA synchronous=FULL")
            if create:
                self.db.executescript("""
                    CREATE TABLE identity (body TEXT NOT NULL);
                    CREATE TABLE records (sequence INTEGER PRIMARY KEY, body TEXT NOT NULL);
                    CREATE TRIGGER identity_no_update BEFORE UPDATE ON identity BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER identity_no_delete BEFORE DELETE ON identity BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER records_no_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER records_no_delete BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT,'immutable'); END;
                """)
                self.db.execute(
                    "INSERT INTO identity VALUES (?)",
                    (
                        canonical(
                            {
                                "binding": binding,
                                "public_key": public_key(key),
                                "epoch": str(uuid4()),
                            }
                        ).decode(),
                    ),
                )
            identities = self.db.execute("SELECT body FROM identity").fetchall()
            require(len(identities) == 1)
            self.identity = json.loads(identities[0][0])
            require(
                self.identity["binding"] == binding
                and self.identity["public_key"] == public_key(key)
            )
            self.bundle()  # Verify retained history before any new source I/O/signing.
        except BaseException:
            self.close()
            raise

    def close(self):
        if hasattr(self, "db"):
            self.db.close()
        self.lock.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def bundle(self):
        count, size = self.db.execute(
            "SELECT count(*),coalesce(sum(length(body)),0) FROM records"
        ).fetchone()
        require(count <= 10000 and size <= MAX_SPOOL)
        records: list[dict] = []
        for seq, raw in self.db.execute("SELECT sequence,body FROM records ORDER BY sequence"):
            require(seq == len(records) + 1)
            records.append(json.loads(raw))
        bundle = {"schema_version": 1, **self.identity, "records": records}
        if records:
            self.contract.verify_bundle(bundle, self.binding, public_key(self.key))
        return bundle

    def append(self, observation):
        start, end, raw = observation
        bundle = self.bundle()
        old = bundle["records"]
        require(len(old) < 10000)
        previous = digest({k: old[-1][k] for k in ("body", "signature")}) if old else ZERO
        body = {
            "schema_version": 1,
            "kind": self.contract.KIND,
            "scope": self.binding,
            "epoch": self.identity["epoch"],
            "sequence": len(old) + 1,
            "previous_hash": previous,
            "observed_start_ns": start,
            "observed_end_ns": end,
            "raw_sha256": digest(raw),
            "result": self.contract.derive(self.binding, raw),
            "accounting_eligible": False,
            "release_verified": False,
        }
        record = {"body": body, "signature": self.contract.sign(self.key, body), "raw": raw}
        head = self.contract.validate(
            record,
            self.binding,
            public_key(self.key),
            self.identity["epoch"],
            len(old) + 1,
            previous,
            old[-1]["body"]["observed_end_ns"] if old else 0,
        )
        encoded = canonical(record).decode()
        size = self.db.execute("SELECT coalesce(sum(length(body)),0) FROM records").fetchone()[0]
        require(size + len(encoded) <= MAX_SPOOL)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("INSERT INTO records VALUES (?,?)", (body["sequence"], encoded))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        return {
            "sequence": body["sequence"],
            "head": head,
            **body["result"],
            "accounting_eligible": False,
            "release_verified": False,
        }

    def export(self, path):
        bundle = self.bundle()
        require(bool(bundle["records"]))
        write_new(path, canonical(bundle) + b"\n")
