import hashlib
from uuid import UUID

from gpu_platform_evidence.observation import registration

from gpu_platform.domain.models import Problem


class ObservationService:
    def __init__(self, uow):
        self.uow = uow

    def register(self, token, values, revision, key):
        try:
            registration(values["registration"])
        except (ValueError, TypeError, KeyError) as error:
            raise Problem(
                "InvalidObservationSource", 422, "관측 source 계약과 다릅니다."
            ) from error
        with self.uow() as u:
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            u.identity.require_admin(actor)
            project = UUID(values["project_id"])
            u.identity.project_exists(actor, project)
            from gpu_platform.application.service import Service

            hashed = Service.digest({"values": values, "revision": revision})
            previous = u.operations.replay(actor, project, "observation.register", key, hashed)
            if previous is not None:
                return previous
            result = u.observations.register(
                actor, project, values["registration"], values["token_hash"], revision
            )
            u.operations.audit(
                actor,
                project,
                "observation.register",
                UUID(result["source_id"]),
                {"reason": values["reason"], "revision": result["revision"]},
            )
            u.operations.remember(actor, project, "observation.register", key, hashed, result)
            u.commit()
            return result

    def revoke(self, token, source_id, revision, reason, key):
        with self.uow() as u:
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            u.identity.require_admin(actor)
            row = u.observations.source(actor, source_id)
            from gpu_platform.application.service import Service

            hashed = Service.digest(
                {"source_id": str(source_id), "revision": revision, "reason": reason}
            )
            old = u.operations.replay(actor, row["project_id"], "observation.revoke", key, hashed)
            if old is not None:
                return old
            result = u.observations.revoke(row, revision)
            u.operations.audit(
                actor, row["project_id"], "observation.revoke", source_id, {"reason": reason}
            )
            u.operations.remember(
                actor, row["project_id"], "observation.revoke", key, hashed, result
            )
            u.commit()
            return result

    def ingest(self, token, envelope):
        with self.uow() as u:
            source = u.observations.authenticate(hashlib.sha256(token.encode()).hexdigest())
            try:
                result = u.observations.append(source, envelope)
            except (ValueError, TypeError, KeyError) as error:
                raise Problem(
                    "InvalidObservation", 422, "서명·등록·projection 계약을 확인하세요."
                ) from error
            u.commit()
            return result

    def catalog(self, token):
        with self.uow() as u:
            source = u.observations.authenticate(hashlib.sha256(token.encode()).hexdigest())
            return u.observations.sessions(source)

    def read(self, token, sid, sequence=None, *, source=False):
        with self.uow() as u:
            if source:
                row = u.observations.authenticate(hashlib.sha256(token.encode()).hexdigest())
                u.observations.source_session(row, sid)
            else:
                actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
                session = u.observations.session(sid)
                row = u.observations.source(actor, session["source_id"])
                u.identity.authorize(actor, row["project_id"], "view")
            return (
                u.observations.receipt(sid, sequence)
                if sequence is not None
                else u.observations.view(sid, row)
            )
