"""Scope/workload context association with current ACL and immutable snapshots."""

import hashlib
import json

from gpu_platform.application.investigations import Investigations
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


class InventoryLinksService:
    def __init__(self, uow):
        self.uow = uow

    def read(self, token, *, agent_id=None, workload_id=None, link_id=None, after=0, limit=50):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            if agent_id is not None:
                agent = u.agents.get(actor, agent_id)
                Investigations.access(u, actor, agent["project_id"])
                u.inventory.get(agent_id)
            else:
                workload = u.workloads.get(actor, workload_id)
                Investigations.access(u, actor, workload["project_id"])
            if link_id is not None:
                return u.inventory_links.get(actor, agent_id, link_id)
            return u.inventory_links.page(
                actor, agent_id=agent_id, workload_id=workload_id, after=after, limit=limit
            )

    def create(self, token, agent_id, values, revision, key):
        with self.uow() as u:
            # Serialize current authority, workload investigation and scope changes.
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            u.identity.require_admin(actor)
            agent = u.agents.get(actor, agent_id)
            attempt = u.inventory_links.attempt(actor, values["attempt_id"])
            if attempt["agent_id"] != agent_id or attempt["project_id"] != agent["project_id"]:
                raise Problem("NotFound", 404, "해당 scope에 등록된 실행이 아닙니다.")
            Investigations.access(u, actor, agent["project_id"])
            if agent["disabled"]:
                raise Problem("AgentUnavailable", 409, "비활성 agent의 새 연결은 금지됩니다.")
            action = f"inventory.link:{agent_id}"
            fingerprint = Service.digest({"values": values, "revision": revision})
            previous = u.identity.admin_replay(actor, action, key, fingerprint)
            if previous is not None:
                return previous
            workload = u.workloads.get(actor, attempt["workload_id"], lock=True)
            if workload["attempt_id"] != attempt["id"]:
                raise Problem("InventoryAttemptChanged", 409, "현재 실행이 변경되었습니다.")
            scope = u.inventory.get(agent_id, lock=True)
            if (
                values["source_id"] != str(scope["source_id"])
                or values["namespace_uid"] != scope["namespace_uid"]
            ):
                raise Problem("InventoryScopeMismatch", 409, "scope/source 신원이 다릅니다.")
            if scope["revision"] != revision or scope["scan_digest"] != values["scan_digest"]:
                raise Problem(
                    "InventoryReviewChanged", 409, "scope revision/digest가 변경되었습니다."
                )
            if scope["scan"] is None:
                raise Problem("InventoryScanRequired", 409, "기록할 scan이 없습니다.")
            row = u.inventory_links.create(
                actor, scope, workload, attempt, u.investigations.get(workload), values
            )
            u.inventory.advance(
                scope,
                scope["state"],
                "AttemptLinked",
                {
                    "link_id": str(row["id"]),
                    "attempt_id": str(attempt["id"]),
                    "workload_id": str(workload["id"]),
                    "evidence_revision": revision,
                    "scan_digest": scope["scan_digest"],
                },
                scope["request_id"],
            )
            result = json.loads(json.dumps(row, default=str))
            u.identity.admin_remember(actor, action, key, result)
            u.operations.audit(
                actor,
                agent["project_id"],
                action,
                workload["id"],
                {
                    "link_id": str(row["id"]),
                    "agent_id": str(agent_id),
                    "attempt_id": str(attempt["id"]),
                    "evidence_revision": revision,
                    "reason": values["reason"],
                },
            )
            u.commit()
            return result
