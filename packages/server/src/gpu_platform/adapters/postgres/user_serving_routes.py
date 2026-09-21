from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class UserServingRoutes:
    def __init__(self, conn):
        self.c = conn

    def latest(self, tenant, group_id):
        return self.c.execute(
            "SELECT * FROM control.user_serving_routes WHERE tenant_id=%s AND group_id=%s ORDER BY generation DESC LIMIT 1",
            (tenant, group_id),
        ).fetchone()

    def get(self, tenant, route_id):
        row = self.c.execute(
            "SELECT * FROM control.user_serving_routes WHERE tenant_id=%s AND id=%s",
            (tenant, route_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "등록된 사용자 실행 경로가 없습니다.")
        return row

    def started(self, group_id):
        return self.c.execute(
            "SELECT * FROM control.user_serving_starts WHERE group_id=%s", (group_id,)
        ).fetchone()

    def active(self, row, now):
        if row is None or row["revoked_at"] is not None:
            raise Problem("UserServingRouteInactive", 409, "활성 사용자 실행 경로가 필요합니다.")
        current = self.c.execute(
            "SELECT 1 FROM control.principals WHERE id=%s AND tenant_id=%s AND policy_admin AND NOT disabled AND revision=%s",
            (row["approved_by"], row["tenant_id"], row["approver_revision"]),
        ).fetchone()
        from datetime import datetime

        if not current or not datetime.fromisoformat(
            row["route"]["issued_at"]
        ) <= now < datetime.fromisoformat(row["route"]["expires_at"]):
            raise Problem(
                "UserServingRouteInactive",
                409,
                "실행 경로가 만료되거나 승인 권한이 변경되었습니다.",
            )
        return row

    def register(self, actor, group, route, digest, generation):
        return self.c.execute(
            """INSERT INTO control.user_serving_routes
        (id,tenant_id,project_id,deployment_id,group_id,generation,route,route_sha256,approved_by,approver_revision)
        SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s,revision FROM control.principals WHERE id=%s RETURNING *""",
            (
                uuid4(),
                actor.tenant_id,
                group["project_id"],
                group["deployment_id"],
                group["id"],
                generation,
                Jsonb(route),
                digest,
                actor.id,
                actor.id,
            ),
        ).fetchone()

    def revoke(self, row):
        return (
            self.c.execute(
                "UPDATE control.user_serving_routes SET revoked_at=clock_timestamp() WHERE id=%s AND revoked_at IS NULL RETURNING *",
                (row["id"],),
            ).fetchone()
            or row
        )

    def start(self, actor, group, route):
        self.c.execute(
            "INSERT INTO control.user_serving_starts(group_id,route_id,caller_id) VALUES(%s,%s,%s)",
            (group["id"], route["id"], actor.id),
        )
