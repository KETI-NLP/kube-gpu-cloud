from datetime import datetime, timedelta
from fractions import Fraction
from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.credits import Credits
from gpu_platform.adapters.postgres.serving_incidents import AUDITED_READMISSION_SQL
from gpu_platform.domain.accounting import month_segments, resource_request
from gpu_platform.domain.credits import price_usage, rounded, selected_rates, utc_month
from gpu_platform.domain.execution_window import (
    funded_duration,
    require_serving_window,
    start_window,
)
from gpu_platform.domain.models import Problem


class CreditExecution:
    def __init__(self, conn):
        self.c = conn
        self.pricing = Credits(conn)

    def mode(self, tenant):
        row = self.c.execute(
            "SELECT * FROM control.credit_enforcement WHERE tenant_id=%s", (tenant,)
        ).fetchone()
        return {
            "enabled": row is not None,
            "revision": 1 if row else 0,
            "enabled_at": row["enabled_at"] if row else None,
        }

    def lock(self, tenant):
        # Cleanup does not authenticate a revoked user. It still follows the tenant guard order.
        self.c.execute("SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (tenant,))
        self.c.execute(
            "SELECT tenant_id FROM control.credit_enforcement WHERE tenant_id=%s FOR UPDATE",
            (tenant,),
        )

    def enable(self, actor, revision, reason):
        if revision != 0 or self.mode(actor.tenant_id)["enabled"]:
            raise Problem("RevisionMismatch", 412, "집행 설정 revision이 다릅니다.")
        pending = self.c.execute(
            """SELECT 1 FROM control.workloads w WHERE w.tenant_id=%s AND (
            EXISTS(SELECT 1 FROM control.attempts a WHERE a.workload_id=w.id AND (a.phase<>'Finished' OR a.release_state='ReleaseUnknown')) OR
            EXISTS(SELECT 1 FROM control.reservations r WHERE r.workload_id=w.id AND r.state<>'Released') OR
            EXISTS(SELECT 1 FROM control.outbox o WHERE o.workload_id=w.id AND o.state<>'Done') OR
            EXISTS(SELECT 1 FROM control.usage_intervals i JOIN control.attempts a ON a.id=i.attempt_id WHERE a.workload_id=w.id AND i.ended_at IS NULL)) LIMIT 1""",
            (actor.tenant_id,),
        ).fetchone()
        if pending:
            raise Problem(
                "LegacyWorkPending", 409, "기존 미종료/미확정 작업을 먼저 해결해야 합니다."
            )
        self.c.execute(
            "INSERT INTO control.credit_enforcement(tenant_id,actor_id,reason) VALUES (%s,%s,%s)",
            (actor.tenant_id, actor.id, reason),
        )
        return self.mode(actor.tenant_id)

    def uncertain(self, tenant, *, serving_project=None):
        # Permit only new serving reservations in the reviewed project. The old hold
        # still counts against grants and all four budgets in reserve().
        active = self.c.execute(
            f"""SELECT 1 FROM control.credit_holds h WHERE h.tenant_id=%s
            AND h.state<>'Released' AND (h.state='Unknown' OR h.valid_until<=clock_timestamp())
            AND NOT EXISTS (
                SELECT 1 FROM control.serving_group_events e
                WHERE e.kind='LostEvidenceIncidentRequested'
                  AND e.body->'target'->>'project_id'=%s::text
                  AND e.body->'target'->>'attempt_id'=h.attempt_id::text
                  AND e.body->'target'->'credit_hold'->>'id'=h.id::text
                  AND EXISTS (SELECT 1 {AUDITED_READMISSION_SQL}
                      AND r.body->'credit_hold'->>'state'=h.state
                      AND r.body->'credit_hold'->>'unconsumed_microcredits'=h.unconsumed_microcredits::text
                      AND r.body->'credit_hold'->>'provisional_microcredits'=h.provisional_microcredits::text
                      AND r.body->'credit_hold'->>'finalized_microcredits'=h.finalized_microcredits::text)
            ) LIMIT 1""",
            (tenant, serving_project),
        ).fetchone()
        # Approved corrections affect the original period; a new month never forgives old debt.
        debt = self.c.execute(
            """SELECT 1 FROM control.credit_rounding_groups g
            JOIN control.credit_periods t ON t.id=g.period_id JOIN control.workloads w ON w.id=g.workload_id
            JOIN control.credit_costs costs ON costs.group_id=g.id
            WHERE g.tenant_id=%s AND w.credit_enforced AND t.ends_at<=clock_timestamp()
            GROUP BY g.account_id,g.period_id HAVING sum(costs.cost_microcredits)>
            (SELECT coalesce(sum(c.amount_microcredits),0) FROM control.credit_grants c WHERE c.account_id=g.account_id AND c.period_id=g.period_id) LIMIT 1""",
            (tenant,),
        ).fetchone()
        return active is not None or debt is not None

    def prepare(self, actor, w, remaining):
        if not w["credit_enforced"]:
            return None
        if not self.mode(actor.tenant_id)["enabled"]:
            raise Problem("CreditConfigurationMissing", 409, "Credit 집행 설정이 없습니다.")
        serving_project = (
            w["project_id"]
            if w.get("coordinator") in {"serving-reservation", "serving-lws"}
            else None
        )
        if self.uncertain(actor.tenant_id, serving_project=serving_project):
            raise Problem(
                "CreditExposureUncertain", 409, "미확정/상한 초과 사용량의 반환 증거가 필요합니다."
            )
        binding = self.c.execute(
            "SELECT * FROM control.credit_rate_bindings WHERE tenant_id=%s AND project_id=%s AND kind=%s",
            (actor.tenant_id, w["project_id"], w["spec"].get("kind", "training")),
        ).fetchone()
        if binding is None:
            raise Problem("Unpriced", 409, "가격 binding이 없습니다.")
        window = start_window(binding)
        require_serving_window(w["spec"].get("kind", "training"), remaining, window)
        snapshot = self.pricing.pin(
            actor.tenant_id, w["id"], binding["version_id"], binding["tier"], binding["classes"]
        )
        _, rates = self.pricing.rates(actor.tenant_id, snapshot["version_id"])
        rate = selected_rates(rates, snapshot["tier"], snapshot["classes"])
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        start, end = utc_month(now)
        duration = funded_duration(binding, remaining)
        valid_until = now + timedelta(milliseconds=duration)
        if valid_until >= end:
            raise Problem(
                "PeriodBoundary", 409, "현재 UTC 월 안에 실행/정리 상한이 들어와야 합니다."
            )
        needed = rounded(
            price_usage(rate, {m: q * duration for m, q in resource_request(w["spec"]).items()})
        )
        policies = self.c.execute(
            """SELECT * FROM control.credit_budget_policies WHERE tenant_id=%s AND
            ((scope_type='tenant') OR (scope_type='principal' AND principal_id=%s) OR (scope_type='team' AND team_id=%s) OR (scope_type='project' AND project_id=%s)) ORDER BY id FOR UPDATE""",
            (
                actor.tenant_id,
                snapshot["principal_id"],
                snapshot["billing_team_id"],
                w["project_id"],
            ),
        ).fetchall()
        if {p["scope_type"] for p in policies} != {"tenant", "principal", "team", "project"}:
            raise Problem(
                "CreditConfigurationMissing", 409, "네 scope의 예산 설정이 모두 필요합니다."
            )
        return {
            "snapshot": snapshot,
            "start_window_ms": window,
            "binding": binding,
            "needed": needed,
            "start": start,
            "end": end,
            "valid_until": valid_until,
            "policies": policies,
        }

    def charges(self, tenant, start, scope, target):
        field = {
            "account": "g.account_id",
            "tenant": "p.tenant_id",
            "principal": "s.principal_id",
            "team": "s.billing_team_id",
            "project": "p.project_id",
        }[scope]
        return int(
            self.c.execute(
                f"""SELECT coalesce(sum(p.cost_microcredits),0) AS n FROM control.credit_costs p
            JOIN control.credit_rounding_groups g ON g.id=p.group_id JOIN control.credit_periods t ON t.id=g.period_id
            JOIN control.credit_snapshots s ON s.workload_id=g.workload_id WHERE p.tenant_id=%s AND t.starts_at=%s AND {field}=%s""",
                (tenant, start, target),
            ).fetchone()["n"]
        )

    def reserve(self, actor, w, plan, grant):
        if plan is None:
            return
        plan["valid_until"] = datetime.fromisoformat(grant["start_before"]) + timedelta(
            milliseconds=grant["remaining_ms"] + plan["binding"]["cleanup_margin_ms"]
        )
        if plan["valid_until"] >= plan["end"]:
            raise Problem("PeriodBoundary", 409, "실행 grant가 월 경계를 넘습니다.")
        snap = plan["snapshot"]
        account = snap["account_id"]
        self.c.execute("SELECT id FROM control.billing_accounts WHERE id=%s FOR UPDATE", (account,))
        self.c.execute(
            "INSERT INTO control.credit_periods VALUES (%s,%s,%s,%s,%s) ON CONFLICT(account_id,starts_at) DO NOTHING",
            (uuid4(), actor.tenant_id, account, plan["start"], plan["end"]),
        )
        period = self.c.execute(
            "SELECT id FROM control.credit_periods WHERE account_id=%s AND starts_at=%s",
            (account, plan["start"]),
        ).fetchone()["id"]
        grants = int(
            self.c.execute(
                "SELECT coalesce(sum(amount_microcredits),0) AS n FROM control.credit_grants WHERE account_id=%s AND valid_from<=clock_timestamp() AND expires_at>clock_timestamp()",
                (account,),
            ).fetchone()["n"]
        )
        exposure = int(
            self.c.execute(
                "SELECT coalesce(sum(unconsumed_microcredits+provisional_microcredits),0) AS n FROM control.credit_holds WHERE account_id=%s AND period_id=%s AND state<>'Released'",
                (account, period),
            ).fetchone()["n"]
        )
        available = (
            grants - self.charges(actor.tenant_id, plan["start"], "account", account) - exposure
        )
        if available < plan["needed"]:
            raise Problem(
                "CreditInsufficient",
                409,
                "Project Credit 잔액이 부족합니다.",
                details={
                    "scope": "account",
                    "needed_microcredits": str(plan["needed"]),
                    "available_microcredits": str(max(0, available)),
                },
            )
        revisions = {}
        for p in plan["policies"]:
            self.c.execute(
                """INSERT INTO control.credit_budget_periods VALUES (%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT(policy_id,starts_at) DO NOTHING""",
                (
                    uuid4(),
                    actor.tenant_id,
                    p["id"],
                    plan["start"],
                    plan["end"],
                    p["limit_microcredits"],
                    p["revision"],
                ),
            )
            bucket = self.c.execute(
                "SELECT * FROM control.credit_budget_periods WHERE policy_id=%s AND starts_at=%s FOR UPDATE",
                (p["id"], plan["start"]),
            ).fetchone()
            held = int(
                self.c.execute(
                    """SELECT coalesce(sum(h.unconsumed_microcredits+h.provisional_microcredits),0) AS n
                FROM control.credit_holds h JOIN control.credit_hold_budgets b ON b.hold_id=h.id
                JOIN control.credit_periods t ON t.id=h.period_id WHERE b.policy_id=%s AND t.starts_at=%s AND h.state<>'Released' """,
                    (p["id"], plan["start"]),
                ).fetchone()["n"]
            )
            spent = self.charges(actor.tenant_id, plan["start"], p["scope_type"], p["scope_id"])
            if int(bucket["limit_microcredits"]) - spent - held < plan["needed"]:
                raise Problem(
                    "BudgetExceeded",
                    409,
                    p["scope_type"] + " 예산이 부족합니다.",
                    details={
                        "scope": p["scope_type"],
                        "needed_microcredits": str(plan["needed"]),
                        "available_microcredits": str(
                            max(0, int(bucket["limit_microcredits"]) - spent - held)
                        ),
                    },
                )
            revisions[str(p["id"])] = p["revision"]
        self.c.execute(
            """INSERT INTO control.credit_holds(id,tenant_id,project_id,workload_id,attempt_id,account_id,period_id,state,initial_microcredits,unconsumed_microcredits,binding_revision,budget_snapshot,valid_until)
            VALUES (%s,%s,%s,%s,%s,%s,%s,'Held',%s,%s,%s,%s,%s)""",
            (
                uuid4(),
                actor.tenant_id,
                w["project_id"],
                w["id"],
                w["attempt_id"],
                account,
                period,
                plan["needed"],
                plan["needed"],
                plan["binding"]["revision"],
                Jsonb(revisions),
                plan["valid_until"],
            ),
        )
        for p in plan["policies"]:
            self.c.execute(
                "INSERT INTO control.credit_hold_budgets SELECT tenant_id,id,%s FROM control.credit_holds WHERE attempt_id=%s",
                (p["id"], w["attempt_id"]),
            )

    def sync(self, w, *, release=False, unknown=False):
        hold = self.c.execute(
            "SELECT * FROM control.credit_holds WHERE attempt_id=%s FOR UPDATE", (w["attempt_id"],)
        ).fetchone()
        if hold is None or hold["state"] == "Released":
            return
        for row in self.c.execute(
            "SELECT id FROM control.ledger WHERE attempt_id=%s ORDER BY segment_start,id",
            (w["attempt_id"],),
        ).fetchall():
            self.pricing.price(w["tenant_id"], row["id"])
        settled = int(
            self.c.execute(
                """SELECT coalesce(sum(p.amount_microcredits),0) AS n FROM control.credit_postings p JOIN control.priced_usage u ON u.id=p.priced_usage_id JOIN control.ledger l ON l.id=u.ledger_id WHERE l.attempt_id=%s""",
                (w["attempt_id"],),
            ).fetchone()["n"]
        )
        snapshot = self.c.execute(
            "SELECT * FROM control.credit_snapshots WHERE workload_id=%s", (w["id"],)
        ).fetchone()
        _, rates = self.pricing.rates(w["tenant_id"], snapshot["version_id"])
        selected = selected_rates(rates, snapshot["tier"], snapshot["classes"])
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        intervals = self.c.execute(
            "SELECT * FROM control.usage_intervals WHERE attempt_id=%s", (w["attempt_id"],)
        ).fetchall()
        if release and any(i["ended_at"] is None for i in intervals):
            raise Problem("CreditIntegrityError", 409, "미종료 할당의 hold를 반환할 수 없습니다.")
        parts: dict[datetime, Fraction] = {}
        for i in intervals:
            if i["ended_at"] is None:
                for start, _end, ms in month_segments(
                    i["started_at"], max(now, i["observed_until"])
                ):
                    month = utc_month(start)[0]
                    parts[month] = parts.get(month, Fraction()) + price_usage(
                        selected, {m: int(i[m]) * ms for m in ("gpu", "cpu", "memory")}
                    )
        provisional = 0
        for month, exact in parts.items():
            group = self.c.execute(
                """SELECT g.* FROM control.credit_rounding_groups g JOIN control.credit_periods p ON p.id=g.period_id WHERE g.workload_id=%s AND p.starts_at=%s""",
                (w["id"], month),
            ).fetchone()
            prior = (
                Fraction(int(group["exact_numerator"]), int(group["exact_denominator"]))
                if group
                else Fraction()
            )
            posted = int(group["posted_microcredits"]) if group else 0
            provisional += rounded(prior + exact) - posted
        state = (
            "Released"
            if release
            else "Unknown"
            if unknown or hold["state"] == "Unknown" or now >= hold["valid_until"]
            else "Consuming"
            if intervals
            else "Held"
        )
        remaining = (
            0 if release else max(0, int(hold["initial_microcredits"]) - settled - provisional)
        )
        self.c.execute(
            """UPDATE control.credit_holds SET state=%s,unconsumed_microcredits=%s,provisional_microcredits=%s,
            finalized_microcredits=%s,as_of=%s,released_at=%s WHERE id=%s""",
            (
                state,
                remaining,
                0 if release else provisional,
                settled,
                now,
                now if release else None,
                hold["id"],
            ),
        )

    def unknown(self, attempt):
        self.c.execute(
            "UPDATE control.credit_holds SET state='Unknown' WHERE attempt_id=%s AND state<>'Released'",
            (attempt,),
        )

    def incident_disposition(self, w, position, posting_id):
        """Use existing exact pricing only; NEVER end an unknown usage interval.

        Caller holds tenant/credit/workload/reservation guards and has inserted
        the independently reviewed decision in this SAME transaction. The
        deferred DB constraint refuses a partial commit. The amount-zero marker
        is excluded from credit_costs; the unquantified operator loss lives in
        that immutable decision, not in the initial hold or a fabricated Charge.
        """
        hold = self.c.execute(
            "SELECT * FROM control.credit_holds WHERE attempt_id=%s FOR UPDATE", (w["attempt_id"],)
        ).fetchone()
        if hold is None or hold["state"] == "Released":
            raise Problem("IncidentDispositionChanged", 409, "원래 Credit 보류가 변경되었습니다.")
        for row in self.c.execute(
            "SELECT id FROM control.ledger WHERE attempt_id=%s ORDER BY segment_start,id",
            (w["attempt_id"],),
        ).fetchall():
            self.pricing.price(w["tenant_id"], row["id"])
        settled = self.c.execute(
            """SELECT coalesce(sum(p.amount_microcredits),0) AS n
            FROM control.credit_postings p JOIN control.priced_usage v ON v.id=p.priced_usage_id
            JOIN control.ledger l ON l.id=v.ledger_id WHERE l.attempt_id=%s""",
            (w["attempt_id"],),
        ).fetchone()["n"]
        self.c.execute(
            """INSERT INTO control.credit_postings
            (id,tenant_id,project_id,kind,amount_microcredits,incident_position)
            VALUES (%s,%s,%s,'IncidentDisposition',0,%s)""",
            (posting_id, w["tenant_id"], w["project_id"], position),
        )
        self.c.execute(
            """UPDATE control.credit_holds SET state='Released',unconsumed_microcredits=0,
            provisional_microcredits=0,finalized_microcredits=%s,as_of=clock_timestamp(),
            released_at=clock_timestamp() WHERE id=%s""",
            (settled, hold["id"]),
        )

    def hold(self, attempt):
        return self.c.execute(
            "SELECT id,state,initial_microcredits,unconsumed_microcredits,provisional_microcredits,finalized_microcredits,as_of FROM control.credit_holds WHERE attempt_id=%s",
            (attempt,),
        ).fetchone()

    def balance(self, actor, project, full):
        start, end = utc_month(
            self.c.execute("SELECT transaction_timestamp() AS now").fetchone()["now"]
        )
        row = self.c.execute(
            """SELECT coalesce(sum(h.unconsumed_microcredits),0) AS held,coalesce(sum(h.provisional_microcredits),0) AS provisional,
            min(h.as_of) AS measured_at FROM control.credit_holds h JOIN control.credit_snapshots s ON s.workload_id=h.workload_id
            WHERE h.tenant_id=%s AND h.project_id=%s AND h.state<>'Released' AND (%s OR s.principal_id=%s)""",
            (actor.tenant_id, project, full, actor.id),
        ).fetchone()
        return {
            "held_microcredits": str(row["held"]),
            "provisional_microcredits": str(row["provisional"]),
            "exposure_blocked": self.uncertain(actor.tenant_id),
            "exposure_as_of": row["measured_at"],
        }
