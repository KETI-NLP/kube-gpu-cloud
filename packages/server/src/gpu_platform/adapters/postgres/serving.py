"""Durable non-executable serving intent; read-only budget capacity assessment."""

from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.credit_execution import CreditExecution
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.domain.models import Problem


class Serving:
    def __init__(self, conn):
        self.c = conn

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
            "SELECT * FROM control.serving_deployments WHERE tenant_id=%s AND id=%s"
            + (" FOR UPDATE" if lock else ""),
            (actor.tenant_id, deployment_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 추론 배포가 없습니다.")
        return row

    def page(self, actor, project, after, limit):
        return self.c.execute(
            """SELECT * FROM control.serving_deployments WHERE tenant_id=%s AND project_id=%s
            AND position>%s ORDER BY position LIMIT %s""",
            (actor.tenant_id, project, after, limit),
        ).fetchall()

    def stop(self, deployment_id):
        return self.c.execute(
            """UPDATE control.serving_deployments SET state='Stopped',revision=revision+1,
            stopped_at=clock_timestamp() WHERE id=%s AND state='Draft' RETURNING *""",
            (deployment_id,),
        ).fetchone()

    def credit_capacity(self, actor, project, needed, start):
        # One repeatable-read snapshot supplied by the application. No buckets are materialized.
        execution = CreditExecution(self.c)
        management = CreditManagement(self.c)
        balance = management.balances(actor, project, True)
        account = balance["account_id"]
        held = self.c.execute(
            """SELECT coalesce(sum(h.unconsumed_microcredits+h.provisional_microcredits),0) AS n
            FROM control.credit_holds h JOIN control.credit_periods p ON p.id=h.period_id
            WHERE h.account_id=%s AND p.starts_at=%s AND h.state<>'Released'""",
            (account, start),
        ).fetchone()["n"]
        account_fits = account is not None and (
            int(balance["unreserved_net_microcredits"]) - int(held) >= needed
        )
        team = self.c.execute(
            "SELECT billing_team_id FROM control.projects WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, project),
        ).fetchone()["billing_team_id"]
        scopes = []
        for scope, target in [
            ("tenant", actor.tenant_id),
            ("principal", actor.id),
            ("team", team),
            ("project", project),
        ]:
            budget = management.budget(actor, scope, target)
            fits = None
            if budget is not None:
                held = self.c.execute(
                    """SELECT coalesce(sum(h.unconsumed_microcredits+h.provisional_microcredits),0) AS n
                    FROM control.credit_holds h JOIN control.credit_hold_budgets b ON b.hold_id=h.id
                    JOIN control.credit_periods p ON p.id=h.period_id
                    WHERE b.policy_id=%s AND p.starts_at=%s AND h.state<>'Released'""",
                    (budget["id"], start),
                ).fetchone()["n"]
                spent = execution.charges(actor.tenant_id, start, scope, target)
                fits = int(budget["limit_microcredits"]) - int(held) - spent >= needed
            # Do not disclose other principals' balances or shared scope amounts.
            scopes.append({"scope": scope, "configured": budget is not None, "fits": fits})
        return {
            "account_fits": account_fits,
            "scopes": scopes,
            "exposure_blocked": execution.uncertain(actor.tenant_id),
        }
