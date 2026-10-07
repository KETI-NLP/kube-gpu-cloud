"""Private authority source custody and intake; receipts never authorize accounting."""

import hashlib
from uuid import UUID

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import registration as allocation_registration
from gpu_platform_evidence.release_authority import registration as release_registration

from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


class AuthoritySourceService:
    def __init__(self, uow, kind):
        if kind not in {"allocation", "release"}:
            raise ValueError("unsupported authority source kind")
        self.uow = uow
        self.kind = kind
        self.validate = allocation_registration if kind == "allocation" else release_registration

    def _repository(self, unit):
        return getattr(unit, self.kind + "_authority")

    def register(self, credential, values, revision, key):
        try:
            self.validate(values["registration"])
        except (ValueError, TypeError, KeyError) as error:
            raise Problem(
                "InvalidAuthoritySource", 422, "authority source 계약과 다릅니다."
            ) from error
        project_id = UUID(values["project_id"])
        source_id = UUID(values["registration"]["registration"]["source_id"])
        with self.uow() as unit:
            actor = unit.identity.authenticate(
                hashlib.sha256(credential.encode()).hexdigest(), exclusive=True
            )
            unit.identity.require_admin(actor)
            unit.identity.project_exists(actor, project_id, lock=True)
            fingerprint = Service.digest({"values": values, "revision": revision})
            action = f"{self.kind}-authority.register"
            previous = unit.operations.replay(actor, project_id, action, key, fingerprint)
            if previous is not None:
                return previous
            result = self._repository(unit).register(
                values["registration"],
                values["token_hash"],
                revision,
                actor,
                project_id,
            )
            unit.operations.audit(
                actor,
                project_id,
                action,
                source_id,
                {
                    "reason": values["reason"],
                    "revision": result["revision"],
                    "epoch": result["epoch"],
                },
            )
            unit.operations.remember(actor, project_id, action, key, fingerprint, result)
            unit.commit()
            return result

    def revoke(self, credential, source_id, project_id, revision, reason, key):
        with self.uow() as unit:
            actor = unit.identity.authenticate(
                hashlib.sha256(credential.encode()).hexdigest(), exclusive=True
            )
            unit.identity.require_admin(actor)
            unit.identity.project_exists(actor, project_id, lock=True)
            repository = self._repository(unit)
            repository.managed_source(actor, project_id, source_id)
            fingerprint = Service.digest(
                {
                    "source_id": str(source_id),
                    "project_id": str(project_id),
                    "revision": revision,
                    "reason": reason,
                }
            )
            action = f"{self.kind}-authority.revoke"
            previous = unit.operations.replay(actor, project_id, action, key, fingerprint)
            if previous is not None:
                return previous
            result = repository.revoke(source_id, revision, actor, project_id)
            unit.operations.audit(
                actor, project_id, action, source_id, {"reason": reason, "revision": revision}
            )
            unit.operations.remember(actor, project_id, action, key, fingerprint, result)
            unit.commit()
            return result

    def ingest(self, credential, envelope):
        with self.uow() as unit:
            repository = self._repository(unit)
            source = repository.authenticate(hashlib.sha256(credential.encode()).hexdigest())
            try:
                result = repository.append(source, envelope)
            except (ValueError, TypeError, KeyError) as error:
                raise Problem(
                    "InvalidAuthorityEvidence", 422, "서명·등록·head 계약을 확인하세요."
                ) from error
            unit.commit()
            return result

    def catalog(self, credential):
        with self.uow() as unit:
            repository = self._repository(unit)
            source = repository.authenticate(hashlib.sha256(credential.encode()).hexdigest())
            return repository.sessions(source)

    def current_registration(self, credential):
        """Read ONLY the authenticated source's current public registration.

        Same existing auth/revocation lock, no key, token, history or grant.
        The returned snapshot is not a distributed provisioning/launch lease.
        """
        with self.uow() as unit:
            repository = self._repository(unit)
            source = repository.authenticate(hashlib.sha256(credential.encode()).hexdigest())
            registered = source["body"]
            self.validate(registered)
            return {
                "registration": registered,
                "registration_digest": digest(registered),
                "current_registration": True,
                "accounting_eligible": False,
                "release_verified": False,
                "execution_enabled": False,
            }

    def read(self, credential, session_id, sequence=None):
        with self.uow() as unit:
            repository = self._repository(unit)
            source = repository.authenticate(hashlib.sha256(credential.encode()).hexdigest())
            result = (
                repository.receipt(source, session_id, sequence)
                if sequence is not None
                else repository.session(source, session_id)
            )
            if result is None:
                raise Problem("NotFound", 404, "현재 source에 속한 증거가 없습니다.")
            return result
