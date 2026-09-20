from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Delivery, Problem


class Workloads:
    def __init__(self, conn):
        self.c = conn

    def create(self, actor, spec, coordinator="batch", agent_id=None):
        if coordinator not in {
            "batch",
            "serving-reservation",
            "serving-lws",
            "user-reservation",
            "user-cpu",
            "user-training",
        }:
            raise ValueError("unsupported workload coordinator")
        agent = None
        if coordinator in {"user-cpu", "user-training"}:
            runtime = (
                "kubernetes-user-training-experimental"
                if coordinator == "user-training"
                else "kubernetes-user-cpu-experimental"
            )
            agent = self.c.execute(
                "SELECT * FROM control.agents WHERE id=%s AND tenant_id=%s AND project_id=%s AND runtime=%s AND NOT disabled FOR SHARE",
                (agent_id, actor.tenant_id, spec["project_id"], runtime),
            ).fetchone()
            if agent is None:
                raise Problem(
                    "UserExecutionAgentUnavailable", 409, "선택된 사용자 실행 agent가 필요합니다."
                )
        elif agent_id is not None:
            raise ValueError("explicit agent only allowed for user execution coordinator")
        elif coordinator == "batch":
            agent = self.c.execute(
                "SELECT * FROM control.agents WHERE tenant_id=%s AND project_id=%s AND routing IS NULL FOR SHARE",
                (actor.tenant_id, spec["project_id"]),
            ).fetchone()
        w, a, project = uuid4(), uuid4(), UUID(spec["project_id"])
        self.c.execute(
            "INSERT INTO control.workloads(id,tenant_id,project_id,submitter_id,spec,billing_team_id,principal_revision,membership_revision,credit_enforced,coordinator,execution_mode) SELECT %s,p.tenant_id,p.id,%s,%s,p.billing_team_id,i.revision,m.revision,EXISTS(SELECT 1 FROM control.credit_enforcement e WHERE e.tenant_id=p.tenant_id),%s,%s FROM control.projects p JOIN control.memberships m ON (m.tenant_id,m.project_id)=(p.tenant_id,p.id) JOIN control.principals i ON i.id=m.principal_id WHERE p.tenant_id=%s AND p.id=%s AND i.id=%s",
            (
                w,
                actor.id,
                Jsonb(spec),
                coordinator,
                {
                    "batch": "fake",
                    "serving-reservation": "serving-reservation-only",
                    "serving-lws": "kubernetes-serving-experimental",
                    "user-reservation": "user-reservation-only",
                    "user-cpu": "kubernetes-user-cpu-experimental",
                    "user-training": "kubernetes-user-training-experimental",
                }[coordinator],
                actor.tenant_id,
                project,
                actor.id,
            ),
        )
        self.c.execute(
            "INSERT INTO control.attempts(id,tenant_id,project_id,workload_id,agent_id,phase) VALUES (%s,%s,%s,%s,%s,%s)",
            (
                a,
                actor.tenant_id,
                project,
                w,
                agent["id"] if agent else None,
                "Queued" if coordinator == "batch" else "Preparing",
            ),
        )
        if coordinator == "batch" and agent:
            self.c.execute(
                "UPDATE control.workloads SET execution_mode=%s WHERE id=%s",
                ("fake" if agent["runtime"] == "local-simulated" else agent["runtime"], w),
            )
        return w, a

    def get(self, actor, workload_id, lock=False):
        row = self.c.execute(
            "SELECT w.*,(SELECT state FROM control.checkpoints c WHERE c.workload_id=w.id) AS checkpoint_state, a.id AS attempt_id,a.phase,a.outcome,a.health,a.release_state,a.observed_generation,a.wait_reason,a.credit_wait_detail FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id WHERE w.id=%s AND w.tenant_id=%s ORDER BY a.ordinal DESC LIMIT 1"
            + (" FOR UPDATE OF w" if lock else ""),
            (workload_id, actor.tenant_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 자원이 없습니다.")
        return self.view(row)

    @staticmethod
    def view(row):
        row.setdefault("execution_mode", "fake")
        checkpoint = row.pop("checkpoint_state", None)
        row["artifact_state"] = (
            "Complete"
            if checkpoint == "Complete"
            else "Failed"
            if checkpoint and row["phase"] == "Finished" and row["outcome"] != "Succeeded"
            else "Unverified"
            if checkpoint and row["phase"] == "Finished"
            else "Staging"
            if checkpoint and row["phase"] == "Running"
            else "Requested"
            if checkpoint
            else "NotRequired"
        )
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
            "SELECT w.*,(SELECT state FROM control.checkpoints c WHERE c.workload_id=w.id) AS checkpoint_state,a.id AS attempt_id,a.phase,a.outcome,a.health,a.release_state,a.observed_generation,a.wait_reason,a.credit_wait_detail "
            "FROM control.workloads w JOIN LATERAL "
            "(SELECT * FROM control.attempts WHERE workload_id=w.id ORDER BY ordinal DESC LIMIT 1) a ON true "
            "WHERE w.tenant_id=%s AND w.project_id=%s AND w.coordinator='batch'"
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
            "UPDATE control.attempts SET phase='Stopping',wait_reason=NULL,credit_wait_detail=NULL WHERE workload_id=%s AND phase<>'Finished' RETURNING id",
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
            "UPDATE control.attempts SET health='Healthy',wait_reason=NULL,credit_wait_detail=NULL,observed_generation=%s,phase=%s,outcome=%s,release_state=%s WHERE workload_id=%s",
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

    def finish(self, workload_id, generation, outcome):
        return (
            self.c.execute(
                "UPDATE control.attempts a SET phase='Finished',outcome=%s,health='Healthy',release_state='ReleaseVerified',observed_generation=%s,wait_reason=NULL,credit_wait_detail=NULL FROM control.workloads w WHERE a.workload_id=w.id AND w.id=%s AND w.desired='Run' AND w.generation=%s RETURNING a.id",
                (outcome, generation, workload_id, generation),
            ).fetchone()
            is not None
        )

    def release_unknown(self, workload_id):
        self.c.execute(
            "UPDATE control.attempts SET health='Unknown',release_state='ReleaseUnknown' WHERE workload_id=%s",
            (workload_id,),
        )

    def waiting(self, workload_id, reason, details=None):
        self.c.execute(
            "UPDATE control.attempts SET wait_reason=%s,credit_wait_detail=%s WHERE workload_id=%s AND phase<>'Finished'",
            (reason, Jsonb(details) if details else None, workload_id),
        )

    def held(self, workload_id):
        self.c.execute(
            "UPDATE control.attempts SET release_state='Held',wait_reason=NULL,credit_wait_detail=NULL WHERE workload_id=%s AND phase<>'Finished'",
            (workload_id,),
        )

    def running(self, workload_id):
        self.c.execute(
            "UPDATE control.attempts a SET phase=CASE WHEN w.desired='Run' THEN 'Running' ELSE a.phase END,release_state=CASE WHEN w.desired='Run' THEN 'Held' ELSE a.release_state END,health='Healthy',wait_reason=NULL,credit_wait_detail=NULL FROM control.workloads w WHERE a.workload_id=w.id AND w.id=%s",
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
            "FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id WHERE w.coordinator IN ('batch','user-cpu','user-training') AND "
            + condition
            + " ORDER BY a.last_checked_at NULLS FIRST,w.created_at,w.id LIMIT %s FOR UPDATE OF a SKIP LOCKED) "
            "UPDATE control.attempts a SET last_checked_at=clock_timestamp() FROM batch "
            "WHERE a.id=batch.attempt_id RETURNING batch.*",
            (limit,),
        ).fetchall()

    def diagnostics(self, workload):
        # One query for command/reservation facts; no raw outbox payload or runtime secrets.
        return self.c.execute(
            """SELECT
            (SELECT row_to_json(r) FROM (SELECT state,gpu,cpu,memory::text AS memory
             FROM control.reservations WHERE attempt_id=%(attempt)s) r) AS reservation,
            coalesce((SELECT json_agg(c) FROM (SELECT id,operation_id,action,state,retries,error AS error_code,available_at,lease_until
             FROM control.outbox WHERE workload_id=%(workload)s ORDER BY created_at DESC,id DESC LIMIT 20) c),'[]') AS commands,
            (SELECT count(*)>20 FROM control.outbox WHERE workload_id=%(workload)s) AS commands_truncated,
            coalesce((SELECT json_object_agg(state,n) FROM (SELECT state,count(*) AS n FROM control.outbox WHERE workload_id=%(workload)s GROUP BY state) c),'{}') AS command_counts,
            clock_timestamp() AS observed_at""",
            {"attempt": workload["attempt_id"], "workload": workload["id"]},
        ).fetchone()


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
        owner = self.c.execute(
            "SELECT coordinator FROM control.workloads WHERE id=%s AND tenant_id=%s",
            (workload, actor.tenant_id),
        ).fetchone()
        if owner is None or owner["coordinator"] not in {"batch", "user-cpu", "user-training"}:
            raise Problem(
                "CoordinatorMismatch", 409, "일반 command는 추론 예약에 발급할 수 없습니다."
            )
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
          SELECT id FROM control.outbox WHERE EXISTS(SELECT 1 FROM control.workloads w
          WHERE w.id=workload_id AND w.coordinator IN ('batch','user-cpu','user-training')) AND
          ((state='Ready' AND available_at<=clock_timestamp()) OR
          (state='Claimed' AND lease_until<clock_timestamp()))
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

    def defer(self, delivery):
        self.c.execute(
            "UPDATE control.outbox SET state='Ready',lease_until=NULL,error='AwaitingAgentObservation',available_at=clock_timestamp()+interval '250 milliseconds' WHERE id=%s AND lease_epoch=%s AND state='Claimed'",
            (delivery.id, delivery.lease_epoch),
        )

    def reconcile(self):
        # Desired-state recovery for exhausted delivery; never marks the operation successful.
        rows = self.c.execute(
            "UPDATE control.outbox o SET state='Ready',retries=0,available_at=clock_timestamp()+interval '30 seconds' FROM control.workloads w WHERE w.coordinator IN ('batch','user-cpu','user-training') AND o.workload_id=w.id AND o.generation=w.generation AND o.state='DeadLetter' AND o.available_at<clock_timestamp()-interval '5 minutes' RETURNING o.id"
        ).fetchall()
        return len(rows)

    def audit_page(self, actor, project, target, limit, after):
        clauses = ["tenant_id=%s"]
        params = [actor.tenant_id]
        if project is not None:
            clauses.append("project_id=%s")
            params.append(project)
        if target is not None:
            clauses.append("target_id=%s")
            params.append(target)
        if after:
            clauses.append("(created_at,id)>(%s,%s)")
            params.extend(after)
        params.append(limit)
        return self.c.execute(
            "SELECT id,project_id,actor_id,action,target_id,detail,created_at FROM control.audit WHERE "
            + " AND ".join(clauses)
            + " ORDER BY created_at,id LIMIT %s",
            params,
        ).fetchall()
