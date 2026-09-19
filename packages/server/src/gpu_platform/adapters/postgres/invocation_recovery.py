from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class InvocationRecovery:
    def __init__(self, conn):
        self.c = conn

    def request(self, actor, deployment_id, invocation_id, *, lock=False, admin=False):
        row = self.c.execute(
            """SELECT * FROM control.serving_invocations WHERE tenant_id=%s
            AND deployment_id=%s AND id=%s AND (caller_id=%s OR %s)"""
            + (" FOR UPDATE" if lock else ""),
            (actor.tenant_id, deployment_id, invocation_id, actor.id, admin and actor.policy_admin),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 추론 요청이 없습니다.")
        return row

    def backend(self, invocation_id):
        return self.c.execute(
            """SELECT b.* FROM control.serving_backends b
            JOIN control.serving_invocation_backend_bindings x ON x.backend_id=b.id
            WHERE x.invocation_id=%s""",
            (invocation_id,),
        ).fetchone()

    def receipt(self, invocation_id):
        return self.c.execute(
            "SELECT * FROM control.serving_invocation_terminations WHERE invocation_id=%s",
            (invocation_id,),
        ).fetchone()

    def previous(self, body):
        return self.c.execute(
            """SELECT * FROM control.serving_invocation_terminations
            WHERE backend_id=%s AND source_id=%s AND epoch=%s ORDER BY sequence DESC LIMIT 1""",
            (body["backend_id"], body["source_id"], body["epoch"]),
        ).fetchone()

    def fence_used(self, body):
        return (
            self.c.execute(
                """SELECT 1 FROM control.serving_invocation_terminations WHERE backend_id=%s
            AND envelope->'body'->>'fence_id'=%s""",
                (body["backend_id"], body["fence_id"]),
            ).fetchone()
            is not None
        )

    def insert(self, actor, invocation, envelope, authority, body_hash, envelope_hash):
        body = envelope["body"]
        return self.c.execute(
            """INSERT INTO control.serving_invocation_terminations
            (invocation_id,tenant_id,backend_id,source_id,epoch,sequence,body_sha256,envelope_sha256,
             envelope,authority,accepted_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                invocation["id"],
                actor.tenant_id,
                body["backend_id"],
                body["source_id"],
                body["epoch"],
                body["sequence"],
                body_hash,
                envelope_hash,
                Jsonb(envelope),
                Jsonb(authority),
                actor.id,
            ),
        ).fetchone()
