import hmac
from datetime import datetime, timedelta

from gpu_platform_evidence import digest
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem
from gpu_platform.domain.reporting import estimate


class Reports:
    def __init__(self, conn):
        self.c = conn

    def register(self, agent, values):
        row = self.c.execute(
            "SELECT a.*,w.desired,g.created_at AS grant_at,g.remaining_ms FROM control.attempts a "
            "JOIN control.workloads w ON w.id=a.workload_id JOIN control.grants g ON g.attempt_id=a.id "
            "WHERE a.id=%s AND a.agent_id=%s FOR SHARE OF a,w",
            (values["attempt_id"], agent["id"]),
        ).fetchone()
        if (
            not row
            or row["epoch"] != values["epoch"]
            or row["phase"] not in {"Running", "Preparing"}
            or row["desired"] != "Run"
        ):
            raise Problem("ReportScopeMismatch", 409, "활성 실행 승인 범위가 필요합니다.")
        # Bind to an already independently addressable allocation, not a caller's workload string.
        if agent["runtime"] == "kubernetes-ddp-experimental":
            pins = self.c.execute(
                "SELECT body FROM control.attempt_group_pins WHERE attempt_id=%s", (row["id"],)
            ).fetchone()
            valid = pins and values["pod_uid"] in pins["body"]["ranks"][values["rank"]]["pod_uids"]
        else:
            valid = (
                values["rank"] == 0
                and self.c.execute(
                    "SELECT id FROM control.usage_intervals WHERE attempt_id=%s AND id=%s AND ended_at IS NULL",
                    (row["id"], values["pod_uid"]),
                ).fetchone()
            )
        if not valid:
            raise Problem("ReportScopeMismatch", 409, "보고자가 해당 rank의 관측된 Pod가 아닙니다.")
        expires = row["grant_at"] + timedelta(milliseconds=row["remaining_ms"], seconds=30)
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        if expires <= now:
            raise Problem("ReportCredentialExpired", 409, "보고 등록 기한이 지났습니다.")
        old = self.c.execute(
            "SELECT * FROM control.report_producers WHERE attempt_id=%s AND rank=%s",
            (row["id"], values["rank"]),
        ).fetchone()
        if old:
            if any(
                str(old[k]) != str(values[v])
                for k, v in [
                    ("id", "id"),
                    ("pod_uid", "pod_uid"),
                    ("boot_id", "boot_id"),
                    ("epoch", "epoch"),
                    ("token_hash", "token_digest"),
                ]
            ):
                raise Problem(
                    "ReportProducerConflict", 409, "이 rank는 이미 다른 보고자에 고정되었습니다."
                )
        else:
            if self.c.execute(
                "SELECT id FROM control.report_producers WHERE id=%s OR (attempt_id=%s AND boot_id=%s)",
                (values["id"], row["id"], values["boot_id"]),
            ).fetchone():
                raise Problem("ReportProducerConflict", 409, "이미 사용 중인 보고자 식별자입니다.")
            self.c.execute(
                "INSERT INTO control.report_producers(id,attempt_id,agent_id,epoch,rank,pod_uid,boot_id,token_hash,expires_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    values["id"],
                    row["id"],
                    agent["id"],
                    row["epoch"],
                    values["rank"],
                    values["pod_uid"],
                    values["boot_id"],
                    values["token_digest"],
                    expires,
                ),
            )
        return {
            "id": values["id"],
            "attempt_id": str(row["id"]),
            "rank": values["rank"],
            "expires_at": expires,
            "audience": "progress-report",
            "max_reports": 10000,
        }

    def ingest(self, token_hash, producer_id, body):
        # Agent lock precedes attempt/producer locks, matching registration and immediate revocation.
        owner = self.c.execute(
            "SELECT agent_id FROM control.report_producers WHERE id=%s", (producer_id,)
        ).fetchone()
        agent = (
            self.c.execute(
                "SELECT disabled FROM control.agents WHERE id=%s FOR SHARE", (owner["agent_id"],)
            ).fetchone()
            if owner
            else None
        )
        producer = self.c.execute(
            "SELECT * FROM control.report_producers WHERE id=%s FOR UPDATE", (producer_id,)
        ).fetchone()
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        if (
            not producer
            or not agent
            or agent["disabled"]
            or not hmac.compare_digest(token_hash, producer["token_hash"])
            or now >= producer["expires_at"]
        ):
            raise Problem("Unauthenticated", 401, "유효한 attempt 보고 credential이 필요합니다.")
        for k, v in (
            ("attempt_id", "attempt_id"),
            ("epoch", "epoch"),
            ("boot_id", "producer_boot_id"),
            ("rank", "rank"),
        ):
            if str(producer[k]) != str(body[v]):
                raise Problem("ReportScopeMismatch", 409, "보고 범위가 credential과 다릅니다.")
        attempt = self.c.execute(
            "SELECT epoch,phase FROM control.attempts WHERE id=%s FOR SHARE",
            (producer["attempt_id"],),
        ).fetchone()
        if attempt["epoch"] != producer["epoch"]:
            raise Problem("ReportScopeMismatch", 409, "이전 실행 세대의 보고입니다.")
        hashed = digest(body)
        old = self.c.execute(
            "SELECT body_hash FROM control.progress_reports WHERE producer_id=%s AND seq=%s",
            (producer_id, body["seq"]),
        ).fetchone()
        if old and old["body_hash"] != hashed:
            raise Problem("ReportConflict", 409, "같은 seq에 다른 내용이 있습니다.")
        latest = self.c.execute(
            "SELECT body FROM control.progress_reports WHERE producer_id=%s ORDER BY seq DESC LIMIT 1",
            (producer_id,),
        ).fetchone()
        head = latest["body"]["seq"] if latest else 0
        if not old:
            observed = datetime.fromisoformat(body["observed_at"])
            if observed < producer["created_at"] - timedelta(
                seconds=1
            ) or observed > now + timedelta(seconds=1):
                raise Problem("ReportClockMismatch", 409, "관측 시각이 허용 범위 밖입니다.")
            if body["seq"] != head + 1:
                raise Problem("ReportSequenceGap", 409, "연속 seq로 다시 전달해야 합니다.")
            if not latest and body["phase_revision"] != 1:
                raise Problem("ReportRegression", 409, "첫 phase revision은 1이어야 합니다.")
            if latest:
                prior = latest["body"]
                if (
                    body["phase_revision"] < prior["phase_revision"]
                    or body["phase_revision"] > prior["phase_revision"] + 1
                    or observed < datetime.fromisoformat(prior["observed_at"])
                ):
                    raise Problem("ReportRegression", 409, "보고 세대/시각이 역행했습니다.")
                if body["phase_revision"] == prior["phase_revision"] and (
                    body["completed"] < prior["completed"]
                    or any(body[k] != prior[k] for k in ("phase", "unit", "total"))
                ):
                    raise Problem("ReportRegression", 409, "phase 변경은 새 revision이 필요합니다.")
            self.c.execute(
                "INSERT INTO control.progress_reports(producer_id,seq,body,body_hash) VALUES (%s,%s,%s,%s)",
                (producer_id, body["seq"], Jsonb(body), hashed),
            )
            head = body["seq"]
        return {"producer_id": str(producer_id), "ack_seq": head, "stored_seq": body["seq"]}

    def history(self, workload, rank, after, limit):
        rows = self.c.execute(
            "SELECT r.body,r.received_at FROM control.progress_reports r JOIN control.report_producers p ON p.id=r.producer_id WHERE p.attempt_id=%s AND p.rank=%s AND r.seq>%s ORDER BY r.seq LIMIT %s",
            (workload["attempt_id"], rank, after, limit + 1),
        ).fetchall()
        return {
            "items": rows[:limit],
            "next_after_seq": rows[limit - 1]["body"]["seq"] if len(rows) > limit else None,
        }

    def latest(self, workload):
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        producers = self.c.execute(
            "SELECT p.*,a.disabled FROM control.report_producers p JOIN control.agents a ON a.id=p.agent_id WHERE p.attempt_id=%s ORDER BY rank",
            (workload["attempt_id"],),
        ).fetchall()
        ranks = []
        global_rows = []
        by_rank = {p["rank"]: p for p in producers}
        for rank in range(workload["spec"].get("resources", {}).get("nodes", 1)):
            producer = by_rank.get(rank)
            if producer is None:
                ranks.append(
                    {"rank": rank, "producer_id": None, "latest": None, "health": "missing"}
                )
                continue
            rows = self.c.execute(
                "SELECT body,received_at FROM control.progress_reports WHERE producer_id=%s ORDER BY seq DESC LIMIT 20",
                (producer["id"],),
            ).fetchall()[::-1]
            latest = rows[-1] if rows else None
            stale = (
                latest is None
                or (now - datetime.fromisoformat(latest["body"]["observed_at"])).total_seconds()
                > 30
            )
            ranks.append(
                {
                    "rank": producer["rank"],
                    "producer_id": str(producer["id"]),
                    "latest": latest,
                    "health": "disabled"
                    if producer["disabled"]
                    else "expired"
                    if now >= producer["expires_at"]
                    else "stale"
                    if stale
                    else "fresh",
                }
            )
            if producer["rank"] == 0:
                global_rows = rows
        active = (
            workload["phase"] == "Running"
            and workload["desired"] == "Run"
            and all(not p["disabled"] and now < p["expires_at"] for p in producers)
        )
        return {
            "workload_id": str(workload["id"]),
            "attempt_id": str(workload["attempt_id"]),
            "as_of": now,
            "aggregation": "rank-0-global",
            "ranks": ranks,
            "progress": global_rows[-1]["body"] if global_rows else None,
            "eta": estimate(global_rows, now, active),
            "affects_deadline": False,
            "affects_accounting": False,
        }
