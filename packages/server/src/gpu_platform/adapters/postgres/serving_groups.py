"""Dedicated group journal. Create is issued at most once; API deletion never settles usage."""

from datetime import datetime, timedelta
from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.adapters.lws_runtime import manifest
from gpu_platform.domain.models import Problem

DELETE_RETRY_EPOCH_LIMIT = 9


class ServingGroups:
    def __init__(self, conn):
        self.c = conn

    def create(self, deployment, workload, binding, grant, *, execution=None):
        group_id = uuid4()
        start_before = datetime.fromisoformat(grant["start_before"])
        deadline = start_before + timedelta(milliseconds=grant["remaining_ms"])
        if execution is None:
            if deployment["profile"] == "user-lws-v1":
                raise Problem(
                    "UserServingPlacementRequired", 422, "사용자 실행 바인딩이 필요합니다."
                )
            compiled = manifest({"id": group_id, "binding": binding, "deadline": deadline})
        else:
            from gpu_platform_contracts.workload_bindings import PlacementBinding, WorkloadBinding

            from gpu_platform.adapters.user_lws import compile_user_group

            now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
            supplied = PlacementBinding.model_validate(execution["runtime"])
            if not supplied.issued_at <= now < supplied.expires_at:
                raise Problem("UserServingPlacementExpired", 409, "실행 바인딩이 만료되었습니다.")
            runtime = supplied.model_dump(mode="json")
            runtime.update(
                attempt_id=str(workload["attempt_id"]),
                deadline=deadline.isoformat(),
                expires_at=min(supplied.expires_at, deadline).isoformat(),
            )
            runtime = WorkloadBinding.model_validate(runtime).model_dump(mode="json")
            group = {
                "id": group_id,
                "attempt_id": workload["attempt_id"],
                "binding": binding,
                "start_before": start_before,
                "deadline": deadline,
            }
            gateway = execution.get("gateway")
            if gateway is not None:
                from gpu_platform_contracts.serving_gateway import serving_gateway_binding

                gateway = serving_gateway_binding(gateway).model_dump(mode="json")
            compiled = compile_user_group(
                group, execution["draft"], execution["policy"], runtime, now=now, gateway=gateway
            )
            binding = {
                **binding,
                "user_runtime": runtime,
                **({"user_gateway": gateway} if gateway is not None else {}),
            }
        row = self.c.execute(
            """INSERT INTO control.serving_groups(id,deployment_id,tenant_id,project_id,
            workload_id,attempt_id,binding,compiled_manifest,start_before,deadline)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                group_id,
                deployment["id"],
                deployment["tenant_id"],
                deployment["project_id"],
                workload["id"],
                workload["attempt_id"],
                Jsonb(binding),
                Jsonb(compiled),
                grant["start_before"],
                deadline,
            ),
        ).fetchone()
        self.command(row["id"], "Create")
        self.transition(row, "Pending", "ExecutionPending")
        self.event(
            row["id"], "Prepared", {"workload_id": str(workload["id"]), "dispatch_enabled": False}
        )
        return row

    def get(self, tenant, deployment, lock=False):
        row = self.c.execute(
            "SELECT * FROM control.serving_groups WHERE tenant_id=%s AND deployment_id=%s"
            + (" FOR UPDATE" if lock else ""),
            (tenant, deployment),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "추론 실행 그룹이 없습니다.")
        return row

    def by_id(self, group_id):
        return self.c.execute(
            "SELECT * FROM control.serving_groups WHERE id=%s", (group_id,)
        ).fetchone()

    def candidates(self, limit=50, after=None):
        return self.c.execute(
            """SELECT g.*,w.submitter_id FROM control.serving_groups g
            JOIN control.workloads w ON w.id=g.workload_id
            WHERE g.state NOT IN ('Stopped','ApiAbsent','Settled')
            AND (%s::timestamptz IS NULL OR (g.created_at,g.id)>(%s,%s::uuid))
            ORDER BY g.created_at,g.id LIMIT %s""",
            (
                after[0] if after else None,
                after[0] if after else None,
                after[1] if after else None,
                limit,
            ),
        ).fetchall()

    def command(self, group_id, action):
        self.c.execute(
            "INSERT INTO control.serving_commands(id,group_id,action) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
            (uuid4(), group_id, action),
        )

    def next_command(self, group_id):
        return self.c.execute(
            "SELECT * FROM control.serving_commands WHERE group_id=%s AND state='Ready' ORDER BY action DESC LIMIT 1",
            (group_id,),
        ).fetchone()

    def unknown_create(self, group_id):
        return self.c.execute(
            "SELECT * FROM control.serving_commands WHERE group_id=%s AND action='Create' AND state='Unknown' FOR UPDATE",
            (group_id,),
        ).fetchone()

    def issue(self, command):
        return self.c.execute(
            """UPDATE control.serving_commands SET state='Issued',lease_epoch=lease_epoch+1,
            lease_until=clock_timestamp()+interval '30 seconds' WHERE id=%s AND state='Ready' RETURNING *""",
            (command["id"],),
        ).fetchone()

    def issued(self, group_id):
        return self.c.execute(
            "SELECT EXISTS(SELECT 1 FROM control.serving_commands WHERE group_id=%s AND action='Create' AND state IN ('Issued','Done','Unknown')) AS ok",
            (group_id,),
        ).fetchone()["ok"]

    def expired_command(self, group_id, now):
        return self.c.execute(
            "SELECT * FROM control.serving_commands WHERE group_id=%s AND state='Issued' AND lease_until<=%s LIMIT 1",
            (group_id, now),
        ).fetchone()

    def retry_delete(self, group_id, now):
        return (
            self.c.execute(
                """UPDATE control.serving_commands SET state='Ready',lease_epoch=lease_epoch+1
            WHERE group_id=%s AND action='Delete' AND state='Unknown'
            AND lease_epoch<%s AND lease_until<=%s RETURNING id""",
                (group_id, DELETE_RETRY_EPOCH_LIMIT, now),
            ).fetchone()
            is not None
        )

    def exhausted_delete(self, group_id, now):
        return self.c.execute(
            """SELECT * FROM control.serving_commands
            WHERE group_id=%s AND action='Delete' AND state='Unknown'
            AND lease_epoch>=%s AND lease_until<=%s""",
            (group_id, DELETE_RETRY_EPOCH_LIMIT, now),
        ).fetchone()

    def complete(self, command, state):
        return (
            self.c.execute(
                """UPDATE control.serving_commands SET state=%s WHERE id=%s AND group_id=%s
            AND lease_epoch=%s AND action=%s AND state IN ('Issued','Unknown') RETURNING id""",
                (
                    state,
                    command["id"],
                    command["group_id"],
                    command["lease_epoch"],
                    command["action"],
                ),
            ).fetchone()
            is not None
        )

    def cancel_ready(self, group_id):
        self.c.execute(
            "UPDATE control.serving_commands SET state='Cancelled',lease_epoch=lease_epoch+1 WHERE group_id=%s AND state='Ready'",
            (group_id,),
        )

    def bind_uid(self, group, uid):
        if group["lws_uid"] is not None and str(group["lws_uid"]) != str(uid):
            raise Problem("ServingUidChanged", 409, "실행 객체 UID가 변경되었습니다.")
        self.c.execute(
            "UPDATE control.serving_groups SET lws_uid=%s WHERE id=%s", (uid, group["id"])
        )

    def transition(self, group, state, deployment_state):
        self.c.execute(
            "UPDATE control.serving_groups SET state=%s WHERE id=%s", (state, group["id"])
        )
        self.c.execute(
            """UPDATE control.serving_deployments SET state=%s,revision=revision+1,
            stopped_at=CASE WHEN %s='Stopped' THEN clock_timestamp() ELSE NULL END
            WHERE id=%s AND state<>%s""",
            (deployment_state, deployment_state, group["deployment_id"], deployment_state),
        )

    def event(self, group_id, kind, body):
        self.c.execute(
            "INSERT INTO control.serving_group_events(group_id,kind,body) VALUES (%s,%s,%s)",
            (group_id, kind, Jsonb(body)),
        )

    def events(self, group_id, after, limit):
        return self.c.execute(
            "SELECT * FROM control.serving_group_events WHERE group_id=%s AND position>%s ORDER BY position LIMIT %s",
            (group_id, after, limit),
        ).fetchall()

    def last_observation(self, group_id):
        row = self.c.execute(
            "SELECT body FROM control.serving_group_events WHERE group_id=%s AND kind='UidGraphObserved' AND jsonb_array_length(body->'pod_uids')>=2 ORDER BY position DESC LIMIT 1",
            (group_id,),
        ).fetchone()
        return row["body"] if row else None

    def unissued(self, group):
        return self.c.execute(
            """SELECT EXISTS(SELECT 1 FROM control.serving_groups g
            JOIN control.workloads w ON w.id=g.workload_id JOIN control.attempts a ON a.id=g.attempt_id
            JOIN control.reservations r ON r.attempt_id=a.id JOIN control.credit_holds h ON h.attempt_id=a.id
            WHERE g.id=%s AND g.state='Pending' AND g.lws_uid IS NULL AND w.coordinator='serving-lws'
            AND w.desired='Run' AND w.generation=1 AND a.phase='Preparing' AND a.agent_id IS NULL
            AND a.health='Healthy' AND a.release_state='Held' AND r.state='Held' AND h.state='Held'
            AND NOT EXISTS(SELECT 1 FROM control.serving_commands c WHERE c.group_id=g.id AND c.state<>'Ready')
            AND NOT EXISTS(SELECT 1 FROM control.usage_intervals i WHERE i.attempt_id=a.id)
            AND NOT EXISTS(SELECT 1 FROM control.ledger l WHERE l.attempt_id=a.id)
            AND NOT EXISTS(SELECT 1 FROM control.outbox o WHERE o.workload_id=w.id)
            AND NOT control.reservation_has_fake_execution(a.id)) AS ok""",
            (group["id"],),
        ).fetchone()["ok"]
