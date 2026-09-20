"""User stdout reporting v1: one local leader per node, no API credentials."""

import hashlib
import json
import os
import re
import sys
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid5

from gpu_platform_sdk.spool import ReportSpool

PROFILE = "user-training-report-v1"
SOURCE = "kubernetes-user-training-log-v1"
MARKER = "GPU_PLATFORM_USER_REPORT_V1 "
MAX_REPORTS = 64
MAX_LOG_BYTES = 262144
CONTRACT = {"profile": PROFILE, "max_reports": MAX_REPORTS, "max_log_bytes": MAX_LOG_BYTES}


def identity(attempt, pod_uid, rank):
    UUID(attempt)
    UUID(pod_uid)
    if type(rank) is not int or rank not in (0, 1):
        raise ValueError("invalid node rank")
    boot = uuid5(NAMESPACE_URL, f"gpu-platform:{PROFILE}:{attempt}:{pod_uid}:{rank}")
    return {
        "producer_id": str(uuid5(boot, "producer")),
        "attempt_id": attempt,
        "epoch": 1,
        "rank": rank,
        "producer_boot_id": str(boot),
    }


def validate(body, expected, previous=None):
    keys = {
        "schema_version",
        "seq",
        "phase_revision",
        "phase",
        "unit",
        "completed",
        "total",
        "observed_at",
    }
    scope = {k: v for k, v in expected.items() if k != "producer_id"}
    if not isinstance(body, dict) or set(body) != keys | set(scope):
        raise ValueError("invalid report fields")
    if any(body[k] != v for k, v in scope.items()) or any(
        type(body[k]) is not int
        for k in ("schema_version", "seq", "phase_revision", "completed", "epoch", "rank")
    ):
        raise ValueError("invalid report identity/types")
    if (
        body["schema_version"] != 1
        or not 1 <= body["seq"] <= MAX_REPORTS
        or not 1 <= body["phase_revision"] <= MAX_REPORTS
        or not isinstance(body["phase"], str)
        or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", body["phase"])
        or body["unit"] not in ("step", "epoch", "sample", "token")
        or not 0 <= body["completed"] <= 10**15
        or (
            body["total"] is not None
            and (type(body["total"]) is not int or not body["completed"] <= body["total"] <= 10**15)
        )
    ):
        raise ValueError("invalid user progress")
    observed = datetime.fromisoformat(body["observed_at"])
    if observed.utcoffset() is None:
        raise ValueError("aware timestamp required")
    if previous is None:
        if body["seq"] != 1 or body["phase_revision"] != 1:
            raise ValueError("initial sequence/revision required")
    elif (
        body["seq"] != previous["seq"] + 1
        or not previous["phase_revision"]
        <= body["phase_revision"]
        <= previous["phase_revision"] + 1
        or observed < datetime.fromisoformat(previous["observed_at"])
        or (
            body["phase_revision"] == previous["phase_revision"]
            and (
                body["completed"] < previous["completed"]
                or any(body[k] != previous[k] for k in ("phase", "unit", "total"))
            )
        )
    ):
        raise ValueError("nonconsecutive or regressing report")


class Reporter:
    def __init__(self, attempt=None, rank=None, pod_uid=None, *, stream=None):
        if os.environ.get("GPU_PLATFORM_REPORT_PROFILE") not in (None, PROFILE):
            raise ValueError("unsupported user report profile")
        if os.environ.get("LOCAL_RANK", "0") != "0":
            raise ValueError("only LOCAL_RANK=0 reports node progress")
        self.pod_uid = pod_uid or os.environ["GPU_PLATFORM_POD_UID"]
        self.identity = identity(
            attempt or os.environ["GPU_PLATFORM_ATTEMPT_ID"],
            self.pod_uid,
            int(os.environ["GPU_PLATFORM_NODE_RANK"]) if rank is None else rank,
        )
        self.stream = stream or sys.stdout
        self.previous = None
        self.closed = False

    def emit(self, payload):
        frame = {"profile": PROFILE, "pod_uid": self.pod_uid, **payload}
        self.stream.write(
            "\n" + MARKER + json.dumps(frame, sort_keys=True, separators=(",", ":")) + "\n"
        )
        self.stream.flush()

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
        if self.closed:
            raise ValueError("report stream sealed")
        body = {
            **{k: v for k, v in self.identity.items() if k != "producer_id"},
            "schema_version": 1,
            "seq": self.previous["seq"] + 1 if self.previous else 1,
            "phase_revision": phase_revision,
            "phase": phase,
            "unit": unit,
            "completed": completed,
            "total": total,
            "observed_at": (observed_at or datetime.now(UTC)).isoformat(),
        }
        validate(body, self.identity, self.previous)
        self.emit({"report": body})
        self.previous = body
        return body

    def close(self):
        if self.previous is None or self.closed:
            raise ValueError("one nonempty stream may be sealed once")
        self.emit({"complete": {**self.identity, "final_seq": self.previous["seq"]}})
        self.closed = True


def frames(text, attempt, pod_uid, rank):
    if len(text.encode()) >= MAX_LOG_BYTES:
        raise ValueError("log truncated or over budget")
    expected, final = identity(attempt, pod_uid, rank), None
    reports: list[dict] = []
    for line in text.splitlines():
        if not line.startswith(MARKER):
            continue
        if len(line.encode()) > 2048:
            raise ValueError("frame byte limit")
        frame = json.loads(line[len(MARKER) :])
        if (
            not isinstance(frame, dict)
            or frame.get("profile") != PROFILE
            or frame.get("pod_uid") != pod_uid
            or final is not None
        ):
            raise ValueError("foreign or sealed stream")
        if set(frame) == {"profile", "pod_uid", "report"}:
            validate(frame["report"], expected, reports[-1] if reports else None)
            reports.append(frame["report"])
        elif set(frame) == {"profile", "pod_uid", "complete"} and reports:
            if (
                not isinstance(frame["complete"], dict)
                or any(
                    type(frame["complete"].get(k)) is not int
                    for k in ("epoch", "rank", "final_seq")
                )
                or frame["complete"] != {**expected, "final_seq": reports[-1]["seq"]}
            ):
                raise ValueError("invalid final watermark")
            final = reports[-1]["seq"]
        else:
            raise ValueError("invalid frame")
    return expected, reports, final


# Separate acceptance semantics; the frozen legacy spool/ACK implementation is reused.


class UserReportSpool(ReportSpool):
    def accept(self, body):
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
            last = self.c.execute("SELECT value FROM meta WHERE key='last_report'").fetchone()
            validate(body, self.identity, json.loads(last[0]) if last else None)
            used = self.c.execute(
                "SELECT coalesce(sum(length(CAST(body AS BLOB))),0) FROM reports"
            ).fetchone()[0]
            if used + len(raw.encode()) > self.max_bytes:
                raise BufferError("report spool full")
            self.c.execute("INSERT INTO reports VALUES (?,?)", (body["seq"], raw))
            self.c.execute("INSERT INTO seen VALUES (?,?)", (body["seq"], hashed))
            self.c.execute("UPDATE meta SET value=? WHERE key='head'", (str(body["seq"]),))
            self.c.execute("INSERT OR REPLACE INTO meta VALUES ('last_report',?)", (raw,))
        return True
