"""Operator preparation, with no database transaction held during cluster reads."""

from gpu_platform_contracts.planning import DraftError
from pydantic import ValidationError

from gpu_platform.application.service import Service
from gpu_platform.application.serving import draft_view
from gpu_platform.application.serving_groups import ServingGroupService
from gpu_platform.application.user_serving import current_intent
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem


def prepare_operation(deployment_id, revision, profile_id):
    return f"user-serving.prepare:{deployment_id}", Service.digest(
        {"revision": revision, "profile_id": str(profile_id)}
    )


def replay_view(row, cached):
    # Historical preparation is not a claim that a stopped deployment is executable.
    return {"group_id": cached["group_id"], "deployment": draft_view(row)}


class UserServingPrepareService:
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    def prepare(self, credential, deployment_id, revision, profile_id, key):
        action, digest = prepare_operation(deployment_id, revision, profile_id)
        with self.uow() as u:
            actor = UserWorkloadService.actor(u, credential, exclusive=True)
            u.identity.require_admin(actor)
            u.credit_execution.lock(actor.tenant_id)
            row = u.serving.get(actor, deployment_id, lock=True)
            if row["profile"] != "user-lws-v1":
                raise Problem("UserServingProfileRequired", 409, "사용자 추론 배포가 필요합니다.")
            cached = u.operations.replay(actor, row["project_id"], action, key, digest)
            if cached is not None:
                return replay_view(row, cached)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            if row["state"] != "Reserved":
                raise Problem("ServingNotReserved", 409, "미전송 예약 상태가 필요합니다.")
            owner = u.identity.for_admission(actor.tenant_id, row["owner_id"])
            u.identity.authorize(owner, row["project_id"], "submit")
            draft, policy = current_intent(u, owner, row)
            registered = u.serving_placements.latest(actor.tenant_id, deployment_id, profile_id)
            if registered:
                u.serving_placements.active(registered, u.credit_management.now())
        if self.catalog is None:
            raise Problem("UserServingCatalogUnavailable", 503, "운영 실행 catalog가 필요합니다.")
        bound, runtime, gateway = (
            self.catalog.registered_placement(registered, row, draft, policy)
            if registered
            else self.catalog.placement(profile_id, row, draft, policy)
        )
        # Reauthenticate administrator and owner, CAS, policy validation and quota/Credit
        # replacement all happen again in the same transaction that stores the group.
        try:
            return ServingGroupService(self.uow).prepare(
                credential,
                deployment_id,
                revision,
                bound,
                key,
                user_runtime=runtime,
                user_gateway=gateway,
                operator_profile=profile_id,
                placement_record=registered,
                placement_catalog=self.catalog,
            )
        except (DraftError, ValidationError):
            raise Problem(
                "UserServingPlacementInvalid", 409, "현재 정책과 실행 바인딩을 확인하세요."
            ) from None
