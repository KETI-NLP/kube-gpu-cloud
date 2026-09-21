"""Audited registry CAS, read-only verification outside locks, caller-scoped credentials."""

import hashlib
import secrets

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving import ServingDeployments
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_backends import (
    TOKEN_PREFIX,
    backend_revision,
    descriptor_for,
    select_backend,
)
from gpu_platform.domain.serving_invocations import validate_witness


def backend_view(row):
    return public(
        {
            **{
                k: row[k]
                for k in (
                    "id",
                    "deployment_id",
                    "group_id",
                    "descriptor",
                    "created_at",
                    "revoked_at",
                )
            },
            "revision": backend_revision(row),
            "state": "Active" if row["revoked_at"] is None else "Revoked",
            "launch_authority": False,
        }
    )


def credential_view(row):
    return public(
        {
            k: row[k]
            for k in ("id", "backend_id", "audience", "issued_at", "expires_at", "revoked_at")
        }
    )


class ServingBackendService:
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    @staticmethod
    def admin(u, credential, deployment_id):
        actor = u.identity.authenticate(
            hashlib.sha256(credential.encode()).hexdigest(), exclusive=True
        )
        u.identity.require_admin(actor)
        deployment = u.serving.get(actor, deployment_id)
        u.credit_execution.lock(actor.tenant_id)
        deployment = u.serving.get(actor, deployment_id, lock=True)
        return actor, deployment

    def get(self, credential, deployment_id):
        with self.uow() as u:
            actor = ServingDeployments.actor(u, credential)
            deployment = u.serving.get(actor, deployment_id)
            if not actor.policy_admin:
                u.identity.authorize(actor, deployment["project_id"], "view")
            row = u.serving_backends.latest(actor.tenant_id, deployment_id)
            if row is None:
                raise Problem("NotFound", 404, "등록된 backend가 없습니다.")
            if row["descriptor"].get("contract") == "user-serving-json-backend-v1":
                raise Problem("NotFound", 404, "사용자 backend 전용 경로를 사용하세요.")
            return backend_view(row)

    @staticmethod
    def expected(previous, revision):
        if backend_revision(previous) != revision:
            raise Problem("RevisionMismatch", 412, "backend revision이 변경되었습니다.")

    def register(self, credential, deployment_id, values, key):
        action = f"serving.backend-register:{deployment_id}"
        digest = Service.digest(values)
        with self.uow() as u:
            actor, deployment = self.admin(u, credential, deployment_id)
            old = u.operations.replay(actor, deployment["project_id"], action, key, digest)
            if old is not None:
                return backend_view(u.serving_backends.get(actor.tenant_id, old["id"]))
            previous = u.serving_backends.latest(actor.tenant_id, deployment_id)
            self.expected(previous, values["revision"])
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            ServingInvocationService.live(u, actor, deployment, group)
            descriptor, engine = descriptor_for(self.catalog, values["profile_id"], group)
        try:
            witness = engine.witness(group)
        except Exception:
            raise Problem(
                "ServingBackendUnverified", 503, "현재 두 rank 엔진을 검증할 수 없습니다."
            ) from None
        with self.uow() as u:
            actor, deployment = self.admin(u, credential, deployment_id)
            old = u.operations.replay(actor, deployment["project_id"], action, key, digest)
            if old is not None:
                return backend_view(u.serving_backends.get(actor.tenant_id, old["id"]))
            previous = u.serving_backends.latest(actor.tenant_id, deployment_id)
            self.expected(previous, values["revision"])
            current = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
            ServingInvocationService.live(u, actor, deployment, current)
            after, _ = descriptor_for(self.catalog, values["profile_id"], current)
            if descriptor != after:
                raise Problem(
                    "ServingBackendChanged", 409, "검증 중 backend 설정이 변경되었습니다."
                )
            witness = validate_witness(witness, current, u.credit_management.now())
            row = u.serving_backends.register(actor, current, descriptor, witness, previous)
            u.operations.audit(
                actor,
                current["project_id"],
                "serving.backend-registered",
                row["id"],
                {"reason": values["reason"], "revision": backend_revision(row)},
            )
            u.operations.remember(
                actor, current["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return backend_view(row)

    def revoke(self, credential, deployment_id, values, key):
        action = f"serving.backend-revoke:{deployment_id}"
        digest = Service.digest(values)
        with self.uow() as u:
            actor, deployment = self.admin(u, credential, deployment_id)
            old = u.operations.replay(actor, deployment["project_id"], action, key, digest)
            if old is not None:
                return backend_view(u.serving_backends.get(actor.tenant_id, old["id"]))
            row = u.serving_backends.latest(actor.tenant_id, deployment_id)
            if (
                row is not None
                and row["descriptor"].get("contract") == "user-serving-json-backend-v1"
            ):
                raise Problem("NotFound", 404, "사용자 backend 전용 경로를 사용하세요.")
            self.expected(row, values["revision"])
            if row is None:
                raise Problem("NotFound", 404, "등록된 backend가 없습니다.")
            row = u.serving_backends.revoke(row)
            u.operations.audit(
                actor,
                deployment["project_id"],
                "serving.backend-revoked",
                row["id"],
                {"reason": values["reason"]},
            )
            u.operations.remember(
                actor, deployment["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return backend_view(row)

    def issue_credential(self, credential, deployment_id):
        with self.uow() as u:
            # Only management credentials can mint/rotate a delegated credential.
            actor = ServingDeployments.actor(u, credential)
            deployment = u.serving.get(actor, deployment_id)
            u.identity.authorize(actor, deployment["project_id"], "submit")
            u.credit_execution.lock(actor.tenant_id)
            deployment = u.serving.get(actor, deployment_id, lock=True)
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            ServingInvocationService.live(u, actor, deployment, group)
            backend, _ = select_backend(u.serving_backends, self.catalog, group, None)
            if backend is None:
                raise Problem("ServingBackendInactive", 503, "등록된 backend가 필요합니다.")
            secret = TOKEN_PREFIX + secrets.token_urlsafe(32)
            row = u.serving_backends.issue_credential(
                actor, backend, group, secret, u.credit_management.now()
            )
            u.operations.audit(
                actor,
                deployment["project_id"],
                "serving.invocation-credential-issued",
                row["id"],
                {"backend_id": str(backend["id"])},
            )
            u.commit()
            return {**credential_view(row), "token": secret}

    def revoke_credential(self, credential, deployment_id, credential_id):
        with self.uow() as u:
            actor = ServingDeployments.actor(u, credential)
            deployment = u.serving.get(actor, deployment_id)
            u.identity.authorize(actor, deployment["project_id"], "submit")
            u.credit_execution.lock(actor.tenant_id)
            u.serving.get(actor, deployment_id, lock=True)
            row, changed = u.serving_backends.revoke_credential(actor, deployment_id, credential_id)
            if changed:
                u.operations.audit(
                    actor,
                    deployment["project_id"],
                    "serving.invocation-credential-revoked",
                    row["id"],
                    {},
                )
            u.commit()
            return credential_view(row)
