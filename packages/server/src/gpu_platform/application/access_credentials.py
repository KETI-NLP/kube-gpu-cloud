"""Short-lived local probe credentials and a current-authority grant boundary."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from gpu_platform.application.access_leases import AccessLeaseService
from gpu_platform.application.ports import UnitOfWork
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem
from gpu_platform.modules.identity.credential_ports import AccessSigner


@dataclass(frozen=True)
class AccessGrant:
    tenant_id: UUID
    project_id: UUID
    principal_id: UUID
    lease_id: UUID
    lease_revision: int
    revocation_generation: int
    source_id: UUID | None
    cluster_uid: str
    namespace: str
    namespace_uid: str
    profile: str
    expires_at: datetime
    audience: str
    serving_group_id: UUID | None = None
    serving_lws_uid: UUID | None = None


class AccessCredentialService:
    def __init__(self, uow: Callable[[], UnitOfWork], signer: AccessSigner | None):
        self.uow, self.signer = uow, signer

    def configured(self):
        if self.signer is None:
            raise Problem("AccessIssuerUnavailable", 503, "개발용 issuer가 구성되지 않았습니다.")
        return self.signer

    def status(self, token):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token)
            u.identity.require_admin(actor)
            signer = self.configured()
            row = u.access_credentials.issuer(actor.tenant_id, signer.issuer_id)
            binding = signer.binding()
            return {
                "configured": binding,
                "revision": row["revision"] if row else 0,
                "active": bool(
                    row and all(str(row[k]) == binding[k] for k in ("epoch", "key_id", "audience"))
                ),
            }

    def activate(self, token, revision, reason, key):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            u.identity.require_admin(actor)
            signer = self.configured()
            binding = signer.binding()
            action = f"access.issuer.activate:{signer.issuer_id}"
            old = u.identity.admin_replay(
                actor,
                action,
                key,
                Service.digest({"binding": binding, "revision": revision, "reason": reason}),
            )
            if old is not None:
                # A historical activation response must not advertise current readiness.
                row = u.access_credentials.require_issuer(actor.tenant_id, binding)
                return {"configured": binding, "revision": row["revision"], "active": True}
            row = u.access_credentials.activate(actor, binding, revision)
            result = {"configured": binding, "revision": row["revision"], "active": True}
            u.identity.admin_remember(actor, action, key, result)
            u.operations.audit(
                actor,
                None,
                action,
                signer.issuer_id,
                {**binding, "reason": reason, "revision": row["revision"]},
            )
            u.commit()
            return result

    def issue(self, token, lease_id, audience):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            signer = self.configured()
            if audience != signer.audience:
                raise Problem("AccessAudienceMismatch", 422, "지원하지 않는 audience입니다.")
            # Metadata visibility never gives an administrator impersonation rights.
            visible = u.access_leases.get(actor, lease_id)
            if visible["principal_id"] != actor.id:
                raise Problem("Forbidden", 403, "소유자만 credential을 발급받을 수 있습니다.")
            u.access_credentials.require_issuer(actor.tenant_id, signer.binding())
            row = u.access_credentials.lease(actor.tenant_id, lease_id, actor.id)
            credential = signer.issue()
            hashed = hashlib.sha256(credential.encode()).hexdigest()
            issued = u.access_credentials.issue(row, signer.binding(), hashed)
            u.operations.audit(
                actor,
                row["project_id"],
                "access.credential.issue",
                lease_id,
                {
                    "token_hash": hashed,
                    **signer.binding(),
                    "lease_revision": row["revision"],
                    "revocation_generation": row["revocation_generation"],
                },
            )
            u.commit()
            return {
                "token": credential,
                "expires_at": issued["expires_at"],
                "audience": signer.audience,
                "lease_id": lease_id,
            }

    def authorize(self, credential, consume):
        """Run a bounded internal consumer under the current tenant authority guard.

        This is not an external authorization cache or arbitrary upstream proxy.
        Streams and delayed upstream responses require their own reauthorization.
        """
        signer = self.configured()
        digest = signer.verify(credential)
        with self.uow() as u:
            checked = u.access_credentials.credential(digest, signer.binding())
            lease, issuance = checked["lease"], checked["credential"]
            grant = AccessGrant(
                lease["tenant_id"],
                lease["project_id"],
                lease["principal_id"],
                lease["id"],
                lease["revision"],
                lease["revocation_generation"],
                lease["source_id"],
                lease["cluster_uid"],
                lease["namespace"],
                lease["namespace_uid"],
                lease["profile"],
                min(lease["expires_at"], issuance["expires_at"]),
                signer.audience,
                lease.get("serving_group_id"),
                lease.get("serving_lws_uid"),
            )
            return consume(grant)
