"""Incident intake in the existing immutable group journal; no accounting writes."""

from gpu_platform_contracts.serving_incidents import EVENT, REPLAN_EVENT
from gpu_platform_evidence import incident_maintenance as maintenance
from gpu_platform_evidence import incident_reboot as reboot

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_incident_scope import registered_scope


class ServingIncidents:
    def __init__(self, conn):
        self.c = conn

    def latest(self, group_id):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind IN (%s,%s) ORDER BY position DESC LIMIT 1""",
            (group_id, EVENT, REPLAN_EVENT),
        ).fetchone()

    def maintenance(self, group_id):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=ANY(%s) ORDER BY position DESC LIMIT 1""",
            (group_id, list(maintenance.EVENTS)),
        ).fetchone()

    def release_key(self, source_id):
        return self.c.execute(
            "SELECT body FROM control.release_authority_sources WHERE id=%s FOR SHARE",
            (source_id,),
        ).fetchone()["body"]["registration"]["public_key"]

    def reboot(self, group_id, node_uid):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=%s AND body->>'node_uid'=%s
            ORDER BY position DESC LIMIT 1""",
            (group_id, reboot.CONSUMED, str(node_uid)),
        ).fetchone()

    def now(self):
        return self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]

    def reboot_revoked(self, group_id, command_id):
        return (
            self.c.execute(
                """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=%s AND body->>'command_id'=%s LIMIT 1""",
                (group_id, reboot.REVOKED, str(command_id)),
            ).fetchone()
            is not None
        )

    def contributors(self, group_id):
        rows = self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=ANY(%s)""",
            (group_id, [EVENT, REPLAN_EVENT, *maintenance.EVENTS, *reboot.EVENTS]),
        ).fetchall()
        return {
            row["body"][name]
            for row in rows
            for name in (
                "requester_id",
                "replan_actor_id",
                "creator_id",
                "observer_id",
                "reviewer_id",
                "actor_id",
            )
            if name in row["body"]
        }

    def snapshot(self, group, *, lock_sources=True):
        attempt = group["attempt_id"]
        reservation = self.c.execute(
            "SELECT * FROM control.reservations WHERE attempt_id=%s", (attempt,)
        ).fetchone()
        hold = self.c.execute(
            """SELECT id,state,initial_microcredits,unconsumed_microcredits,
            provisional_microcredits,finalized_microcredits,binding_revision,
            budget_snapshot,valid_until FROM control.credit_holds WHERE attempt_id=%s""",
            (attempt,),
        ).fetchone()
        if reservation is None or hold is None:
            raise Problem(
                "ServingIncidentExposureMissing", 409, "원래 예약과 Credit 보류가 필요합니다."
            )
        buckets = self.c.execute(
            """SELECT b.bucket_id,q.scope_type FROM control.reservation_buckets b
            JOIN control.quota_buckets q ON q.id=b.bucket_id
            WHERE b.reservation_id=%s ORDER BY b.bucket_id""",
            (reservation["id"],),
        ).fetchall()
        commands = self.c.execute(
            """SELECT id,action,state,lease_epoch FROM control.serving_commands
            WHERE group_id=%s ORDER BY action,id""",
            (group["id"],),
        ).fetchall()
        # Intake events do not invalidate their own captured snapshot. Actual
        # runtime events, reports and decisions remain part of the current cut.
        head = self.c.execute(
            """SELECT coalesce(max(position),0) AS position FROM control.serving_group_events
            WHERE group_id=%s AND NOT(kind=ANY(%s))""",
            (group["id"], [EVENT, REPLAN_EVENT, *maintenance.EVENTS, *reboot.EVENTS]),
        ).fetchone()["position"]
        evidence = {}
        for name in (
            "runtime_operating_pins",
            "runtime_operating_returns",
            "serving_usage_reports",
            "serving_settlements",
        ):
            evidence[name] = self.c.execute(
                f"SELECT count(*) AS count FROM control.{name} WHERE group_id=%s",
                (group["id"],),
            ).fetchone()["count"]
        rows = {}
        nodes = [str(node["uid"]) for node in group["binding"]["user_runtime"]["nodes"]]
        if lock_sources:
            # Existing source register() exclusive advisory locks also cover
            # new IDs. Row locks alone cannot exclude a phantom second source.
            for lock in (681954059, 681954060):
                self.c.execute("SELECT pg_advisory_xact_lock_shared(%s)", (lock,))
        for kind in ("allocation", "release"):
            rows[kind] = self.c.execute(
                f"""SELECT id,epoch,revision,revoked,body,tenant_id,project_id
                FROM control.{kind}_authority_sources
                WHERE tenant_id=%s AND project_id=%s
                AND body->'registration'->'scope'->>'node_uid'=ANY(%s)
                ORDER BY id LIMIT 65"""
                + (" FOR SHARE" if lock_sources else ""),
                (group["tenant_id"], group["project_id"], nodes),
            ).fetchall()
            if len(rows[kind]) > 64:
                raise Problem(
                    "ServingIncidentSourceLimit", 409, "현재 source 대상 상한을 초과했습니다."
                )
        return dict(
            reservation={k: reservation[k] for k in ("id", "state", "gpu", "cpu", "memory")},
            credit_hold=hold,
            buckets=buckets,
            commands=commands,
            group_event_head=head,
            evidence_counts=evidence,
            registered_device_scope=registered_scope(group, rows, reservation["gpu"]),
        )
