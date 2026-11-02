import hmac
from datetime import datetime, timedelta

from gpu_platform_evidence import digest
from gpu_platform_sdk.checkpoint_reporting import checkpoint_progress
from gpu_platform_sdk.user_reporting import MAX_REPORTS, SOURCE
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem
from gpu_platform.domain.reporting import estimate
from gpu_platform.domain.volcano_training import (
    CHECKPOINT_CAPABILITY,
    CHECKPOINT_PROFILE,
    checkpoint_spec,
)


class Reports:
    def __init__(self, conn):
        self.c = conn

    def retirement(self, agent, producer_id, body=None):
        from gpu_platform.adapters.postgres.report_retirement import Retirement

        repository = Retirement(self.c)
        return (
            repository.get(agent, producer_id)
            if body is None
            else repository.retire(agent, producer_id, body)
        )

    def retire_unregistered(self, agent, producer, body):
        if body["state"] != "Expired":
            raise Problem("ReportScopeMismatch", 409, "미등록 보고자는 만료 증명이 필요합니다.")
        self.register(agent, producer, expired_only=True)
        return self.retirement(agent, producer["id"], body)

    def register(self, agent, values, *, expired_only=False):
        user = agent["runtime"] == "kubernetes-user-training-experimental"
        if (user and values.get("source") != SOURCE) or (
            not user and values.get("source") == SOURCE
        ):
            raise Problem(
                "UnsupportedReportProfile", 422, "사용자 학습 전용 보고 capability가 필요합니다."
            )
        values = {"source": "local-spool", **values}
        row = self.c.execute(
            "SELECT a.*,w.desired,g.created_at AS grant_at,g.remaining_ms,g.start_before FROM control.attempts a "
            "JOIN control.workloads w ON w.id=a.workload_id JOIN control.grants g ON g.attempt_id=a.id "
            "WHERE a.id=%s AND a.agent_id=%s FOR SHARE OF a,w",
            (values["attempt_id"], agent["id"]),
        ).fetchone()
        pod_source = values["source"] in {
            "kubernetes-pod-log-v1",
            "kubernetes-checkpoint-log-v1",
            SOURCE,
        }
        v4 = values["source"] == "kubernetes-checkpoint-log-v1"
        expected_profile = "pod-log-v2" if v4 else "pod-log-v1"
        contract = None
        if (
            not row
            or row["epoch"] != values["epoch"]
            or (
                not pod_source
                and (row["phase"] not in {"Running", "Preparing"} or row["desired"] != "Run")
            )
        ):
            raise Problem("ReportScopeMismatch", 409, "활성 실행 승인 범위가 필요합니다.")
        # Bind to an already independently addressable allocation, not a caller's workload string.
        if user:
            from gpu_platform.adapters.postgres.user_training_reports import report_contract

            contract = report_contract(self.c, agent, row, values)
            valid = True
        elif agent["runtime"] in {
            "kubernetes-ddp-experimental",
            "kubernetes-ddp-volcano-experimental",
        }:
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
        if (
            pod_source
            and not user
            and (
                agent["runtime"]
                not in {"kubernetes-ddp-experimental", "kubernetes-ddp-volcano-experimental"}
                or not pins
                or pins["body"]["scope"].get("report_profile") != expected_profile
                or agent["report_profile"] not in {expected_profile, "pod-log-v2"}
            )
        ):
            raise Problem("ReportScopeMismatch", 409, "고정 Pod 보고 profile이 필요합니다.")
        if agent["runtime"] == "kubernetes-ddp-volcano-experimental" and (
            not v4
            or agent["volcano_checkpoint_profile"] != CHECKPOINT_CAPABILITY
            or not pins
            or pins["body"]["scope"].get("volcano", {}).get("profile") != CHECKPOINT_PROFILE
        ):
            raise Problem("ReportScopeMismatch", 409, "Volcano checkpoint 보고만 지원합니다.")
        if v4:
            contract = checkpoint_progress(pins["body"]["scope"]["checkpoint_execution"]["mode"])
        if not valid:
            raise Problem("ReportScopeMismatch", 409, "보고자가 해당 rank의 관측된 Pod가 아닙니다.")
        # Retain the legacy 30s registration convention; a longer NEW grant is
        # bounded by its own immutable start_before, never a later binding edit.
        expires = max(row["grant_at"] + timedelta(seconds=30), row["start_before"]) + timedelta(
            milliseconds=row["remaining_ms"]
        )
        from gpu_platform.adapters.postgres.report_retirement import Retirement

        now = Retirement(self.c).now()
        if expired_only and (not pod_source or expires > now):
            raise Problem(
                "ReportNotExpired", 409, "고정 Pod 보고의 서버 등록 기한이 지나야 합니다."
            )
        old = self.c.execute(
            "SELECT * FROM control.report_producers WHERE attempt_id=%s AND rank=%s",
            (row["id"], values["rank"]),
        ).fetchone()
        if old:
            expires = old["expires_at"]
            if old["progress_contract"] != contract or any(
                str(old[k]) != str(values[v])
                for k, v in [
                    ("id", "id"),
                    ("pod_uid", "pod_uid"),
                    ("boot_id", "boot_id"),
                    ("epoch", "epoch"),
                    ("token_hash", "token_digest"),
                    ("source", "source"),
                ]
            ):
                raise Problem(
                    "ReportProducerConflict", 409, "이 rank는 이미 다른 보고자에 고정되었습니다."
                )
        else:
            if expires <= now and not expired_only:
                raise Problem("ReportCredentialExpired", 409, "보고 등록 기한이 지났습니다.")
            if self.c.execute(
                "SELECT id FROM control.report_producers WHERE id=%s OR (attempt_id=%s AND boot_id=%s)",
                (values["id"], row["id"], values["boot_id"]),
            ).fetchone():
                raise Problem("ReportProducerConflict", 409, "이미 사용 중인 보고자 식별자입니다.")
            self.c.execute(
                "INSERT INTO control.report_producers(id,attempt_id,agent_id,epoch,rank,pod_uid,boot_id,token_hash,expires_at,source,not_before,progress_contract) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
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
                    values["source"],
                    row["grant_at"] if pod_source else None,
                    Jsonb(contract) if contract else None,
                ),
            )
        return {
            "id": values["id"],
            "attempt_id": str(row["id"]),
            "rank": values["rank"],
            "expires_at": expires,
            "source": values["source"],
            "audience": "progress-report",
            "max_reports": MAX_REPORTS if user else 10000,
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
            or self.c.execute(
                "SELECT producer_id FROM control.report_revocations WHERE producer_id=%s",
                (producer_id,),
            ).fetchone()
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
        contract = producer["progress_contract"] or {"baseline": 0, "end": 3, "total": 3}
        expected_count = (
            contract.get("max_reports", 0)
            if producer["source"] == SOURCE
            else contract["end"] - contract["baseline"] + 1
        )
        if producer["source"] in {"kubernetes-pod-log-v1", "kubernetes-checkpoint-log-v1"} and (
            body["seq"] > expected_count
            or body["completed"] != contract["baseline"] + body["seq"] - 1
            or body["total"] != contract["total"]
            or body["phase_revision"] != 1
            or body["phase"] != "train"
            or body["unit"] != "step"
        ):
            raise Problem("ReportScopeMismatch", 409, "고정 Pod 보고 profile과 다른 내용입니다.")
        if producer["source"] == SOURCE and (
            body["seq"] > MAX_REPORTS or body["phase_revision"] > MAX_REPORTS
        ):
            raise Problem("ReportScopeMismatch", 409, "사용자 보고 상한 초과입니다.")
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
        if (
            not old
            and producer["source"] == SOURCE
            and self.c.execute(
                "SELECT producer_id FROM control.report_collection_status WHERE producer_id=%s AND body->>'state'='Complete'",
                (producer_id,),
            ).fetchone()
        ):
            raise Problem("ReportProducerRetired", 409, "보고 stream이 완료되었습니다.")
        if not old:
            observed = datetime.fromisoformat(body["observed_at"])
            if observed < (producer["not_before"] or producer["created_at"]) - timedelta(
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

    def control(self, agent, producer_id, body):
        producer = self.c.execute(
            "SELECT id,source,progress_contract FROM control.report_producers WHERE id=%s AND agent_id=%s FOR UPDATE",
            (producer_id, agent["id"]),
        ).fetchone()
        if not producer:
            raise Problem("NotFound", 404, "해당 agent의 보고자가 아닙니다.")
        if body is None:
            self.c.execute(
                "INSERT INTO control.report_revocations(producer_id) VALUES (%s) ON CONFLICT DO NOTHING",
                (producer_id,),
            )
            return {"producer_id": str(producer_id), "revoked": True}
        if producer["source"] not in {
            "kubernetes-pod-log-v1",
            "kubernetes-checkpoint-log-v1",
            SOURCE,
        }:
            raise Problem("ReportScopeMismatch", 409, "Pod 수집기 보고자가 필요합니다.")
        contract = producer["progress_contract"] or {"baseline": 0, "end": 3, "total": 3}
        expected_count = (
            contract.get("max_reports", 0)
            if producer["source"] == SOURCE
            else contract["end"] - contract["baseline"] + 1
        )
        if body["collected_seq"] > expected_count:
            raise Problem("ReportScopeMismatch", 409, "수집 건수가 profile 범위를 벗어났습니다.")
        old = self.c.execute(
            "SELECT seq,body FROM control.report_collection_status WHERE producer_id=%s",
            (producer_id,),
        ).fetchone()
        if old and old["seq"] == body["seq"] and old["body"] != body:
            raise Problem("CollectionStatusConflict", 409, "같은 collection seq의 내용이 다릅니다.")
        retired = self.c.execute(
            "SELECT state FROM control.report_retirements WHERE producer_id=%s",
            (producer_id,),
        ).fetchone()
        if retired:
            if (
                old
                and body["seq"] <= old["seq"]
                and not (body["state"] == "Complete" and retired["state"] != "Complete")
            ):
                return {"producer_id": str(producer_id), "ack_seq": old["seq"]}
            raise Problem("ReportProducerRetired", 409, "종료된 수집 상태는 변경할 수 없습니다.")
        if (
            producer["source"] == SOURCE
            and old
            and old["body"]["state"] == "Complete"
            and (
                body["state"] != "Complete" or body["collected_seq"] != old["body"]["collected_seq"]
            )
        ):
            raise Problem("CollectionStatusConflict", 409, "완료 watermark는 불변입니다.")
        if body["state"] == "Complete":
            latest = self.c.execute(
                "SELECT body FROM control.progress_reports WHERE producer_id=%s ORDER BY seq DESC LIMIT 1",
                (producer_id,),
            ).fetchone()
            if (
                not latest
                or (producer["source"] == SOURCE and latest["body"]["seq"] != body["collected_seq"])
                or (
                    producer["source"] != SOURCE
                    and (
                        latest["body"]["seq"] != expected_count
                        or latest["body"]["completed"] != contract["end"]
                        or body["collected_seq"] != expected_count
                    )
                )
            ):
                raise Problem(
                    "IncompleteReportDelivery", 409, "완료 보고의 중앙 저장이 먼저 필요합니다."
                )
        if not old or body["seq"] > old["seq"]:
            self.c.execute(
                "INSERT INTO control.report_collection_status(producer_id,seq,body) VALUES (%s,%s,%s) ON CONFLICT(producer_id) DO UPDATE SET seq=excluded.seq,body=excluded.body,received_at=clock_timestamp()",
                (producer_id, body["seq"], Jsonb(body)),
            )
        return {
            "producer_id": str(producer_id),
            "ack_seq": max(body["seq"], old["seq"] if old else 0),
        }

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
            "SELECT p.*,a.disabled,EXISTS(SELECT 1 FROM control.report_revocations v WHERE v.producer_id=p.id) AS revoked FROM control.report_producers p JOIN control.agents a ON a.id=p.agent_id WHERE p.attempt_id=%s ORDER BY rank",
            (workload["attempt_id"],),
        ).fetchall()
        ranks: list[dict] = []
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
            collection = self.c.execute(
                "SELECT body,received_at FROM control.report_collection_status WHERE producer_id=%s",
                (producer["id"],),
            ).fetchone()
            retirement = self.c.execute(
                "SELECT receipt FROM control.report_retirements WHERE producer_id=%s",
                (producer["id"],),
            ).fetchone()
            ranks.append(
                {
                    "rank": producer["rank"],
                    "producer_id": str(producer["id"]),
                    "latest": latest,
                    "source": producer["source"],
                    "eta": estimate(
                        rows,
                        now,
                        workload["phase"] == "Running"
                        and workload["desired"] == "Run"
                        and not producer["disabled"]
                        and not producer["revoked"]
                        and now < producer["expires_at"],
                    ),
                    "collection": collection,
                    "retirement": retirement["receipt"] if retirement else None,
                    "health": "disabled"
                    if producer["disabled"]
                    else "revoked"
                    if producer["revoked"]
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
        basis = None
        eta_rows = global_rows
        if checkpoint_spec(workload["spec"]) or (
            workload["spec"].get("template", {}).get("version") in {4, 5}
            and workload["spec"].get("checkpoint")
        ):
            contract = checkpoint_progress(workload["spec"]["checkpoint"]["mode"])
            completed = global_rows[-1]["body"]["completed"] if global_rows else None
            basis = {
                "baseline_step": contract["baseline"],
                "stage_end_step": contract["end"],
                "total_steps": contract["total"],
                "completed_this_attempt": None
                if completed is None
                else completed - contract["baseline"],
                "remaining_steps": None if completed is None else contract["total"] - completed,
                "stage_complete": completed == contract["end"],
            }
            eta_rows = [{**r, "body": {**r["body"], "total": contract["end"]}} for r in global_rows]
        eta = estimate(eta_rows, now, active)
        if basis is not None:
            eta["scope"] = "execution-stage"
            if active and any(
                r["health"] in {"missing", "stale", "disabled", "expired"} for r in ranks
            ):
                eta = {**eta, "seconds": None, "reason": "rank-report-unavailable"}
        for rank_view in ranks:
            if rank_view.get("source") in {
                "kubernetes-pod-log-v1",
                "kubernetes-checkpoint-log-v1",
                SOURCE,
            }:
                collection = rank_view["collection"]
                if (
                    not collection
                    or collection["body"]["state"] not in {"Healthy", "Complete"}
                    or (
                        collection["body"]["state"] != "Complete"
                        and (now - collection["received_at"]).total_seconds() > 30
                    )
                ):
                    eta = {**eta, "seconds": None, "reason": "collector-unavailable"}
        if any(
            r["health"] == "revoked"
            and (not r.get("collection") or r["collection"]["body"]["state"] != "Complete")
            for r in ranks
        ) and eta["reason"] not in {
            "phase-complete",
            "attempt-inactive",
        }:
            eta = {**eta, "seconds": None, "reason": "report-credential-revoked"}
        if any(r.get("retirement") and r["retirement"]["state"] != "Complete" for r in ranks):
            eta = {**eta, "seconds": None, "reason": "collector-retired"}
        if workload.get("coordinator") == "user-training":
            from gpu_platform.domain.user_reporting import user_phase_eta

            eta = user_phase_eta(ranks, now, eta)
        return {
            "workload_id": str(workload["id"]),
            "attempt_id": str(workload["attempt_id"]),
            "as_of": now,
            "aggregation": "slowest-rank-phase"
            if workload.get("coordinator") == "user-training"
            else "rank-0-global",
            "execution_progress": basis,
            "ranks": ranks,
            "progress": global_rows[-1]["body"] if global_rows else None,
            "eta": eta,
            "affects_deadline": False,
            "affects_accounting": False,
        }
