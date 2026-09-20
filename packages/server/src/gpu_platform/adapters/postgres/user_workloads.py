"""Durable immutable user revisions, mutable submission state, operator policy history."""

from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.reservation_evidence import unissued
from gpu_platform.domain.models import Problem

SELECT = """SELECT s.*,r.owner_id,r.pool_id,r.policy_revision,r.revision_sha256,r.spec,r.plan,
 r.created_at,r.principal_revision,r.membership_revision,
 (SELECT jsonb_build_object('workload_id',b.workload_id,'attempt_id',b.attempt_id,
 'policy_revision',b.policy_revision,'expires_at',b.expires_at)
 FROM control.user_workload_reservations b WHERE b.submission_id=s.id) AS reservation,
 (SELECT jsonb_build_object('workload_id',e.workload_id,'attempt_id',e.attempt_id,'agent_id',e.agent_id,
 'phase',a.phase,'outcome',a.outcome,'health',a.health,'release_state',a.release_state,
 'desired',w.desired,'policy_revision',e.policy_revision,'stop_reason',w.stop_reason)
 FROM control.user_workload_executions e JOIN control.attempts a ON a.id=e.attempt_id
 JOIN control.workloads w ON w.id=e.workload_id WHERE e.submission_id=s.id) AS execution
 FROM control.user_workload_submissions s JOIN control.user_workload_revisions r ON r.id=s.id"""


