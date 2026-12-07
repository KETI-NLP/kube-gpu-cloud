"""Durable execution-scope plan, object ownership and worker command journal."""

from datetime import datetime
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem

# One predicate for gateway/explicit cleanup AND automatic expiry. An ApiAbsent
# or Unknown group is still active unless its ORIGINAL incident was formally
# disposed through schema068's atomic journal/accounting guard. This only
# classifies central scope use; it grants no device, fence or launch authority.
_ACTIVE_GROUP_SQL = """(
 EXISTS(SELECT 1 FROM control.serving_invocation_slots slot WHERE slot.group_id=g.id)
 OR (g.state NOT IN ('Stopped','Settled') AND NOT EXISTS(
  SELECT 1 FROM control.serving_group_events r
  JOIN control.serving_group_events i ON i.group_id=r.group_id
   AND i.kind='LostEvidenceIncidentRequested'
   AND i.body->>'id'=r.body->>'incident_id'
   AND i.body->'target'->>'group_id'=g.id::text
   AND i.body->'target'->>'attempt_id'=g.attempt_id::text
  JOIN control.reservations reservation ON reservation.attempt_id=g.attempt_id
   AND reservation.id::text=r.body->'target'->'reservation'->>'id'
   AND reservation.state='Released'
  JOIN control.credit_holds hold ON hold.attempt_id=g.attempt_id
   AND hold.id::text=r.body->'target'->'credit_hold'->>'id'
   AND hold.state='Released'
  WHERE r.group_id=g.id AND r.kind='LostEvidenceIncidentResolved'
   AND r.body->>'profile'='incident-operator-disposition/v1'
   AND r.body->>'policy'='operator-borne-unmeasured-usage/v1'
   AND r.body->'target'->>'group_id'=g.id::text
   AND r.body->'target'->>'attempt_id'=g.attempt_id::text
   AND r.body->'original_attempt_permanently_retired'='true'::jsonb
 ))
)"""


