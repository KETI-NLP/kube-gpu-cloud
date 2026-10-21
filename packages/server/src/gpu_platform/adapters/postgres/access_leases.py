"""DB-clock lease metadata and fail-closed current eligibility projections."""

from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Actor, Problem


class AccessLeases:
    def __init__(self, conn):
        self.c = conn

    def get(self, actor: Actor, lease_id):
        row = self.c.execute(
            "SELECT * FROM control.access_leases WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, lease_id),
        ).fetchone()
        if not row or (not actor.policy_admin and row["principal_id"] != actor.id):
            raise Problem("NotFound", 404, "접근 가능한 lease가 없습니다.")
        return row

    def authority(self, actor: Actor, project_id, principal_id):
        row = self.c.execute(
            "SELECT p.revision AS principal_revision,m.revision AS membership_revision "
            "FROM control.principals p JOIN control.memberships m "
            "ON m.tenant_id=p.tenant_id AND m.principal_id=p.id "
            "WHERE p.tenant_id=%s AND p.id=%s AND m.project_id=%s "
            "AND NOT p.disabled AND m.active",
            (actor.tenant_id, principal_id, project_id),
        ).fetchone()
        if not row:
            raise Problem("PermissionRevoked", 403, "현재 project membership이 필요합니다.")
        return row

    def view(self, row):
        # All callers hold the tenant authority lock. Never persist or cache eligibility.
        current = self.c.execute(
            "SELECT p.disabled,p.revision AS principal_revision,m.active,"
            "m.revision AS membership_revision,a.disabled AS agent_disabled,"
            "a.revision AS agent_revision,a.source_id,a.cluster_uid,a.namespace,s.namespace_uid,"
            "ap.disabled AS approver_disabled,ap.policy_admin AS approver_admin,"
            "ap.revision AS approver_revision,clock_timestamp() AS evaluated_at "
            "FROM control.principals p LEFT JOIN control.agents a ON a.id=%s "
            "LEFT JOIN control.memberships m ON m.tenant_id=p.tenant_id "
            "AND m.principal_id=p.id AND m.project_id=%s "
            "LEFT JOIN control.inventory_scopes s ON s.agent_id=a.id "
            "LEFT JOIN control.principals ap ON ap.id=%s WHERE p.id=%s",
            (row["agent_id"], row["project_id"], row["approved_by"], row["principal_id"]),
        ).fetchone()
        reason = None
        if (
            current["disabled"]
            or not current["active"]
            or any(current[k] != row[k] for k in ("principal_revision", "membership_revision"))
        ):
            reason = "AuthorityChanged"
        elif row.get("serving_group_id") is not None:
            from gpu_platform.adapters.postgres.serving_access_targets import current as target

            try:
                target(self.c, row)
            except Problem:
                reason = "TargetChanged"
        elif current["agent_disabled"] or any(
            current[k] != row[k]
            for k in ("agent_revision", "source_id", "cluster_uid", "namespace", "namespace_uid")
        ):
            reason = "TargetChanged"
        if (
            reason is None
            and row["approved_by"]
            and (
                current["approver_disabled"]
                or not current["approver_admin"]
                or current["approver_revision"] != row["approver_revision"]
            )
        ):
            reason = "ApproverChanged"
        effective = row["state"]
        if effective not in ("Denied", "Revoked"):
            if current["evaluated_at"] >= row["expires_at"]:
                effective, reason = "Expired", "DeadlineReached"
            elif reason:
                effective = "Invalidated"
        return {
            **row,
            "effective_state": effective,
            "eligibility_reason": reason,
            "evaluated_at": current["evaluated_at"],
            "credentials_available": False,
            "provisioning_state": "Unavailable",
        }

    def event(self, row, actor: Actor, kind, reason):
        body = {
            "target_kind": "serving-group" if row.get("serving_group_id") else "agent",
            "serving_group_id": str(row["serving_group_id"])
            if row.get("serving_group_id")
            else None,
            "serving_lws_uid": str(row["serving_lws_uid"]) if row.get("serving_lws_uid") else None,
            "state": row["state"],
            "profile": row["profile"],
            "profile_version": row["profile_version"],
            "revocation_generation": row["revocation_generation"],
            "expires_at": row["expires_at"].isoformat(),
            "approved_by": str(row["approved_by"]) if row["approved_by"] else None,
            "reason": reason,
        }
        self.c.execute(
            "INSERT INTO control.access_lease_events(lease_id,revision,actor_id,kind,body) "
            "VALUES (%s,%s,%s,%s,%s)",
            (row["id"], row["revision"], actor.id, kind, Jsonb(body)),
        )

    def create(self, actor: Actor, scope, agent, authority, values):
        row = self.c.execute(
            "INSERT INTO control.access_leases(id,tenant_id,project_id,principal_id,"
            "agent_id,source_id,cluster_uid,namespace,namespace_uid,principal_revision,"
            "membership_revision,agent_revision,profile,requested_ttl_seconds,expires_at,"
            "max_expires_at,reason) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
            "clock_timestamp()+make_interval(secs=>%s),clock_timestamp()+interval '24 hours',%s) "
            "RETURNING *",
            (
                uuid4(),
                actor.tenant_id,
                agent["project_id"],
                actor.id,
                agent["id"],
                agent["source_id"],
                agent["cluster_uid"],
                agent["namespace"],
                scope["namespace_uid"],
                authority["principal_revision"],
                authority["membership_revision"],
                agent["revision"],
                values["profile"],
                values["ttl_seconds"],
                values["ttl_seconds"],
                values["reason"],
            ),
        ).fetchone()
        self.event(row, actor, "Requested", values["reason"])
        return row

    def create_serving(self, actor, group, authority, values):
        binding = group["binding"]
        row = self.c.execute(
            "INSERT INTO control.access_leases(id,tenant_id,project_id,principal_id,"
            "serving_group_id,serving_lws_uid,cluster_uid,namespace,namespace_uid,"
            "principal_revision,membership_revision,profile,requested_ttl_seconds,"
            "expires_at,max_expires_at,reason) VALUES "
            "(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
            "clock_timestamp()+make_interval(secs=>%s),clock_timestamp()+interval '24 hours',%s) "
            "RETURNING *",
            (
                uuid4(),
                actor.tenant_id,
                group["project_id"],
                actor.id,
                group["id"],
                group["lws_uid"],
                binding["cluster_uid"],
                binding["namespace"],
                binding["namespace_uid"],
                authority["principal_revision"],
                authority["membership_revision"],
                values["profile"],
                values["ttl_seconds"],
                values["ttl_seconds"],
                values["reason"],
            ),
        ).fetchone()
        self.event(row, actor, "Requested", values["reason"])
        return row

    def serving_target(self, actor, values):
        from gpu_platform.adapters.postgres.serving_access_targets import target

        return target(
            self.c,
            actor.tenant_id,
            values["project_id"],
            values["serving_group_id"],
            values["lws_uid"],
        )

    def change(self, row, actor: Actor, action, values):
        state = {
            "approve": "Approved",
            "deny": "Denied",
            "renew": "Requested",
            "revoke": "Revoked",
        }[action]
        approver = actor.id if action == "approve" else None
        approver_revision = None
        if approver:
            approver_revision = self.c.execute(
                "SELECT revision FROM control.principals WHERE id=%s", (approver,)
            ).fetchone()["revision"]
        ttl = values.get("ttl_seconds", row["requested_ttl_seconds"])
        result = self.c.execute(
            "UPDATE control.access_leases SET state=%s,revision=revision+1,"
            "revocation_generation=revocation_generation+%s,approved_by=%s,approver_revision=%s,"
            "requested_ttl_seconds=%s,expires_at=CASE WHEN %s THEN "
            "LEAST(max_expires_at,clock_timestamp()+make_interval(secs=>%s)) ELSE expires_at END "
            "WHERE id=%s AND (%s OR expires_at>clock_timestamp()) RETURNING *",
            (
                state,
                int(action in ("renew", "revoke")),
                approver,
                approver_revision,
                ttl,
                action == "renew",
                ttl,
                row["id"],
                action == "revoke",
            ),
        ).fetchone()
        if result is None:
            raise Problem("AccessLeaseStateConflict", 409, "처리 중 lease 기한이 지났습니다.")
        self.event(result, actor, action.capitalize(), values["reason"])
        return result

    def page(self, actor: Actor, project_id, after, limit):
        rows = self.c.execute(
            "SELECT * FROM control.access_leases WHERE tenant_id=%s AND project_id=%s "
            "AND position>%s AND (%s OR principal_id=%s) ORDER BY position LIMIT %s",
            (actor.tenant_id, project_id, after, actor.policy_admin, actor.id, limit + 1),
        ).fetchall()
        return {
            "items": [self.view(row) for row in rows[:limit]],
            "next_after_position": rows[limit - 1]["position"] if len(rows) > limit else None,
        }

    def events(self, lease_id, after, limit):
        rows = self.c.execute(
            "SELECT revision,actor_id,kind,body,created_at FROM control.access_lease_events "
            "WHERE lease_id=%s AND revision>%s ORDER BY revision LIMIT %s",
            (lease_id, after, limit + 1),
        ).fetchall()
        return {
            "items": rows[:limit],
            "next_after_revision": rows[limit - 1]["revision"] if len(rows) > limit else None,
        }
