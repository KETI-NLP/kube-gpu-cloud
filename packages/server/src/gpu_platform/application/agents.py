import hashlib
from collections.abc import Callable

from gpu_platform.application.ports import UnitOfWork
from gpu_platform.application.service import Service


class AgentService:
    def __init__(self, uow: Callable[[], UnitOfWork]):
        self.uow = uow

    def get(self, token, agent_id):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.require_admin(actor)
            return u.agents.get(actor, agent_id)

    def change(self, token, values, key, agent_id=None, revision=None):
        with self.uow() as u:
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            u.identity.require_admin(actor)
            target = agent_id or values["id"]
            action = f"agent.update:{target}" if agent_id else f"agent.register:{target}"
            hashed = Service.digest({"values": values, "revision": revision})
            prior = u.identity.admin_replay(actor, action, key, hashed)
            if prior is not None:
                return prior
            row = (
                u.agents.disable(actor, agent_id, revision, values["disabled"])
                if agent_id
                else u.agents.register(actor, values)
            )
            result = {
                k: str(v) if k in {"id", "project_id", "source_id"} else v
                for k, v in row.items()
                if k not in {"last_seen_at"}
            }
            u.identity.admin_remember(actor, action, key, result)
            u.operations.audit(
                actor,
                row["project_id"],
                "agent.update" if agent_id else "agent.register",
                row["id"],
                {"reason": values["reason"], "revision": row["revision"]},
            )
            u.commit()
            return result

    def poll(self, token, agent_id, limit):
        with self.uow() as u:
            agent = u.agents.authenticate(agent_id, hashlib.sha256(token.encode()).hexdigest())
            return u.agents.poll(agent, limit)

    def ingest(self, token, agent_id, body):
        with self.uow() as u:
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            result = u.agents.ingest(
                agent,
                body.source_id,
                body.seq,
                body.command_id,
                body.result.model_dump(mode="json", exclude_unset=True),
            )
            u.commit()
            return result
