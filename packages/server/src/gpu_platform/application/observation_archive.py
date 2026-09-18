import hashlib

from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


class ObservationArchiveService:
    def __init__(self, uow):
        self.uow = uow

    def mutate(self, token, sid, seq, action, reason, key, policy_revision=None):
        with self.uow() as u:
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            u.identity.require_admin(actor)
            session = u.observations.session(sid)
            source = u.observations.source(actor, session["source_id"])
            hashed = Service.digest(
                {
                    "sid": str(sid),
                    "sequence": seq,
                    "reason": reason,
                    "policy_revision": policy_revision,
                }
            )
            name = "observation.archive." + action
            old = u.operations.replay(actor, source["project_id"], name, key, hashed)
            if old is not None:
                return old
            r = u.observation_archive
            if action == "intent":
                result = r.intent(sid, seq)
            elif action == "verify":
                result = r.verify_archive(sid, seq)
            elif action == "purge":
                result = r.purge(source, actor, sid, seq, policy_revision)
            else:
                raise Problem("InvalidAction", 400, "지원하지 않는 archive 변경입니다.")
            u.operations.audit(
                actor,
                source["project_id"],
                name,
                source["id"],
                {
                    "reason": reason,
                    "archive_id": result["archive_id"],
                    "session_id": str(sid),
                    "sequence": seq,
                },
            )
            u.operations.remember(actor, source["project_id"], name, key, hashed, result)
            u.commit()
            return result

    def read(self, token, sid=None, seq=None, *, source=False, plan=False):
        with self.uow() as u:
            if source:
                row = u.observations.authenticate(hashlib.sha256(token.encode()).hexdigest())
                if sid is None:
                    return u.observation_archive.protocol()
                u.observations.source_session(row, sid)
                return u.observation_archive.export(sid, seq)
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            session = u.observations.session(sid)
            row = u.observations.source(actor, session["source_id"])
            u.identity.authorize(actor, row["project_id"], "view")
            return (
                u.observation_archive.purge_plan(row, sid, seq)
                if plan
                else u.observation_archive.status(sid, seq)
            )
