import hashlib
import json
from datetime import timedelta
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.reservation_evidence import EFFECTIVE_QUOTA_BUCKETS
from gpu_platform.domain.accounting import resource_request
from gpu_platform.domain.execution_window import (
    DEFAULT_START_WINDOW_MS,
    require_serving_window,
    start_window,
)
from gpu_platform.domain.models import Problem
from gpu_platform.domain.profiles import PROFILES
from gpu_platform.domain.volcano_training import (
    CHECKPOINT_CAPABILITY,
    checkpoint_spec,
)

FAKE_POOL = UUID("33333333-3333-4333-8333-333333333333")


class Policy:
    def __init__(self, conn):
        self.c = conn

    def scopes(self, actor, project_id, spec, billing_team=None):
        project = self.c.execute(
            "SELECT billing_team_id FROM control.projects WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, project_id),
        ).fetchone()
        pool_id = UUID(str(spec.get("resources", {}).get("pool_id", FAKE_POOL)))
        pool = self.c.execute("SELECT * FROM control.pools WHERE id=%s", (pool_id,)).fetchone()
        if not project or not pool:
            raise Problem("UnsupportedPool", 422, "등록된 프로젝트/pool 정책이 없습니다.")
        scopes = [
            ("tenant", actor.tenant_id),
            ("principal", actor.id),
            ("team", billing_team or project["billing_team_id"]),
            ("project", project_id),
            ("pool", pool_id),
            ("physical", pool["physical_id"]),
        ]
        buckets = []
        for kind, scope_id in scopes:
            row = self.c.execute(
                EFFECTIVE_QUOTA_BUCKETS
                + " WHERE q.tenant_id IS NOT DISTINCT FROM %s AND q.scope_type=%s AND q.scope_id=%s",
                (None if kind == "physical" else actor.tenant_id, kind, scope_id),
            ).fetchone()
            if row is None:
                raise Problem(
                    "MissingQuotaPolicy", 422, "필수 quota bucket이 없어 승인할 수 없습니다."
                )
            buckets.append(row)
        return sorted(buckets, key=lambda b: str(b["id"]))

    @staticmethod
    def check_caps(buckets, spec):
        request = resource_request(spec)
        limit = spec.get("limits", {}).get("max_allocated_ms", 600000)
        for bucket in buckets:
            if any(request[k] > bucket[k + "_cap"] for k in request):
                raise Problem("QuotaRequestTooLarge", 422, "요청 자원이 허용 상한보다 큽니다.")
            if limit > bucket["max_elapsed_ms"]:
                raise Problem("TimeLimitExceeded", 422, "요청 시간이 정책 상한보다 큽니다.")
        return request

    def validate(self, actor, project_id, spec):
        if spec.get("kind") in {"serving-lws", "user-container", "user-torchrun", "user-lws"}:
            raise Problem(
                "CoordinatorMismatch", 409, "추론 계획은 serving coordinator가 필요합니다."
            )
        agent = self.c.execute(
            "SELECT disabled,runtime,report_profile,checkpoint_profile,rendezvous_profile,fault_probe_profile,volcano_checkpoint_profile FROM control.agents WHERE tenant_id=%s AND project_id=%s AND routing IS NULL",
            (actor.tenant_id, project_id),
        ).fetchone()
        if agent and agent["disabled"]:
            raise Problem("AgentUnavailable", 422, "해당 프로젝트 agent가 비활성 상태입니다.")
        profile = PROFILES.get(spec.get("kind"))
        expected = profile.runtime if profile else "local-simulated"
        if (agent["runtime"] if agent else "local-simulated") != expected:
            raise Problem(
                "RuntimeProfileMismatch", 422, "Profile과 등록 agent runtime이 일치해야 합니다."
            )
        if (
            spec.get("kind") == "ddp-smoke"
            and spec.get("template", {}).get("version") == 2
            and (not agent or agent["report_profile"] not in {"pod-log-v1", "pod-log-v2"})
        ):
            raise Problem(
                "ReportProfileUnavailable", 422, "Pod 보고를 지원하는 agent 등록이 필요합니다."
            )
        if (
            spec.get("kind") == "ddp-smoke"
            and spec.get("template", {}).get("version") in {4, 5}
            and (not agent or agent["report_profile"] != "pod-log-v2")
        ):
            raise Problem(
                "ReportProfileUnavailable", 422, "checkpoint 보고 지원 agent가 필요합니다."
            )
        if (
            spec.get("kind") == "ddp-smoke"
            and spec.get("template", {}).get("version") == 5
            and (not agent or agent["rendezvous_profile"] != "cluster-ip-v1")
        ):
            raise Problem(
                "RendezvousUnavailable", 422, "ClusterIP rendezvous 지원 agent가 필요합니다."
            )
        if (
            spec.get("kind") == "ddp-volcano-smoke"
            and spec.get("template", {}).get("version") == 2
            and (not agent or agent["fault_probe_profile"] != "gpu-ready-delay-v1")
        ):
            raise Problem("FaultProbeUnavailable", 422, "진단 profile 지원 agent가 필요합니다.")
        if checkpoint_spec(spec) and (
            not agent
            or agent["volcano_checkpoint_profile"] != CHECKPOINT_CAPABILITY
            or agent["report_profile"] != "pod-log-v2"
            or agent["checkpoint_profile"] != "rank-pvc-v1"
            or agent["rendezvous_profile"] != "cluster-ip-v1"
        ):
            raise Problem(
                "CheckpointUnavailable", 422, "Volcano checkpoint 기능 등록이 필요합니다."
            )
        checkpoint = spec.get("checkpoint")
        v3 = checkpoint_spec(spec) or (
            spec.get("kind") == "ddp-smoke" and spec.get("template", {}).get("version") in {3, 4, 5}
        )
        if bool(checkpoint) != v3 or (
            v3
            and (
                not agent
                or agent["checkpoint_profile"] != "rank-pvc-v1"
                or checkpoint.get("mode") not in {"baseline", "save", "restore"}
            )
        ):
            raise Problem(
                "CheckpointUnavailable", 422, "고정 checkpoint v3/v4/v5와 지원 agent가 필요합니다."
            )
        resource = spec.get("resources", {})
        if profile:
            if (
                resource.get("nodes") != profile.nodes
                or resource.get("gpu_per_node") != profile.gpu
                or resource.get("cpu_millicores_per_node") != profile.cpu
                or resource.get("memory_bytes_per_node") != profile.memory
                or str(resource.get("pool_id")) != profile.pool
                or spec.get("limits", {}).get("max_allocated_ms", 600000) > 60000
            ):
                raise Problem(
                    profile.error,
                    422,
                    "고정 시험 profile의 자원·전용 pool·60초 제한과 일치해야 합니다.",
                )
        elif resource.get("gpu_per_node", 1) < 1 or str(resource.get("pool_id")) in {
            p.pool for p in PROFILES.values()
        }:
            raise Problem(
                "UnsupportedGpuProfile", 422, "기존 학습 profile에는 일반 GPU pool이 필요합니다."
            )
        buckets = self.scopes(actor, project_id, spec)
        self.check_caps(buckets, spec)
        return buckets

    def _resource_reuse(self, successor_id, *, replacing_attempt_id=None):
        """Return only shared buckets of the reviewed original reservation."""
        rows = self.c.execute(
            """SELECT bucket_id,sum(cpu)::bigint AS cpu,sum(memory)::bigint AS memory FROM (
               SELECT b.bucket_id,charged.id,
                      max(least(charged.cpu,(a.detail->>'cpu_millicores')::bigint)) AS cpu,
                      max(least(charged.memory,
                          (d.plan->'resources'->>'memory_bytes_per_node')::bigint *
                          (d.plan->'resources'->>'nodes_per_group')::bigint *
                          (d.plan->'resources'->>'replica_groups')::bigint)) AS memory
               FROM control.serving_deployments d JOIN control.audit a ON a.project_id=d.project_id
                    AND a.tenant_id=d.tenant_id AND a.detail->>'successor_deployment_id'=d.id::text
               JOIN control.serving_groups g ON g.id=a.target_id AND g.project_id=d.project_id
                    AND a.action='user-serving.approve-cpu-reuse:'||g.deployment_id::text
               JOIN control.reservations r ON r.attempt_id=g.attempt_id AND r.id::text=a.detail->>'reservation_id'
               JOIN control.reservations charged ON charged.tenant_id=r.tenant_id
                    AND charged.project_id=r.project_id AND charged.state='Unknown'
                    AND (charged.id=r.id
                         OR charged.id::text=a.detail->>'predecessor_reservation_id'
                         OR (jsonb_typeof(a.detail->'predecessor_reservation_ids')='array'
                             AND a.detail->'predecessor_reservation_ids' ? charged.id::text))
               JOIN control.reservation_buckets b ON b.reservation_id=charged.id
               WHERE d.id=%s AND r.state='Unknown'
                   AND a.detail->>'profile'='incident-successor-cpu-reuse/v1'
                   AND (NOT (a.detail ? 'predecessor_reservation_id') OR
                       (a.detail->>'cpu_millicores')::bigint =
                           (d.plan->'resources'->>'cpu_millicores_per_node')::bigint *
                           (d.plan->'resources'->>'nodes_per_group')::bigint *
                           (d.plan->'resources'->>'replica_groups')::bigint)
                   AND (
                       (d.state='Draft' AND %s::uuid IS NULL AND NOT EXISTS (
                           SELECT 1 FROM control.serving_reservations x WHERE x.deployment_id=d.id
                       ))
                       OR (d.state='Reserved' AND NOT EXISTS (
                           SELECT 1 FROM control.serving_groups sg WHERE sg.deployment_id=d.id
                       ) AND EXISTS (
                           SELECT 1 FROM control.serving_reservations x
                           JOIN control.reservations old ON old.attempt_id=x.attempt_id
                           WHERE x.deployment_id=d.id AND x.attempt_id=%s AND old.state='Released'
                       ))
                   ) GROUP BY b.bucket_id,charged.id) reviewed GROUP BY bucket_id""",
            (successor_id, replacing_attempt_id, replacing_attempt_id),
        ).fetchall()
        return {r["bucket_id"]: (r["cpu"], r["memory"]) for r in rows}

    def cpu_reuse(self, successor_id, *, replacing_attempt_id=None):
        return {
            k: v[0]
            for k, v in self._resource_reuse(
                successor_id, replacing_attempt_id=replacing_attempt_id
            ).items()
        }

    def successor_buckets(self, buckets, successor_id, *, replacing_attempt_id=None):
        allowance = self._resource_reuse(successor_id, replacing_attempt_id=replacing_attempt_id)
        result = []
        for b in buckets:
            cpu, mem = allowance.get(b["id"], (0, 0))
            updated = dict(b, reserved_cpu=b["reserved_cpu"] - cpu)
            if "reserved_memory" in b:
                updated["reserved_memory"] = b["reserved_memory"] - mem
            result.append(updated)
        return result

    def admit(
        self,
        actor,
        workload,
        remaining_ms,
        *,
        start_window_ms=DEFAULT_START_WINDOW_MS,
        successor_id=None,
        replacing_attempt_id=None,
    ):
        # Validate before snapshot, quota or grant effects; never rewrite an old grant.
        window = start_window({"start_window_ms": start_window_ms})
        require_serving_window(workload["spec"].get("kind", "training"), remaining_ms, window)
        existing = self.c.execute(
            "SELECT id FROM control.reservations WHERE attempt_id=%s", (workload["attempt_id"],)
        ).fetchone()
        if existing:
            return None
        buckets = self.scopes(
            actor, workload["project_id"], workload["spec"], workload["billing_team_id"]
        )
        bucket_ids = [bucket["id"] for bucket in buckets]
        self.c.execute(
            "SELECT id FROM control.quota_buckets WHERE id=ANY(%s) ORDER BY id FOR UPDATE",
            (bucket_ids,),
        ).fetchall()
        # New statement after the locks: include decisions and reservations
        # committed by a transaction for which the lock acquisition waited.
        locked = self.c.execute(
            EFFECTIVE_QUOTA_BUCKETS + " WHERE q.id=ANY(%s) ORDER BY q.id", (bucket_ids,)
        ).fetchall()
        if successor_id is not None:
            locked = self.successor_buckets(
                locked, successor_id, replacing_attempt_id=replacing_attempt_id
            )
        request = self.check_caps(locked, workload["spec"])
        if remaining_ms <= 0:
            raise Problem("TimeLimitExceeded", 422, "남은 실행 시간이 없습니다.")
        if any(b["reserved_" + k] + request[k] > b[k + "_cap"] for b in locked for k in request):
            return None
        rid, gid = uuid4(), uuid4()
        self.c.execute(
            "INSERT INTO control.reservations(id,tenant_id,project_id,workload_id,attempt_id,state,gpu,cpu,memory) VALUES (%s,%s,%s,%s,%s,'Held',%s,%s,%s)",
            (
                rid,
                actor.tenant_id,
                workload["project_id"],
                workload["id"],
                workload["attempt_id"],
                request["gpu"],
                request["cpu"],
                request["memory"],
            ),
        )
        for b in locked:
            self.c.execute(
                "UPDATE control.quota_buckets SET reserved_gpu=reserved_gpu+%s,reserved_cpu=reserved_cpu+%s,reserved_memory=reserved_memory+%s WHERE id=%s",
                (request["gpu"], request["cpu"], request["memory"], b["id"]),
            )
            self.c.execute("INSERT INTO control.reservation_buckets VALUES (%s,%s)", (rid, b["id"]))
        snapshot = {str(b["id"]): b["revision"] for b in locked}
        envelope = workload["spec"].get("resources", {})
        resource_hash = hashlib.sha256(
            json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        now = self.c.execute(
            "SELECT date_trunc('milliseconds',clock_timestamp()) AS now"
        ).fetchone()["now"]
        start_before = now + timedelta(milliseconds=window)
        self.c.execute(
            "INSERT INTO control.grants(id,reservation_id,attempt_id,epoch,generation,resource_hash,policy_snapshot,resource_envelope,remaining_ms,start_before) VALUES (%s,%s,%s,1,%s,%s,%s,%s,%s,%s)",
            (
                gid,
                rid,
                workload["attempt_id"],
                workload["generation"],
                resource_hash,
                Jsonb(snapshot),
                Jsonb(envelope),
                remaining_ms,
                start_before,
            ),
        )
        return {
            "grant_id": str(gid),
            "reservation_id": str(rid),
            "grant_revision": 1,
            "resources": envelope,
            "resource_hash": resource_hash,
            "remaining_ms": remaining_ms,
            "start_before": start_before.isoformat(),
        }

    def lock_reservation(self, attempt_id):
        row = self.c.execute(
            "SELECT * FROM control.reservations WHERE attempt_id=%s", (attempt_id,)
        ).fetchone()
        if row is None:
            return None
        ids = self.c.execute(
            "SELECT bucket_id FROM control.reservation_buckets WHERE reservation_id=%s ORDER BY bucket_id",
            (row["id"],),
        ).fetchall()
        for b in ids:
            self.c.execute(
                "SELECT id FROM control.quota_buckets WHERE id=%s FOR UPDATE", (b["bucket_id"],)
            ).fetchone()
        return self.c.execute(
            "SELECT * FROM control.reservations WHERE id=%s FOR UPDATE", (row["id"],)
        ).fetchone()

    def bind(self, attempt_id):
        self.c.execute(
            "UPDATE control.reservations SET state='Bound' WHERE attempt_id=%s AND state IN ('Held','Unknown')",
            (attempt_id,),
        )

    def unknown(self, attempt_id):
        self.c.execute(
            "UPDATE control.reservations SET state='Unknown' WHERE attempt_id=%s AND state<>'Released'",
            (attempt_id,),
        )

    def release(self, attempt_id):
        row = self.c.execute(
            "UPDATE control.reservations SET state='Released',released_at=clock_timestamp() WHERE attempt_id=%s AND state<>'Released' RETURNING *",
            (attempt_id,),
        ).fetchone()
        if row is None:
            return
        ids = self.c.execute(
            "SELECT bucket_id FROM control.reservation_buckets WHERE reservation_id=%s ORDER BY bucket_id",
            (row["id"],),
        ).fetchall()
        for bucket in ids:
            self.c.execute(
                "UPDATE control.quota_buckets SET reserved_gpu=reserved_gpu-%s,reserved_cpu=reserved_cpu-%s,reserved_memory=reserved_memory-%s WHERE id=%s",
                (row["gpu"], row["cpu"], row["memory"], bucket["bucket_id"]),
            )

    def quotas(self, actor, project_id, pool_id):
        return self.scopes(actor, project_id, {"resources": {"pool_id": str(pool_id)}})

    def update(self, actor, bucket_id, revision, values):
        if not actor.policy_admin:
            raise Problem("Forbidden", 403, "정책 관리 권한이 필요합니다.")
        row = self.c.execute(
            "SELECT * FROM control.quota_buckets WHERE tenant_id=%s AND id=%s FOR UPDATE",
            (actor.tenant_id, bucket_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "수정 가능한 bucket이 없습니다.")
        if row["revision"] != revision:
            raise Problem("RevisionMismatch", 412, "정책 revision이 변경되었습니다.")
        self.c.execute(
            "UPDATE control.quota_buckets SET gpu_cap=%s,cpu_cap=%s,memory_cap=%s,max_elapsed_ms=%s,revision=revision+1 WHERE id=%s",
            (
                values["gpu_cap"],
                values["cpu_cap"],
                values["memory_cap"],
                values["max_elapsed_ms"],
                bucket_id,
            ),
        )
        return self.c.execute(EFFECTIVE_QUOTA_BUCKETS + " WHERE q.id=%s", (bucket_id,)).fetchone()

    def start_expired(self, attempt_id):
        return (
            self.c.execute(
                "SELECT id FROM control.grants WHERE attempt_id=%s AND start_before<=clock_timestamp() AND NOT EXISTS (SELECT 1 FROM control.usage_intervals WHERE attempt_id=%s)",
                (attempt_id, attempt_id),
            ).fetchone()
            is not None
        )
