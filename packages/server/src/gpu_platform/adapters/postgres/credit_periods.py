from gpu_platform.domain.credits import utc_month


class CreditPeriods:
    def __init__(self, conn):
        self.c = conn

    def summary(self, tenant, project, start):
        start, end = utc_month(start)
        now = self.c.execute("SELECT transaction_timestamp() AS now").fetchone()["now"]
        row = self.c.execute(
            """SELECT p.id AS period_id,
            (SELECT coalesce(sum(amount_microcredits),0) FROM control.credit_grants WHERE period_id=p.id AND valid_from<=%s) AS granted,
            (SELECT coalesce(sum(c.cost_microcredits),0) FROM control.credit_costs c JOIN control.credit_rounding_groups g ON g.id=c.group_id WHERE g.period_id=p.id) AS charged,
            (SELECT coalesce(sum(unconsumed_microcredits+provisional_microcredits),0) FROM control.credit_holds WHERE period_id=p.id AND state<>'Released') AS exposure
            FROM control.credit_periods p JOIN control.billing_accounts a ON a.id=p.account_id
            WHERE a.tenant_id=%s AND a.project_id=%s AND p.starts_at=%s""",
            (now, tenant, project, start),
        ).fetchone()
        granted, charged, exposure = (
            (int(row[k]) for k in ("granted", "charged", "exposure")) if row else (0, 0, 0)
        )
        unused = max(0, granted - charged - exposure)
        return {
            "project_id": project,
            "period_id": row["period_id"] if row else None,
            "period_start": start,
            "period_end": end,
            "as_of": now,
            "expired": now >= end,
            "granted_microcredits": str(granted),
            "net_charged_microcredits": str(charged),
            "exposure_microcredits": str(exposure),
            "debt_microcredits": str(max(0, charged - granted)),
            "unfunded_exposure_microcredits": str(max(0, exposure - max(0, granted - charged))),
            "expired_unused_microcredits": str(unused if now >= end else 0),
            "unreserved_microcredits": str(unused if start <= now < end else 0),
        }

    def allocations(self, tenant, project, start, limit, after):
        report = self.summary(tenant, project, start)
        if report["period_id"] is None:
            return []
        charged, exposure = (
            int(report["net_charged_microcredits"]),
            int(report["exposure_microcredits"]),
        )
        rows = self.c.execute(
            """WITH allocated AS (
              SELECT g.*,coalesce(sum(amount_microcredits) OVER(ORDER BY valid_from,id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),0) AS prior
              FROM control.credit_grants g WHERE tenant_id=%s AND project_id=%s AND period_id=%s AND valid_from<=%s
            ) SELECT * FROM allocated WHERE true"""
            + (" AND (created_at,id)<(%s,%s)" if after else "")
            + " ORDER BY created_at DESC,id DESC LIMIT %s",
            (tenant, project, report["period_id"], report["as_of"], *(after or ()), limit),
        ).fetchall()
        result = []
        for row in rows:
            amount, prior = int(row["amount_microcredits"]), int(row["prior"])
            consumed = min(amount, max(0, charged - prior))
            covered = min(amount, max(0, charged + exposure - prior))
            held, free = covered - consumed, amount - covered
            result.append(
                {
                    "id": row["id"],
                    "created_at": row["created_at"],
                    "valid_from": row["valid_from"],
                    "expires_at": row["expires_at"],
                    "amount_microcredits": str(amount),
                    "consumed_microcredits": str(consumed),
                    "reserved_microcredits": str(held),
                    "expired_unused_microcredits": str(free if report["expired"] else 0),
                    "unreserved_microcredits": str(0 if report["expired"] else free),
                    "as_of": report["as_of"],
                }
            )
        return result

    def prior_debt(self, tenant, project):
        return str(
            self.c.execute(
                """SELECT coalesce(sum(greatest(0,
            (SELECT coalesce(sum(c.cost_microcredits),0) FROM control.credit_costs c JOIN control.credit_rounding_groups g ON g.id=c.group_id WHERE g.period_id=p.id)
            -(SELECT coalesce(sum(amount_microcredits),0) FROM control.credit_grants WHERE period_id=p.id))),0) AS n
            FROM control.credit_periods p JOIN control.billing_accounts a ON a.id=p.account_id
            WHERE a.tenant_id=%s AND a.project_id=%s AND p.ends_at<=transaction_timestamp()""",
                (tenant, project),
            ).fetchone()["n"]
        )
