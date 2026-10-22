"""Two-transaction verification; no authority lock or active grant during network I/O."""

from gpu_platform.application.access_leases import AccessLeaseService
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem
from gpu_platform.modules.identity.cluster_ports import reader_matches


class ReaderProviderService:
    def __init__(self, uow, provider):
        self.uow, self.provider = uow, provider

    def configured(self, check=False):
        if self.provider is None:
            raise Problem(
                "ReaderProviderUnavailable", 503, "reader provider가 구성되지 않았습니다."
            )
        if check:
            self.provider.current()
        return self.provider.descriptor()

    @staticmethod
    def view(u, row, binding):
        valid = bool(
            row
            and row["state"] in {"Verified", "Active"}
            and row["proof"]
            and u.reader_providers.valid(row, binding)
        )
        return {
            "configured": {k: v for k, v in binding.items() if k != "token_sha256"},
            "revision": row["revision"] if row else 0,
            "state": row["state"] if row else "Unavailable",
            "eligible": valid,
            "active": bool(valid and row["state"] == "Active"),
            "expires_at": row["expires_at"] if row else None,
            "proof": row["proof"] if row else None,
            "error_code": row["error_code"] if row else None,
        }

    def status(self, token):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token)
            u.identity.require_admin(actor)
            binding = self.configured(True)
            return self.view(u, u.reader_providers.get(actor.tenant_id, binding["id"]), binding)

    @staticmethod
    def record(u, actor, row, action, reason):
        u.reader_providers.event(actor, row, reason)
        u.operations.audit(
            actor,
            None,
            action,
            row["id"],
            {
                "reason": reason,
                "revision": row["revision"],
                "state": row["state"],
                "config_hash": row["config_hash"],
            },
        )

    def verify(self, token, revision, reason, key):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            u.identity.require_admin(actor)
            binding = self.configured(True)
            action = "reader.verify:" + binding["id"]
            old = u.identity.admin_replay(
                actor,
                action,
                key,
                Service.digest({"binding": binding, "revision": revision, "reason": reason}),
            )
            if old is not None:
                return self.view(u, u.reader_providers.get(actor.tenant_id, binding["id"]), binding)
            row = u.reader_providers.start(actor, binding, revision)
            self.record(u, actor, row, action, reason)
            u.identity.admin_remember(actor, action, key, {"id": binding["id"]})
            u.commit()
        proof, error = None, None
        try:
            proof = self.provider.verify()
            if binding.get("contract") == "restricted-serving-reader-v1" and proof != dict(
                identity="Matched",
                scope="Matched",
                permission_checks=34,
                permission_contract="restricted-serving-reader-v1",
                actual_negative_requests=False,
            ):
                raise ValueError("exact serving reader verification required")
        except Exception:
            error = "ProviderVerificationFailed"
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            u.identity.require_admin(actor)
            current = u.reader_providers.get(actor.tenant_id, binding["id"])
            if current["revision"] != row["revision"] or current["state"] != "Checking":
                raise Problem(
                    "ProviderVerificationSuperseded", 409, "검증이 회수되거나 대체되었습니다."
                )
            try:
                unchanged = self.configured(True) == binding
            except Problem:
                unchanged = False
            if not unchanged or not u.reader_providers.valid(current, binding):
                error = "ProviderAuthorityChanged"
            current = u.reader_providers.finish(
                current, "Failed" if error else "Verified", None if error else proof, error
            )
            self.record(u, actor, current, action + ".complete", reason)
            result = self.view(u, u.reader_providers.get(actor.tenant_id, binding["id"]), binding)
            u.commit()
            return result

    def change(self, token, state, revision, reason, key):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token, True)
            u.identity.require_admin(actor)
            binding = self.configured(state == "Active")
            row = u.reader_providers.get(actor.tenant_id, binding["id"])
            action = "reader." + state.lower() + ":" + binding["id"]
            old = u.identity.admin_replay(
                actor,
                action,
                key,
                Service.digest({"binding": binding, "revision": revision, "reason": reason}),
            )
            if old is not None:
                return self.view(u, row, binding)
            if not row or row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "provider revision이 변경되었습니다.")
            if state == "Active" and (
                row["state"] != "Verified"
                or not row["proof"]
                or not u.reader_providers.valid(row, binding)
            ):
                raise Problem(
                    "ProviderNotVerified", 409, "현재 설정의 유효한 검증 증거가 필요합니다."
                )
            row = u.reader_providers.change(actor, row, state)
            self.record(u, actor, row, action, reason)
            u.identity.admin_remember(actor, action, key, {"id": binding["id"]})
            result = self.view(u, u.reader_providers.get(actor.tenant_id, binding["id"]), binding)
            u.commit()
            return result

    def require(self, token, lease_id):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token)
            lease = u.access_credentials.lease(actor.tenant_id, lease_id, actor.id)
            binding = self.configured(True)
            row = u.reader_providers.get(actor.tenant_id, binding["id"])
            if (
                not row
                or row["state"] != "Active"
                or not u.reader_providers.valid(row, binding)
                or not reader_matches(lease, binding)
            ):
                raise Problem(
                    "ReaderProviderInactive", 503, "현재 실행 범위의 활성 provider가 필요합니다."
                )
            return row["revision"]
