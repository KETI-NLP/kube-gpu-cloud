from uuid import uuid4

from gpu_platform.domain.models import Problem


class CreditCorrections:
    def __init__(self, conn):
        self.c = conn

    def group(self, tenant, group_id):
        row = self.c.execute(
            "SELECT * FROM control.credit_rounding_groups WHERE tenant_id=%s AND id=%s",
            (tenant, group_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "가격화된 사용량이 없습니다.")
        return row

    def source(self, group):
        w = group["workload_id"]
        pending = self.c.execute(
            """SELECT 1 WHERE
            EXISTS(SELECT 1 FROM control.attempts WHERE workload_id=%s AND (phase<>'Finished' OR release_state<>'ReleaseVerified')) OR
            EXISTS(SELECT 1 FROM control.reservations WHERE workload_id=%s AND state<>'Released') OR
            EXISTS(SELECT 1 FROM control.credit_holds WHERE workload_id=%s AND state<>'Released') OR
            EXISTS(SELECT 1 FROM control.usage_intervals i JOIN control.attempts a ON a.id=i.attempt_id WHERE a.workload_id=%s AND i.ended_at IS NULL)""",
            (w, w, w, w),
        ).fetchone()
        if pending:
            raise Problem("CreditSourceUnsettled", 409, "물리 반환과 정산이 먼저 완료돼야 합니다.")
        row = self.c.execute(
            """SELECT coalesce(sum(cost_microcredits),0) AS net,
            count(correction_id) AS corrections FROM control.credit_costs WHERE group_id=%s""",
            (group["id"],),
        ).fetchone()
        return int(group["posted_microcredits"]), int(row["net"]), row["corrections"]

    def request(self, actor, values):
        group = self.group(actor.tenant_id, values["group_id"])
        charged, net, count = self.source(group)
        amount = int(values["amount_microcredits"])
        if values["direction"] == "Credit" and amount > net:
            raise Problem("CreditRefundExceeded", 409, "정정액이 남은 순비용을 넘습니다.")
        request_id = uuid4()
        self.c.execute(
            """INSERT INTO control.credit_corrections(id,tenant_id,project_id,group_id,requester_id,direction,amount_microcredits,
            source_charged,source_net,source_corrections,reason,evidence_ref,evidence_sha256)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                request_id,
                actor.tenant_id,
                group["project_id"],
                group["id"],
                actor.id,
                values["direction"],
                amount,
                charged,
                net,
                count,
                values["reason"],
                values["evidence_ref"],
                values["evidence_sha256"],
            ),
        )
        return self.get(actor.tenant_id, request_id)

    SELECT = """SELECT r.*,coalesce(d.decision,'Pending') AS state,
        CASE WHEN d.id IS NULL THEN 1 ELSE 2 END AS revision,d.actor_id AS decider_id,
        d.reason AS decision_reason,d.created_at AS decided_at
        FROM control.credit_corrections r LEFT JOIN control.credit_correction_decisions d ON d.id=r.id """

    def get(self, tenant, request_id):
        row = self.c.execute(
            self.SELECT + "WHERE r.tenant_id=%s AND r.id=%s", (tenant, request_id)
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "정정 요청이 없습니다.")
        return row

    def decide(self, actor, request_id, revision, values):
        row = self.get(actor.tenant_id, request_id)
        if row["revision"] != revision or row["state"] != "Pending":
            raise Problem("RevisionMismatch", 412, "정정 요청 revision이 다릅니다.")
        if row["requester_id"] == actor.id:
            raise Problem("SeparationRequired", 403, "다른 관리자가 결정해야 합니다.")
        if values["decision"] == "Approved":
            requester = self.c.execute(
                "SELECT disabled,policy_admin FROM control.principals WHERE tenant_id=%s AND id=%s",
                (actor.tenant_id, row["requester_id"]),
            ).fetchone()
            if not requester or requester["disabled"] or not requester["policy_admin"]:
                raise Problem(
                    "RequesterRevoked", 409, "요청자의 관리자 권한을 다시 확인해야 합니다."
                )
            group = self.group(actor.tenant_id, row["group_id"])
            source = self.source(group)
            if source != (
                int(row["source_charged"]),
                int(row["source_net"]),
                row["source_corrections"],
            ):
                raise Problem(
                    "CreditSourceChanged", 409, "원본 비용이 바뀌어 새 요청이 필요합니다."
                )
            if row["direction"] == "Credit" and int(row["amount_microcredits"]) > source[1]:
                raise Problem("CreditRefundExceeded", 409, "정정액이 남은 순비용을 넘습니다.")
        self.c.execute(
            "INSERT INTO control.credit_correction_decisions(id,tenant_id,project_id,group_id,actor_id,decision,reason) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (
                request_id,
                actor.tenant_id,
                row["project_id"],
                row["group_id"],
                actor.id,
                values["decision"],
                values["reason"],
            ),
        )
        if values["decision"] == "Approved":
            self.c.execute(
                "INSERT INTO control.credit_postings(id,tenant_id,project_id,group_id,kind,amount_microcredits,correction_id) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (
                    uuid4(),
                    actor.tenant_id,
                    row["project_id"],
                    row["group_id"],
                    row["direction"] + "Adjustment",
                    row["amount_microcredits"],
                    request_id,
                ),
            )
        return self.get(actor.tenant_id, request_id)

    def page(self, tenant, project, limit, after):
        return self.c.execute(
            self.SELECT
            + "WHERE r.tenant_id=%s AND r.project_id=%s"
            + (" AND (r.created_at,r.id)<(%s,%s)" if after else "")
            + " ORDER BY r.created_at DESC,r.id DESC LIMIT %s",
            (tenant, project, *(after or ()), limit),
        ).fetchall()
