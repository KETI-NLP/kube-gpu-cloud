"""Immutable approval generations; registry tombstones take precedence over files."""

from datetime import datetime
from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class ServingPlacements:
    def __init__(self, conn):
        self.c = conn

    def lock(self, profile_id):
        self.c.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended('serving-placement:'||%s,0))",
            (str(profile_id),),
        )

    def latest(self, tenant, deployment, profile):
        row = self.c.execute(
            "SELECT * FROM control.user_serving_placements WHERE profile_id=%s ORDER BY generation DESC LIMIT 1",
            (profile,),
        ).fetchone()
        if row and (str(row["tenant_id"]), str(row["deployment_id"])) != (
            str(tenant),
            str(deployment),
        ):
            raise Problem("NotFound", 404, "현재 배포의 실행 위치가 없습니다.")
        return row

    def listing(self, tenant, deployment, after, limit):
        return self.c.execute(
            """SELECT DISTINCT ON (profile_id) * FROM control.user_serving_placements
            WHERE tenant_id=%s AND deployment_id=%s AND (%s::uuid IS NULL OR profile_id>%s)
            ORDER BY profile_id,generation DESC LIMIT %s""",
            (tenant, deployment, after, after, limit),
        ).fetchall()

    def history(self, tenant, deployment, profile, after, limit):
        return self.c.execute(
            """SELECT * FROM control.user_serving_placements WHERE tenant_id=%s
            AND deployment_id=%s AND profile_id=%s AND generation>%s ORDER BY generation LIMIT %s""",
            (tenant, deployment, profile, after, limit),
        ).fetchall()

    def active(self, row, now):
        if row is None or row["state"] != "Approved":
            raise Problem(
                "UserServingPlacementInactive", 409, "현재 승인된 실행 위치가 필요합니다."
            )
        current = self.latest(row["tenant_id"], row["deployment_id"], row["profile_id"])
        approver = self.c.execute(
            "SELECT 1 FROM control.principals WHERE id=%s AND tenant_id=%s AND policy_admin AND NOT disabled AND revision=%s",
            (row["approved_by"], row["tenant_id"], row["approver_revision"]),
        ).fetchone()
        runtime = row["profile"]["runtime"]
        if (
            current["id"] != row["id"]
            or not approver
            or not (
                datetime.fromisoformat(runtime["issued_at"])
                <= now
                < datetime.fromisoformat(runtime["expires_at"])
            )
        ):
            raise Problem(
                "UserServingPlacementInactive",
                409,
                "실행 위치 승인 세대/권한/기한이 변경되었습니다.",
            )
        return row

    def active_for_group(self, group, now):
        row = self.c.execute(
            """SELECT p.* FROM control.user_serving_group_placements b
            JOIN control.user_serving_placements p ON p.id=b.placement_id
            WHERE b.group_id=%s AND p.tenant_id=%s AND p.deployment_id=%s""",
            (group["id"], group["tenant_id"], group["deployment_id"]),
        ).fetchone()
        if row:
            self.active(row, now)
        return row

    def append(
        self, actor, deployment, profile, profile_sha, catalog_sha, generation, reason, state
    ):
        return self.c.execute(
            """INSERT INTO control.user_serving_placements
            (id,profile_id,tenant_id,project_id,deployment_id,generation,state,profile,
             profile_sha256,catalog_sha256,approved_by,approver_revision,reason)
            SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,revision,%s
            FROM control.principals WHERE id=%s RETURNING *""",
            (
                uuid4(),
                profile["profile_id"],
                actor.tenant_id,
                deployment["project_id"],
                deployment["id"],
                generation,
                state,
                Jsonb(profile),
                profile_sha,
                catalog_sha,
                actor.id,
                reason,
                actor.id,
            ),
        ).fetchone()

    def bind(self, group, row):
        self.c.execute(
            "INSERT INTO control.user_serving_group_placements(group_id,placement_id) VALUES(%s,%s)",
            (group["id"], row["id"]),
        )

    def linked(self, placement):
        return self.c.execute(
            "SELECT group_id FROM control.user_serving_group_placements WHERE placement_id=%s",
            (placement["id"],),
        ).fetchone()
