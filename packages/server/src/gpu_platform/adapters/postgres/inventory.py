"""Scope investigation and clearance; independent of attempt recovery/accounting."""

from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.agents import digest
from gpu_platform.domain.models import Problem


class Inventory:
    def __init__(self, conn):
        self.c = conn

    def agent_guard(self, agent_id):
        row = self.c.execute(
            "SELECT tenant_id FROM control.agents WHERE id=%s", (agent_id,)
        ).fetchone()
        if not row:
            raise Problem("Unauthenticated", 401, "유효한 agent가 필요합니다.")
        self.c.execute("SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (row["tenant_id"],))

    def get(self, agent_id, lock=False):
        row = self.c.execute(
            "SELECT s.*,a.cluster_uid,a.namespace,a.source_id FROM control.inventory_scopes s JOIN control.agents a ON a.id=s.agent_id WHERE s.agent_id=%s"
            + (" FOR UPDATE OF s" if lock else ""),
            (agent_id,),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "중앙 관리 scope가 없습니다.")
        return row

    def event(self, scope, kind, body):
        self.c.execute(
            "INSERT INTO control.inventory_events(agent_id,revision,kind,body) VALUES (%s,%s,%s,%s)",
            (scope["agent_id"], scope["revision"], kind, Jsonb(body)),
        )

    def advance(self, scope, state, kind, body, request_id=None):
        self.c.execute(
            "UPDATE control.inventory_scopes SET state=%s,request_id=%s,revision=revision+1 WHERE agent_id=%s",
            (state, request_id, scope["agent_id"]),
        )
        result = self.get(scope["agent_id"])
        self.event(result, kind, body)
        return result

    def bind(self, agent, namespace_uid):
        if agent["runtime"] == "local-simulated":
            raise Problem("InventoryUnsupported", 409, "Kubernetes agent가 필요합니다.")
        old = self.c.execute(
            "SELECT namespace_uid FROM control.inventory_scopes WHERE agent_id=%s", (agent["id"],)
        ).fetchone()
        if old:
            raise Problem("ScopeAlreadyBound", 409, "기존 scope binding은 변경할 수 없습니다.")
        self.c.execute(
            "INSERT INTO control.inventory_scopes(agent_id,tenant_id,project_id,namespace_uid) VALUES (%s,%s,%s,%s)",
            (agent["id"], agent["tenant_id"], agent["project_id"], namespace_uid),
        )
        scope = self.get(agent["id"])
        self.event(scope, "Bound", {"namespace_uid": namespace_uid})
        return scope

    def request(self, scope):
        if not scope["request_id"]:
            return None
        return self.c.execute(
            "SELECT * FROM control.inventory_clear_requests WHERE id=%s", (scope["request_id"],)
        ).fetchone()

    def authorized(self, request):
        if not request:
            return False
        actor = self.c.execute(
            "SELECT disabled,policy_admin,revision FROM control.principals WHERE id=%s FOR SHARE",
            (request["actor_id"],),
        ).fetchone()
        return bool(
            actor
            and not actor["disabled"]
            and actor["policy_admin"]
            and actor["revision"] == request["actor_revision"]
        )

    def fresh(self, scope):
        return bool(
            scope["scanned_at"]
            and self.c.execute(
                "SELECT %s >= clock_timestamp()-interval '60 seconds' AS fresh",
                (scope["scanned_at"],),
            ).fetchone()["fresh"]
        )

    def request_fresh(self, request):
        return bool(
            request
            and self.c.execute(
                "SELECT %s >= clock_timestamp()-interval '60 seconds' AS fresh",
                (request["created_at"],),
            ).fetchone()["fresh"]
        )

    @staticmethod
    def clean(scope):
        scan = scope["scan"] or {}
        return scan.get("scan_complete", False) and not scan.get("issues")

    def receipt(self, request_id):
        row = self.c.execute(
            "SELECT receipt FROM control.inventory_decisions WHERE request_id=%s", (request_id,)
        ).fetchone()
        return row["receipt"] if row else None

    def reject(self, scope, reason):
        if scope["state"] == "ClearRequested" and scope["request_id"]:
            self.store_decision(scope, "Rejected", reason)
        return self.advance(
            scope,
            "Quarantined",
            "Quarantined",
            {"reason": reason, "scan_digest": scope["scan_digest"]},
        )

    def store_decision(self, scope, outcome, reason):
        receipt = {
            "request_id": str(scope["request_id"]),
            "agent_id": str(scope["agent_id"]),
            "namespace_uid": scope["namespace_uid"],
            "outcome": outcome,
            "reason": reason,
            "scan_digest": scope["scan_digest"],
        }
        self.c.execute(
            "INSERT INTO control.inventory_decisions(request_id,receipt) VALUES (%s,%s) ON CONFLICT DO NOTHING",
            (scope["request_id"], Jsonb(receipt)),
        )
        return self.receipt(scope["request_id"])

    def scan(self, agent, values):
        scope = self.get(agent["id"], True)
        if (
            values["source_id"] != str(agent["source_id"])
            or values["namespace_uid"] != scope["namespace_uid"]
        ):
            raise Problem("InventoryScopeMismatch", 409, "scope/source 신원이 다릅니다.")
        fingerprint = digest(values)
        if values["seq"] == scope["scan_seq"] and fingerprint == scope["scan_hash"]:
            return {"ack_seq": scope["scan_seq"], "scan_digest": scope["scan_digest"]}
        if values["seq"] != scope["scan_seq"] + 1:
            raise Problem(
                "InventorySequenceConflict", 409, "연속 scan seq 또는 동일 재전송이 필요합니다."
            )
        evidence = {k: v for k, v in values.items() if k not in {"seq", "source_id"}}
        scan_digest = digest(evidence)
        changed = scan_digest != scope["scan_digest"]
        self.c.execute(
            "UPDATE control.inventory_scopes SET scan_seq=%s,scan_hash=%s,scan_digest=%s,scan=%s,scanned_at=clock_timestamp() WHERE agent_id=%s",
            (values["seq"], fingerprint, scan_digest, Jsonb(evidence), agent["id"]),
        )
        updated = self.get(agent["id"])
        if changed:
            if scope["state"] == "ClearRequested":
                self.reject(updated, "ScanChanged")
            elif scope["state"] == "Clear" and (not self.clean(updated) or values["quarantined"]):
                self.reject(updated, "InventoryUnsafe")
            else:
                self.advance(
                    updated,
                    scope["state"],
                    "ScanChanged",
                    {"scan": evidence, "scan_digest": scan_digest},
                    scope["request_id"],
                )
        return {"ack_seq": values["seq"], "scan_digest": scan_digest}

    def control(self, agent):
        scope = self.get(agent["id"], True)
        request = self.request(scope)
        if scope["state"] in {"Clear", "ClearRequested"} and (
            not self.authorized(request)
            or not self.fresh(scope)
            or (scope["state"] == "ClearRequested" and not self.request_fresh(request))
        ):
            scope = self.reject(scope, "AuthorityOrFreshnessLost")
            request = None
        command = None
        if scope["state"] == "ClearRequested":
            command = {
                "request_id": str(request["id"]),
                "agent_id": str(agent["id"]),
                "namespace_uid": scope["namespace_uid"],
                "scan_digest": request["scan_digest"],
            }
        return {
            "scope": scope,
            "command": command,
            "permit": scope["state"] == "Clear" and self.clean(scope),
        }

    def review(self, agent, actor, revision, values):
        scope = self.get(agent["id"], True)
        if scope["revision"] != revision or scope["scan_digest"] != values["scan_digest"]:
            raise Problem("InventoryReviewChanged", 409, "검토 revision/digest가 변경되었습니다.")
        if scope["state"] != "Quarantined" or not self.clean(scope) or not self.fresh(scope):
            raise Problem(
                "InventoryNotReviewable", 409, "새 완전 목록의 문제 해결을 먼저 확인하세요."
            )
        principal = self.c.execute(
            "SELECT revision FROM control.principals WHERE id=%s", (actor.id,)
        ).fetchone()
        request_id = uuid4()
        self.c.execute(
            "INSERT INTO control.inventory_clear_requests(id,agent_id,tenant_id,actor_id,actor_revision,scan_digest,reason) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (
                request_id,
                agent["id"],
                actor.tenant_id,
                actor.id,
                principal["revision"],
                scope["scan_digest"],
                values["reason"],
            ),
        )
        return self.advance(
            scope,
            "ClearRequested",
            "ClearRequested",
            {"request_id": str(request_id), "actor_id": str(actor.id), **values},
            request_id,
        )

    def decide(self, agent, request_id, values):
        scope = self.get(agent["id"], True)
        request = self.c.execute(
            "SELECT * FROM control.inventory_clear_requests WHERE id=%s AND agent_id=%s",
            (request_id, agent["id"]),
        ).fetchone()
        if not request:
            raise Problem("NotFound", 404, "해당 scope의 해제 요청이 없습니다.")
        previous = self.receipt(request_id)
        if previous:
            return {"receipt": previous, **self.control(agent)}
        if scope["request_id"] != request_id or scope["state"] != "ClearRequested":
            raise Problem("InventoryRequestSuperseded", 409, "현재 해제 요청이 아닙니다.")
        valid = (
            values["decision"] == "Accept"
            and values["scan_seq"] == scope["scan_seq"]
            and values["scan_digest"] == scope["scan_digest"] == request["scan_digest"]
            and self.clean(scope)
            and self.fresh(scope)
            and self.authorized(request)
            and self.request_fresh(request)
        )
        receipt = self.store_decision(
            scope,
            "Accepted" if valid else "Rejected",
            "ReviewedCleanScan" if valid else "ReviewNoLongerValid",
        )
        self.advance(
            scope,
            "Clear" if valid else "Quarantined",
            "ClearCommitted" if valid else "ClearRejected",
            {"receipt": receipt},
            request_id if valid else None,
        )
        return {"receipt": receipt, **self.control(agent)}

    def events(self, agent_id, after, limit):
        return self.c.execute(
            "SELECT revision,kind,body,created_at FROM control.inventory_events WHERE agent_id=%s AND revision>%s ORDER BY revision LIMIT %s",
            (agent_id, after, limit),
        ).fetchall()

    def page(self, actor, project, after, limit):
        return self.c.execute(
            "SELECT s.*,a.cluster_uid,a.namespace,a.source_id FROM control.inventory_scopes s JOIN control.agents a ON a.id=s.agent_id WHERE s.tenant_id=%s AND s.project_id=%s"
            + (" AND s.agent_id>%s" if after else "")
            + " ORDER BY s.agent_id LIMIT %s",
            (actor.tenant_id, project, *([after] if after else []), limit),
        ).fetchall()
