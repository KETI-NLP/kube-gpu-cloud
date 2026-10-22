"""Owner-bound cluster sessions, with network verification outside authority locks."""

import hashlib

from gpu_platform.application.access_leases import AccessLeaseService
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem
from gpu_platform.modules.identity.cluster_ports import CLUSTER_AUDIENCE, reader_matches


class ClusterSessionService:
    def __init__(self, uow, signer, provider):
        self.uow, self.signer, self.provider = uow, signer, provider

    def configured(self):
        if self.signer is None or self.provider is None:
            raise Problem(
                "ClusterAccessUnavailable", 503, "cluster issuer/provider 구성이 필요합니다."
            )
        self.provider.current()
        return self.signer.binding(), self.provider.descriptor()

    def current(self, u, lease):
        if lease.get("serving_group_id") is not None and (
            self.provider is None
            or self.provider.descriptor().get("contract") != "restricted-serving-reader-v1"
        ):
            raise Problem(
                "ServingClusterReaderUnavailable",
                503,
                "LWS 전용 현재 reader 검증이 필요하며 agent reader를 재사용하지 않습니다.",
            )
        issuer, binding = self.configured()
        u.access_credentials.require_issuer(lease["tenant_id"], issuer)
        provider = u.reader_providers.get(lease["tenant_id"], binding["id"])
        if (
            not provider
            or provider["state"] != "Active"
            or not provider["proof"]
            or not u.reader_providers.valid(provider, binding)
            or not reader_matches(lease, binding)
        ):
            raise Problem(
                "ReaderProviderInactive", 503, "현재 실행 범위의 활성 provider가 필요합니다."
            )
        return issuer, provider

    def valid(self, u, row, lease):
        # Re-read the approval instead of trusting a display DTO or old snapshot.
        current = u.access_credentials.lease(lease["tenant_id"], lease["id"], lease["principal_id"])
        issuer, provider = self.current(u, current)
        if (
            not row
            or row["expires_at"] <= row["now"]
            or row["lease_revision"] != current["revision"]
            or row["revocation_generation"] != current["revocation_generation"]
            or row["issuer"] != issuer
            or any(
                row[a] != provider[b]
                for a, b in (
                    ("provider_id", "id"),
                    ("provider_epoch", "epoch"),
                    ("provider_revision", "revision"),
                    ("provider_hash", "config_hash"),
                )
            )
        ):
            raise Problem(
                "ClusterSessionUnavailable", 403, "현재 승인과 구성의 활성 세션이 필요합니다."
            )
        return current

    def view(self, u, row, lease):
        state = row["state"] if row else "Unavailable"
        effective = state
        if row:
            if row["expires_at"] <= row["now"]:
                effective = "Expired"
            else:
                try:
                    self.valid(u, row, lease)
                except Problem:
                    effective = "Invalidated"
        return {
            "lease_id": lease["id"],
            "revision": row["revision"] if row else 0,
            "lease_revision": row["lease_revision"] if row else lease["revision"],
            "state": state,
            "effective_state": effective,
            "active": effective == "Active",
            "credentials_available": effective == "Active",
            "expires_at": row["expires_at"] if row else None,
            "error_code": row["error_code"] if row else None,
        }

    def status(self, token, lease_id):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token)
            lease = u.access_leases.get(actor, lease_id)
            result = self.view(u, u.cluster_sessions.get(actor.tenant_id, lease_id), lease)
            result["credentials_available"] = result["active"] and lease["principal_id"] == actor.id
            return result

    @staticmethod
    def owner(u, actor, lease_id):
        lease = u.access_leases.get(actor, lease_id)
        if lease["principal_id"] != actor.id:
            raise Problem("Forbidden", 403, "소유자만 세션/credential을 요청할 수 있습니다.")
        return u.access_credentials.lease(actor.tenant_id, lease_id, actor.id)

    @staticmethod
    def record(u, actor, row, lease, action, reason):
        u.cluster_sessions.event(actor, row, reason)
        u.operations.audit(
            actor,
            lease["project_id"],
            action,
            lease["id"],
            {"reason": reason, "session_revision": row["revision"], "state": row["state"]},
        )

    def provision(self, token, lease_id, revision, lease_revision, reason, key):
        action = f"cluster.provision:{lease_id}"
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            visible = u.access_leases.get(actor, lease_id)
            if visible["principal_id"] != actor.id:
                raise Problem("Forbidden", 403, "소유자만 세션을 요청할 수 있습니다.")
            old = u.identity.admin_replay(
                actor,
                action,
                key,
                Service.digest(
                    {"revision": revision, "lease_revision": lease_revision, "reason": reason}
                ),
            )
            if old is not None:
                return self.view(u, u.cluster_sessions.get(actor.tenant_id, lease_id), visible)
            lease = self.owner(u, actor, lease_id)
            if lease["revision"] != lease_revision:
                raise Problem("RevisionMismatch", 412, "승인 lease revision이 변경되었습니다.")
            issuer, provider = self.current(u, lease)
            row = u.cluster_sessions.start(actor, lease, provider, issuer, revision)
            self.record(u, actor, row, lease, action, reason)
            u.identity.admin_remember(actor, action, key, {"lease_id": str(lease_id)})
            u.commit()
        error = None
        try:
            proof = self.provider.verify()
            contract = self.provider.descriptor()["contract"]
            if proof != {
                "identity": "Matched",
                "scope": "Matched",
                "permission_checks": {
                    "restricted-reader-v1": 19,
                    "restricted-watch-v2": 23,
                    "restricted-serving-reader-v1": 34,
                }[contract],
                "permission_contract": contract,
                "actual_negative_requests": False,
            }:
                error = "ClusterVerificationFailed"
        except Exception:
            error = "ClusterVerificationFailed"
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            visible = u.access_leases.get(actor, lease_id)
            current = u.cluster_sessions.get(actor.tenant_id, lease_id)
            if current["revision"] != row["revision"] or current["state"] != "Provisioning":
                raise Problem("ClusterProvisionSuperseded", 409, "세션 검증이 대체되었습니다.")
            try:
                self.valid(u, current, visible)
            except Problem:
                error = "ClusterAuthorityChanged"
            row = u.cluster_sessions.finish(current, "Failed" if error else "Active", error)
            self.record(u, actor, row, visible, action + ".complete", reason)
            result = self.view(u, u.cluster_sessions.get(actor.tenant_id, lease_id), visible)
            u.commit()
            return result

    def issue(self, token, lease_id, audience, attempt_id=None):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            if audience != CLUSTER_AUDIENCE:
                raise Problem("AccessAudienceMismatch", 422, "지원하지 않는 audience입니다.")
            lease = self.owner(u, actor, lease_id)
            row = u.cluster_sessions.get(actor.tenant_id, lease_id)
            self.require(u, row, lease)
            if attempt_id is not None:
                u.execution_objects.read(lease, attempt_id)
            credential = self.signer.issue()
            hashed = hashlib.sha256(credential.encode()).hexdigest()
            issued = u.cluster_sessions.issue(row, hashed)
            # Check again immediately before committing a credential response.
            self.require(u, u.cluster_sessions.get(actor.tenant_id, lease_id), lease)
            u.operations.audit(
                actor,
                lease["project_id"],
                "cluster.credential.issue",
                lease_id,
                {"token_hash": hashed, "session_revision": row["revision"]},
            )
            u.commit()
            return {
                "token": credential,
                "expires_at": issued["expires_at"],
                "audience": CLUSTER_AUDIENCE,
                "lease_id": lease_id,
            }

    def owner_objects(self, token, lease_id, attempt_id):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token)
            lease = self.owner(u, actor, lease_id)
            self.require(u, u.cluster_sessions.get(actor.tenant_id, lease_id), lease)
            return u.execution_objects.read(lease, attempt_id)

    def require(self, u, row, lease):
        if not row or row["state"] != "Active":
            raise Problem("ClusterSessionUnavailable", 403, "활성 cluster 세션이 필요합니다.")
        return self.valid(u, row, lease)

    def checked(self, u, credential, lease_id):
        self.configured()
        issued = u.cluster_sessions.credential(self.signer.verify(credential))
        if str(issued["lease_id"]) != str(lease_id):
            raise Problem("Forbidden", 403, "다른 세션의 credential입니다.")
        lease = u.access_credentials.lease(issued["tenant_id"], lease_id)
        row = u.cluster_sessions.get(issued["tenant_id"], lease_id)
        self.require(u, row, lease)
        if row["revision"] != issued["session_revision"]:
            raise Problem("InvalidClusterCredential", 401, "세션 세대가 변경되었습니다.")
        return row, lease

    def authorize(self, credential, lease_id):
        with self.uow() as u:
            row, lease = self.checked(u, credential, lease_id)
            return row["revision"], row["provider_revision"], lease["revision"]

    def objects(self, credential, lease_id, attempt_id):
        with self.uow() as u:
            _, lease = self.checked(u, credential, lease_id)
            result = u.execution_objects.read(lease, attempt_id)
            self.checked(u, credential, lease_id)
            return result


def validate_cluster_signers(probe, cluster):
    if cluster and (
        cluster.audience != CLUSTER_AUDIENCE
        or (
            probe
            and (
                probe.issuer_id == cluster.issuer_id
                or probe.epoch == cluster.epoch
                or probe.key_id == cluster.key_id
            )
        )
    ):
        raise ValueError("Cluster issuer must use a distinct ID, epoch, key and audience")
