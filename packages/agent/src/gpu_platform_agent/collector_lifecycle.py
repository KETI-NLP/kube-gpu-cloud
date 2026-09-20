"""Retirement intent/receipt and conservative local spool GC. SDK wire bytes stay frozen."""

import hashlib
import json
import os
import time
from datetime import datetime

from gpu_platform_agent.journal import ProtocolError, digest


def report_digest(body):
    # Match the parsed ProgressReport JSON timestamp without changing raw spool
    # or frozen SDK bytes. UTC uses Z and fractional seconds use auto precision.
    observed = datetime.fromisoformat(body["observed_at"])
    if observed.utcoffset() is None:
        raise ProtocolError("timezone-aware report required")
    return digest({**body, "observed_at": observed.isoformat().replace("+00:00", "Z")})


class CollectorLifecycle:
    def __init__(self, collector):
        self.collector = collector
        self.c, self.root = collector.c, collector.root

    def row(self, uid):
        row = self.c.execute("SELECT * FROM producers WHERE id=?", (uid,)).fetchone()
        if not row:
            raise ProtocolError("unknown collector producer")
        return row

    def prepare(self, uid, state, reason):
        row = self.row(uid)
        if (
            state not in {"Complete", "Expired", "Quarantined"}
            or not reason.strip()
            or len(reason) > 256
        ):
            raise ProtocolError("invalid retirement state/reason")
        if row["retirement_request"]:
            body = json.loads(row["retirement_request"])
            if body["state"] != state or body["reason"] != reason:
                raise ProtocolError("retirement intent is immutable")
            return body
        path = self.root / (uid + ".sqlite")
        if not path.is_file() or path.is_symlink():
            raise ProtocolError("retirement requires retained spool evidence")
        with self.collector.spool_class(path, json.loads(row["identity"])) as spool:
            meta = dict(spool.c.execute("SELECT key,value FROM meta"))
            body = {
                "state": state,
                "reason": reason,
                "collected_seq": int(meta["head"]),
                "acknowledged_seq": int(meta["ack"]),
                "pending": [
                    {"seq": p["seq"], "body_hash": report_digest(p)} for p in spool.pending()
                ],
            }
        with self.c:
            self.c.execute(
                "UPDATE producers SET lifecycle='Retiring',retirement_request=? WHERE id=?",
                (json.dumps(body, sort_keys=True), uid),
            )
        return body

    def finish(self, uid, control):
        row = self.row(uid)
        if row["lifecycle"] in {"Retired", "Purging", "Purged"}:
            return json.loads(row["retirement_receipt"])
        if row["lifecycle"] != "Retiring" or not row["retirement_request"]:
            raise ProtocolError("durable retirement intent required")
        body = json.loads(row["retirement_request"])
        receipt = (
            control.request("/report-producers/" + uid + ":retire", body)
            if row["registered"]
            else control.request(
                "/report-producers:retire-expired",
                {"producer": self.collector.registration(row), "retirement": body},
            )
        )
        confirmed = receipt.get("confirmed_seq")
        if (
            receipt.get("producer_id") != uid
            or receipt.get("state") != body["state"]
            or receipt.get("request_digest") != digest(body)
            or receipt.get("revoked") is not True
            or type(confirmed) is not int
            or not body["acknowledged_seq"] <= confirmed <= body["collected_seq"]
            or receipt.get("collected_seq") != body["collected_seq"]
            or receipt.get("retained_count") != body["collected_seq"] - confirmed
        ):
            raise ProtocolError("retirement receipt mismatch")
        # No unconfirmed report is removed. Recovery reuses the original request,
        # including after this SQLite commit but before the registry commit.
        with self.collector.spool_class(
            self.root / (uid + ".sqlite"), json.loads(row["identity"])
        ) as spool:
            meta = dict(spool.c.execute("SELECT key,value FROM meta"))
            if (
                int(meta["head"]) != body["collected_seq"]
                or not body["acknowledged_seq"] <= int(meta["ack"]) <= confirmed
            ):
                raise ProtocolError("spool changed after retirement intent")
            expected = {p["seq"]: p["body_hash"] for p in body["pending"]}
            pending = spool.pending()
            if [p["seq"] for p in pending] != list(
                range(int(meta["ack"]) + 1, int(meta["head"]) + 1)
            ) or any(expected.get(p["seq"]) != report_digest(p) for p in pending):
                raise ProtocolError("retained report evidence changed")
            with spool.c:
                spool.c.execute("DELETE FROM reports WHERE seq<=?", (confirmed,))
                spool.c.execute("UPDATE meta SET value=? WHERE key='ack'", (str(confirmed),))
        with self.c:
            self.c.execute(
                "UPDATE producers SET lifecycle='Retired',state=?,complete=?,token=NULL,retirement_receipt=?,retired_ms=? WHERE id=?",
                (
                    body["state"],
                    int(body["state"] == "Complete"),
                    json.dumps(receipt, sort_keys=True),
                    time.time_ns() // 1000000,
                    uid,
                ),
            )
        return receipt

    def gc(self, uid, *, now_ms=None):
        row = self.row(uid)
        path = self.root / (uid + ".sqlite")
        if row["lifecycle"] == "Purged":
            if path.exists() or path.is_symlink():
                raise ProtocolError("unexpected spool after GC tombstone")
            return False
        now_ms = time.time_ns() // 1000000 if now_ms is None else now_ms
        if (
            row["lifecycle"] not in {"Retired", "Purging"}
            or row["token"] is not None
            or not row["retirement_receipt"]
        ):
            raise ProtocolError("confirmed credential retirement required for GC")
        if now_ms < row["retired_ms"] + 86400000:
            raise ProtocolError("24-hour minimum retention has not elapsed")
        if row["lifecycle"] == "Retired":
            if not path.is_file() or path.is_symlink():
                raise ProtocolError("retained spool missing or replaced")
            with self.collector.spool_class(path, json.loads(row["identity"])) as spool:
                if spool.pending():
                    raise ProtocolError("unconfirmed backlog must be retained")
                meta = dict(spool.c.execute("SELECT key,value FROM meta"))
                receipt = json.loads(row["retirement_receipt"])
                if (
                    int(meta["head"]) != receipt["collected_seq"]
                    or int(meta["ack"]) != receipt["confirmed_seq"]
                ):
                    raise ProtocolError("GC watermark mismatch")
            with self.c:
                self.c.execute(
                    "UPDATE producers SET lifecycle='Purging',spool_digest=? WHERE id=?",
                    (hashlib.sha256(path.read_bytes()).hexdigest(), uid),
                )
            row = self.row(uid)
        if path.exists() or path.is_symlink():
            if (
                path.is_symlink()
                or hashlib.sha256(path.read_bytes()).hexdigest() != row["spool_digest"]
            ):
                raise ProtocolError("spool changed after GC intent")
            path.unlink()
        descriptor = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        with self.c:
            self.c.execute("UPDATE producers SET lifecycle='Purged' WHERE id=?", (uid,))
        return True
