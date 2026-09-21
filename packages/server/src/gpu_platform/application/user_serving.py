"""User programs join the existing serving lifecycle without inheriting trial-model trust."""

from gpu_platform_contracts.user_serving import PROFILE, UserServingDraft, serving_plan

from gpu_platform.application.service import Service
from gpu_platform.application.serving import ServingDeployments, draft_view
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem


def current_intent(u, owner, row):
    """Call after current owner authorization, inside the admission transaction."""
    intent = u.serving.user_intent(row["id"])
    if intent is None or not u.serving.user_authority_current(row, intent):
        raise Problem("PermissionRevoked", 403, "제출 이후 권한 변경을 확인하세요.")
    draft = UserServingDraft.model_validate(intent["draft"])
    policy, _ = UserWorkloadService.evaluate(u, owner, draft.spec)
    pinned = serving_plan(draft)
    if pinned != row["plan"]:
        raise Problem("ServingPlanChanged", 409, "사용자 추론 계획이 변경되었습니다.")
    return draft, policy


def user_intent_revoked(u, owner, row, runtime=None):
    if row["profile"] != PROFILE:
        return False
    try:
        _, policy = current_intent(u, owner, row)
        return runtime is not None and runtime["policy_sha256"] != policy["policy_sha256"]
    except Problem as error:
        if not 400 <= error.status < 500:
            raise
        return True


class UserServingService:
    def __init__(self, uow):
        self.uow = uow

    def create(self, credential, values, key):
        draft = UserServingDraft.model_validate(values)
        document = draft.model_dump(mode="json")
        with self.uow() as u:
            actor = ServingDeployments.actor(u, credential)
            project = draft.spec.project_id
            u.identity.authorize(actor, project, "submit")
            digest = Service.digest(document)
            cached = u.operations.replay(actor, project, "user-serving.create", key, digest)
            if cached is not None:
                # Read current lifecycle; a replay never restores a stopped deployment.
                return draft_view(u.serving.get(actor, cached["id"]))
            policy, _ = UserWorkloadService.evaluate(u, actor, draft.spec)
            pinned = serving_plan(draft)
            row = u.serving.create(
                actor,
                {
                    "project_id": str(project),
                    "name": draft.name,
                    "profile": PROFILE,
                    "pool_id": str(draft.spec.resources.pool_id),
                    "max_allocated_seconds": draft.spec.max_allocated_seconds,
                },
                pinned,
            )
            u.serving.create_user_intent(actor, row, document, policy["revision"])
            response = draft_view(row)
            u.operations.remember(actor, project, "user-serving.create", key, digest, response)
            u.operations.audit(
                actor,
                project,
                "user-serving.create",
                row["id"],
                {
                    "revision_sha256": pinned["revision_sha256"],
                    "options_sha256": pinned["options_sha256"],
                    "policy_revision": policy["revision"],
                },
            )
            u.commit()
            return response

    def intent(self, credential, identity):
        with self.uow() as u:
            actor = ServingDeployments.actor(u, credential)
            row = u.serving.get(actor, identity)
            u.identity.authorize(actor, row["project_id"], "cancel", row["owner_id"])
            intent = u.serving.user_intent(identity)
            if intent is None:
                raise Problem("NotFound", 404, "사용자 추론 명세가 없습니다.")
            return {"deployment_id": str(identity), "draft": intent["draft"]}
