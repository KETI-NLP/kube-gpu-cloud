from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.credits import utc_month
from gpu_platform.domain.execution_window import start_window
from gpu_platform.domain.models import Problem


class CreditManagement:
    def __init__(self, conn):
        self.c = conn

    def read_snapshot(self):
        # Before authentication's first query. Current auth locks may force a fresh retry.
        self.c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")

    def now(self):
        return self.c.execute("SELECT transaction_timestamp() AS now").fetchone()["now"]

    def version_exists(self, tenant, version):
        return (
            self.c.execute(
                "SELECT 1 FROM control.rate_versions WHERE tenant_id=%s AND id=%s",
                (tenant, version),
            ).fetchone()
            is not None
        )

    def binding(self, actor, project, kind):
        return self.c.execute(
            "SELECT * FROM control.credit_rate_bindings WHERE tenant_id=%s AND project_id=%s AND kind=%s",
            (actor.tenant_id, project, kind),
        ).fetchone()

    def set_binding(self, actor, project, kind, revision, values):
        old = self.binding(actor, project, kind)
        if (old["revision"] if old else 0) != revision:
            raise Problem("RevisionMismatch", 412, "가격 binding revision이 다릅니다.")
        return self.c.execute(
            """INSERT INTO control.credit_rate_bindings
            (tenant_id,project_id,kind,version_id,tier,classes,cleanup_margin_ms,revision,start_window_ms)
            VALUES (%s,%s,%s,%s,%s,%s,%s,1,%s)
            ON CONFLICT(project_id,kind) DO UPDATE SET version_id=excluded.version_id,tier=excluded.tier,
            classes=excluded.classes,cleanup_margin_ms=excluded.cleanup_margin_ms,
            start_window_ms=excluded.start_window_ms,revision=control.credit_rate_bindings.revision+1 RETURNING *""",
            (
                actor.tenant_id,
                project,
                kind,
                values["version_id"],
                values["tier"],
                Jsonb(values["classes"]),
                values["cleanup_margin_ms"],
                start_window(values),
            ),
        ).fetchone()

    def manager(self, actor, project):
        if actor.policy_admin:
            return True
        row = self.c.execute(
            "SELECT role FROM control.memberships WHERE tenant_id=%s AND project_id=%s AND principal_id=%s AND active",
            (actor.tenant_id, project, actor.id),
        ).fetchone()
        return row is not None and row["role"] == "manager"

    def scope_exists(self, actor, scope, target):
        if scope == "tenant":
            exists = target == actor.tenant_id
        else:
            table = {"principal": "principals", "team": "teams", "project": "projects"}[scope]
            exists = (
                self.c.execute(
                    f"SELECT 1 FROM control.{table} WHERE tenant_id=%s AND id=%s",
                    (actor.tenant_id, target),
                ).fetchone()
                is not None
            )
        if not exists:
            raise Problem("NotFound", 404, "예산 scope가 없습니다.")

    def budget(self, actor, scope, target):
        row = self.c.execute(
            "SELECT * FROM control.credit_budget_policies WHERE tenant_id=%s AND scope_type=%s AND scope_id=%s",
            (actor.tenant_id, scope, target),
        ).fetchone()
        if row is None:
            return None
        start, end = utc_month(self.now())
        bucket = self.c.execute(
            "SELECT * FROM control.credit_budget_periods WHERE policy_id=%s AND starts_at=%s",
            (row["id"], start),
        ).fetchone()
        # Reads never create buckets. The current policy defines a virtual new-month bucket.
        return {
            **row,
            "period_start": start,
            "period_end": end,
            "materialized": bucket is not None,
            "limit_microcredits": bucket["limit_microcredits"]
            if bucket
            else row["limit_microcredits"],
        }

    def set_budget(self, actor, scope, target, revision, amount):
        self.scope_exists(actor, scope, target)
        old = self.budget(actor, scope, target)
        if (old["revision"] if old else 0) != revision:
            raise Problem("RevisionMismatch", 412, "예산 revision이 다릅니다.")
        row = self.c.execute(
            """INSERT INTO control.credit_budget_policies(id,tenant_id,scope_type,principal_id,team_id,project_id,limit_microcredits,revision)
            VALUES (%s,%s,%s,%s,%s,%s,%s,1) ON CONFLICT(tenant_id,scope_type,scope_id)
            DO UPDATE SET limit_microcredits=excluded.limit_microcredits,revision=control.credit_budget_policies.revision+1 RETURNING *""",
            (
                uuid4(),
                actor.tenant_id,
                scope,
                target if scope == "principal" else None,
                target if scope == "team" else None,
                target if scope == "project" else None,
                amount,
            ),
        ).fetchone()
        start, end = utc_month(self.now())
        self.c.execute(
            """INSERT INTO control.credit_budget_periods VALUES (%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(policy_id,starts_at) DO UPDATE SET limit_microcredits=excluded.limit_microcredits,policy_revision=excluded.policy_revision""",
            (uuid4(), actor.tenant_id, row["id"], start, end, amount, row["revision"]),
        )
        return self.budget(actor, scope, target)

    def grant(self, actor, account, revision, values):
        self.c.execute(
            "INSERT INTO control.credit_account_controls(tenant_id,account_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
            (actor.tenant_id, account["id"]),
        )
        control = self.c.execute(
            "SELECT * FROM control.credit_account_controls WHERE account_id=%s FOR UPDATE",
            (account["id"],),
        ).fetchone()
        if control["revision"] != revision:
            raise Problem("RevisionMismatch", 412, "계정 revision이 다릅니다.")
        now = self.now()
        start, end = utc_month(now)
        self.c.execute(
            "INSERT INTO control.credit_periods VALUES (%s,%s,%s,%s,%s) ON CONFLICT(account_id,starts_at) DO NOTHING",
            (uuid4(), actor.tenant_id, account["id"], start, end),
        )
        period = self.c.execute(
            "SELECT id FROM control.credit_periods WHERE account_id=%s AND starts_at=%s",
            (account["id"], start),
        ).fetchone()["id"]
        row = self.c.execute(
            """INSERT INTO control.credit_grants(id,tenant_id,project_id,account_id,period_id,amount_microcredits,valid_from,expires_at,actor_id,source,reason)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                uuid4(),
                actor.tenant_id,
                account["project_id"],
                account["id"],
                period,
                int(values["amount_microcredits"]),
                now,
                end,
                actor.id,
                values["source"],
                values["reason"],
            ),
        ).fetchone()
        self.c.execute(
            "INSERT INTO control.credit_postings(id,tenant_id,project_id,kind,amount_microcredits,grant_id) VALUES (%s,%s,%s,'Grant',%s,%s)",
            (
                uuid4(),
                actor.tenant_id,
                account["project_id"],
                row["amount_microcredits"],
                row["id"],
            ),
        )
        self.c.execute(
            "UPDATE control.credit_account_controls SET revision=revision+1 WHERE account_id=%s",
            (account["id"],),
        )
        return {**row, "revision": revision + 1}

    def balances(self, actor, project, full):
        start, end = utc_month(self.now())
        row = self.c.execute(
            """SELECT
            (SELECT id FROM control.billing_accounts WHERE tenant_id=%(tenant)s AND project_id=%(project)s) AS account_id,
            coalesce((SELECT c.revision FROM control.credit_account_controls c JOIN control.billing_accounts a ON a.id=c.account_id WHERE a.tenant_id=%(tenant)s AND a.project_id=%(project)s),0) AS revision,
            (SELECT coalesce(sum(amount_microcredits),0) FROM control.credit_grants WHERE tenant_id=%(tenant)s AND project_id=%(project)s AND valid_from<=transaction_timestamp() AND expires_at>transaction_timestamp()) AS granted,
            (SELECT coalesce(sum(p.cost_microcredits),0) FROM control.credit_costs p JOIN control.credit_rounding_groups g ON g.id=p.group_id
                JOIN control.credit_snapshots s ON s.workload_id=g.workload_id JOIN control.credit_periods t ON t.id=g.period_id
                WHERE p.tenant_id=%(tenant)s AND p.project_id=%(project)s AND t.starts_at=%(start)s AND (%(full)s OR s.principal_id=%(actor)s)) AS charged,
            (SELECT count(*) FROM control.ledger l JOIN control.attempts a ON a.id=l.attempt_id JOIN control.workloads w ON w.id=a.workload_id
                WHERE l.tenant_id=%(tenant)s AND l.project_id=%(project)s AND (%(full)s OR w.submitter_id=%(actor)s)
                AND NOT EXISTS(SELECT 1 FROM control.priced_usage p WHERE p.ledger_id=l.id)) AS unpriced_segments,
            (SELECT count(*) FROM control.usage_intervals i JOIN control.attempts a ON a.id=i.attempt_id JOIN control.workloads w ON w.id=a.workload_id
                WHERE i.tenant_id=%(tenant)s AND i.project_id=%(project)s AND i.ended_at IS NULL AND (%(full)s OR w.submitter_id=%(actor)s)) AS open_intervals""",
            {
                "tenant": actor.tenant_id,
                "project": project,
                "actor": actor.id,
                "start": start,
                "full": full,
            },
        ).fetchone()
        return {
            "project_id": project,
            "scope": "project" if full else "self",
            "account_id": row["account_id"] if full else None,
            "revision": row["revision"] if full else None,
            "period_start": start,
            "period_end": end,
            "granted_microcredits": str(row["granted"]) if full else None,
            "charged_microcredits": str(row["charged"]),
            "unreserved_net_microcredits": str(int(row["granted"]) - int(row["charged"]))
            if full
            else None,
            "available_microcredits": None,
            "held_microcredits": None,
            "provisional_microcredits": None,
            "unpriced_segments": row["unpriced_segments"],
            "open_intervals": row["open_intervals"],
            "enforced": False,
            "as_of": self.now(),
        }

    def entries(self, actor, project, full, limit, after):
        return self.c.execute(
            """SELECT p.id,p.kind,p.amount_microcredits,p.created_at,p.group_id,p.correction_id,g.workload_id,g.version_id,
            coalesce(t.starts_at,gt.starts_at) AS period_start,cr.reason
            FROM control.credit_postings p LEFT JOIN control.credit_rounding_groups g ON g.id=p.group_id
            LEFT JOIN control.credit_snapshots s ON s.workload_id=g.workload_id
            LEFT JOIN control.credit_periods t ON t.id=g.period_id
            LEFT JOIN control.credit_grants cr ON cr.id=p.grant_id LEFT JOIN control.credit_periods gt ON gt.id=cr.period_id
            WHERE p.tenant_id=%s AND p.project_id=%s AND (%s OR s.principal_id=%s)"""
            + (" AND (p.created_at,p.id)<(%s,%s)" if after else "")
            + " ORDER BY p.created_at DESC,p.id DESC LIMIT %s",
            (actor.tenant_id, project, full, actor.id, *(after or ()), limit),
        ).fetchall()

    def capacity(self, actor, project, needed, start, *, serving=False):
        # One repeatable-read snapshot supplied by the application. No buckets are materialized.
        from gpu_platform.adapters.postgres.credit_execution import CreditExecution

        execution = CreditExecution(self.c)
        management = self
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
            "exposure_blocked": execution.uncertain(
                actor.tenant_id, serving_project=project if serving else None
            ),
        }
