"""Operator-owned engine registry; publication never invokes a backend."""

from gpu_platform_contracts.serving_engine_profiles import ServingEngineProfilePublication

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem


def engine_profile_view(u, row):
    if row is None:
        raise Problem("NotFound", 404, "등록된 engine profile이 없습니다.")
    try:
        u.serving_engine_profiles.active(row, u.credit_management.now())
        active = True
    except Problem:
        active = False
    return public({**row, "active": active})


class ServingEngineProfileService:
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    @staticmethod
    def access(u, credential, project_id, *, write=False):
        actor = UserWorkloadService.actor(u, credential, exclusive=write)
        u.identity.require_admin(actor)
        if write:
            u.credit_execution.lock(actor.tenant_id)
        project = u.identity.project_exists(actor, project_id, lock=write)
        return actor, project

    def get(self, credential, project_id, profile_id):
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id)
            return engine_profile_view(
                u, u.serving_engine_profiles.latest(actor.tenant_id, project_id, profile_id)
            )

    def listing(self, credential, project_id, *, after=None, limit=50):
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id)
            rows = u.serving_engine_profiles.listing(actor.tenant_id, project_id, after, limit + 1)
            return {
                "items": [engine_profile_view(u, r) for r in rows[:limit]],
                "next_after_id": str(rows[limit - 1]["profile_id"]) if len(rows) > limit else None,
            }

    def history(self, credential, project_id, profile_id, *, after=0, limit=50):
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id)
            engine_profile_view(
                u, u.serving_engine_profiles.latest(actor.tenant_id, project_id, profile_id)
            )
            rows = u.serving_engine_profiles.history(
                actor.tenant_id, project_id, profile_id, after, limit + 1
            )
            return {
                "items": [engine_profile_view(u, r) for r in rows[:limit]],
                "next_after_generation": rows[limit - 1]["generation"]
                if len(rows) > limit
                else None,
            }

    def publish(self, credential, project_id, profile_id, values, revision, key):
        body = ServingEngineProfilePublication.model_validate(values)
        profile = body.profile.model_dump(mode="json")
        action = f"user-serving.engine-profile-publish:{project_id}:{profile_id}"
        request = Service.digest({"body": body.model_dump(mode="json"), "revision": revision})
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id, write=True)
            u.serving_engine_profiles.lock(profile_id)
            old = u.serving_engine_profiles.latest(actor.tenant_id, project_id, profile_id)
            replay = u.operations.replay(actor, project_id, action, key, request)
            if replay is not None:
                return engine_profile_view(
                    u, u.serving_engine_profiles.get(actor.tenant_id, replay["id"])
                )
            if (old["generation"] if old else 0) != revision:
                raise Problem("RevisionMismatch", 412, "engine profile 세대가 변경되었습니다.")
            expected = {
                "profile_id": profile_id,
                "tenant_id": actor.tenant_id,
                "project_id": project_id,
            }
            if any(str(profile[k]) != str(v) for k, v in expected.items()):
                raise Problem(
                    "UserServingEngineProfileScopeMismatch", 409, "engine profile 범위가 다릅니다."
                )
            if not body.profile.issued_at <= u.credit_management.now() < body.profile.expires_at:
                raise Problem("UserServingEngineProfileExpired", 409, "승인 기한이 아닙니다.")
            if self.catalog is None:
                raise Problem(
                    "UserServingCatalogUnavailable", 503, "로컬 신뢰 catalog가 필요합니다."
                )
            stamp = self.catalog.engine_profile_stamp(profile)
            row = u.serving_engine_profiles.append(
                actor,
                project_id,
                profile,
                Service.digest(profile),
                stamp,
                revision + 1,
                body.reason,
                "Approved",
            )
            u.operations.audit(
                actor,
                project_id,
                "user-serving.engine-profile-publish",
                row["id"],
                {
                    "profile_id": str(profile_id),
                    "generation": row["generation"],
                    "profile_sha256": row["profile_sha256"],
                    "catalog_sha256": stamp,
                },
            )
            u.operations.remember(actor, project_id, action, key, request, {"id": str(row["id"])})
            u.commit()
            return engine_profile_view(u, row)

    def revoke(self, credential, project_id, profile_id, revision, key, reason):
        action = f"user-serving.engine-profile-revoke:{project_id}:{profile_id}"
        request = Service.digest({"revision": revision, "reason": reason})
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id, write=True)
            u.serving_engine_profiles.lock(profile_id)
            old = u.serving_engine_profiles.latest(actor.tenant_id, project_id, profile_id)
            replay = u.operations.replay(actor, project_id, action, key, request)
            if replay is not None:
                return engine_profile_view(
                    u, u.serving_engine_profiles.get(actor.tenant_id, replay["id"])
                )
            if old is None or old["generation"] != revision:
                raise Problem("RevisionMismatch", 412, "engine profile 세대가 변경되었습니다.")
            if old["state"] != "Approved":
                raise Problem("UserServingEngineProfileInactive", 409, "이미 철회된 승인입니다.")
            row = u.serving_engine_profiles.append(
                actor,
                project_id,
                old["profile"],
                old["profile_sha256"],
                old["catalog_sha256"],
                revision + 1,
                reason,
                "Revoked",
            )
            u.operations.audit(
                actor,
                project_id,
                "user-serving.engine-profile-revoke",
                row["id"],
                {"profile_id": str(profile_id), "generation": row["generation"]},
            )
            u.operations.remember(actor, project_id, action, key, request, {"id": str(row["id"])})
            u.commit()
            return engine_profile_view(u, row)
