import hashlib
import json

from gpu_platform.application.investigations import Investigations
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


class InventoryService:
    def __init__(self, uow):
        self.uow = uow

    def read(self, token, agent_id, *, after=None, limit=50):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            agent = u.agents.get(actor, agent_id)
            Investigations.access(u, actor, agent["project_id"])
            scope = u.inventory.get(agent_id)
            if after is None:
                return scope
            rows = u.inventory.events(agent_id, after, limit + 1)
            return {
                "items": rows[:limit],
                "next_after_revision": rows[limit - 1]["revision"] if len(rows) > limit else None,
            }

    def page(self, token, project, after, limit):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            Investigations.access(u, actor, project)
            rows = u.inventory.page(actor, project, after, limit + 1)
            return {
                "items": rows[:limit],
                "next_after_id": rows[limit - 1]["agent_id"] if len(rows) > limit else None,
            }

    def change(self, token, agent_id, values, key, revision=None):
        with self.uow() as u:
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            u.identity.require_admin(actor)
            agent = {**u.agents.get(actor, agent_id), "tenant_id": actor.tenant_id}
            if agent["disabled"]:
                raise Problem("AgentUnavailable", 409, "비활성 agent는 변경할 수 없습니다.")
            action = f"inventory.{'bind' if revision is None else 'review'}:{agent_id}"
            hashed = Service.digest({"values": values, "revision": revision})
            prior = u.identity.admin_replay(actor, action, key, hashed)
            if prior is not None:
                return prior
            row = (
                u.inventory.bind(agent, values["namespace_uid"])
                if revision is None
                else u.inventory.review(agent, actor, revision, values)
            )
            result = json.loads(json.dumps(row, default=str))
            u.identity.admin_remember(actor, action, key, result)
            u.operations.audit(
                actor,
                agent["project_id"],
                action,
                agent_id,
                {"revision": row["revision"], **values},
            )
            u.commit()
            return result

    def agent(self, token, agent_id, *, scan=None, request_id=None, decision=None):
        with self.uow() as u:
            # Same tenant->principal/agent->scope ordering as administration.
            u.inventory.agent_guard(agent_id)
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            if scan is not None:
                result = u.inventory.scan(agent, scan)
            elif request_id is not None:
                result = u.inventory.decide(agent, request_id, decision)
            else:
                result = u.inventory.control(agent)
            u.commit()
            return result
