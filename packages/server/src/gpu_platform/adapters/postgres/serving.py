"""Durable non-executable serving intent; read-only budget capacity assessment."""

from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.reservation_evidence import unissued
from gpu_platform.domain.models import Problem


class Serving:
    def __init__(self, conn):
        self.c = conn

    def user_intent(self, deployment_id):
        return self.c.execute(
            "SELECT * FROM control.user_serving_intents WHERE deployment_id=%s", (deployment_id,)
        ).fetchone()

    def create_user_intent(self, actor, row, draft, policy_revision):
        self.c.execute(
            """INSERT INTO control.user_serving_intents
            (deployment_id,tenant_id,project_id,pool_id,policy_revision,
             principal_revision,membership_revision,draft)
            SELECT %s,%s,%s,%s,%s,p.revision,m.revision,%s
            FROM control.principals p JOIN control.memberships m
            ON m.principal_id=p.id AND m.tenant_id=p.tenant_id
            WHERE p.id=%s AND p.tenant_id=%s AND m.project_id=%s""",
            (
                row["id"],
                actor.tenant_id,
                row["project_id"],
                row["pool_id"],
                policy_revision,
                Jsonb(draft),
                actor.id,
                actor.tenant_id,
                row["project_id"],
            ),
        )

    def user_authority_current(self, row, intent):
        return self.c.execute(
            """SELECT EXISTS(SELECT 1 FROM control.principals p
            JOIN control.memberships m ON m.principal_id=p.id AND m.tenant_id=p.tenant_id
            WHERE p.tenant_id=%s AND p.id=%s AND m.project_id=%s
            AND NOT p.disabled AND m.active AND p.revision=%s AND m.revision=%s) AS ok""",
            (
                row["tenant_id"],
                row["owner_id"],
                row["project_id"],
                intent["principal_revision"],
                intent["membership_revision"],
            ),
        ).fetchone()["ok"]

    def create(self, actor, values, plan):
        exists = self.c.execute(
            "SELECT 1 FROM control.pools WHERE id=%s", (values["pool_id"],)
        ).fetchone()
        if not exists:
            raise Problem("UnsupportedPool", 422, "등록된 계획 pool이 필요합니다.")
        return self.c.execute(
            """INSERT INTO control.serving_deployments
            (id,tenant_id,project_id,owner_id,name,pool_id,profile,max_allocated_seconds,plan)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                uuid4(),
                actor.tenant_id,
                values["project_id"],
                actor.id,
                values["name"],
                values["pool_id"],
                values["profile"],
                values["max_allocated_seconds"],
                Jsonb(plan),
            ),
        ).fetchone()

    def get(self, actor, deployment_id, lock=False):
        row = self.c.execute(
            "SELECT d.*,EXISTS(SELECT 1 FROM control.serving_reservations s WHERE s.deployment_id=d.id) AS reservation_created FROM control.serving_deployments d WHERE d.tenant_id=%s AND d.id=%s"
            + (" FOR UPDATE OF d" if lock else ""),
            (actor.tenant_id, deployment_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 추론 배포가 없습니다.")
        return row

    def page(self, actor, project, after, limit):
        return self.c.execute(
            """SELECT d.*,EXISTS(SELECT 1 FROM control.serving_reservations s WHERE s.deployment_id=d.id) AS reservation_created
            FROM control.serving_deployments d WHERE d.tenant_id=%s AND d.project_id=%s
            AND d.position>%s ORDER BY d.position LIMIT %s""",
            (actor.tenant_id, project, after, limit),
        ).fetchall()

    def stop(self, deployment_id):
        return self.c.execute(
            """UPDATE control.serving_deployments SET state='Stopped',revision=revision+1,
            stopped_at=clock_timestamp() WHERE id=%s AND state IN ('Draft','Reserved') RETURNING *,
            EXISTS(SELECT 1 FROM control.serving_reservations s WHERE s.deployment_id=control.serving_deployments.id) AS reservation_created""",
            (deployment_id,),
        ).fetchone()

    def reserve(self, row, workload, grant):
        self.c.execute(
            """INSERT INTO control.serving_reservations
            (deployment_id,tenant_id,project_id,workload_id,attempt_id,expires_at)
            VALUES (%s,%s,%s,%s,%s,%s)""",
            (
                row["id"],
                row["tenant_id"],
                row["project_id"],
                workload["id"],
                workload["attempt_id"],
                grant["start_before"],
            ),
        )
        return self.c.execute(
            """UPDATE control.serving_deployments SET state='Reserved',revision=revision+1
            WHERE id=%s AND state='Draft' RETURNING *,true AS reservation_created""",
            (row["id"],),
        ).fetchone()

    def reservation(self, deployment_id):
        return self.c.execute(
            "SELECT * FROM control.serving_reservations WHERE deployment_id=%s",
            (deployment_id,),
        ).fetchone()

    def unissued(self, workload):
        return unissued(self.c, workload, "serving-reservation")

    def unknown(self, deployment_id):
        return self.c.execute(
            """UPDATE control.serving_deployments SET state='ReservationUnknown',
            revision=revision+1 WHERE id=%s AND state='Reserved' RETURNING *,true AS reservation_created""",
            (deployment_id,),
        ).fetchone()

    def pending_reservations(self, limit):
        return self.c.execute(
            """SELECT d.* FROM control.serving_deployments d
            JOIN control.serving_reservations s ON s.deployment_id=d.id
            WHERE d.state='Reserved' ORDER BY s.expires_at,d.id LIMIT %s""",
            (limit,),
        ).fetchall()

    def credit_capacity(self, actor, project, needed, start):
        return CreditManagement(self.c).capacity(actor, project, needed, start)
