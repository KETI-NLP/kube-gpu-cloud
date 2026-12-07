"""Operator-owned durable placement approvals; no credential or cluster mutation."""

from gpu_platform_contracts.serving_placements import ServingPlacementPublication

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving_groups import stop_group
from gpu_platform.application.user_serving import current_intent
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem


def placement_view(u, row):
    if row is None:
        raise Problem("NotFound", 404, "등록된 실행 위치가 없습니다.")
    try:
        u.serving_placements.active(row, u.credit_management.now())
        active = True
    except Problem:
        active = False
    return public({**row, "active": active})


class ServingPlacementService:
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    @staticmethod
    def access(u, credential, deployment_id, *, write=False):
        actor = UserWorkloadService.actor(u, credential, exclusive=write)
        u.identity.require_admin(actor)
        if write:
            u.credit_execution.lock(actor.tenant_id)
        row = u.serving.get(actor, deployment_id, lock=write)
        if row["profile"] != "user-lws-v1":
            raise Problem("UserServingProfileRequired", 409, "사용자 추론 배포가 필요합니다.")
        return actor, row

    def get(self, credential, deployment_id, profile_id):
        with self.uow() as u:
            actor, _ = self.access(u, credential, deployment_id)
            return placement_view(
                u, u.serving_placements.latest(actor.tenant_id, deployment_id, profile_id)
            )

    def listing(self, credential, deployment_id, *, after=None, limit=50):
        with self.uow() as u:
            actor, _ = self.access(u, credential, deployment_id)
            rows = u.serving_placements.listing(actor.tenant_id, deployment_id, after, limit + 1)
            return {
                "items": [placement_view(u, r) for r in rows[:limit]],
                "next_after_id": str(rows[limit - 1]["profile_id"]) if len(rows) > limit else None,
            }

    def history(self, credential, deployment_id, profile_id, *, after=0, limit=50):
        with self.uow() as u:
            actor, _ = self.access(u, credential, deployment_id)
            placement_view(
                u, u.serving_placements.latest(actor.tenant_id, deployment_id, profile_id)
            )
            rows = u.serving_placements.history(
                actor.tenant_id, deployment_id, profile_id, after, limit + 1
            )
            return {
                "items": [placement_view(u, r) for r in rows[:limit]],
                "next_after_generation": rows[limit - 1]["generation"]
                if len(rows) > limit
                else None,
            }

    def check(self, credential, deployment_id, profile_id, revision, generation):
        """Observe dependencies BEFORE reserve, without starting the 30s window.

        This optional operator tool is not an admission receipt, cache or lease.
        The existing prepare/worker/native paths still repeat their own gates.
        No DB transaction is held during cluster GETs, and no state is written.
        """

        def snapshot(u):
            actor, deployment = self.access(u, credential, deployment_id)
            if deployment["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            if deployment["state"] not in {"Draft", "Reserved"}:
                raise Problem(
                    "UserServingAlreadyPrepared", 409, "준비 전 배포만 검사할 수 있습니다."
                )
            record = u.serving_placements.latest(actor.tenant_id, deployment_id, profile_id)
            if record is None:
                raise Problem("NotFound", 404, "등록된 실행 위치가 없습니다.")
            if record["generation"] != generation:
                raise Problem("RevisionMismatch", 412, "실행 위치 승인 세대가 변경되었습니다.")
            u.serving_placements.active(record, u.credit_management.now())
            owner = u.identity.for_admission(actor.tenant_id, deployment["owner_id"])
            u.identity.authorize(owner, deployment["project_id"], "submit")
            draft, policy = current_intent(u, owner, deployment)
            u.serving_incidents.require_launch_allowed(record["profile"]["runtime"])
            # Publication already targets the next Reserved revision for a Draft.
            # Only that expected revision is used for resolution; no row/ID is made.
            prospective = {
                **deployment,
                "revision": deployment["revision"] + (deployment["state"] == "Draft"),
            }
            return actor, prospective, record, draft, policy

        with self.uow() as u:
            actor, prospective, record, draft, policy = snapshot(u)
        if self.catalog is None:
            raise Problem(
                "UserServingCatalogUnavailable", 503, "고정 transport catalog가 필요합니다."
            )
        catalog = self.catalog
        stamp = catalog.placement_stamp(record["profile"])
        if stamp != record["catalog_sha256"]:
            raise Problem(
                "UserServingPlacementCatalogChanged", 409, "승인한 transport catalog와 다릅니다."
            )
        catalog.registered_placement(record, prospective, draft, policy)
        with self.uow() as u:
            current_actor, current, latest, current_draft, current_policy = snapshot(u)
            if latest["id"] != record["id"]:
                raise Problem(
                    "UserServingPlacementChanged", 409, "조회 중 실행 위치가 변경되었습니다."
                )
            if (
                current_actor != actor
                or current != prospective
                or current_draft != draft
                or current_policy != policy
            ):
                raise Problem(
                    "UserServingPlacementStale", 409, "조회 중 명세/권한/정책이 변경되었습니다."
                )
            if self.catalog is not catalog or catalog.placement_stamp(latest["profile"]) != stamp:
                raise Problem(
                    "UserServingPlacementCatalogChanged", 409, "조회 중 transport가 변경되었습니다."
                )
        return {
            "deployment_id": str(deployment_id),
            "deployment_revision": revision,
            "expected_reserved_revision": prospective["revision"],
            "profile_id": str(profile_id),
            "placement_generation": generation,
            "placement_dependencies_observed": True,
            "reservation_created": False,
            "execution_enabled": False,
            "admission_authorized": False,
        }

    def publish(self, credential, deployment_id, profile_id, values, revision, key):
        body = ServingPlacementPublication.model_validate(values)
        profile = body.profile.model_dump(mode="json")
        action = f"user-serving.placement-publish:{deployment_id}:{profile_id}"
        digest = Service.digest({"body": body.model_dump(mode="json"), "revision": revision})
        with self.uow() as u:
            actor, deployment = self.access(u, credential, deployment_id, write=True)
            u.serving_placements.lock(profile_id)
            old = u.serving_placements.latest(actor.tenant_id, deployment_id, profile_id)
            replay = u.operations.replay(actor, deployment["project_id"], action, key, digest)
            if replay is not None:
                return placement_view(u, old)
            if (old["generation"] if old else 0) != revision:
                raise Problem("RevisionMismatch", 412, "실행 위치 승인 세대가 변경되었습니다.")
            if deployment["state"] not in {"Draft", "Reserved"}:
                raise Problem(
                    "UserServingAlreadyPrepared", 409, "준비 전 배포만 승인할 수 있습니다."
                )
            expected_revision = deployment["revision"] + (deployment["state"] == "Draft")
            expected = {
                "profile_id": profile_id,
                "deployment_id": deployment_id,
                "tenant_id": actor.tenant_id,
                "project_id": deployment["project_id"],
                "pool_id": deployment["pool_id"],
                "revision": expected_revision,
            }
            if any(str(profile[k]) != str(v) for k, v in expected.items()):
                raise Problem(
                    "UserServingPlacementScopeMismatch",
                    409,
                    "현재 배포 범위/예상 revision이 다릅니다.",
                )
            owner = u.identity.for_admission(actor.tenant_id, deployment["owner_id"])
            u.identity.authorize(owner, deployment["project_id"], "submit")
            _, policy = current_intent(u, owner, deployment)
            runtime = body.profile.runtime
            if (
                runtime.revision_sha256 != deployment["plan"]["revision_sha256"]
                or runtime.policy_sha256 != policy["policy_sha256"]
            ):
                raise Problem("UserServingPlacementStale", 409, "승인 명세/정책이 변경되었습니다.")
            if not runtime.issued_at <= u.credit_management.now() < runtime.expires_at:
                raise Problem("UserServingPlacementExpired", 409, "승인 기한이 아닙니다.")
            if self.catalog is None:
                raise Problem(
                    "UserServingCatalogUnavailable", 503, "고정 transport catalog가 필요합니다."
                )
            # This computes a local immutable descriptor; no network I/O in this transaction.
            stamp = self.catalog.placement_stamp(profile)
            row = u.serving_placements.append(
                actor,
                deployment,
                profile,
                Service.digest(profile),
                stamp,
                revision + 1,
                body.reason,
                "Approved",
            )
            u.operations.audit(
                actor,
                deployment["project_id"],
                "user-serving.placement-publish",
                row["id"],
                {
                    "profile_id": str(profile_id),
                    "generation": row["generation"],
                    "profile_sha256": row["profile_sha256"],
                    "catalog_sha256": stamp,
                },
            )
            u.operations.remember(
                actor, deployment["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return placement_view(u, row)

    def revoke(self, credential, deployment_id, profile_id, revision, key, reason):
        action = f"user-serving.placement-revoke:{deployment_id}:{profile_id}"
        digest = Service.digest({"revision": revision, "reason": reason})
        with self.uow() as u:
            actor, deployment = self.access(u, credential, deployment_id, write=True)
            u.serving_placements.lock(profile_id)
            old = u.serving_placements.latest(actor.tenant_id, deployment_id, profile_id)
            replay = u.operations.replay(actor, deployment["project_id"], action, key, digest)
            if replay is not None:
                return placement_view(u, old)
            if old is None or old["generation"] != revision:
                raise Problem("RevisionMismatch", 412, "실행 위치 승인 세대가 변경되었습니다.")
            if old["state"] != "Approved":
                raise Problem("UserServingPlacementInactive", 409, "이미 철회된 승인입니다.")
            row = u.serving_placements.append(
                actor,
                deployment,
                old["profile"],
                old["profile_sha256"],
                old["catalog_sha256"],
                revision + 1,
                reason,
                "Revoked",
            )
            if u.serving_placements.linked(old):
                stop_group(u, actor, deployment, "PermissionRevoked")
            u.operations.audit(
                actor,
                deployment["project_id"],
                "user-serving.placement-revoke",
                row["id"],
                {"profile_id": str(profile_id), "generation": row["generation"]},
            )
            u.operations.remember(
                actor, deployment["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return placement_view(u, row)
