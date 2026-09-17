"""Bounded durable telemetry queue; independent of the execution/stop command journal."""

import hashlib
import json
import os
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID


class ReportSpool:
    def __init__(self, path, identity, max_bytes=8 * 1024 * 1024):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.path.is_symlink():
            raise ValueError("report spool cannot be a symlink")
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        if self.path.stat().st_mode & 0o077:
            raise ValueError("report spool must be owner-only")
        if set(identity) != {"producer_id", "attempt_id", "epoch", "rank", "producer_boot_id"}:
            raise ValueError("invalid producer identity")
        for key in ("producer_id", "attempt_id", "producer_boot_id"):
            UUID(identity[key])
        if (
            type(identity["epoch"]) is not int
            or not 1 <= identity["epoch"] < 2**63
            or type(identity["rank"]) is not int
            or identity["rank"] not in (0, 1)
        ):
            raise ValueError("invalid epoch/rank")
        self.identity = dict(identity)
        self.max_bytes = max_bytes
        self.c = sqlite3.connect(self.path, timeout=5)
        try:
            self.c.execute("PRAGMA journal_mode=DELETE")
            self.c.execute("PRAGMA synchronous=FULL")
            with self.c:
                self.c.execute(
                    "CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)"
                )
                self.c.execute(
                    "CREATE TABLE IF NOT EXISTS reports(seq INTEGER PRIMARY KEY,body TEXT NOT NULL)"
                )
                hashed = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
                old = self.c.execute("SELECT value FROM meta WHERE key='identity'").fetchone()
                if old and old[0] != hashed:
                    raise ValueError("report spool identity changed")
                for k, v in (("identity", hashed), ("head", "0"), ("ack", "0")):
                    self.c.execute("INSERT OR IGNORE INTO meta VALUES (?,?)", (k, v))
        except BaseException:
            self.c.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.c.close()

    def report(
        self,
        completed,
        total=None,
        *,
        phase="train",
        phase_revision=1,
        unit="step",
        observed_at=None,
    ):
        if (
            type(completed) is not int
            or not 0 <= completed <= 10**15
            or total is not None
            and (type(total) is not int or not completed <= total <= 10**15)
            or type(phase_revision) is not int
            or not 1 <= phase_revision <= 10000
            or not isinstance(phase, str)
            or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", phase)
            or unit not in {"step", "epoch", "sample", "token"}
        ):
            raise ValueError("invalid report")
        observed_at = observed_at or datetime.now(UTC)
        if observed_at.utcoffset() is None:
            raise ValueError("timezone-aware observed_at required")
        with self.c:
            self.c.execute("BEGIN IMMEDIATE")
            head = int(self.c.execute("SELECT value FROM meta WHERE key='head'").fetchone()[0])
            if head >= 10000:
                raise BufferError("fixed-profile report count limit reached")
            body = {
                **{k: v for k, v in self.identity.items() if k != "producer_id"},
                "schema_version": 1,
                "seq": head + 1,
                "phase_revision": phase_revision,
                "phase": phase,
                "unit": unit,
                "completed": completed,
                "total": total,
                "observed_at": observed_at.isoformat(),
            }
            raw = json.dumps(body, sort_keys=True, separators=(",", ":"))
            used = self.c.execute(
                "SELECT coalesce(sum(length(CAST(body AS BLOB))),0) FROM reports"
            ).fetchone()[0]
            if used + len(raw.encode()) > self.max_bytes:
                raise BufferError("report spool full; no report was dropped")
            self.c.execute("INSERT INTO reports VALUES (?,?)", (head + 1, raw))
            self.c.execute("UPDATE meta SET value=? WHERE key='head'", (str(head + 1),))
        return body

    def pending(self, limit=100):
        if not 1 <= limit <= 100:
            raise ValueError("invalid batch size")
        return [
            json.loads(r[0])
            for r in self.c.execute("SELECT body FROM reports ORDER BY seq LIMIT ?", (limit,))
        ]

    def deliver(self, send, limit=100):
        count = 0
        for body in self.pending(limit):
            reply = send(self.identity["producer_id"], body)
            if (
                reply.get("producer_id") != self.identity["producer_id"]
                or reply.get("stored_seq") != body["seq"]
                or type(reply.get("ack_seq")) is not int
                or reply["ack_seq"] < body["seq"]
            ):
                raise ValueError("invalid report acknowledgement")
            # Remove only the exact report acknowledged, even if a peer claims a higher cursor.
            with self.c:
                self.c.execute("DELETE FROM reports WHERE seq=?", (body["seq"],))
                self.c.execute("UPDATE meta SET value=? WHERE key='ack'", (str(body["seq"]),))
            count += 1
        return count

    def accept(self, body):
        """Persist an exact externally emitted report, including hashes after delivery."""
        identity = {k: v for k, v in self.identity.items() if k != "producer_id"}
        if (
            set(body)
            != set(identity)
            | {
                "schema_version",
                "seq",
                "phase_revision",
                "phase",
                "unit",
                "completed",
                "total",
                "observed_at",
            }
            or any(body[k] != v for k, v in identity.items())
            or any(
                type(body[k]) is not int
                for k in (
                    "schema_version",
                    "seq",
                    "phase_revision",
                    "completed",
                    "total",
                    "epoch",
                    "rank",
                )
            )
            or body["schema_version"] != 1
            or not 1 <= body["seq"] <= 10000
            or body["phase_revision"] != 1
            or body["phase"] != "train"
            or body["unit"] != "step"
            or not 0 <= body["completed"] <= body["total"] <= 10000
            or datetime.fromisoformat(body["observed_at"]).utcoffset() is None
        ):
            raise ValueError("invalid fixed-profile report")
        raw = json.dumps(body, sort_keys=True, separators=(",", ":"))
        hashed = hashlib.sha256(raw.encode()).hexdigest()
        with self.c:
            self.c.execute("BEGIN IMMEDIATE")
            self.c.execute(
                "CREATE TABLE IF NOT EXISTS seen(seq INTEGER PRIMARY KEY,body_hash TEXT NOT NULL)"
            )
            old = self.c.execute(
                "SELECT body_hash FROM seen WHERE seq=?", (body["seq"],)
            ).fetchone()
            if old:
                if old[0] != hashed:
                    raise ValueError("conflicting retained report")
                return False
            head = int(self.c.execute("SELECT value FROM meta WHERE key='head'").fetchone()[0])
            if body["seq"] != head + 1:
                raise ValueError("report sequence gap")
            used = self.c.execute(
                "SELECT coalesce(sum(length(CAST(body AS BLOB))),0) FROM reports"
            ).fetchone()[0]
            if used + len(raw.encode()) > self.max_bytes:
                raise BufferError("report spool full")
            self.c.execute("INSERT INTO reports VALUES (?,?)", (body["seq"], raw))
            self.c.execute("INSERT INTO seen VALUES (?,?)", (body["seq"], hashed))
            self.c.execute("UPDATE meta SET value=? WHERE key='head'", (str(body["seq"]),))
        return True
