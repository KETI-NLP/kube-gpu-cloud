import copy
import hashlib

from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem


class CheckpointService:
    def __init__(self, uow):
        self.uow = uow

    def read(self, token, workload_id):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            w = u.workloads.get(actor, workload_id)
            u.identity.authorize(actor, w["project_id"], "view")
            return u.checkpoints.list(w)

    def lineage(self, token, workload_id):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            w = u.workloads.get(actor, workload_id)
            u.identity.authorize(actor, w["project_id"], "view")
            return u.checkpoints.lineage(actor, w)

    def commit(self, token, agent_id, attempt, body):
        with self.uow() as u:
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            result = u.checkpoints.commit(agent, attempt, body)
            u.commit()
            return result

    def resume(self, token, workload_id, revision, key, values):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            parent = u.workloads.get(actor, workload_id)
            u.identity.authorize(actor, parent["project_id"], "submit")
            if actor.id != parent["submitter_id"]:
                raise Problem("Forbidden", 403, "원래 제출자만 checkpoint를 재개할 수 있습니다.")
            hashed = Service.digest(
                {"parent": str(workload_id), "revision": revision, "values": values}
            )
            action = f"resume:{workload_id}"
            replay = u.operations.replay(actor, parent["project_id"], action, key, hashed)
            if replay is not None:
                return replay
            parent = u.workloads.get(actor, workload_id, lock=True)
            if parent["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "원본 revision이 변경되었습니다.")
            if parent["phase"] != "Finished" or parent["release_state"] != "ReleaseVerified":
                raise Problem(
                    "CheckpointUnverified", 409, "원본 실행의 자원 반환 확인이 필요합니다."
                )
            checkpoint = u.checkpoints.get(parent, values["checkpoint_id"], lock=True)
            if checkpoint["state"] != "Complete" or checkpoint["resumed_workload_id"]:
                raise Problem(
                    "CheckpointUnavailable", 409, "미완료 또는 이미 재개한 checkpoint입니다."
                )
            remaining = u.accounting.workload_time(parent)
            if remaining["provisional"] or remaining["remaining_ms"] <= 0:
                raise Problem(
                    "CheckpointBudgetExhausted", 409, "재개 가능한 확정 잔여 시간이 없습니다."
                )
            spec = copy.deepcopy(parent["spec"])
            spec["checkpoint"] = {"mode": "restore", "checkpoint_id": str(checkpoint["id"])}
            spec["limits"]["max_allocated_ms"] = remaining["remaining_ms"]
            u.policy.validate(actor, parent["project_id"], spec)
            workload, attempt = u.workloads.create(actor, spec)
            u.checkpoints.link(checkpoint, parent, workload, attempt, remaining["remaining_ms"])
            op = u.operations.create(actor, parent["project_id"], workload, attempt, "Prepare", 1)
            response = {
                "operation_id": str(op),
                "workload_id": str(workload),
                "revision": 1,
                "execution_mode": parent["execution_mode"],
                "links": {
                    "operation": f"/api/v1/operations/{op}",
                    "workload": f"/api/v1/workloads/{workload}",
                    "resumed_from": f"/api/v1/workloads/{workload_id}/checkpoints",
                },
            }
            u.operations.remember(actor, parent["project_id"], action, key, hashed, response)
            u.operations.audit(
                actor,
                parent["project_id"],
                "checkpoint.resume",
                workload,
                {
                    "checkpoint_id": str(checkpoint["id"]),
                    "parent_workload_id": str(workload_id),
                    "baseline_step": 2,
                    "remaining_ms": remaining["remaining_ms"],
                    "reason": values["reason"],
                },
            )
            u.commit()
            return response
