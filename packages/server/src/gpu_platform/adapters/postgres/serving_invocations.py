from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class ServingInvocations:
    READ = """SELECT i.*,w.created_at AS withdrawn_at,e.response_sha256 AS erased_response_sha256,
        t.invocation_id AS terminated_invocation_id
        FROM control.serving_invocations i
        LEFT JOIN control.serving_invocation_withdrawals w ON w.invocation_id=i.id
        LEFT JOIN control.serving_invocation_erasures e ON e.invocation_id=i.id
        LEFT JOIN control.serving_invocation_terminations t ON t.invocation_id=i.id"""

    def __init__(self, conn):
        self.c = conn

    def by_key(self, actor, deployment_id, key):
        return self.c.execute(
            self.READ
            + " WHERE i.tenant_id=%s AND i.caller_id=%s AND i.deployment_id=%s AND i.request_key=%s",
            (actor.tenant_id, actor.id, deployment_id, key),
        ).fetchone()

    def get(self, actor, deployment_id, invocation_id, *, lock=False):
        row = self.c.execute(
            self.READ
            + " WHERE i.tenant_id=%s AND i.caller_id=%s AND i.deployment_id=%s AND i.id=%s"
            + (" FOR UPDATE OF i" if lock else ""),
            (actor.tenant_id, actor.id, deployment_id, invocation_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 추론 요청이 없습니다.")
        return row

    def withdraw(self, actor, invocation_id):
        self.c.execute(
            """INSERT INTO control.serving_invocation_withdrawals(invocation_id,caller_id)
            VALUES(%s,%s)""",
            (invocation_id, actor.id),
        )

    def erase(self, actor, invocation_id):
        # The DB computes the hash of the exact stored jsonb, then atomically removes the output.
        self.c.execute(
            """INSERT INTO control.serving_invocation_erasures
            (invocation_id,caller_id,response_sha256) VALUES(%s,%s,%s)""",
            (invocation_id, actor.id, "0" * 64),
        )

    def busy(self, group_id):
        return (
            self.c.execute(
                "SELECT invocation_id FROM control.serving_invocation_slots WHERE group_id=%s",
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
            completed_at=clock_timestamp() WHERE id=%s AND state='Issued'
            AND NOT EXISTS(SELECT 1 FROM control.serving_group_events e
             WHERE e.group_id=control.serving_invocations.group_id AND e.kind='LostEvidenceIncidentResolved')
            RETURNING *""",
            (state, Jsonb(response) if response is not None else None, reason, invocation_id),
        ).fetchone()
