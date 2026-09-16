from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Actor, Delivery, Problem


class Identity:
    def __init__(self, conn):
        self.c = conn

    def authenticate(self, token_hash: str, exclusive: bool = False) -> Actor:
        row = self.c.execute(
            "SELECT id,tenant_id,subject FROM control.principals WHERE token_hash=%s", (token_hash,)
        ).fetchone()
        if not row:
            raise Problem("Unauthenticated", 401, "유효한 개발 credential이 필요합니다.")
        self.c.execute(
            "SELECT id FROM control.tenants WHERE id=%s "
            + ("FOR UPDATE" if exclusive else "FOR SHARE"),
            (row["tenant_id"],),
        ).fetchone()
        current = self.c.execute(
            "SELECT * FROM control.principals WHERE id=%s FOR SHARE", (row["id"],)
        ).fetchone()
        if current["disabled"] or current["token_hash"] != token_hash:
            raise Problem("Unauthenticated", 401, "비활성 또는 만료 credential입니다.")
        return Actor(
            current["tenant_id"], current["id"], current["subject"], current["policy_admin"]
        )

    def for_admission(self, tenant_id, principal_id):
        self.c.execute("SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (tenant_id,))
        row = self.c.execute(
            "SELECT * FROM control.principals WHERE tenant_id=%s AND id=%s FOR SHARE",
            (tenant_id, principal_id),
        ).fetchone()
        if row is None or row["disabled"]:
            raise Problem("PermissionRevoked", 403, "실행 권한이 철회되었습니다.")
        return Actor(row["tenant_id"], row["id"], row["subject"], row["policy_admin"])

    def authorize(self, actor: Actor, project_id: UUID, action: str, owner: UUID | None = None):
        team = self.c.execute(
            "SELECT billing_team_id FROM control.projects WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, project_id),
        ).fetchone()
        if team:
            self.c.execute(
                "SELECT id FROM control.teams WHERE id=%s FOR SHARE", (team["billing_team_id"],)
            )
        project = self.c.execute(
            "SELECT id FROM control.projects WHERE tenant_id=%s AND id=%s FOR SHARE",
            (actor.tenant_id, project_id),
        ).fetchone()
        member = self.c.execute(
            "SELECT role FROM control.memberships WHERE tenant_id=%s AND project_id=%s AND principal_id=%s AND active",
            (actor.tenant_id, project_id, actor.id),
        ).fetchone()
        if not project or not member:
            raise Problem("NotFound", 404, "접근 가능한 자원이 없습니다.")
        if action == "cancel" and owner != actor.id and member["role"] != "manager":
            raise Problem("Forbidden", 403, "타 사용자 작업의 취소 권한이 없습니다.")

    def projects(self, actor: Actor):
        return self.c.execute(
            "SELECT p.id,p.name FROM control.projects p JOIN control.memberships m ON (p.tenant_id,p.id)=(m.tenant_id,m.project_id) WHERE p.tenant_id=%s AND m.principal_id=%s AND m.active ORDER BY p.id",
            (actor.tenant_id, actor.id),
        ).fetchall()


class Workloads:
    def __init__(self, conn):
        self.c = conn

    def create(self, actor, spec):
        w, a, project = uuid4(), uuid4(), UUID(spec["project_id"])
        self.c.execute(
            "INSERT INTO control.workloads(id,tenant_id,project_id,submitter_id,spec,billing_team_id) SELECT %s,%s,%s,%s,%s,billing_team_id FROM control.projects WHERE tenant_id=%s AND id=%s",
            (w, actor.tenant_id, project, actor.id, Jsonb(spec), actor.tenant_id, project),
        )
        self.c.execute(
            "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id) VALUES (%s,%s,%s,%s)",
            (a, actor.tenant_id, project, w),
        )
        return w, a

    def get(self, actor, workload_id, lock=False):
        row = self.c.execute(
            "SELECT w.*, a.id AS attempt_id,a.phase,a.outcome,a.health,a.release_state,a.observed_generation,a.wait_reason FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id WHERE w.id=%s AND w.tenant_id=%s ORDER BY a.ordinal DESC LIMIT 1"
            + (" FOR UPDATE OF w" if lock else ""),
            (workload_id, actor.tenant_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 자원이 없습니다.")
        return self.view(row)

    @staticmethod
    def view(row):
        row["execution_mode"] = "fake"
        row["artifact_state"] = "NotRequired"
        row["settlement"] = (
            "Final"
            if row["release_state"] == "ReleaseVerified"
            else "Provisional"
            if row["phase"] in {"Running", "Stopping"}
            else "Open"
        )
        row["wait_reason"] = row.get("wait_reason")
        return row

    def list(self, actor, project_id, limit, after):
        rows = self.c.execute(
            "SELECT w.*,a.id AS attempt_id,a.phase,a.outcome,a.health,a.release_state,a.observed_generation,a.wait_reason "
            "FROM control.workloads w JOIN LATERAL "
            "(SELECT * FROM control.attempts WHERE workload_id=w.id ORDER BY ordinal DESC LIMIT 1) a ON true "
            "WHERE w.tenant_id=%s AND w.project_id=%s"
            + (" AND (w.created_at,w.id)>(%s,%s)" if after else "")
            + " ORDER BY w.created_at,w.id LIMIT %s",
            (actor.tenant_id, project_id, *(() if after is None else after), limit),
        ).fetchall()
        return [self.view(row) for row in rows]

    def cancel(self, workload_id, reason="Cancelled"):
        row = self.c.execute(
            "UPDATE control.workloads SET desired='Cancel',stop_reason=%s,generation=generation+1,revision=revision+1 WHERE id=%s RETURNING *",
            (reason, workload_id),
        ).fetchone()
        a = self.c.execute(
            "UPDATE control.attempts SET phase='Stopping' WHERE workload_id=%s AND phase<>'Finished' RETURNING id",
            (workload_id,),
        ).fetchone()
        row["attempt_id"] = a["id"]
        return row

    def observe(self, workload_id, generation, cancelled):
        current = self.c.execute(
            "SELECT generation,desired,stop_reason FROM control.workloads WHERE id=%s",
            (workload_id,),
        ).fetchone()
        if current["generation"] != generation or (current["desired"] == "Cancel") != cancelled:
            return False
        self.c.execute(
            "UPDATE control.attempts SET health='Healthy',observed_generation=%s,phase=%s,outcome=%s,release_state=%s WHERE workload_id=%s",
            (
                generation,
                "Finished" if cancelled else "Preparing",
                ("TimedOut" if current["stop_reason"] == "TimedOut" else "Cancelled")
                if cancelled
                else None,
                "ReleaseVerified" if cancelled else "NotAllocated",
                workload_id,
            ),
        )
        return True

    def release_unknown(self, workload_id):
        self.c.execute(
            "UPDATE control.attempts SET health='Unknown',release_state='ReleaseUnknown' WHERE workload_id=%s",
            (workload_id,),
        )

    def waiting(self, workload_id, reason):
        self.c.execute(
            "UPDATE control.attempts SET wait_reason=%s WHERE workload_id=%s AND phase<>'Finished'",
            (reason, workload_id),
        )

    def held(self, workload_id):
        self.c.execute(
            "UPDATE control.attempts SET release_state='Held',wait_reason=NULL WHERE workload_id=%s AND phase<>'Finished'",
            (workload_id,),
        )

    def running(self, workload_id):
        self.c.execute(
            "UPDATE control.attempts a SET phase=CASE WHEN w.desired='Run' THEN 'Running' ELSE a.phase END,health='Healthy',wait_reason=NULL FROM control.workloads w WHERE a.workload_id=w.id AND w.id=%s",
            (workload_id,),
        )

    def candidates(self, active=False, limit=50):
        condition = (
            "EXISTS (SELECT 1 FROM control.reservations r WHERE r.attempt_id=a.id AND r.state<>'Released')"
            if active
            else "a.phase='Preparing' AND w.desired='Run' AND NOT EXISTS (SELECT 1 FROM control.reservations r WHERE r.attempt_id=a.id)"
        )
        return self.c.execute(
            "WITH batch AS (SELECT w.id,w.tenant_id,w.submitter_id,a.id AS attempt_id "
            "FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id WHERE "
            + condition
            + " ORDER BY a.last_checked_at NULLS FIRST,w.created_at,w.id LIMIT %s FOR UPDATE OF a SKIP LOCKED) "
            "UPDATE control.attempts a SET last_checked_at=clock_timestamp() FROM batch "
            "WHERE a.id=batch.attempt_id RETURNING batch.*",
            (limit,),
        ).fetchall()


class Operations:
    def __init__(self, conn):
        self.c = conn

    def replay(self, actor, project, action, key, request_hash):
        inserted = self.c.execute(
            "INSERT INTO control.idempotency(tenant_id,actor_id,project_id,action,key,request_hash) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING key",
            (actor.tenant_id, actor.id, project, action, key, request_hash),
        ).fetchone()
        if inserted:
            return None
        old = self.c.execute(
            "SELECT request_hash,response FROM control.idempotency WHERE tenant_id=%s AND actor_id=%s AND project_id=%s AND action=%s AND key=%s",
            (actor.tenant_id, actor.id, project, action, key),
        ).fetchone()
        if old["request_hash"] != request_hash:
            raise Problem("IdempotencyConflict", 409, "같은 key에 다른 입력을 사용할 수 없습니다.")
        if old["response"] is None:
            raise Problem("IncompleteIdempotency", 503, "요청 상태를 다시 확인하세요.", True)
        return old["response"]

    def remember(self, actor, project, action, key, request_hash, response):
        self.c.execute(
            "UPDATE control.idempotency SET response=%s WHERE tenant_id=%s AND actor_id=%s AND project_id=%s AND action=%s AND key=%s AND request_hash=%s",
            (Jsonb(response), actor.tenant_id, actor.id, project, action, key, request_hash),
        )

    def create(self, actor, project, workload, attempt, action, generation, payload=None):
        op = uuid4()
        self.c.execute(
            "INSERT INTO control.operations(id,tenant_id,project_id,workload_id,action,generation) VALUES (%s,%s,%s,%s,%s,%s)",
            (op, actor.tenant_id, project, workload, action, generation),
        )
        self.c.execute(
            "INSERT INTO control.outbox(id,command_id,tenant_id,project_id,workload_id,attempt_id,operation_id,action,generation,payload,priority) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                uuid4(),
                uuid4(),
                actor.tenant_id,
                project,
                workload,
                attempt,
                op,
                action,
                generation,
                Jsonb({**(payload or {}), "submitter_id": str(actor.id)}),
                10 if action == "Stop" else 0,
            ),
        )
        return op

    def get(self, actor, operation_id):
        row = self.c.execute(
            "SELECT * FROM control.operations WHERE id=%s AND tenant_id=%s",
            (operation_id, actor.tenant_id),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "접근 가능한 자원이 없습니다.")
        return row

    def audit(self, actor, project, action, target, detail=None):
        self.c.execute(
            "INSERT INTO control.audit(id,tenant_id,project_id,actor_id,action,target_id,detail) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (uuid4(), actor.tenant_id, project, actor.id, action, target, Jsonb(detail or {})),
        )

    def claim(self, lease_seconds):
        row = self.c.execute(
            """WITH candidate AS (
          SELECT id FROM control.outbox WHERE (state='Ready' AND available_at<=clock_timestamp()) OR
          (state='Claimed' AND lease_until<clock_timestamp())
          ORDER BY priority + extract(epoch from clock_timestamp()-created_at)/10 DESC,created_at,id
          FOR UPDATE SKIP LOCKED LIMIT 1)
          UPDATE control.outbox o SET state='Claimed',lease_epoch=lease_epoch+1,
          lease_until=clock_timestamp()+%s*interval '1 second'
          FROM candidate WHERE o.id=candidate.id RETURNING o.*""",
            (lease_seconds,),
        ).fetchone()
        if row is None:
            return None
        return Delivery(**{k: row[k] for k in Delivery.__dataclass_fields__})

    def owned(self, delivery):
        return (
            self.c.execute(
                "SELECT id FROM control.outbox WHERE id=%s AND state='Claimed' AND lease_epoch=%s FOR UPDATE",
                (delivery.id, delivery.lease_epoch),
            ).fetchone()
            is not None
        )

    def complete(self, delivery, applied):
        row = self.c.execute(
            "UPDATE control.outbox SET state='Done',lease_until=NULL WHERE id=%s AND state='Claimed' AND lease_epoch=%s RETURNING operation_id",
            (delivery.id, delivery.lease_epoch),
        ).fetchone()
        if row:
            self.c.execute(
                "UPDATE control.operations SET state=%s,reason=%s WHERE id=%s",
                (
                    "Succeeded" if applied else "Superseded",
                    None if applied else "NewerDesiredGeneration",
                    row["operation_id"],
                ),
            )

    def retry(self, delivery, error):
        self.c.execute(
            "UPDATE control.outbox SET retries=retries+1,state=CASE WHEN retries+1>=5 THEN 'DeadLetter' ELSE 'Ready' END,error=%s,lease_until=NULL,available_at=clock_timestamp()+least(60,power(2,retries))*interval '1 second' WHERE id=%s AND lease_epoch=%s AND state='Claimed'",
            (error, delivery.id, delivery.lease_epoch),
        )

    def reconcile(self):
        # Desired-state recovery for exhausted delivery; never marks the operation successful.
        rows = self.c.execute(
            "UPDATE control.outbox o SET state='Ready',retries=0,available_at=clock_timestamp()+interval '30 seconds' FROM control.workloads w WHERE o.workload_id=w.id AND o.generation=w.generation AND o.state='DeadLetter' AND o.available_at<clock_timestamp()-interval '5 minutes' RETURNING o.id"
        ).fetchall()
        return len(rows)
