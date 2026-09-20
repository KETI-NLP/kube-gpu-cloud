"""User execution start is an atomic replacement of optional preparation, never a mode change."""

from datetime import datetime

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.user_cpu import require_cpu_execution
from gpu_platform_contracts.user_training import require_training_execution
from gpu_platform_contracts.workloads import PolicySnapshot

from gpu_platform.application.admission import reserve_resources
from gpu_platform.application.service import Service
from gpu_platform.application.user_workloads import UserWorkloadService, view
from gpu_platform.domain.models import Problem


class UserExecutionService:
    def __init__(self, uow):
        self.uow = uow

    def start(self, token, identity, revision, key):
        with self.uow() as u:
            actor = UserWorkloadService.actor(u, token)
            row = u.user_workloads.get(actor, identity)
            project = row["project_id"]
            u.identity.authorize(actor, project, "cancel", row["owner_id"])
            owner = u.identity.for_admission(actor.tenant_id, row["owner_id"])
            u.identity.authorize(owner, project, "submit")
            u.credit_execution.lock(actor.tenant_id)
            action = f"user-workload.start:{identity}"
            digest = Service.digest({"revision": revision})
            cached = u.operations.replay(actor, project, action, key, digest)
            if cached is not None:
                return cached
            row = u.user_workloads.get(actor, identity, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "작업 revision이 변경되었습니다.")
            if row["state"] not in {"AwaitingAdmission", "Reserved"}:
                raise Problem("UserWorkloadNotStartable", 409, "미실행 작업만 시작할 수 있습니다.")
            if u.identity.workload_revoked({**row, "submitter_id": row["owner_id"]}):
                raise Problem("PermissionRevoked", 403, "제출 후 권한이 철회되었습니다.")
            try:
                training = row["spec"]["adapter"] == "torchrun-v1"
                spec = (require_training_execution if training else require_cpu_execution)(
                    row["spec"]
                )
            except DraftError as error:
                raise Problem(
                    error.code, 422, "승인된 CPU 또는 2노드 학습 capability가 필요합니다."
                ) from None
            policy, _ = UserWorkloadService.evaluate(u, owner, spec)
            restore = u.user_checkpoints.restore(row["id"])
            if restore:
                from gpu_platform.application.user_checkpoints import guard_restore

                guard_restore(u, owner, row, restore)
            agent = u.user_workloads.execution_agent(
                owner, project, spec, restore["agent_id"] if restore else None
            )
            if (
                restore
                and agent["routing"]["configuration_sha256"]
                != restore["context"]["configuration_sha256"]
            ):
                raise Problem("UserCheckpointStorageChanged", 409, "원본 복원 scope가 필요합니다.")
            if not u.credit_execution.mode(actor.tenant_id)["enabled"]:
                raise Problem("CreditEnforcementDisabled", 409, "Credit 집행 설정이 필요합니다.")
            if row["state"] == "Reserved":
                link = row["reservation"]
                old = u.workloads.get(owner, link["workload_id"], lock=True)
                u.policy.lock_reservation(old["attempt_id"])
                if (
                    str(old["attempt_id"]) != link["attempt_id"]
                    or datetime.fromisoformat(link["expires_at"]) <= u.credit_management.now()
                    or not u.user_workloads.unissued(old)
                ):
                    raise Problem(
                        "UserReservationUnverified", 409, "유효한 미전송 예약이 필요합니다."
                    )
                old = u.workloads.cancel(old["id"])
                u.policy.release(old["attempt_id"])
                u.credit_execution.sync(old, release=True)
                u.workloads.observe(old["id"], old["generation"], True)
            accounting = {
                "project_id": str(project),
                "kind": "user-torchrun" if training else "user-container",
                "submission_id": str(identity),
                "revision_sha256": row["revision_sha256"],
                "policy_sha256": policy["policy_sha256"],
                "resources": spec.resources.model_dump(mode="json"),
                "limits": {"max_allocated_ms": spec.max_allocated_seconds * 1000},
            }
            wid, _ = u.workloads.create(
                owner,
                accounting,
                coordinator="user-training" if training else "user-cpu",
                agent_id=agent["id"],
            )
            w = u.workloads.get(owner, wid, lock=True)
            grant = reserve_resources(u, owner, w, accounting["limits"]["max_allocated_ms"])
            if (
                datetime.fromisoformat(grant["start_before"])
                > PolicySnapshot.model_validate(policy["policy"]).expires_at
            ):
                raise Problem("PolicyWindowTooShort", 409, "시작 창을 포함하는 정책이 필요합니다.")
            context = {"spec": row["spec"], "policy": policy["policy"]}
            if restore:
                context["checkpoint_restore"] = restore["context"]
            if agent["routing"]:
                from gpu_platform_contracts.training_routes import parse_route

                route = parse_route(agent["routing"])
                if route.valid_until < datetime.fromisoformat(grant["start_before"]):
                    raise Problem(
                        "AgentRouteWindowTooShort", 409, "시작 창을 포함하는 route가 필요합니다."
                    )
                context["route"] = agent["routing"]
                if training:
                    context["configuration_sha256"] = route.configuration_sha256
            row = u.user_workloads.start(owner, row, w, policy, agent)
            u.operations.create(
                owner,
                project,
                wid,
                w["attempt_id"],
                "Authorize",
                w["generation"],
                {**grant, "user_workload": context},
            )
            response = view(row)
            u.operations.remember(actor, project, action, key, digest, response)
            u.operations.audit(
                actor,
                project,
                "user-workload.start",
                identity,
                {"workload_id": str(wid), "policy_revision": policy["revision"]},
            )
            u.commit()
            return response


