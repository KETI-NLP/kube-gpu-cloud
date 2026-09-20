"""Explicit restore creates one immutable child intent; existing start admits it atomically."""

import copy
import hashlib

from gpu_platform_contracts.planning import revision_document
from gpu_platform_contracts.workloads import WorkloadSpec

from gpu_platform.application.service import Service
from gpu_platform.application.user_workloads import UserWorkloadService, view
from gpu_platform.domain.models import Problem


def remaining(u, actor, parent):
    if not parent.get("execution"):
        raise Problem("UserCheckpointUnverified", 409, "부모 실행이 필요합니다.")
    w = u.workloads.get(actor, parent["execution"]["workload_id"], lock=True)
    budget = u.accounting.workload_time(w)
    if (
        w["phase"] != "Finished"
        or w["release_state"] != "ReleaseVerified"
        or w["outcome"] != "Succeeded"
        or budget["provisional"]
        or budget["remaining_ms"] < 1000
        or u.identity.workload_revoked(w)
    ):
        raise Problem(
            "UserCheckpointBudgetUnavailable",
            409,
            "부모의 확정 반환과 유효한 잔여 시간이 필요합니다.",
        )
    return budget["remaining_ms"] // 1000 * 1000


def guard_restore(u, actor, row, restore):
    parent = u.user_workloads.get(actor, restore["parent_submission_id"])
    if (
        remaining(u, actor, parent) < restore["remaining_ms"]
        or row["spec"]["max_allocated_seconds"] * 1000 != restore["remaining_ms"]
        or not u.user_checkpoints.group(restore["source_attempt_id"])
    ):
        raise Problem("UserCheckpointBudgetUnavailable", 409, "복원 예산/계보가 다릅니다.")


class UserCheckpointService:
    def __init__(self, uow):
        self.uow = uow

    def read(self, token, identity):
        with self.uow() as u:
            actor = UserWorkloadService.actor(u, token)
            row = u.user_workloads.get(actor, identity)
            u.identity.authorize(actor, row["project_id"], "view", row["owner_id"])
            return u.user_checkpoints.view(row)

    def commit(self, token, agent_id, attempt, body):
        with self.uow() as u:
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            result = u.user_checkpoints.commit(agent, attempt, body)
            u.commit()
            return result

    def restore(self, token, identity, revision, key, reason):
        with self.uow() as u:
            actor = UserWorkloadService.actor(u, token)
            parent = u.user_workloads.get(actor, identity)
            project = parent["project_id"]
            u.identity.authorize(actor, project, "submit")
            if actor.id != parent["owner_id"]:
                raise Problem("Forbidden", 403, "원래 제출자만 복원할 수 있습니다.")
            u.credit_execution.lock(actor.tenant_id)
            action, hashed = (
                f"user-checkpoint.restore:{identity}",
                Service.digest({"revision": revision, "reason": reason}),
            )
            cached = u.operations.replay(actor, project, action, key, hashed)
            if cached is not None:
                return cached
            parent = u.user_workloads.get(actor, identity, lock=True)
            if parent["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "부모 작업 revision이 변경되었습니다.")
            budget = remaining(u, actor, parent)
            group = u.user_checkpoints.group(parent["execution"]["attempt_id"])
            if not group:
                raise Problem("UserCheckpointUnverified", 409, "양 rank checkpoint가 필요합니다.")
            document = copy.deepcopy(parent["spec"])
            document["max_allocated_seconds"] = budget // 1000
            spec = WorkloadSpec.model_validate(document)
            policy, plan = UserWorkloadService.evaluate(u, actor, spec)
            agent = u.user_workloads.execution_agent(
                actor, project, spec, parent["execution"]["agent_id"]
            )
            if agent["routing"]["configuration_sha256"] != group["body"]["configuration_sha256"]:
                raise Problem(
                    "UserCheckpointStorageChanged",
                    409,
                    "원본 checkpoint 실행/저장소 scope가 필요합니다.",
                )
            child = u.user_workloads.create(
                actor, revision_document(spec), plan, policy["revision"]
            )
            u.user_checkpoints.link(child, parent, group, budget)
            response = {
                "submission": view(child),
                "parent_submission_id": str(identity),
                "source_attempt_id": str(group["attempt_id"]),
                "remaining_ms": budget,
                "execution_started": False,
            }
            u.operations.remember(actor, project, action, key, hashed, response)
            u.operations.audit(
                actor,
                project,
                "user-checkpoint.restore",
                child["id"],
                {"parent_submission_id": str(identity), "remaining_ms": budget, "reason": reason},
            )
            u.commit()
            return response