class ServingScopes:
    def __init__(self, conn):
        self.c = conn

    def lock(self, scope_id):
        self.c.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended('serving-scope:'||%s,0))",
            (str(scope_id),),
        )

    def approval(self, row):
        """Overlay the latest explicit approval; original SQL056 fields stay immutable.

        A renewal is append-only in the existing scope journal. It does not
        alter a group binding/grant, expiry, retirement or financial state.
        """
        if row is None:
            return None
        event = self.c.execute(
            """SELECT body FROM control.user_serving_scope_events
            WHERE scope_id=%s AND kind='ApprovalRenewed' ORDER BY position DESC LIMIT 1""",
            (row["id"],),
        ).fetchone()
        if event is None:
            return row
        body = event["body"]
        try:
            expiry = datetime.fromisoformat(body["expires_at"])
            if (
                body["contract"] != "serving-scope-approval/v1"
                or body["plan_sha256"] != row["plan_sha256"]
                or body["scope_id"] != str(row["id"])
                or type(body["revision"]) is not int
                or not 1 < body["revision"] <= row["revision"]
                or type(body["approver_revision"]) is not int
                or body["approver_revision"] < 1
                or expiry.tzinfo is None
            ):
                raise ValueError
            return {
                **row,
                "approved_by": UUID(body["approved_by"]),
                "approver_revision": body["approver_revision"],
                "expires_at": expiry,
            }
        except (KeyError, TypeError, ValueError):
            raise Problem(
                "ServingScopeApprovalInvalid", 409, "현재 범위 승인 이력을 확인하세요."
            ) from None

    def renew_approval(self, row, actor, expires_at, reason):
        principal = self.c.execute(
            "SELECT revision FROM control.principals WHERE id=%s AND tenant_id=%s AND policy_admin AND NOT disabled",
            (actor.id, actor.tenant_id),
        ).fetchone()
        if principal is None:
            raise Problem("PermissionRevoked", 403, "현재 관리자 승인이 필요합니다.")
        updated = self.c.execute(
            """UPDATE control.user_serving_scopes SET revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s AND revision=%s RETURNING *""",
            (row["id"], row["revision"]),
        ).fetchone()
        if updated is None:
            raise Problem("RevisionMismatch", 412, "실행 범위 revision이 변경되었습니다.")
        self.event(
            row["id"],
            "ApprovalRenewed",
            dict(
                contract="serving-scope-approval/v1",
                scope_id=str(row["id"]),
                plan_sha256=row["plan_sha256"],
                revision=updated["revision"],
                approved_by=str(actor.id),
                approver_revision=principal["revision"],
                expires_at=expires_at.isoformat(),
                previous_approved_by=str(row["approved_by"]),
                previous_approver_revision=row["approver_revision"],
                previous_expires_at=row["expires_at"].isoformat(),
                reason=reason,
            ),
        )
        return self.approval(updated)

    def insert(self, actor, project, scope_id, plan, plan_sha, owner, expires_at, objects):
        row = self.c.execute(
            """INSERT INTO control.user_serving_scopes
            (id,tenant_id,project_id,revision,state,plan,plan_sha256,ownership_token,
             cluster_uid,namespace,queue,approved_by,approver_revision,expires_at)
            SELECT %s,%s,%s,1,'Planned',%s,%s,%s,%s,%s,%s,%s,revision,%s
            FROM control.principals WHERE id=%s RETURNING *""",
            (
                scope_id,
                actor.tenant_id,
                project,
                Jsonb(plan),
                plan_sha,
                owner,
                plan["cluster_uid"],
                plan["namespace"],
                plan["queue"],
                actor.id,
                expires_at,
                actor.id,
            ),
        ).fetchone()
        for item in objects:
            self.c.execute(
                """INSERT INTO control.user_serving_scope_objects
                (scope_id,logical_key,ordinal,api_version,kind,name,collection_path,
                 object_path,desired_body,desired_sha256,state)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Planned')""",
                (
                    scope_id,
                    item["logical_key"],
                    item["ordinal"],
                    item["api_version"],
                    item["kind"],
                    item["name"],
                    item["collection_path"],
                    item["object_path"],
                    Jsonb(item["desired_body"]),
                    item["desired_sha256"],
                ),
            )
        self.event(scope_id, "Planned", {"plan_sha256": plan_sha, "objects": len(objects)})
        return row

    def get(self, tenant, project, scope_id, *, lock=False):
        row = self.c.execute(
            """SELECT * FROM control.user_serving_scopes
            WHERE tenant_id=%s AND project_id=%s AND id=%s"""
            + (" FOR UPDATE" if lock else ""),
            (tenant, project, scope_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "현재 프로젝트의 실행 범위가 없습니다.")
        return self.approval(row)

    def any(self, scope_id, *, lock=False):
        return self.approval(
            self.c.execute(
                "SELECT * FROM control.user_serving_scopes WHERE id=%s"
                + (" FOR UPDATE" if lock else ""),
                (scope_id,),
            ).fetchone()
        )

    def objects(self, scope_id, *, reverse=False):
        return self.c.execute(
            "SELECT * FROM control.user_serving_scope_objects WHERE scope_id=%s ORDER BY ordinal "
            + ("DESC" if reverse else "ASC"),
            (scope_id,),
        ).fetchall()

    def listing(self, tenant, project, after, limit):
        rows = self.c.execute(
            """SELECT * FROM control.user_serving_scopes WHERE tenant_id=%s AND project_id=%s
            AND (%s::uuid IS NULL OR id>%s) ORDER BY id LIMIT %s""",
            (tenant, project, after, after, limit),
        ).fetchall()
        return [self.approval(row) for row in rows]

    def events(self, scope_id, after, limit):
        return self.c.execute(
            """SELECT * FROM control.user_serving_scope_events WHERE scope_id=%s
            AND position>%s ORDER BY position LIMIT %s""",
            (scope_id, after, limit),
        ).fetchall()

    def event(self, scope_id, kind, body, *, command=None, logical_key=None):
        self.c.execute(
            """INSERT INTO control.user_serving_scope_events
            (scope_id,command_id,logical_key,kind,body) VALUES (%s,%s,%s,%s,%s)""",
            (scope_id, command, logical_key, kind, Jsonb(body)),
        )

    def current_approver(self, row):
        return self.c.execute(
            """SELECT EXISTS(SELECT 1 FROM control.principals WHERE id=%s AND tenant_id=%s
            AND policy_admin AND NOT disabled AND revision=%s) AS ok""",
            (row["approved_by"], row["tenant_id"], row["approver_revision"]),
        ).fetchone()["ok"]

    def active_group(self, row):
        return self.c.execute(
            f"""SELECT EXISTS(SELECT 1 FROM control.serving_groups g
            WHERE g.tenant_id=%s AND g.project_id=%s
            AND g.binding->'user_runtime'->>'cluster_uid'=%s
            AND g.binding->'user_runtime'->'namespace'->>'name'=%s
            AND {_ACTIVE_GROUP_SQL}) AS ok""",
            (row["tenant_id"], row["project_id"], str(row["cluster_uid"]), row["namespace"]),
        ).fetchone()["ok"]

    def enqueue(self, row, actor, action, reason):
        command = self.c.execute(
            """INSERT INTO control.user_serving_scope_commands
            (id,scope_id,goal,action,requested_by,reason) VALUES (%s,%s,%s,%s,%s,%s)
            RETURNING *""",
            (uuid4(), row["id"], action, action, actor.id, reason),
        ).fetchone()
        state = "Applying" if action == "Apply" else "Deleting"
        updated = self.c.execute(
            """UPDATE control.user_serving_scopes SET state=%s,revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s AND revision=%s RETURNING *""",
            (state, row["id"], row["revision"]),
        ).fetchone()
        if updated is None:
            raise Problem("RevisionMismatch", 412, "실행 범위 revision이 변경되었습니다.")
        self.event(
            row["id"],
            action + "Requested",
            {"revision": updated["revision"], "reason": reason},
            command=command["id"],
        )
        return self.approval(updated), command

    def enqueue_reconcile(self, row, actor, reason):
        goal = "Delete" if row["state"] == "Deleting" else "Apply"
        if row["state"] in {"Failed", "Unknown"}:
            requested = self.c.execute(
                """SELECT kind FROM control.user_serving_scope_events WHERE scope_id=%s
                AND kind IN ('ApplyRequested','DeleteRequested') ORDER BY position DESC LIMIT 1""",
                (row["id"],),
            ).fetchone()
            if requested and requested["kind"] == "DeleteRequested":
                if self.active_group(row):
                    raise Problem(
                        "ServingScopeInUse", 409, "실행 범위를 사용 중인 그룹이 있습니다."
                    )
                goal = "Delete"
        command = self.c.execute(
            """INSERT INTO control.user_serving_scope_commands
            (id,scope_id,goal,action,requested_by,reason) VALUES (%s,%s,%s,'Reconcile',%s,%s)
            RETURNING *""",
            (uuid4(), row["id"], goal, actor.id, reason),
        ).fetchone()
        updated = self.c.execute(
            """UPDATE control.user_serving_scopes SET state='Unknown',revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s AND revision=%s RETURNING *""",
            (row["id"], row["revision"]),
        ).fetchone()
        if updated is None:
            raise Problem("RevisionMismatch", 412, "실행 범위 revision이 변경되었습니다.")
        self.event(
            row["id"],
            "ReconcileRequested",
            {"goal": goal, "reason": reason},
            command=command["id"],
        )
        return self.approval(updated), command

    def command(self, scope_id, command_id):
        row = self.c.execute(
            "SELECT * FROM control.user_serving_scope_commands WHERE scope_id=%s AND id=%s",
            (scope_id, command_id),
        ).fetchone()
        if row is None:
            raise Problem("ServingScopeCommandMissing", 404, "실행 범위 command가 없습니다.")
        return row

    def active_commands(self, scope_id):
        return self.c.execute(
            """SELECT * FROM control.user_serving_scope_commands
            WHERE scope_id=%s AND state IN ('Ready','Claimed') ORDER BY created_at,id""",
            (scope_id,),
        ).fetchall()

    def superseding_command(self, scope_id, command):
        return self.c.execute(
            """SELECT EXISTS(SELECT 1 FROM control.user_serving_scope_commands
            WHERE scope_id=%s AND id<>%s AND created_at>=%s) AS found""",
            (scope_id, command["id"], command["created_at"]),
        ).fetchone()["found"]

    def access_successor_conflict(self, scope_id, command):
        """Read access may follow explicit reconciliation, never a new creation/deletion.

        Keep failed read history, but require a later completed full reconciliation.
        This does not claim, revive, complete or otherwise change any command.
        """
        return self.c.execute(
            """WITH successors AS (
              SELECT * FROM control.user_serving_scope_commands
              WHERE scope_id=%s AND id<>%s AND created_at>=%s
            ) SELECT EXISTS(SELECT 1 FROM successors
              WHERE goal<>'Apply' OR action<>'Reconcile' OR automatic
              OR state NOT IN ('Done','Failed'))
            OR COALESCE((SELECT state<>'Done' FROM successors
              ORDER BY created_at DESC,id DESC LIMIT 1),false) AS found""",
            (scope_id, command["id"], command["created_at"]),
        ).fetchone()["found"]

    def event_head(self, scope_id):
        return self.c.execute(
            "SELECT COALESCE(max(position),0) AS position FROM control.user_serving_scope_events WHERE scope_id=%s",
            (scope_id,),
        ).fetchone()["position"]

    def claim(self, scope_id=None, command_id=None):
        command = self.c.execute(
            """SELECT * FROM control.user_serving_scope_commands
            WHERE (%s::uuid IS NULL OR scope_id=%s)
            AND (%s::uuid IS NULL OR id=%s)
            AND (state='Ready' OR (state='Claimed' AND lease_until<=clock_timestamp()))
            ORDER BY created_at,id FOR UPDATE SKIP LOCKED LIMIT 1""",
            (scope_id, scope_id, command_id, command_id),
        ).fetchone()
        if command is None:
            return None
        recovered = command["state"] == "Claimed"
        if recovered:
            self.c.execute(
                """UPDATE control.user_serving_scope_objects SET state='Unknown',
                uncertain_reason='WorkerLeaseExpired',updated_at=clock_timestamp()
                WHERE scope_id=%s AND state IN ('Applying','Deleting')""",
                (command["scope_id"],),
            )
            self.c.execute(
                """UPDATE control.user_serving_scopes SET state='Unknown',
                revision=revision+1,updated_at=clock_timestamp() WHERE id=%s""",
                (command["scope_id"],),
            )
        command = self.c.execute(
            """UPDATE control.user_serving_scope_commands SET state='Claimed',
            action=CASE WHEN %s THEN 'Reconcile' ELSE action END,
            lease_epoch=lease_epoch+1,lease_until=clock_timestamp()+interval '30 seconds',
            updated_at=clock_timestamp() WHERE id=%s RETURNING *""",
            (recovered, command["id"]),
        ).fetchone()
        if recovered:
            self.event(
                command["scope_id"],
                "WorkerLeaseRecovered",
                {"goal": command["goal"], "lease_epoch": command["lease_epoch"]},
                command=command["id"],
            )
        return command

    def expire_one(self, scope_id=None):
        row = self.c.execute(
            f"""SELECT s.* FROM control.user_serving_scopes s
            LEFT JOIN LATERAL (SELECT body FROM control.user_serving_scope_events
              WHERE scope_id=s.id AND kind='ApprovalRenewed' ORDER BY position DESC LIMIT 1) a ON true
            WHERE coalesce((a.body->>'expires_at')::timestamptz,s.expires_at)<=clock_timestamp()
            AND (%s::uuid IS NULL OR s.id=%s)
            AND s.state NOT IN ('Deleting','Absent')
            AND NOT EXISTS(SELECT 1 FROM control.user_serving_scope_commands c
              WHERE c.scope_id=s.id AND c.state IN ('Ready','Claimed'))
            AND NOT EXISTS(SELECT 1 FROM control.user_serving_scope_commands c
              WHERE c.scope_id=s.id AND c.automatic AND c.goal='Delete')
            AND NOT EXISTS(SELECT 1 FROM control.serving_groups g
              WHERE g.tenant_id=s.tenant_id AND g.project_id=s.project_id
              AND g.binding->'user_runtime'->>'cluster_uid'=s.cluster_uid::text
              AND g.binding->'user_runtime'->'namespace'->>'name'=s.namespace
              AND {_ACTIVE_GROUP_SQL})
            ORDER BY s.expires_at,s.id FOR UPDATE OF s SKIP LOCKED LIMIT 1""",
            (scope_id, scope_id),
        ).fetchone()
        if row is None:
            return None
        # A concurrent renewal may commit while SELECT waits for the row.
        # Read the journal again AFTER that lock, not the earlier statement snapshot.
        row = self.approval(row)
        now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        if row["expires_at"] > now:
            return None
        command = self.c.execute(
            """INSERT INTO control.user_serving_scope_commands
            (id,scope_id,goal,action,requested_by,automatic,reason)
            VALUES (%s,%s,'Delete','Delete',%s,true,'scope TTL expired') RETURNING *""",
            (uuid4(), row["id"], row["approved_by"]),
        ).fetchone()
        updated = self.c.execute(
            """UPDATE control.user_serving_scopes SET state='Deleting',revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s RETURNING *""",
            (row["id"],),
        ).fetchone()
        self.event(
            row["id"],
            "ExpiredCleanupRequested",
            {"revision": updated["revision"], "expires_at": row["expires_at"].isoformat()},
            command=command["id"],
        )
        return command

    def command_ready(self, command, action, cursor):
        return self.c.execute(
            """UPDATE control.user_serving_scope_commands SET state='Ready',action=%s,cursor=%s,
            uncertain_attempts=0,lease_until=NULL,updated_at=clock_timestamp()
            WHERE id=%s AND state='Claimed'
            AND lease_epoch=%s RETURNING *""",
            (action, cursor, command["id"], command["lease_epoch"]),
        ).fetchone()

    def command_uncertain(self, command):
        return self.c.execute(
            """UPDATE control.user_serving_scope_commands SET
            state=CASE WHEN uncertain_attempts+1>=9 THEN 'Failed' ELSE 'Ready' END,
            action='Reconcile',uncertain_attempts=uncertain_attempts+1,lease_until=NULL,
            updated_at=clock_timestamp() WHERE id=%s AND state='Claimed' AND lease_epoch=%s
            RETURNING *""",
            (command["id"], command["lease_epoch"]),
        ).fetchone()

    def command_done(self, command):
        return self.c.execute(
            """UPDATE control.user_serving_scope_commands SET state='Done',lease_until=NULL,
            updated_at=clock_timestamp() WHERE id=%s AND state='Claimed' AND lease_epoch=%s
            RETURNING *""",
            (command["id"], command["lease_epoch"]),
        ).fetchone()

    def command_failed(self, command):
        return self.c.execute(
            """UPDATE control.user_serving_scope_commands SET state='Failed',lease_until=NULL,
            updated_at=clock_timestamp() WHERE id=%s AND state='Claimed' AND lease_epoch=%s
            RETURNING *""",
            (command["id"], command["lease_epoch"]),
        ).fetchone()

    def object_begin(self, command, obj, state):
        self.require_claimed(command)
        attempts = ",create_attempts=create_attempts+1" if state == "Applying" else ""
        return self.c.execute(
            f"""UPDATE control.user_serving_scope_objects SET state=%s{attempts},
            uncertain_reason=NULL,error_code=NULL,updated_at=clock_timestamp()
            WHERE scope_id=%s AND logical_key=%s RETURNING *""",
            (state, command["scope_id"], obj["logical_key"]),
        ).fetchone()

    def object_ready(self, command, obj, uid, recovered=False):
        self.require_claimed(command)
        row = self.c.execute(
            """UPDATE control.user_serving_scope_objects SET state='Ready',observed_uid=%s,
            uncertain_reason=NULL,error_code=NULL,updated_at=clock_timestamp()
            WHERE scope_id=%s AND logical_key=%s
            AND (observed_uid IS NULL OR observed_uid=%s) RETURNING *""",
            (uid, command["scope_id"], obj["logical_key"], uid),
        ).fetchone()
        if row is None:
            raise Problem("ServingScopeUidChanged", 409, "실행 범위 객체 UID가 변경되었습니다.")
        self.event(
            command["scope_id"],
            "ObjectRecovered" if recovered else "ObjectCreated",
            {"uid": str(uid), "desired_sha256": obj["desired_sha256"]},
            command=command["id"],
            logical_key=obj["logical_key"],
        )
        return row

    def object_absent(self, command, obj):
        self.require_claimed(command)
        row = self.c.execute(
            """UPDATE control.user_serving_scope_objects SET state='Absent',
            uncertain_reason=NULL,error_code=NULL,updated_at=clock_timestamp()
            WHERE scope_id=%s AND logical_key=%s RETURNING *""",
            (command["scope_id"], obj["logical_key"]),
        ).fetchone()
        self.event(
            command["scope_id"],
            "ObjectAbsent",
            {"uid": str(obj["observed_uid"]) if obj["observed_uid"] else None},
            command=command["id"],
            logical_key=obj["logical_key"],
        )
        return row

    def object_unknown(self, command, obj, reason):
        self.require_claimed(command)
        self.c.execute(
            """UPDATE control.user_serving_scope_objects SET state='Unknown',
            uncertain_reason=%s,updated_at=clock_timestamp()
            WHERE scope_id=%s AND logical_key=%s""",
            (reason, command["scope_id"], obj["logical_key"]),
        )
        self.c.execute(
            """UPDATE control.user_serving_scopes SET state='Unknown',revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s""",
            (command["scope_id"],),
        )
        self.event(
            command["scope_id"],
            "ObjectUnknown",
            {"reason": reason},
            command=command["id"],
            logical_key=obj["logical_key"],
        )

    def object_failed(self, command, obj, code):
        self.require_claimed(command)
        self.c.execute(
            """UPDATE control.user_serving_scope_objects SET state='Failed',error_code=%s,
            updated_at=clock_timestamp() WHERE scope_id=%s AND logical_key=%s""",
            (code, command["scope_id"], obj["logical_key"]),
        )
        self.c.execute(
            """UPDATE control.user_serving_scopes SET state='Failed',revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s""",
            (command["scope_id"],),
        )
        self.event(
            command["scope_id"],
            "ObjectFailed",
            {"error_code": code},
            command=command["id"],
            logical_key=obj["logical_key"],
        )

    def integrity_failed(self, command, code):
        self.require_claimed(command)
        self.c.execute(
            """UPDATE control.user_serving_scopes SET state='Failed',revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s""",
            (command["scope_id"],),
        )
        self.command_failed(command)
        self.event(
            command["scope_id"],
            "PlanIntegrityFailed",
            {"error_code": code},
            command=command["id"],
        )

    def finish(self, command, state):
        self.require_claimed(command)
        row = self.c.execute(
            """UPDATE control.user_serving_scopes SET state=%s,revision=revision+1,
            updated_at=clock_timestamp() WHERE id=%s RETURNING *""",
            (state, command["scope_id"]),
        ).fetchone()
        self.command_done(command)
        self.event(
            command["scope_id"],
            state,
            {"revision": row["revision"]},
            command=command["id"],
        )
        return row

    def require_claimed(self, command):
        row = self.c.execute(
            """SELECT id FROM control.user_serving_scope_commands
            WHERE id=%s AND state='Claimed' AND lease_epoch=%s
            AND lease_until>clock_timestamp() FOR UPDATE""",
            (command["id"], command["lease_epoch"]),
        ).fetchone()
        if row is None:
            raise Problem(
                "ServingScopeWorkerLeaseLost",
                409,
                "실행 범위 worker lease가 더 이상 현재가 아닙니다.",
            )
