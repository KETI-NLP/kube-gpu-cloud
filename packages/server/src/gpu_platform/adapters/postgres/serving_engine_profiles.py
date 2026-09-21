"""Append-only reusable engine approvals; a tombstone never falls back to files."""

from datetime import datetime
from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class ServingEngineProfiles:
    def __init__(self, conn):
        self.c = conn

    def lock(self, profile_id):
        self.c.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended('serving-engine-profile:'||%s,0))",
            (str(profile_id),),
        )

    def latest(self, tenant, project, profile):
        row = self.c.execute(
            "SELECT * FROM control.user_serving_engine_profiles WHERE profile_id=%s ORDER BY generation DESC LIMIT 1",
            (profile,),
        ).fetchone()
        if row and (str(row["tenant_id"]), str(row["project_id"])) != (
            str(tenant),
            str(project),
        ):
            raise Problem("NotFound", 404, "현재 프로젝트의 engine profile이 없습니다.")
        return row

    def any_latest(self, profile):
        return self.c.execute(
            "SELECT * FROM control.user_serving_engine_profiles WHERE profile_id=%s ORDER BY generation DESC LIMIT 1",
            (profile,),
        ).fetchone()

    def get(self, tenant, record_id):
        row = self.c.execute(
            "SELECT * FROM control.user_serving_engine_profiles WHERE tenant_id=%s AND id=%s",
            (tenant, record_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "등록된 engine profile 세대가 없습니다.")
        return row

    def listing(self, tenant, project, after, limit):
        return self.c.execute(
            """SELECT DISTINCT ON (profile_id) * FROM control.user_serving_engine_profiles
            WHERE tenant_id=%s AND project_id=%s AND (%s::uuid IS NULL OR profile_id>%s)
            ORDER BY profile_id,generation DESC LIMIT %s""",
            (tenant, project, after, after, limit),
        ).fetchall()

    def history(self, tenant, project, profile, after, limit):
        return self.c.execute(
            """SELECT * FROM control.user_serving_engine_profiles WHERE tenant_id=%s
            AND project_id=%s AND profile_id=%s AND generation>%s ORDER BY generation LIMIT %s""",
            (tenant, project, profile, after, limit),
        ).fetchall()

    def active(self, row, now):
        if row is None or row["state"] != "Approved":
            raise Problem(
                "UserServingEngineProfileInactive", 409, "현재 승인된 engine profile이 필요합니다."
            )
        current = self.any_latest(row["profile_id"])
        approver = self.c.execute(
            "SELECT 1 FROM control.principals WHERE id=%s AND tenant_id=%s AND policy_admin AND NOT disabled AND revision=%s",
            (row["approved_by"], row["tenant_id"], row["approver_revision"]),
        ).fetchone()
        if (
            current["id"] != row["id"]
            or not approver
            or not (
                datetime.fromisoformat(row["profile"]["issued_at"])
                <= now
                < datetime.fromisoformat(row["profile"]["expires_at"])
            )
        ):
            raise Problem(
                "UserServingEngineProfileInactive",
                409,
                "engine profile 세대/권한/기한이 변경되었습니다.",
            )
        return row

    def append(self, actor, project, profile, profile_sha, catalog_sha, generation, reason, state):
        return self.c.execute(
            """INSERT INTO control.user_serving_engine_profiles
            (id,profile_id,tenant_id,project_id,generation,state,profile,profile_sha256,
             catalog_sha256,approved_by,approver_revision,reason)
            SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,revision,%s
            FROM control.principals WHERE id=%s RETURNING *""",
            (
                uuid4(),
                profile["profile_id"],
                actor.tenant_id,
                project,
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
