"""Durable, explicitly simulated allocations. No Kubernetes or GPU calls."""

import hashlib
import json
from datetime import datetime, timedelta
from uuid import uuid5

import psycopg
from psycopg.rows import dict_row

from gpu_platform.domain.models import AllocationEvidence, Delivery, Problem, RuntimeResult


class DurableFakeRuntime:
    def __init__(self, dsn: str):
        self.dsn = dsn

    @staticmethod
    def _clock(c):
        return c.execute("SELECT date_trunc('milliseconds',clock_timestamp()) AS now").fetchone()[
            "now"
        ]

    def _result(self, c, attempt_id):
        row = c.execute(
            "SELECT * FROM fake_runtime.executions WHERE attempt_id=%s FOR UPDATE", (attempt_id,)
        ).fetchone()
        if row is None:
            raise Problem("ExecutionMissing", 409, "모의 실행 증거가 없습니다.")
        now = max(self._clock(c), row["observed_at"]) if row["observed_at"] else self._clock(c)
        if row["deadline"] and now >= row["deadline"] and not row["stopped"]:
            c.execute(
                "UPDATE fake_runtime.executions SET stopped=true,stop_reason='TimedOut' WHERE attempt_id=%s",
                (attempt_id,),
            )
            c.execute(
                "UPDATE fake_runtime.allocations SET ended_at=%s WHERE attempt_id=%s AND ended_at IS NULL",
                (now, attempt_id),
            )
        c.execute(
            "UPDATE fake_runtime.executions SET observed_at=%s WHERE attempt_id=%s",
            (now, attempt_id),
        )
        row = c.execute(
            "SELECT * FROM fake_runtime.executions WHERE attempt_id=%s", (attempt_id,)
        ).fetchone()
        allocations = c.execute(
            "SELECT * FROM fake_runtime.allocations WHERE attempt_id=%s ORDER BY id", (attempt_id,)
        ).fetchall()
        evidence = tuple(
            AllocationEvidence(
                a["id"], a["gpu"], a["cpu"], int(a["memory"]), a["started_at"], a["ended_at"]
            )
            for a in allocations
        )
        return RuntimeResult(
            row["generation"],
            row["desired"],
            row["stopped"],
            "simulated_allocation" if allocations else "fake-not-allocated",
            evidence,
            now,
            row["stop_reason"],
        )

    def apply(self, delivery: Delivery) -> RuntimeResult:
        if delivery.action not in {"Prepare", "Authorize", "Stop"}:
            raise Problem("UnsupportedCommand", 422, "지원하지 않는 fake 명령입니다.")
        key = f"{delivery.attempt_id}:{delivery.epoch}:{delivery.generation}:{delivery.action}"
        if delivery.action == "Authorize":
            key += ":" + str(delivery.payload.get("grant_revision"))
        digest = hashlib.sha256(
            json.dumps({"effect_key": key, "payload": delivery.payload}, sort_keys=True).encode()
        ).hexdigest()
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=3) as c:
            c.execute("SET LOCAL lock_timeout='2s'")
            c.execute("SET LOCAL statement_timeout='5s'")
            inserted = c.execute(
                "INSERT INTO fake_runtime.inbox(command_id,effect_key,payload_hash,attempt_id,generation) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING command_id",
                (delivery.command_id, key, digest, delivery.attempt_id, delivery.generation),
            ).fetchone()
            if not inserted:
                prior = c.execute(
                    "SELECT * FROM fake_runtime.inbox WHERE command_id=%s OR effect_key=%s",
                    (delivery.command_id, key),
                ).fetchall()
                if any(p["payload_hash"] != digest or p["effect_key"] != key for p in prior):
                    raise Problem("CommandConflict", 409, "명령 내용이 변경되었습니다.")
            desired = "Cancel" if delivery.action == "Stop" else "Run"
            c.execute(
                """INSERT INTO fake_runtime.executions(attempt_id,epoch,generation,desired,stopped)
                VALUES (%s,%s,%s,%s,%s) ON CONFLICT (attempt_id) DO UPDATE
                SET epoch=excluded.epoch,generation=excluded.generation,desired=excluded.desired,
                    stopped=excluded.stopped,effect_count=fake_runtime.executions.effect_count+1
                WHERE fake_runtime.executions.desired<>'Cancel' AND
                (fake_runtime.executions.epoch,fake_runtime.executions.generation)<(excluded.epoch,excluded.generation)""",
                (
                    delivery.attempt_id,
                    delivery.epoch,
                    delivery.generation,
                    desired,
                    delivery.action == "Stop",
                ),
            )
            row = c.execute(
                "SELECT * FROM fake_runtime.executions WHERE attempt_id=%s FOR UPDATE",
                (delivery.attempt_id,),
            ).fetchone()
            if row is None:
                raise RuntimeError("Missing durable execution after apply")
            now = max(self._clock(c), row["observed_at"]) if row["observed_at"] else self._clock(c)
            current = (row["epoch"], row["generation"]) == (delivery.epoch, delivery.generation)
            if current and delivery.action == "Stop":
                c.execute(
                    "UPDATE fake_runtime.allocations SET ended_at=%s WHERE attempt_id=%s AND ended_at IS NULL",
                    (now, delivery.attempt_id),
                )
            if (
                current
                and delivery.action == "Authorize"
                and row["desired"] == "Run"
                and not row["stopped"]
                and row["started_at"] is None
            ):
                body = delivery.payload
                resources = body["resources"]
                resource_hash = hashlib.sha256(
                    json.dumps(resources, sort_keys=True, separators=(",", ":")).encode()
                ).hexdigest()
                if (
                    resource_hash != body["resource_hash"]
                    or body["remaining_ms"] <= 0
                    or body["grant_revision"] != 1
                ):
                    raise Problem("InvalidGrant", 409, "유효하지 않은 모의 grant입니다.")
                if now >= datetime.fromisoformat(body["start_before"]):
                    c.execute(
                        "UPDATE fake_runtime.executions SET stopped=true,stop_reason='StartWindowExpired' WHERE attempt_id=%s",
                        (delivery.attempt_id,),
                    )
                else:
                    c.execute(
                        "UPDATE fake_runtime.executions SET started_at=%s,deadline=%s WHERE attempt_id=%s",
                        (
                            now,
                            now + timedelta(milliseconds=body["remaining_ms"]),
                            delivery.attempt_id,
                        ),
                    )
                    for rank in range(resources.get("nodes", 1)):
                        c.execute(
                            "INSERT INTO fake_runtime.allocations(id,attempt_id,gpu,cpu,memory,started_at) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                            (
                                uuid5(delivery.attempt_id, f"rank:{rank}"),
                                delivery.attempt_id,
                                resources.get("gpu_per_node", 1),
                                resources.get("cpu_millicores_per_node", 1000),
                                resources.get("memory_bytes_per_node", 1073741824),
                                now,
                            ),
                        )
            return self._result(c, delivery.attempt_id)

    def observe(self, attempt_id) -> RuntimeResult:
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=3) as c:
            c.execute("SET LOCAL lock_timeout='2s'")
            c.execute("SET LOCAL statement_timeout='5s'")
            return self._result(c, attempt_id)
