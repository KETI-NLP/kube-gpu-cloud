"""Single-writer local simulated execution plus durable observation spool.

SQLite is agent-local only; this package has no server/PostgreSQL dependencies.
"""

import fcntl
import hashlib
import json
import os
import secrets
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4, uuid5

from gpu_platform_agent.commands import CommandIdentity


class ProtocolError(Exception):
    pass


class SpoolFull(ProtocolError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, UTC).isoformat(timespec="milliseconds")


def milliseconds(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ProtocolError("naive timestamp")
    return int(parsed.timestamp() * 1000)


def initialize(
    directory: Path,
    backend="local-simulated",
    *,
    fault_probe_profile=None,
    volcano_checkpoint_profile=None,
):
    if volcano_checkpoint_profile is not None and (
        volcano_checkpoint_profile != "rank-pvc-report-v1"
        or backend != "kubernetes-ddp-volcano-experimental"
    ):
        raise ProtocolError("unsupported Volcano checkpoint capability")
    if fault_probe_profile is not None and (
        fault_probe_profile != "gpu-ready-delay-v1"
        or backend != "kubernetes-ddp-volcano-experimental"
    ):
        raise ProtocolError("unsupported fault probe capability")
    if backend not in {
        "local-simulated",
        "kubernetes-cpu-experimental",
        "kubernetes-user-cpu-experimental",
        "kubernetes-user-training-experimental",
        "kubernetes-gpu-experimental",
        "kubernetes-ddp-experimental",
        "kubernetes-ddp-volcano-experimental",
    }:
        raise ProtocolError("unsupported backend")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    directory.chmod(0o700)
    # Refuse to replace a credential or identity, including after partial initialization.
    if any(directory.iterdir()):
        raise ProtocolError("initialization requires an empty directory")
    identity = {"agent_id": str(uuid4()), "source_id": str(uuid4()), "runtime": backend}
    if fault_probe_profile:
        identity["fault_probe_profile"] = fault_probe_profile
    if volcano_checkpoint_profile:
        identity["volcano_checkpoint_profile"] = volcano_checkpoint_profile
    if backend == "kubernetes-ddp-experimental" or volcano_checkpoint_profile:
        identity["report_profile"] = "pod-log-v2"
        identity["rendezvous_profile"] = "cluster-ip-v1"
        identity["checkpoint_profile"] = "rank-pvc-v1"
    for name, value in [
        ("identity.json", canonical(identity)),
        ("agent.token", secrets.token_urlsafe(32)),
    ]:
        fd = os.open(directory / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(value)
            f.flush()
            os.fsync(f.fileno())
    with Journal(directory, create=True, backend=backend):
        pass
    return identity


class Journal:
    def __init__(
        self,
        directory: Path,
        *,
        create=False,
        max_spool_bytes=1024 * 1024,
        clock=None,
        backend="local-simulated",
    ):
        self.backend = backend
        self.directory = directory
        self.identity = json.loads((directory / "identity.json").read_text())
        if self.identity.get("runtime", "local-simulated") != backend:
            raise ProtocolError("journal backend mismatch")
        self.clock = clock or (lambda: time.time_ns() // 1000000)
        self.max_spool_bytes = max_spool_bytes
        self.lock = open(directory / "writer.lock", "a+")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            path = directory / "journal.sqlite3"
            if not create and not path.exists():
                raise ProtocolError("journal missing; refuse fresh execution state")
            self.c = sqlite3.connect(path, isolation_level=None)
            path.chmod(0o600)
            self.c.row_factory = sqlite3.Row
            self.c.execute("PRAGMA journal_mode=WAL")
            self.c.execute("PRAGMA synchronous=FULL")
            if create:
                self.c.executescript("""
                    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                    CREATE TABLE commands(id TEXT PRIMARY KEY,body_hash TEXT NOT NULL,effect_key TEXT NOT NULL,effect_hash TEXT NOT NULL);
                    CREATE INDEX command_effect ON commands(effect_key);
                    CREATE TABLE executions(attempt_id TEXT PRIMARY KEY,command_id TEXT NOT NULL,state TEXT NOT NULL,active INTEGER NOT NULL);
                    CREATE INDEX execution_refresh ON executions(active,attempt_id);
                    CREATE TABLE spool(seq INTEGER PRIMARY KEY,body TEXT NOT NULL);
                """)
                self.c.executemany(
                    "INSERT INTO meta VALUES (?,?)",
                    [
                        ("identity", canonical(self.identity)),
                        ("head", "0"),
                        ("ack", "0"),
                        ("binding", ""),
                        ("refresh_cursor", ""),
                    ],
                )
            if self.c.execute("SELECT value FROM meta WHERE key='identity'").fetchone()[
                0
            ] != canonical(self.identity):
                raise ProtocolError("journal identity mismatch")
        except BaseException:
            if hasattr(self, "c"):
                self.c.close()
            self.lock.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.c.close()
        self.lock.close()

    def _transaction(self, callback):
        self.c.execute("BEGIN IMMEDIATE")
        try:
            result = callback()
            self.c.execute("COMMIT")
            return result
        except BaseException:
            # COMMIT may finish before an interrupt reaches Python. Preserve
            # that original failure, without retrying or rolling back no transaction.
            if self.c.in_transaction:
                self.c.execute("ROLLBACK")
            raise

    def _emit(self, command_id, state):
        head = int(self.c.execute("SELECT value FROM meta WHERE key='head'").fetchone()[0]) + 1
        result = {
            "applied_generation": state["generation"],
            "desired": state["desired"],
            "release_verified": state.get(
                "release_verified",
                state["desired"] == "Cancel"
                and all(a["ended_at"] is not None for a in state["allocations"]),
            ),
            "evidence": self.backend,
            "allocations": state["allocations"],
            "observed_at": iso(state["observed_ms"]),
            "stop_reason": state["stop_reason"],
            "outcome": state.get("outcome"),
        }
        if state.get("group") is not None:
            result["group"] = state["group"]
        if state.get("execution") is not None:
            result["execution"] = state["execution"]
        body = {
            "schema_version": 1,
            "source_id": self.identity["source_id"],
            "seq": head,
            "command_id": command_id,
            "result": result,
        }
        data = canonical(body)
        used = self.c.execute("SELECT coalesce(sum(length(body)),0) FROM spool").fetchone()[0]
        if used + len(data.encode()) > self.max_spool_bytes:
            raise SpoolFull("observation spool full")
        self.c.execute("INSERT INTO spool VALUES (?,?)", (head, data))
        self.c.execute("UPDATE meta SET value=? WHERE key='head'", (str(head),))
        return body

    def _observe(self, state):
        now = max(self.clock(), state["observed_ms"])
        state["observed_ms"] = now
        if (
            state["deadline_ms"] is not None
            and now >= state["deadline_ms"]
            and not state["stopped"]
        ):
            state["stopped"] = True
            state["stop_reason"] = "TimedOut"
            for allocation in state["allocations"]:
                if allocation["ended_at"] is None:
                    allocation["ended_at"] = iso(now)
        return state

    def validate_command(self, command):
        body = command["body"]
        required = {
            "schema_version",
            "agent_id",
            "source_id",
            "cluster_uid",
            "namespace",
            "command_id",
            "workload_id",
            "attempt_id",
            "epoch",
            "generation",
            "action",
            "payload",
        }
        if set(body) != required or digest(body) != command["body_hash"]:
            raise ProtocolError("command schema/hash mismatch")
        if (
            type(body["schema_version"]) is not int
            or body["schema_version"] != 1
            or body["agent_id"] != self.identity["agent_id"]
            or body["source_id"] != self.identity["source_id"]
        ):
            raise ProtocolError("unsupported protocol or wrong identity")
        if (
            type(body["epoch"]) is not int
            or body["epoch"] != 1
            or type(body["generation"]) is not int
            or body["generation"] < 1
        ):
            raise ProtocolError("unsupported epoch/generation")
        for field in ("command_id", "workload_id", "attempt_id"):
            UUID(body[field])
        if body["action"] not in {"Prepare", "Authorize", "Stop"}:
            raise ProtocolError("unsupported command")
        identity = CommandIdentity(
            UUID(body["agent_id"]),
            UUID(body["attempt_id"]),
            body["epoch"],
            body["generation"],
            body["action"],
            body["payload"].get("grant_revision"),
        )
        effect = canonical([str(v) for v in identity.effect_key()])
        effect_hash = digest({k: v for k, v in body.items() if k != "command_id"})

        return body, effect, effect_hash

    def apply(self, command):
        body, effect, effect_hash = self.validate_command(command)

        def commit():
            binding = canonical(
                {"cluster_uid": body["cluster_uid"], "namespace": body["namespace"]}
            )
            prior_binding = self.c.execute("SELECT value FROM meta WHERE key='binding'").fetchone()[
                0
            ]
            if prior_binding and binding != prior_binding:
                raise ProtocolError("execution binding changed")
            self.c.execute("UPDATE meta SET value=? WHERE key='binding'", (binding,))
            old = self.c.execute(
                "SELECT * FROM commands WHERE id=?", (body["command_id"],)
            ).fetchone()
            prior = self.c.execute(
                "SELECT effect_hash FROM commands WHERE effect_key=? LIMIT 1", (effect,)
            ).fetchone()
            if (old and old["body_hash"] != command["body_hash"]) or (
                prior and prior[0] != effect_hash
            ):
                raise ProtocolError("command identity conflict")
            self.c.execute(
                "INSERT OR IGNORE INTO commands VALUES (?,?,?,?)",
                (body["command_id"], command["body_hash"], effect, effect_hash),
            )
            row = self.c.execute(
                "SELECT state FROM executions WHERE attempt_id=?", (body["attempt_id"],)
            ).fetchone()
            if row is None and body["action"] == "Authorize":
                raise ProtocolError("authorize requires prepared execution")
            now = self.clock()
            state = (
                json.loads(row[0])
                if row
                else {
                    "workload_id": body["workload_id"],
                    "generation": body["generation"],
                    "desired": "Run",
                    "stopped": False,
                    "observed_ms": now,
                    "deadline_ms": None,
                    "allocations": [],
                    "stop_reason": None,
                }
            )
            if state["workload_id"] != body["workload_id"]:
                raise ProtocolError("attempt owner changed")
            state = self._observe(state)
            current = body["generation"] >= state["generation"] and state["desired"] != "Cancel"
            if current:
                state["generation"] = body["generation"]
                if body["action"] == "Stop":
                    state["desired"] = "Cancel"
                    state["stopped"] = True
                    for allocation in state["allocations"]:
                        if allocation["ended_at"] is None:
                            allocation["ended_at"] = iso(state["observed_ms"])
                elif (
                    body["action"] == "Authorize"
                    and not state["stopped"]
                    and not state["allocations"]
                ):
                    grant = body["payload"]
                    resource = grant["resources"]
                    if (
                        type(grant["grant_revision"]) is not int
                        or grant["grant_revision"] != 1
                        or type(grant["remaining_ms"]) is not int
                        or grant["remaining_ms"] <= 0
                        or grant["resource_hash"] != digest(resource)
                    ):
                        raise ProtocolError("invalid grant")
                    if state["observed_ms"] >= milliseconds(grant["start_before"]):
                        state["stopped"] = True
                        state["stop_reason"] = "StartWindowExpired"
                    else:
                        state["deadline_ms"] = state["observed_ms"] + grant["remaining_ms"]
                        for rank in range(resource.get("nodes", 1)):
                            state["allocations"].append(
                                {
                                    "id": str(uuid5(UUID(body["attempt_id"]), f"rank:{rank}")),
                                    "gpu": resource.get("gpu_per_node", 1),
                                    "cpu": resource.get("cpu_millicores_per_node", 1000),
                                    "memory": resource.get("memory_bytes_per_node", 1073741824),
                                    "started_at": iso(state["observed_ms"]),
                                    "ended_at": None,
                                }
                            )
            result = self._emit(body["command_id"], state)
            # Keep latest controlling command, never downgrade snapshot identity to stale Prepare.
            control = (
                body["command_id"]
                if current or row is None
                else self.c.execute(
                    "SELECT command_id FROM executions WHERE attempt_id=?", (body["attempt_id"],)
                ).fetchone()[0]
            )
            self.c.execute(
                "INSERT INTO executions VALUES (?,?,?,?) ON CONFLICT(attempt_id) DO UPDATE SET command_id=excluded.command_id,state=excluded.state,active=excluded.active",
                (
                    body["attempt_id"],
                    control,
                    canonical(state),
                    int(state["desired"] == "Run" and state["deadline_ms"] is not None),
                ),
            )
            return result

        return self._transaction(commit)

    def check_scope(self):
        """Simulated runtime has no external namespace inventory."""

    def apply_batch(self, commands):
        for command in commands:
            self.apply(command)

    def refresh(self, *, tolerate_errors=False):
        def commit():
            cursor = self.c.execute("SELECT value FROM meta WHERE key='refresh_cursor'").fetchone()[
                0
            ]
            rows = self.c.execute(
                "SELECT * FROM executions WHERE active=1 AND attempt_id>? ORDER BY attempt_id LIMIT 50",
                (cursor,),
            ).fetchall()
            if not rows:
                rows = self.c.execute(
                    "SELECT * FROM executions WHERE active=1 ORDER BY attempt_id LIMIT 50"
                ).fetchall()
            if rows:
                self.c.execute(
                    "UPDATE meta SET value=? WHERE key='refresh_cursor'", (rows[-1]["attempt_id"],)
                )
            for row in rows:
                state = json.loads(row["state"])
                if state["desired"] == "Cancel":
                    continue
                state = self._observe(state)
                self._emit(row["command_id"], state)
                self.c.execute(
                    "UPDATE executions SET state=? WHERE attempt_id=?",
                    (canonical(state), row["attempt_id"]),
                )

        self._transaction(commit)

    def pending(self, limit=100):
        return [
            json.loads(row[0])
            for row in self.c.execute(
                "SELECT body FROM spool ORDER BY seq LIMIT ?", (limit,)
            ).fetchall()
        ]

    def acknowledge(self, source, through):
        def commit():
            head = int(self.c.execute("SELECT value FROM meta WHERE key='head'").fetchone()[0])
            if (
                source != self.identity["source_id"]
                or type(through) is not int
                or through < 0
                or through > head
            ):
                raise ProtocolError("invalid contiguous acknowledgement")
            old = int(self.c.execute("SELECT value FROM meta WHERE key='ack'").fetchone()[0])
            self.c.execute("DELETE FROM spool WHERE seq<=?", (through,))
            self.c.execute("UPDATE meta SET value=? WHERE key='ack'", (str(max(old, through)),))

        self._transaction(commit)
