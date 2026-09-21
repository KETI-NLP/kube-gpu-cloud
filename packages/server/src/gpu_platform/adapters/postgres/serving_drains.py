"""Drain and health observations survive worker/API restarts."""

from datetime import timedelta

from gpu_platform.domain.models import Problem


class ServingDrains:
    def __init__(self, conn):
        self.c = conn

    def get(self, group_id):
        return self.c.execute(
            "SELECT * FROM control.user_serving_drains WHERE group_id=%s", (group_id,)
        ).fetchone()

    def create(self, actor, group, deployment, body, now):
        return self.c.execute(
            """INSERT INTO control.user_serving_drains
            (group_id,requested_by,requested_at,deadline,grace_seconds,deployment_revision,reason)
            VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                group["id"],
                actor.id,
                now,
                min(group["deadline"], now + timedelta(seconds=body.grace_seconds)),
                body.grace_seconds,
                deployment["revision"],
                body.reason,
            ),
        ).fetchone()

    def admissible(self, group, now, invocation=None):
        drain = self.get(group["id"])
        if drain and (
            invocation is None
            or invocation["group_id"] != group["id"]
            or invocation["created_at"] > drain["requested_at"]
            or now >= drain["deadline"]
        ):
            raise Problem(
                "UserServingDraining", 409, "새 호출이 차단되었거나 drain 기한이 지났습니다."
            )

    def unresolved(self, group_id):
        # Unknown/Withheld can still be running. Only a released slot or the deadline ends waiting.
        return (
            self.c.execute(
                "SELECT invocation_id FROM control.serving_invocation_slots WHERE group_id=%s",
                (group_id,),
            ).fetchone()
            is not None
        )

    def health(self, group_id):
        return self.c.execute(
            """SELECT * FROM control.serving_group_events WHERE group_id=%s
            AND kind='UserHealthObserved' ORDER BY position DESC LIMIT 1""",
            (group_id,),
        ).fetchone()