class UserWorkloads:
    def __init__(self, conn):
        self.c = conn

    def policy(self, actor, project, pool):
        return self.c.execute(
            "SELECT * FROM control.user_workload_policies WHERE tenant_id=%s AND project_id=%s AND pool_id=%s ORDER BY revision DESC LIMIT 1",
            (actor.tenant_id, project, pool),
        ).fetchone()

    def publish(self, actor, policy, enabled, digest):
        if not self.c.execute(
            "SELECT id FROM control.pools WHERE id=%s", (policy["pool_id"],)
        ).fetchone():
            raise Problem("UnsupportedPool", 422, "등록된 pool이 필요합니다.")
        return self.c.execute(
            """INSERT INTO control.user_workload_policies
            (tenant_id,project_id,pool_id,revision,enabled,policy,policy_sha256,actor_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                actor.tenant_id,
                policy["project_id"],
                policy["pool_id"],
                policy["revision"],
                enabled,
                Jsonb(policy),
                digest,
                actor.id,
            ),
        ).fetchone()

    def create(self, actor, spec, plan, policy_revision):
        identity = uuid4()
        self.c.execute(
            """INSERT INTO control.user_workload_revisions
            (id,tenant_id,project_id,owner_id,pool_id,policy_revision,revision_sha256,spec,plan,principal_revision,membership_revision)
            SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s,p.revision,m.revision
            FROM control.principals p JOIN control.memberships m ON m.principal_id=p.id AND m.tenant_id=p.tenant_id
            WHERE p.id=%s AND p.tenant_id=%s AND m.project_id=%s AND m.active AND NOT p.disabled""",
            (
                identity,
                actor.tenant_id,
                spec["project_id"],
                actor.id,
                spec["resources"]["pool_id"],
                policy_revision,
                plan["revision_sha256"],
                Jsonb(spec),
                Jsonb(plan),
                actor.id,
                actor.tenant_id,
                spec["project_id"],
            ),
        )
        self.c.execute(
            "INSERT INTO control.user_workload_submissions(id,tenant_id,project_id) VALUES (%s,%s,%s)",
            (identity, actor.tenant_id, spec["project_id"]),
        )
        return self.get(actor, identity)

    def get(self, actor, identity, lock=False):
        row = self.c.execute(
            SELECT + " WHERE s.tenant_id=%s AND s.id=%s" + (" FOR UPDATE OF s" if lock else ""),
            (actor.tenant_id, identity),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 사용자 작업이 없습니다.")
        return row

    def page(self, actor, project, after, limit):
        return self.c.execute(
            SELECT
            + " WHERE s.tenant_id=%s AND s.project_id=%s AND s.position>%s ORDER BY s.position LIMIT %s",
            (actor.tenant_id, project, after, limit),
        ).fetchall()

    def cancel(self, actor, identity):
        self.c.execute(
            "UPDATE control.user_workload_submissions SET state='Cancelled',revision=revision+1,cancelled_at=clock_timestamp() WHERE tenant_id=%s AND id=%s AND state IN ('AwaitingAdmission','Reserved')",
            (actor.tenant_id, identity),
        )
        return self.get(actor, identity)

    def reserve(self, actor, row, workload, grant, policy):
        self.c.execute(
            """INSERT INTO control.user_workload_reservations
            (submission_id,tenant_id,project_id,pool_id,workload_id,attempt_id,policy_revision,expires_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                row["id"],
                actor.tenant_id,
                row["project_id"],
                row["pool_id"],
                workload["id"],
                workload["attempt_id"],
                policy["revision"],
                grant["start_before"],
            ),
        )
        self.c.execute(
            "UPDATE control.user_workload_submissions SET state='Reserved',revision=revision+1 WHERE id=%s AND state='AwaitingAdmission'",
            (row["id"],),
        )
        return self.get(actor, row["id"])

    def unissued(self, workload):
        return unissued(self.c, workload, "user-reservation")

    def unknown(self, actor, identity):
        self.c.execute(
            "UPDATE control.user_workload_submissions SET state='ReservationUnknown',revision=revision+1 WHERE id=%s AND state='Reserved'",
            (identity,),
        )
        return self.get(actor, identity)

    def pending_reservations(self, after, limit):
        # Keyset scan avoids starving revoked owners behind unrelated unexpired reservations.
        return self.c.execute(
            SELECT + " WHERE s.state='Reserved' AND s.position>%s ORDER BY s.position LIMIT %s",
            (after, limit),
        ).fetchall()

    def execution_agent(self, actor, project, spec, agent_id=None):
        from gpu_platform_contracts.training_routes import parse_route

        training = spec.adapter == "torchrun-v1"
        runtime = (
            "kubernetes-user-training-experimental"
            if training
            else "kubernetes-user-cpu-experimental"
        )

        # Serialize candidate registration with selection; retain the chosen row lock
        # through admission. Disable cannot race past the transaction's shared lock.
        if agent_id is None:
            self.c.execute(
                "SELECT id FROM control.projects WHERE tenant_id=%s AND id=%s FOR UPDATE",
                (actor.tenant_id, project),
            )
        rows = self.c.execute(
            "SELECT * FROM control.agents WHERE tenant_id=%s AND project_id=%s AND runtime=%s"
            + (" AND id=%s" if agent_id is not None else "")
            + " ORDER BY id FOR SHARE",
            (actor.tenant_id, project, runtime, *([agent_id] if agent_id is not None else [])),
        ).fetchall()
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        if agent_id is not None:
            rows = [r for r in rows if str(r["id"]) == str(agent_id)]
        elif any(r["routing"] is not None for r in rows):
            # An explicit route registry never silently falls back to legacy mapping.
            rows = [r for r in rows if r["routing"] is not None]
        candidates = [
            r
            for r in rows
            if not r["disabled"]
            and (
                (not training and r["routing"] is None)
                or (r["routing"] is not None and parse_route(r["routing"]).accepts(spec, now))
            )
        ]
        if len(candidates) > 1:
            raise Problem("UserExecutionRouteAmbiguous", 409, "실행 route 후보가 여러 개입니다.")
        if not candidates:
            raise Problem(
                "UserExecutionAgentUnavailable", 409, "조건에 맞는 사용자 실행 agent가 필요합니다."
            )
        return candidates[0]

    def start(self, actor, row, workload, policy, agent):
        self.c.execute(
            """INSERT INTO control.user_workload_executions
        (submission_id,tenant_id,project_id,pool_id,workload_id,attempt_id,agent_id,policy_revision)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                row["id"],
                actor.tenant_id,
                row["project_id"],
                row["pool_id"],
                workload["id"],
                workload["attempt_id"],
                agent["id"],
                policy["revision"],
            ),
        )
        self.execution_changed(actor, row["id"])
        return self.get(actor, row["id"])

    def execution_changed(self, actor, identity):
        self.c.execute(
            "UPDATE control.user_workload_submissions SET state='ExecutionRequested',revision=revision+1 WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, identity),
        )
        return self.get(actor, identity)