def check_execution_policy(u, actor, w):
    """A published replacement fences this attempt; Stop never depends on this check."""
    if w["coordinator"] not in {"user-cpu", "user-training"}:
        return
    from gpu_platform_contracts.workloads import WorkloadSpec

    row = u.user_workloads.get(actor, w["spec"]["submission_id"])
    restore = u.user_checkpoints.restore(row["id"])
    if restore:
        from gpu_platform.application.user_checkpoints import guard_restore

        guard_restore(u, actor, row, restore)
    spec = WorkloadSpec.model_validate(row["spec"])
    current, _ = UserWorkloadService.evaluate(u, actor, spec)
    u.user_workloads.execution_agent(actor, w["project_id"], spec, row["execution"]["agent_id"])
    if current["policy_sha256"] != w["spec"]["policy_sha256"]:
        raise Problem("UserExecutionPolicyChanged", 409, "실행 정책이 변경되었습니다.")


def before_dispatch(uow, delivery):
    """Recheck authority under the same locks used by policy/principal mutations."""
    if delivery.action != "Authorize" or not delivery.payload.get("user_workload"):
        return True
    from uuid import UUID

    from gpu_platform.domain.models import Actor

    actor = Actor(delivery.tenant_id, UUID(delivery.payload["submitter_id"]), "worker")
    with uow() as u:
        u.credit_execution.lock(actor.tenant_id)
        w = u.workloads.get(actor, delivery.workload_id, lock=True)
        if w["generation"] != delivery.generation or w["desired"] != "Run":
            return False
        try:
            owner = u.identity.for_admission(actor.tenant_id, w["submitter_id"])
            u.identity.authorize(owner, w["project_id"], "submit")
            if u.identity.workload_revoked(w):
                raise Problem("PermissionRevoked", 403, "권한이 철회되었습니다.")
            check_execution_policy(u, owner, w)
        except Problem:
            w = u.workloads.cancel(w["id"], "PermissionRevoked")
            u.operations.create(
                actor, w["project_id"], w["id"], w["attempt_id"], "Stop", w["generation"]
            )
            u.operations.audit(actor, w["project_id"], "user-workload.execution-fenced", w["id"])
            u.commit()
            return False
        return True
