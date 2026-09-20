import hashlib
import json
from collections.abc import Callable
from uuid import UUID

from gpu_platform.application.admission import require_batch
from gpu_platform.application.ports import UnitOfWork
from gpu_platform.domain.models import Problem
from gpu_platform.domain.profiles import PROFILES, execution_mode


class Service:
    def __init__(self, uow: Callable[[], UnitOfWork]):
        self.uow = uow

    @staticmethod
    def digest(body: dict) -> str:
        return hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    def me(self, token: str) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            return {
                "id": str(a.id),
                "tenant_id": str(a.tenant_id),
                "subject": a.subject,
                "auth_mode": u.identity.auth_mode,
            }

    def projects(self, token: str) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            return {"items": u.identity.projects(a), "next_cursor": None}

    def submit(self, token: str, spec: dict, key: str) -> dict:
        project = UUID(spec["project_id"])
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.authorize(a, project, "submit")
            h = self.digest(spec)
            previous = u.operations.replay(a, project, "submit", key, h)
            if previous is not None:
                return previous
            u.policy.validate(a, project, spec)
            if (spec.get("checkpoint") or {}).get("mode") == "restore":
                raise Problem("CheckpointResumeRequired", 422, "승인된 resume API를 사용하세요.")
            workload, attempt = u.workloads.create(a, spec)
            if (spec.get("checkpoint") or {}).get("mode") == "save":
                u.checkpoints.request(workload, attempt)
            op = u.operations.create(a, project, workload, attempt, "Prepare", 1)
            response = {
                "operation_id": str(op),
                "workload_id": str(workload),
                "revision": 1,
                "execution_mode": u.workloads.get(a, workload)["execution_mode"],
                "links": {
                    "operation": f"/api/v1/operations/{op}",
                    "workload": f"/api/v1/workloads/{workload}",
                },
            }
            u.operations.remember(a, project, "submit", key, h, response)
            u.operations.audit(a, project, "submit", workload)
            u.commit()
            return response

    def validate(self, token: str, spec: dict) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.authorize(a, UUID(spec["project_id"]), "submit")
            u.policy.validate(a, UUID(spec["project_id"]), spec)
            return {
                "valid": True,
                "effective_spec": spec,
                "execution_mode": execution_mode(spec.get("kind")),
                "warnings": ["Experimental Job backend; runtime acceptance is profile-specific."]
                if spec.get("kind") in PROFILES
                else ["Allocations and resource-time are simulated; no GPU compute."],
            }

    def workload(self, token: str, workload_id: UUID) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            w = u.workloads.get(a, workload_id)
            u.identity.authorize(a, w["project_id"], "view")
            require_batch(w)
            w["time"] = u.accounting.workload_time(w)
            return w

    def workloads(self, token: str, project: UUID, limit: int, after: tuple | None) -> list[dict]:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.authorize(a, project, "view")
            rows = u.workloads.list(a, project, limit, after)
            for w in rows:
                w["time"] = u.accounting.workload_time(w)
            return rows

    def cancel(self, token: str, workload_id: UUID, reason: str, revision: int, key: str) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            w = u.workloads.get(a, workload_id)
            u.identity.authorize(a, w["project_id"], "cancel", w["submitter_id"])
            require_batch(w)
            h = self.digest({"id": str(workload_id), "reason": reason, "revision": revision})
            action = f"cancel:{workload_id}"
            previous = u.operations.replay(a, w["project_id"], action, key, h)
            if previous is not None:
                return previous
            w = u.workloads.get(a, workload_id, lock=True)
            if w["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "자원 revision이 변경되었습니다.")
            if w["phase"] == "Finished":
                raise Problem("AlreadyFinished", 409, "이미 종료된 작업입니다.")
            if w["desired"] == "Cancel":
                raise Problem("AlreadyCancelled", 409, "이미 취소가 수락된 작업입니다.")
            w = u.workloads.cancel(workload_id)
            op = u.operations.create(
                a, w["project_id"], workload_id, w["attempt_id"], "Stop", w["generation"]
            )
            response = {
                "operation_id": str(op),
                "workload_id": str(workload_id),
                "revision": w["revision"],
                "execution_mode": w["execution_mode"],
                "links": {"operation": f"/api/v1/operations/{op}"},
            }
            u.operations.remember(a, w["project_id"], action, key, h, response)
            u.operations.audit(a, w["project_id"], "cancel", workload_id, {"reason": reason})
            u.commit()
            return response

    def operation(self, token: str, operation_id: UUID) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            op = u.operations.get(a, operation_id)
            u.identity.authorize(a, op["project_id"], "view")
            return op

    def usage(self, token: str, project: UUID) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.authorize(a, project, "view")
            return u.accounting.usage(a, project)

    def quotas(self, token: str, project: UUID, pool: UUID) -> dict:
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.authorize(actor, project, "view")
            return {
                "items": u.policy.quotas(actor, project, pool),
                "execution_mode": next(
                    (p.runtime for p in PROFILES.values() if p.pool == str(pool)), "fake"
                ),
            }

    def update_quota(self, token, bucket_id, project, revision, values, key):
        with self.uow() as u:
            actor = u.identity.authenticate(
                hashlib.sha256(token.encode()).hexdigest(), exclusive=True
            )
            if not actor.policy_admin:
                raise Problem("Forbidden", 403, "정책 관리 권한이 필요합니다.")
            u.identity.authorize(actor, project, "view")
            action = f"quota:{bucket_id}"
            hashed = self.digest({"bucket": str(bucket_id), "revision": revision, "values": values})
            cached = u.operations.replay(actor, project, action, key, hashed)
            if cached is not None:
                return cached
            bucket = u.policy.update(actor, bucket_id, revision, values)
            response = {"bucket_id": str(bucket_id), "revision": bucket["revision"]}
            u.operations.remember(actor, project, action, key, hashed, response)
            u.operations.audit(actor, project, "quota.update", bucket_id, values)
            u.commit()
            return response
