import hashlib
import json

import psycopg
from psycopg.rows import dict_row

from gpu_platform.domain.models import Delivery, Problem, RuntimeResult


class DurableFakeRuntime:
    """Independent transaction emulates a durable external effect, never GPU allocation."""

    def __init__(self, dsn: str):
        self.dsn = dsn

    def apply(self, delivery: Delivery) -> RuntimeResult:
        if delivery.action not in {"Prepare", "Stop"}:
            raise Problem("UnsupportedCommand", 422, "지원하지 않는 fake 명령입니다.")
        effect_key = (
            f"{delivery.attempt_id}:{delivery.epoch}:{delivery.generation}:{delivery.action}"
        )
        digest = hashlib.sha256(
            json.dumps(
                {"effect_key": effect_key, "payload": delivery.payload}, sort_keys=True
            ).encode()
        ).hexdigest()
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=3) as c:
            c.execute("SET LOCAL lock_timeout='2s'")
            c.execute("SET LOCAL statement_timeout='5s'")
            inserted = c.execute(
                "INSERT INTO fake_runtime.inbox(command_id,effect_key,payload_hash,attempt_id,generation) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING command_id",
                (delivery.command_id, effect_key, digest, delivery.attempt_id, delivery.generation),
            ).fetchone()
            if not inserted:
                prior = c.execute(
                    "SELECT * FROM fake_runtime.inbox WHERE command_id=%s OR effect_key=%s",
                    (delivery.command_id, effect_key),
                ).fetchall()
                if any(p["payload_hash"] != digest or p["effect_key"] != effect_key for p in prior):
                    raise Problem("CommandConflict", 409, "명령 내용이 변경되었습니다.")
            desired = "Cancel" if delivery.action == "Stop" else "Run"
            row = c.execute(
                """INSERT INTO fake_runtime.executions(attempt_id,epoch,generation,desired)
                VALUES (%s,%s,%s,%s) ON CONFLICT (attempt_id) DO UPDATE
                SET epoch=excluded.epoch,generation=excluded.generation,desired=excluded.desired,
                    effect_count=fake_runtime.executions.effect_count+1
                WHERE fake_runtime.executions.desired<>'Cancel' AND
                (fake_runtime.executions.epoch,fake_runtime.executions.generation)<(excluded.epoch,excluded.generation)
                RETURNING *""",
                (delivery.attempt_id, delivery.epoch, delivery.generation, desired),
            ).fetchone()
            if row is None:
                row = c.execute(
                    "SELECT * FROM fake_runtime.executions WHERE attempt_id=%s",
                    (delivery.attempt_id,),
                ).fetchone()
            if row is None:
                raise RuntimeError("Durable fake execution missing after apply")
            return RuntimeResult(
                row["generation"], row["desired"], row["desired"] == "Cancel", "fake-not-allocated"
            )
