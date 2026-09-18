from datetime import timedelta
from uuid import uuid4

from gpu_platform_evidence import digest, verify
from psycopg.types.json import Jsonb

from gpu_platform.application.credits import public
from gpu_platform.domain.models import Problem


class Recovery:
    def __init__(self, conn):
        self.c = conn

    def now(self):
        return self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]

    def issuer(self, tenant, issuer_id):
        row = self.c.execute(
            "SELECT * FROM control.recovery_issuers WHERE tenant_id=%s AND id=%s",
            (tenant, issuer_id),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "관측자 키가 없습니다.")
        return row

    def issuers(self, tenant, project, limit, after):
        return self.c.execute(
            "SELECT * FROM control.recovery_issuers WHERE tenant_id=%s AND project_id=%s"
            + (" AND id>%s" if after else "")
            + " ORDER BY id LIMIT %s",
            (tenant, project, *([after] if after else []), limit),
        ).fetchall()

    def register(self, actor, values):
        group = values.get("group_scope")
        if (values["backend"] == "kubernetes-ddp-v1") != (group is not None) or (
            group
            and (
                group["namespace_uid"] != values["namespace_uid"]
                or group["ranks"][0]["node_uid"] != values["node_uid"]
            )
        ):
            raise Problem("EvidenceScopeMismatch", 422, "DDP 관측자의 전체 노드 범위가 필요합니다.")
        if self.c.execute(
            "SELECT id FROM control.recovery_issuers WHERE id=%s", (values["id"],)
        ).fetchone():
            raise Problem("RevisionMismatch", 412, "이미 등록된 키 ID입니다.")
        owner = self.c.execute(
            "SELECT id FROM control.principals WHERE tenant_id=%s AND id=%s AND NOT disabled",
            (actor.tenant_id, values["owner_id"]),
        ).fetchone()
        if not owner or str(actor.id) == str(values["owner_id"]):
            raise Problem("IndependentObserverRequired", 409, "별도 활성 관측자 신원이 필요합니다.")
        self.c.execute(
            """INSERT INTO control.recovery_issuers(id,tenant_id,project_id,owner_id,public_key,cluster_uid,namespace,namespace_uid,node_uid,backend,group_scope)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                values["id"],
                actor.tenant_id,
                values["project_id"],
                values["owner_id"],
                values["public_key"],
                values["cluster_uid"],
                values["namespace"],
                values["namespace_uid"],
                values["node_uid"],
                values["backend"],
                Jsonb(group) if group else None,
            ),
        )
        return self.issuer(actor.tenant_id, values["id"])

    def revoke(self, actor, issuer_id, revision):
        row = self.issuer(actor.tenant_id, issuer_id)
        if row["revision"] != revision or row["disabled"]:
            raise Problem("RevisionMismatch", 412, "키 revision이 다릅니다.")
        self.c.execute(
            "UPDATE control.recovery_issuers SET disabled=true,revision=revision+1 WHERE id=%s",
            (issuer_id,),
        )
        return self.issuer(actor.tenant_id, issuer_id)

    def snapshot(self, workload):
        attempt = self.c.execute(
            "SELECT id,epoch,agent_id FROM control.attempts WHERE id=%s", (workload["attempt_id"],)
        ).fetchone()
        reservation = self.c.execute(
            "SELECT * FROM control.reservations WHERE attempt_id=%s", (attempt["id"],)
        ).fetchone()
        grant = self.c.execute(
            "SELECT * FROM control.grants WHERE attempt_id=%s", (attempt["id"],)
        ).fetchone()
        intervals = self.c.execute(
            "SELECT * FROM control.usage_intervals WHERE attempt_id=%s ORDER BY id",
            (attempt["id"],),
        ).fetchall()
        case = self.c.execute(
            "SELECT * FROM control.investigations WHERE attempt_id=%s", (attempt["id"],)
        ).fetchone()
        agent = (
            self.c.execute(
                "SELECT id,cluster_uid,namespace,runtime,disabled,revision FROM control.agents WHERE id=%s",
                (attempt["agent_id"],),
            ).fetchone()
            if attempt["agent_id"]
            else None
        )
        if (
            workload["desired"] != "Cancel"
            or workload["release_state"] != "ReleaseUnknown"
            or not case
            or case["state"] != "Open"
            or not reservation
            or reservation["state"] == "Released"
            or not grant
        ):
            raise Problem(
                "RecoveryNotRequired", 409, "취소 중인 미반환 예약과 조사 사건이 필요합니다."
            )
        if agent and not agent["disabled"]:
            raise Problem(
                "AgentMustBeDisabled",
                409,
                "실행 agent의 신규 명령 수신을 먼저 비활성화해야 합니다.",
            )
        source = public(
            {
                "generation": workload["generation"],
                "attempt": attempt,
                "reservation": reservation,
                "grant": grant,
                "intervals": intervals,
                "case": case,
                "agent": agent,
            }
        )
        if workload["execution_mode"] == "kubernetes-ddp-experimental":
            row = self.c.execute(
                "SELECT o.result->'group' AS refs FROM control.agent_observations o "
                "JOIN control.agent_commands c ON c.id=o.command_id "
                "JOIN control.agents a ON a.id=o.agent_id "
                "WHERE c.attempt_id=%s AND o.seq<=a.ack_seq AND o.result->'group' IS NOT NULL "
                "AND o.result->'group'<>'null'::jsonb ORDER BY o.seq DESC LIMIT 1",
                (attempt["id"],),
            ).fetchone()
            group = row["refs"] if row else None
            if (
                not group
                or not group["service_uid"]
                or any(not r["job_uid"] or len(r["pod_uids"]) != 1 for r in group["ranks"])
            ):
                raise Problem(
                    "UnsupportedRecoveryProfile", 422, "전체 rank의 고정 실행 식별자가 필요합니다."
                )
            source["group"] = group
        return source

    def challenge(self, actor, workload, issuer, reason):
        if workload["execution_mode"] == "kubernetes-ddp-volcano-experimental":
            raise Problem(
                "UnsupportedRecoveryProfile",
                422,
                "Volcano PodGroup을 포함한 독립 복구 profile은 아직 지원하지 않습니다.",
            )
        if workload["execution_mode"] == "kubernetes-ddp-experimental" and (
            not issuer or issuer["backend"] != "kubernetes-ddp-v1"
        ):
            raise Problem("UnsupportedRecoveryProfile", 422, "DDP는 전체 rank 관측자가 필요합니다.")
        source = self.snapshot(workload)
        self.active(issuer)
        if actor.id == issuer["owner_id"]:
            raise Problem("IndependentObserverRequired", 403, "관측자와 요청자는 달라야 합니다.")
        agent = source["agent"]
        if issuer["project_id"] != workload["project_id"] or (
            issuer["backend"] == "fixture-v1"
        ) != (workload["execution_mode"] == "fake"):
            raise Problem("EvidenceScopeMismatch", 409, "관측자 실행 범위가 다릅니다.")
        if agent and (
            agent["cluster_uid"] != issuer["cluster_uid"]
            or agent["namespace"] != issuer["namespace"]
        ):
            raise Problem("EvidenceScopeMismatch", 409, "관측자 cluster/namespace가 다릅니다.")
        group = source.get("group")
        if (group is not None) != (issuer["backend"] == "kubernetes-ddp-v1") or (
            group and group["scope"] != issuer["group_scope"]
        ):
            raise Problem("EvidenceScopeMismatch", 409, "전체 rank 관측 범위가 다릅니다.")
        now = self.now()
        challenge_id = uuid4()
        expires = now + timedelta(minutes=10)
        body = public(
            {
                "schema_version": 1,
                "id": challenge_id,
                "tenant_id": actor.tenant_id,
                "project_id": workload["project_id"],
                "workload_id": workload["id"],
                "attempt_id": workload["attempt_id"],
                "generation": workload["generation"],
                "epoch": source["attempt"]["epoch"],
                "issuer_id": issuer["id"],
                "issuer_revision": issuer["revision"],
                "backend": issuer["backend"],
                "cluster_uid": issuer["cluster_uid"],
                "namespace": issuer["namespace"],
                "namespace_uid": issuer["namespace_uid"],
                "node_uid": issuer["node_uid"],
                "kind": workload["spec"].get("kind", "training"),
                "resources": source["grant"]["resource_envelope"],
                "grant_created_at": source["grant"]["created_at"],
                "remaining_ms": source["grant"]["remaining_ms"],
                "allocations": source["intervals"],
                "created_at": now,
                "expires_at": expires,
            }
        )
        if group:
            body["schema_version"] = 2
            body["group"] = group
        self.c.execute(
            """INSERT INTO control.recovery_challenges(id,tenant_id,project_id,workload_id,attempt_id,issuer_id,requester_id,body,body_hash,source_hash,reason,expires_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                challenge_id,
                actor.tenant_id,
                workload["project_id"],
                workload["id"],
                workload["attempt_id"],
                issuer["id"],
                actor.id,
                Jsonb(body),
                digest(body),
                digest(source),
                reason,
                expires,
            ),
        )
        return self.get(actor.tenant_id, challenge_id)

    def active(self, issuer):
        owner = self.c.execute(
            "SELECT disabled FROM control.principals WHERE id=%s", (issuer["owner_id"],)
        ).fetchone()
        if issuer["disabled"] or not owner or owner["disabled"]:
            raise Problem("EvidenceIssuerRevoked", 409, "관측자 키/신원이 비활성입니다.")

    SELECT = """SELECT r.*,CASE WHEN d.id IS NOT NULL THEN d.decision WHEN e.id IS NOT NULL THEN 'EvidenceReady' ELSE 'Pending' END AS state,
    CASE WHEN d.id IS NOT NULL THEN 3 WHEN e.id IS NOT NULL THEN 2 ELSE 1 END AS revision,
    d.actor_id AS decider_id,d.reason AS decision_reason FROM control.recovery_challenges r
    LEFT JOIN control.recovery_evidence e ON e.id=r.id LEFT JOIN control.recovery_decisions d ON d.id=r.id """

    def get(self, tenant, challenge_id):
        row = self.c.execute(
            self.SELECT + "WHERE r.tenant_id=%s AND r.id=%s", (tenant, challenge_id)
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "복구 요청이 없습니다.")
        return row

    def page(self, tenant, workload_id, limit, after):
        return self.c.execute(
            self.SELECT
            + "WHERE r.tenant_id=%s AND r.workload_id=%s"
            + (" AND r.id>%s" if after else "")
            + " ORDER BY r.id LIMIT %s",
            (tenant, workload_id, *([after] if after else []), limit),
        ).fetchall()

    def validate(self, workload, row, body, signature):
        from datetime import datetime

        issuer = self.issuer(workload["tenant_id"], row["issuer_id"])
        self.active(issuer)
        try:
            verify(issuer["public_key"], body, signature)
        except ValueError:
            raise Problem(
                "InvalidEvidenceSignature", 422, "증거 서명이 유효하지 않습니다."
            ) from None
        now = self.now()
        issued = datetime.fromisoformat(body["observed_at"])
        if now >= row["expires_at"] or not row["created_at"] <= issued <= now + timedelta(
            seconds=1
        ):
            raise Problem("EvidenceExpired", 409, "증거 관측 시각/유효기간이 맞지 않습니다.")
        expected = row["body"]
        if body["challenge_hash"] != row["body_hash"] or any(
            str(body[k]) != str(expected[k]) for k in ("cluster_uid", "namespace_uid", "node_uid")
        ):
            raise Problem("EvidenceScopeMismatch", 409, "증거가 요청 범위와 다릅니다.")
        if body["schema_version"] != expected["schema_version"]:
            raise Problem("EvidenceScopeMismatch", 409, "증거 버전이 요청과 다릅니다.")
        if expected.get("group"):
            group = expected["group"]
            group_ids = [p for rank in group["ranks"] for p in rank["pod_uids"]]
            if (
                body.get("group") != group
                or body["job_uid"] != group["ranks"][0]["job_uid"]
                or len(set(group_ids)) != 2
                or {a["id"] for a in body["allocations"]} != set(group_ids)
                or any(
                    (a["gpu"], a["cpu"], a["memory"]) != (1, 2000, 4294967296)
                    for a in body["allocations"]
                )
            ):
                raise Problem(
                    "IncompleteReleaseEvidence",
                    409,
                    "모든 rank의 고정 Job/Pod 종료 증거가 필요합니다.",
                )
        source = self.snapshot(workload)
        if digest(source) != row["source_hash"]:
            raise Problem(
                "RecoverySourceChanged", 409, "실행/관측 상태가 바뀌어 새 요청이 필요합니다."
            )
        if issuer["revision"] != expected["issuer_revision"]:
            raise Problem("EvidenceIssuerRevoked", 409, "관측자 키 revision이 바뀌었습니다.")
        allocations = body["allocations"]
        ids = {a["id"] for a in allocations}
        if (
            len(ids) != len(allocations)
            or not allocations
            or not {a["id"] for a in expected["allocations"]}.issubset(ids)
        ):
            raise Problem(
                "IncompleteReleaseEvidence", 409, "모든 할당의 고유 종료 증거가 필요합니다."
            )
        earliest = datetime.fromisoformat(expected["grant_created_at"]) - timedelta(seconds=1)
        for a in allocations:
            start, end = (
                datetime.fromisoformat(a["started_at"]),
                datetime.fromisoformat(a["ended_at"]),
            )
            if not earliest <= start <= end <= issued:
                raise Problem(
                    "InvalidAllocationEvidence",
                    409,
                    "승인 이후의 실제 할당/종료 시각이 필요합니다.",
                )

    def attach(self, row, body, signature):
        self.c.execute(
            "INSERT INTO control.recovery_evidence(id,body,signature,body_hash) VALUES (%s,%s,%s,%s)",
            (row["id"], Jsonb(body), signature, digest(body)),
        )

    def evidence(self, row):
        return self.c.execute(
            "SELECT * FROM control.recovery_evidence WHERE id=%s", (row["id"],)
        ).fetchone()

    def decide(self, actor, row, decision, reason):
        self.c.execute(
            "INSERT INTO control.recovery_decisions(id,tenant_id,actor_id,decision,reason) VALUES (%s,%s,%s,%s,%s)",
            (row["id"], actor.tenant_id, actor.id, decision, reason),
        )

    def finish_operations(self, workload):
        rows = self.c.execute(
            "UPDATE control.outbox SET state='Done',lease_until=NULL,lease_epoch=lease_epoch+1 WHERE attempt_id=%s AND state<>'Done' RETURNING operation_id,action,generation",
            (workload["attempt_id"],),
        ).fetchall()
        for row in rows:
            success = row["action"] == "Stop" and row["generation"] == workload["generation"]
            self.c.execute(
                "UPDATE control.operations SET state=%s,reason=%s WHERE id=%s",
                ("Succeeded" if success else "Superseded", "VerifiedRecovery", row["operation_id"]),
            )

    def reconciliation(self, actor, project):
        # Read-only discrepancy report; never repairs data based on arithmetic alone.
        rows = self.c.execute(
            """WITH expected AS (
          SELECT rb.bucket_id,coalesce(sum(r.gpu) FILTER(WHERE r.state<>'Released'),0) AS gpu,
          coalesce(sum(r.cpu) FILTER(WHERE r.state<>'Released'),0) AS cpu,
          coalesce(sum(r.memory) FILTER(WHERE r.state<>'Released'),0) AS memory
          FROM control.reservation_buckets rb JOIN control.reservations r ON r.id=rb.reservation_id GROUP BY rb.bucket_id)
          SELECT b.id,b.scope_type FROM control.quota_buckets b LEFT JOIN expected e ON e.bucket_id=b.id
          WHERE b.id IN (SELECT rb.bucket_id FROM control.reservation_buckets rb JOIN control.reservations r ON r.id=rb.reservation_id WHERE r.tenant_id=%s AND r.project_id=%s)
          AND (b.reserved_gpu<>coalesce(e.gpu,0) OR b.reserved_cpu<>coalesce(e.cpu,0) OR b.reserved_memory<>coalesce(e.memory,0)) ORDER BY b.id LIMIT 201""",
            (actor.tenant_id, project),
        ).fetchall()
        groups = self.c.execute(
            """SELECT g.id FROM control.credit_rounding_groups g WHERE g.tenant_id=%s AND g.project_id=%s AND
        (g.posted_microcredits<>coalesce((SELECT sum(p.amount_microcredits) FROM control.credit_postings p WHERE p.group_id=g.id AND p.kind='Charge'),0)
        OR g.posted_microcredits<>(div(g.exact_numerator,g.exact_denominator)+CASE WHEN mod(g.exact_numerator,g.exact_denominator)>0 THEN 1 ELSE 0 END)) ORDER BY g.id LIMIT 201""",
            (actor.tenant_id, project),
        ).fetchall()
        holds = self.c.execute(
            """SELECT h.id FROM control.credit_holds h JOIN control.reservations r ON r.attempt_id=h.attempt_id
        WHERE h.tenant_id=%s AND h.project_id=%s AND ((h.state='Released')<>(r.state='Released') OR (h.state='Released' AND EXISTS(SELECT 1 FROM control.usage_intervals i WHERE i.attempt_id=h.attempt_id AND i.ended_at IS NULL))) ORDER BY h.id LIMIT 201""",
            (actor.tenant_id, project),
        ).fetchall()
        unknown = self.c.execute(
            "SELECT count(*) AS n FROM control.reservations WHERE tenant_id=%s AND project_id=%s AND state='Unknown'",
            (actor.tenant_id, project),
        ).fetchone()["n"]
        return {
            "project_id": project,
            "as_of": self.now(),
            "consistent": not (rows or groups or holds),
            "quota_mismatches": rows[:200],
            "rounding_mismatches": groups[:200],
            "hold_mismatches": holds[:200],
            "truncated": any(len(x) > 200 for x in (rows, groups, holds)),
            "unknown_reservations": unknown,
            "repair_performed": False,
        }
