"""Immutable operator context associations, not Kubernetes ownership evidence."""

import json
from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class InventoryLinks:
    def __init__(self, conn):
        self.c = conn

    def attempt(self, actor, attempt_id):
        row = self.c.execute(
            "SELECT * FROM control.attempts WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, attempt_id),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "접근 가능한 실행이 없습니다.")
        return row

    def create(self, actor, scope, workload, attempt, case, values):
        if attempt["agent_id"] != scope["agent_id"] or attempt["project_id"] != scope["project_id"]:
            raise Problem("NotFound", 404, "해당 scope에 등록된 실행이 아닙니다.")
        command = self.c.execute(
            "SELECT id,body_hash FROM control.agent_commands WHERE agent_id=%s AND attempt_id=%s "
            "AND body->>'source_id'=%s AND body->>'cluster_uid'=%s AND body->>'namespace'=%s "
            "ORDER BY created_at,id LIMIT 1",
            (
                scope["agent_id"],
                attempt["id"],
                str(scope["source_id"]),
                scope["cluster_uid"],
                scope["namespace"],
            ),
        ).fetchone()
        if not command:
            raise Problem(
                "InventoryBindingUnverified", 409, "일치하는 중앙 명령 binding이 없습니다."
            )
        if self.c.execute(
            "SELECT 1 FROM control.inventory_attempt_links WHERE agent_id=%s AND attempt_id=%s AND scan_seq=%s",
            (scope["agent_id"], attempt["id"], scope["scan_seq"]),
        ).fetchone():
            raise Problem("InventoryLinkExists", 409, "이 scan과 실행의 연결이 이미 있습니다.")
        context = json.loads(
            json.dumps(
                {
                    "relation": "OperatorContextOnly",
                    "scope": scope,
                    "command": command,
                    "attempt": {
                        k: workload[k] for k in ("phase", "health", "release_state", "desired")
                    },
                    "investigation": case,
                },
                default=str,
            )
        )
        return self.c.execute(
            "INSERT INTO control.inventory_attempt_links(id,tenant_id,project_id,agent_id,workload_id,attempt_id,actor_id,source_id,namespace_uid,scope_revision,scan_seq,scan_digest,investigation_id,investigation_revision,reason,context) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
            (
                uuid4(),
                actor.tenant_id,
                scope["project_id"],
                scope["agent_id"],
                workload["id"],
                attempt["id"],
                actor.id,
                scope["source_id"],
                scope["namespace_uid"],
                scope["revision"],
                scope["scan_seq"],
                scope["scan_digest"],
                case["id"] if case else None,
                case["revision"] if case else None,
                values["reason"],
                Jsonb(context),
            ),
        ).fetchone()

    def get(self, actor, agent_id, link_id):
        row = self.c.execute(
            "SELECT * FROM control.inventory_attempt_links WHERE tenant_id=%s AND agent_id=%s AND id=%s",
            (actor.tenant_id, agent_id, link_id),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "접근 가능한 연결이 없습니다.")
        return row

    def page(self, actor, *, agent_id=None, workload_id=None, after=0, limit=50):
        # Scope and investigation states are explicitly current, not part of the
        # captured immutable context. Never duplicate the large scan per list row.
        field, value = (
            ("agent_id", agent_id) if agent_id is not None else ("workload_id", workload_id)
        )
        rows = self.c.execute(
            "SELECT l.id,l.position,l.agent_id,l.workload_id,l.attempt_id,l.actor_id,l.source_id,l.namespace_uid,"
            "l.scope_revision,l.scan_seq,l.scan_digest,l.investigation_id,l.investigation_revision,l.reason,l.created_at,"
            "s.state AS current_scope_state,i.id AS current_investigation_id,i.state AS current_investigation_state,"
            "i.revision AS current_investigation_revision,a.phase AS current_attempt_phase,a.release_state AS current_release_state "
            "FROM control.inventory_attempt_links l JOIN control.inventory_scopes s ON s.agent_id=l.agent_id "
            "JOIN control.attempts a ON a.id=l.attempt_id LEFT JOIN control.investigations i ON i.attempt_id=l.attempt_id "
            f"WHERE l.tenant_id=%s AND l.{field}=%s AND l.position>%s ORDER BY l.position LIMIT %s",
            (actor.tenant_id, value, after, limit + 1),
        ).fetchall()
        return {
            "items": rows[:limit],
            "next_after_position": rows[limit - 1]["position"] if len(rows) > limit else None,
        }
