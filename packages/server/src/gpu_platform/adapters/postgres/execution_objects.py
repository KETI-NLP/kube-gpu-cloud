"""Execution UID evidence, never operator context links or label-derived ownership."""

from uuid import UUID

from gpu_platform.domain.models import Problem


class ExecutionObjects:
    def __init__(self, conn):
        self.c = conn

    def record(self, agent, command, seq, result):
        group, single = result.get("group"), result.get("execution")
        if single and agent["runtime"] not in {
            "kubernetes-cpu-experimental",
            "kubernetes-user-cpu-experimental",
            "kubernetes-gpu-experimental",
        }:
            raise Problem("ObjectIdentityConflict", 409, "단일 실행 runtime과 다릅니다.")
        if not group and not single:
            return
        namespace_uid = UUID(
            (
                group["namespace_uid"]
                if group.get("contract") == "user-training-group-v1"
                else group["scope"]["namespace_uid"]
            )
            if group
            else single["namespace_uid"]
        )
        ranks = group["ranks"] if group else [single]
        scope = self.c.execute(
            "SELECT namespace_uid FROM control.inventory_scopes WHERE agent_id=%s", (agent["id"],)
        ).fetchone()
        if scope and str(scope["namespace_uid"]) != str(namespace_uid):
            raise Problem("ObjectIdentityConflict", 409, "namespace UID와 다릅니다.")
        for rank, refs in enumerate(ranks):
            job = refs["job_uid"]
            if not job:
                if refs["pod_uids"]:
                    raise Problem("ObjectIdentityConflict", 409, "Pod에 대한 Job 증거가 없습니다.")
                continue
            for resource, uid in [("jobs", job), *[("pods", p) for p in refs["pod_uids"]]]:
                expected = {
                    "attempt_id": command["attempt_id"],
                    "agent_id": agent["id"],
                    "source_id": agent["source_id"],
                    "cluster_uid": agent["cluster_uid"],
                    "namespace": agent["namespace"],
                    "namespace_uid": namespace_uid,
                    "rank": rank,
                    "resource": resource,
                    "object_uid": UUID(uid),
                    "job_uid": UUID(job),
                }
                old = self.c.execute(
                    "SELECT * FROM control.execution_objects WHERE "
                    "(cluster_uid=%s AND namespace_uid=%s AND object_uid=%s) OR "
                    "(attempt_id=%s AND rank=%s AND resource='jobs' AND %s='jobs')",
                    (
                        agent["cluster_uid"],
                        namespace_uid,
                        uid,
                        command["attempt_id"],
                        rank,
                        resource,
                    ),
                ).fetchall()
                if old and any(any(r[k] != v for k, v in expected.items()) for r in old):
                    raise Problem("ObjectIdentityConflict", 409, "불변 실행 객체가 변경되었습니다.")
                if not old:
                    self.c.execute(
                        "INSERT INTO control.execution_objects "
                        "(attempt_id,agent_id,source_id,cluster_uid,namespace,namespace_uid,rank,resource,object_uid,job_uid,observation_seq) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        (*expected.values(), seq),
                    )

    def read(self, lease, attempt_id):
        if lease.get("serving_group_id") is not None:
            from gpu_platform.adapters.postgres.serving_access_objects import read

            return read(self.c, lease, attempt_id)
        attempt = self.c.execute(
            "SELECT a.id,a.workload_id,w.submitter_id FROM control.attempts a "
            "JOIN control.workloads w ON w.id=a.workload_id "
            "WHERE a.id=%s AND a.tenant_id=%s AND a.project_id=%s AND a.agent_id=%s "
            "AND (%s IN ('project-observer','project-log-reader') OR w.submitter_id=%s)",
            (
                attempt_id,
                lease["tenant_id"],
                lease["project_id"],
                lease["agent_id"],
                lease["profile"],
                lease["principal_id"],
            ),
        ).fetchone()
        if not attempt:
            raise Problem("NotFound", 404, "접근 가능한 attempt가 없습니다.")
        rows = self.c.execute(
            "SELECT e.resource,e.object_uid,e.job_uid,e.rank,e.observation_seq,"
            "o.received_at,c.id AS command_id,c.body_hash AS command_hash "
            "FROM control.execution_objects e "
            "JOIN control.agents a ON a.id=e.agent_id "
            "JOIN control.agent_observations o ON o.agent_id=e.agent_id AND o.seq=e.observation_seq "
            "JOIN control.agent_commands c ON c.id=o.command_id AND c.attempt_id=e.attempt_id "
            "WHERE e.attempt_id=%s AND e.agent_id=%s AND e.source_id=%s "
            "AND e.cluster_uid=%s AND e.namespace=%s AND e.namespace_uid=%s "
            "AND e.observation_seq<=a.ack_seq "
            "AND c.body->>'source_id'=%s AND c.body->>'cluster_uid'=%s "
            "AND c.body->>'namespace'=%s AND c.body->>'attempt_id'=%s "
            "ORDER BY e.rank,e.resource,e.object_uid LIMIT 259",
            (
                attempt_id,
                lease["agent_id"],
                lease["source_id"],
                lease["cluster_uid"],
                lease["namespace"],
                lease["namespace_uid"],
                str(lease["source_id"]),
                lease["cluster_uid"],
                lease["namespace"],
                str(attempt_id),
            ),
        ).fetchall()
        if len(rows) > 258:
            raise Problem("ObjectEvidenceLimit", 409, "객체 증거 한도를 초과했습니다.")
        return {
            "lease_id": lease["id"],
            "lease_revision": lease["revision"],
            "attempt_id": attempt_id,
            "workload_id": attempt["workload_id"],
            "project_id": lease["project_id"],
            "principal_id": lease["principal_id"],
            "source_id": lease["source_id"],
            "cluster_uid": lease["cluster_uid"],
            "namespace": lease["namespace"],
            "namespace_uid": lease["namespace_uid"],
            "evidence_state": "Recorded" if rows else "Unavailable",
            "items": rows,
            "live_observation": False,
        }

    def log_container(self, lease):
        runtime = self.c.execute(
            "SELECT runtime FROM control.agents WHERE id=%s", (lease["agent_id"],)
        ).fetchone()["runtime"]
        container = {
            "kubernetes-cpu-experimental": "cpu",
            "kubernetes-user-cpu-experimental": "workload",
            "kubernetes-user-training-experimental": "workload",
            "kubernetes-gpu-experimental": "gpu",
            "kubernetes-ddp-experimental": "gpu",
        }.get(runtime)
        if not container:
            raise Problem("UnsupportedLogRuntime", 409, "고정 실행 container 증거가 필요합니다.")
        return container
