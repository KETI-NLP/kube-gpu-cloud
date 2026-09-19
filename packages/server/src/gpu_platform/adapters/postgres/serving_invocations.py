from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class ServingInvocations:
    def __init__(self, conn):
        self.c = conn

    def by_key(self, actor, deployment_id, key):
        return self.c.execute(
            """SELECT * FROM control.serving_invocations
            WHERE tenant_id=%s AND caller_id=%s AND deployment_id=%s AND request_key=%s""",
            (actor.tenant_id, actor.id, deployment_id, key),
        ).fetchone()

    def get(self, actor, deployment_id, invocation_id):
        row = self.c.execute(
            """SELECT * FROM control.serving_invocations WHERE tenant_id=%s AND caller_id=%s
            AND deployment_id=%s AND id=%s""",
            (actor.tenant_id, actor.id, deployment_id, invocation_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 추론 요청이 없습니다.")
        return row

    def busy(self, group_id):
        return (
            self.c.execute(
                "SELECT id FROM control.serving_invocations WHERE group_id=%s AND state<>'Succeeded'",
                (group_id,),
            ).fetchone()
            is not None
        )

    def issue(self, actor, group, key, digest, witness, deadline, now):
        return self.c.execute(
            """INSERT INTO control.serving_invocations
            (id,tenant_id,project_id,deployment_id,group_id,caller_id,request_key,request_digest,
             engine_witness,deadline,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING *""",
            (
                uuid4(),
                actor.tenant_id,
                group["project_id"],
                group["deployment_id"],
                group["id"],
                actor.id,
                key,
                digest,
                Jsonb(witness),
                deadline,
                now,
            ),
        ).fetchone()

    def finish(self, invocation_id, state, response=None, reason=None):
        return self.c.execute(
            """UPDATE control.serving_invocations SET state=%s,response=%s,reason=%s,
            completed_at=clock_timestamp() WHERE id=%s AND state='Issued' RETURNING *""",
            (state, Jsonb(response) if response is not None else None, reason, invocation_id),
        ).fetchone()
