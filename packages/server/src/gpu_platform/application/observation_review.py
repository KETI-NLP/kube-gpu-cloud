"""Current ACL at every read and audited, replay-safe investigator mutations."""

import hashlib
from uuid import UUID

from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


class ObservationReviewService:
    def __init__(self, uow):
        self.uow = uow

    def mutate(self, token, source_id, action, values, key, revision=None):
        with self.uow() as u:
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            u.identity.require_admin(actor)
            source = u.observations.source(actor, source_id)
            hashed = Service.digest(
                {"source_id": str(source_id), "values": values, "revision": revision}
            )
            name = "observation." + action
            previous = u.operations.replay(actor, source["project_id"], name, key, hashed)
            if previous is not None:
                return previous
            repo = u.observation_review
            if action == "policy":
                result = repo.set_policy(source, values, revision)
            elif action == "bind":
                result = repo.bind(source, actor, values)
            elif action == "unbind":
                result = repo.revoke_binding(source, actor, values)
            elif action == "retain":
                result = repo.retain(source, actor, values)
            else:
                raise Problem("InvalidAction", 400, "지원하지 않는 조사 변경입니다.")
            u.operations.audit(
                actor,
                source["project_id"],
                name,
                source_id,
                {"reason": values["reason"], "result_id": result.get("id")},
            )
            u.operations.remember(actor, source["project_id"], name, key, hashed, result)
            u.commit()
            return result

    def read(
        self,
        token,
        action,
        *,
        source_id=None,
        sid=None,
        sequence=None,
        ident=None,
        after=0,
        limit=50,
    ):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            if action == "raw" or action == "retained":
                u.identity.require_admin(actor)
            if sid is not None:
                s = u.observations.session(sid)
                source_id = s["source_id"]
            source = u.observations.source(actor, source_id)
            if action not in {"raw", "retained"}:
                u.identity.authorize(actor, source["project_id"], "view")
            r = u.observation_review
            if action == "decision":
                return r.current(source, sid)
            if action == "plan":
                return r.plan(source)
            if action == "raw":
                return r.raw(sid, sequence)
            if action == "retained":
                return r.retained(source, ident)
            if action == "bindings":
                return r.bindings(source, sid, UUID(str(after)), limit)
            if action == "events":
                return r.events(source, ident, after, limit)
            raise Problem("InvalidAction", 400, "지원하지 않는 조사 조회입니다.")
