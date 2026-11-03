"""Incident intake in the existing immutable group journal; no accounting writes."""

from gpu_platform_contracts.serving_incidents import EVENT

from gpu_platform.domain.models import Problem


class ServingIncidents:
    def __init__(self, conn):
        self.c = conn

    def latest(self, group_id):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=%s ORDER BY position DESC LIMIT 1""",
            (group_id, EVENT),
        ).fetchone()

    def snapshot(self, group):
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
            WHERE group_id=%s AND kind<>%s""",
            (group["id"], EVENT),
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
        return dict(
            reservation={k: reservation[k] for k in ("id", "state", "gpu", "cpu", "memory")},
            credit_hold=hold,
            buckets=buckets,
            commands=commands,
            group_event_head=head,
            evidence_counts=evidence,
        )
