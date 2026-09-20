"""Agent-scoped, irreversible reporting retirement; never closes allocation intervals."""

from gpu_platform_evidence import digest
from gpu_platform_sdk.user_reporting import MAX_REPORTS, SOURCE
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class Retirement:
    def __init__(self, conn):
        self.c = conn

    def now(self):
        return self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]

    def producer(self, agent, producer_id):
        row = self.c.execute(
            "SELECT * FROM control.report_producers WHERE id=%s AND agent_id=%s FOR UPDATE",
            (producer_id, agent["id"]),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "해당 agent의 보고자가 아닙니다.")
        return row

    def get(self, agent, producer_id):
        row = self.producer(agent, producer_id)
        now = self.now()
        retirement = self.c.execute(
            "SELECT receipt FROM control.report_retirements WHERE producer_id=%s", (producer_id,)
        ).fetchone()
        return {
            "producer_id": str(producer_id),
            "attempt_id": str(row["attempt_id"]),
            "expires_at": row["expires_at"],
            "expired": now >= row["expires_at"],
            "retirement": retirement["receipt"] if retirement else None,
        }

    def retire(self, agent, producer_id, body):
        producer = self.producer(agent, producer_id)
        if producer["source"] not in {
            "kubernetes-pod-log-v1",
            "kubernetes-checkpoint-log-v1",
            SOURCE,
        }:
            raise Problem("ReportScopeMismatch", 409, "고정 Pod 수집기 보고자가 필요합니다.")
        hashed = digest(body)
        old = self.c.execute(
            "SELECT request_hash,receipt FROM control.report_retirements WHERE producer_id=%s",
            (producer_id,),
        ).fetchone()
        if old:
            if old["request_hash"] != hashed:
                raise Problem(
                    "RetirementConflict", 409, "이미 다른 요청으로 보고자를 종료했습니다."
                )
            return old["receipt"]
        now = self.now()
        if body["state"] == "Expired" and now < producer["expires_at"]:
            raise Problem("ReportNotExpired", 409, "서버 기준 보고 기한이 지나지 않았습니다.")
        contract = producer["progress_contract"] or {"baseline": 0, "end": 3}
        maximum = (
            MAX_REPORTS
            if producer["source"] == SOURCE
            else contract["end"] - contract["baseline"] + 1
        )
        head, ack = body["collected_seq"], body["acknowledged_seq"]
        if not 0 <= ack <= head <= maximum or [p["seq"] for p in body["pending"]] != list(
            range(ack + 1, head + 1)
        ):
            raise Problem(
                "RetirementEvidenceMismatch", 409, "로컬 순서/ACK 증거가 연속적이지 않습니다."
            )
        reports = self.c.execute(
            "SELECT seq,body_hash FROM control.progress_reports WHERE producer_id=%s ORDER BY seq",
            (producer_id,),
        ).fetchall()
        central = {r["seq"]: r["body_hash"] for r in reports}
        stored = len(reports)
        if list(central) != list(range(1, stored + 1)) or not ack <= stored <= head:
            raise Problem(
                "RetirementEvidenceMismatch", 409, "중앙 저장 순서와 로컬 ACK가 다릅니다."
            )
        for pending in body["pending"]:
            if pending["seq"] in central and central[pending["seq"]] != pending["body_hash"]:
                raise Problem("ReportConflict", 409, "보존 보고와 중앙 내용이 다릅니다.")
        collection = self.c.execute(
            "SELECT body FROM control.report_collection_status WHERE producer_id=%s", (producer_id,)
        ).fetchone()
        if body["state"] == "Complete" and (
            (head != maximum if producer["source"] != SOURCE else head < 1)
            or stored != head
            or (collection and collection["body"]["collected_seq"] != head)
            or not collection
            or collection["body"]["state"] != "Complete"
        ):
            raise Problem(
                "IncompleteReportDelivery", 409, "중앙 보고와 수집 완료 증거가 필요합니다."
            )
        receipt = {
            "producer_id": str(producer_id),
            "state": body["state"],
            "revoked": True,
            "request_digest": hashed,
            "collected_seq": head,
            "confirmed_seq": stored,
            "retained_count": head - stored,
            "retired_at": now.isoformat(),
        }
        self.c.execute(
            "INSERT INTO control.report_revocations(producer_id) VALUES (%s) ON CONFLICT DO NOTHING",
            (producer_id,),
        )
        self.c.execute(
            "INSERT INTO control.report_retirements(producer_id,state,request,request_hash,receipt) VALUES (%s,%s,%s,%s,%s)",
            (producer_id, body["state"], Jsonb(body), hashed, Jsonb(receipt)),
        )
        return receipt
