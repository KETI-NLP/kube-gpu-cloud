"""Credit foundation; not wired to admission or public APIs until CR-02/03."""

from fractions import Fraction
from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.credits import (
    Rate,
    accumulate,
    price_usage,
    rate_digest,
    selected_rates,
    utc_month,
)
from gpu_platform.domain.models import Problem


class Credits:
    def __init__(self, conn):
        self.c = conn

    def publish(self, tenant, version, effective_at, rates):
        utc_month(effective_at)  # reject naive timestamps before the database normalizes them
        digest = rate_digest(rates)
        self.c.execute(
            "INSERT INTO control.rate_versions(id,tenant_id,state,effective_at) VALUES (%s,%s,'Draft',%s) ON CONFLICT DO NOTHING",
            (version, tenant, effective_at),
        )
        row = self.c.execute(
            "SELECT * FROM control.rate_versions WHERE tenant_id=%s AND id=%s FOR UPDATE",
            (tenant, version),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "가격 version이 없습니다.")
        if row["state"] == "Published":
            if row["content_hash"] != digest or row["effective_at"] != effective_at:
                raise Problem("RateVersionConflict", 409, "불변 가격 version이 다릅니다.")
            return row
        if row["effective_at"] != effective_at:
            raise Problem("RateVersionConflict", 409, "가격 적용 시각이 다릅니다.")
        for r in rates:
            self.c.execute(
                "INSERT INTO control.rate_rows VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    tenant,
                    version,
                    r.tier,
                    r.resource_class,
                    r.meter,
                    r.basis_quantity,
                    r.basis_ms,
                    r.price_microcredits,
                ),
            )
        return self.c.execute(
            "UPDATE control.rate_versions SET state='Published',content_hash=%s WHERE id=%s RETURNING *",
            (digest, version),
        ).fetchone()

    def rates(self, tenant, version):
        row = self.c.execute(
            "SELECT * FROM control.rate_versions WHERE tenant_id=%s AND id=%s AND state='Published'",
            (tenant, version),
        ).fetchone()
        if row is None:
            raise Problem("Unpriced", 409, "게시된 가격 version이 없습니다.")
        rows = self.c.execute(
            "SELECT * FROM control.rate_rows WHERE tenant_id=%s AND version_id=%s",
            (tenant, version),
        ).fetchall()
        rates = tuple(
            Rate(
                r["tier"],
                r["resource_class"],
                r["meter"],
                int(r["basis_quantity"]),
                int(r["basis_ms"]),
                int(r["price_microcredits"]),
            )
            for r in rows
        )
        if rate_digest(rates) != row["content_hash"]:
            raise Problem("CreditIntegrityError", 409, "가격 hash 검증 실패입니다.")
        return row, rates

    def account(self, tenant, project):
        self.c.execute(
            "INSERT INTO control.billing_accounts(id,tenant_id,project_id) VALUES (%s,%s,%s) ON CONFLICT(tenant_id,project_id) DO NOTHING",
            (uuid4(), tenant, project),
        )
        return self.c.execute(
            "SELECT * FROM control.billing_accounts WHERE tenant_id=%s AND project_id=%s",
            (tenant, project),
        ).fetchone()

    def pin(self, tenant, workload, version, tier, classes):
        w = self.c.execute(
            "SELECT * FROM control.workloads WHERE tenant_id=%s AND id=%s FOR UPDATE",
            (tenant, workload),
        ).fetchone()
        if w is None:
            raise Problem("NotFound", 404, "작업이 없습니다.")
        existing = self.c.execute(
            "SELECT * FROM control.credit_snapshots WHERE workload_id=%s", (workload,)
        ).fetchone()
        if existing:
            if (existing["version_id"], existing["tier"], existing["classes"]) != (
                version,
                tier,
                classes,
            ):
                raise Problem(
                    "CreditSnapshotConflict", 409, "실행 가격 snapshot을 변경할 수 없습니다."
                )
            return existing
        header, rates = self.rates(tenant, version)
        selected_rates(rates, tier, classes)
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        if header["effective_at"] > now:
            raise Problem("Unpriced", 409, "미래 가격은 아직 적용할 수 없습니다.")
        used = self.c.execute(
            """SELECT 1 FROM control.attempts a WHERE a.workload_id=%s AND (
            EXISTS(SELECT 1 FROM control.usage_intervals i WHERE i.attempt_id=a.id) OR
            EXISTS(SELECT 1 FROM control.ledger l WHERE l.attempt_id=a.id) OR
            EXISTS(SELECT 1 FROM control.grants g WHERE g.attempt_id=a.id)) LIMIT 1""",
            (workload,),
        ).fetchone()
        if used:
            raise Problem("Unpriced", 409, "승인/할당 이력이 있는 작업에 가격을 추정하지 않습니다.")
        account = self.account(tenant, w["project_id"])
        return self.c.execute(
            """INSERT INTO control.credit_snapshots(workload_id,tenant_id,project_id,account_id,
            version_id,tier,classes,principal_id,billing_team_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                workload,
                tenant,
                w["project_id"],
                account["id"],
                version,
                tier,
                Jsonb(classes),
                w["submitter_id"],
                w["billing_team_id"],
            ),
        ).fetchone()

    def price(self, tenant, ledger_id):
        source = self.c.execute(
            """SELECT l.*,a.workload_id FROM control.ledger l JOIN control.attempts a ON a.id=l.attempt_id
            WHERE l.tenant_id=%s AND l.id=%s""",
            (tenant, ledger_id),
        ).fetchone()
        if source is None:
            raise Problem("NotFound", 404, "사용량 segment가 없습니다.")
        # Same lock as future admission/cancel. Snapshot membership never follows later moves.
        self.c.execute(
            "SELECT id FROM control.workloads WHERE id=%s FOR UPDATE", (source["workload_id"],)
        )
        snapshot = self.c.execute(
            "SELECT * FROM control.credit_snapshots WHERE workload_id=%s", (source["workload_id"],)
        ).fetchone()
        if (
            snapshot is None
            or source["interval_id"] is None
            or source["segment_start"] is None
            or source["segment_end"] is None
        ):
            raise Problem("Unpriced", 409, "가격 snapshot 또는 확정 구간 근거가 없습니다.")
        # One account lock serializes the foundation. CR-03 must compose it with sorted budget locks.
        self.c.execute(
            "SELECT id FROM control.billing_accounts WHERE id=%s FOR UPDATE",
            (snapshot["account_id"],),
        )
        old = self.c.execute(
            """SELECT p.* FROM control.credit_postings p JOIN control.priced_usage u ON u.id=p.priced_usage_id
            WHERE u.ledger_id=%s""",
            (ledger_id,),
        ).fetchone()
        if old:
            return old
        interval = self.c.execute(
            "SELECT * FROM control.usage_intervals WHERE id=%s", (source["interval_id"],)
        ).fetchone()
        if (
            interval is None
            or interval["attempt_id"] != source["attempt_id"]
            or interval["tenant_id"] != tenant
            or interval["project_id"] != source["project_id"]
            or interval["ended_at"] is None
            or not interval["started_at"]
            <= source["segment_start"]
            <= source["segment_end"]
            <= interval["ended_at"]
        ):
            raise Problem("Unpriced", 409, "할당 종료 증거와 정산 구간이 일치하지 않습니다.")
        start, end = utc_month(source["segment_start"])
        if not source["segment_start"] <= source["segment_end"] <= end:
            raise Problem("Unpriced", 409, "UTC 월 경계로 나눈 확정 원장이 필요합니다.")
        _, rates = self.rates(tenant, snapshot["version_id"])
        exact = price_usage(
            selected_rates(rates, snapshot["tier"], snapshot["classes"]),
            {
                "gpu": int(source["gpu_ms"]),
                "cpu": int(source["cpu_millicore_ms"]),
                "memory": int(source["memory_byte_ms"]),
            },
        )
        self.c.execute(
            "INSERT INTO control.credit_periods VALUES (%s,%s,%s,%s,%s) ON CONFLICT(account_id,starts_at) DO NOTHING",
            (uuid4(), tenant, snapshot["account_id"], start, end),
        )
        period = self.c.execute(
            "SELECT id FROM control.credit_periods WHERE account_id=%s AND starts_at=%s",
            (snapshot["account_id"], start),
        ).fetchone()["id"]
        args = (
            tenant,
            source["project_id"],
            snapshot["account_id"],
            source["workload_id"],
            snapshot["version_id"],
            period,
        )
        self.c.execute(
            """INSERT INTO control.credit_rounding_groups(id,tenant_id,project_id,account_id,workload_id,version_id,period_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(account_id,workload_id,version_id,period_id) DO NOTHING""",
            (uuid4(), *args),
        )
        group = self.c.execute(
            """SELECT * FROM control.credit_rounding_groups WHERE tenant_id=%s AND project_id=%s
            AND account_id=%s AND workload_id=%s AND version_id=%s AND period_id=%s FOR UPDATE""",
            args,
        ).fetchone()
        total, delta = accumulate(
            Fraction(int(group["exact_numerator"]), int(group["exact_denominator"])),
            int(group["posted_microcredits"]),
            exact,
        )
        usage_id = uuid4()
        self.c.execute(
            """INSERT INTO control.priced_usage(id,tenant_id,project_id,group_id,ledger_id,exact_numerator,exact_denominator)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (
                usage_id,
                tenant,
                source["project_id"],
                group["id"],
                ledger_id,
                exact.numerator,
                exact.denominator,
            ),
        )
        posting = self.c.execute(
            """INSERT INTO control.credit_postings(id,tenant_id,project_id,group_id,priced_usage_id,kind,amount_microcredits)
            VALUES (%s,%s,%s,%s,%s,'Charge',%s) RETURNING *""",
            (uuid4(), tenant, source["project_id"], group["id"], usage_id, delta),
        ).fetchone()
        self.c.execute(
            """UPDATE control.credit_rounding_groups SET exact_numerator=%s,exact_denominator=%s,
            posted_microcredits=posted_microcredits+%s WHERE id=%s""",
            (total.numerator, total.denominator, delta, group["id"]),
        )
        return posting
