import hashlib
import json
from collections.abc import Callable
from uuid import UUID

from gpu_platform.application.ports import UnitOfWork
from gpu_platform.domain.models import Problem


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
                "auth_mode": "local-development",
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
            workload, attempt = u.workloads.create(a, spec)
            op = u.operations.create(a, project, workload, attempt, "Prepare", 1)
            response = {
                "operation_id": str(op),
                "workload_id": str(workload),
                "revision": 1,
                "execution_mode": "fake",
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
            return {
                "valid": True,
                "effective_spec": spec,
                "execution_mode": "fake",
                "warnings": ["Only prepare/cancel is implemented; no allocation or compute."],
            }

    def workload(self, token: str, workload_id: UUID) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            w = u.workloads.get(a, workload_id)
            u.identity.authorize(a, w["project_id"], "view")
            return w

    def workloads(self, token: str, project: UUID, limit: int, after: tuple | None) -> list[dict]:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            u.identity.authorize(a, project, "view")
            return u.workloads.list(a, project, limit, after)

    def cancel(self, token: str, workload_id: UUID, reason: str, revision: int, key: str) -> dict:
        with self.uow() as u:
            a = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            w = u.workloads.get(a, workload_id)
            u.identity.authorize(a, w["project_id"], "cancel", w["submitter_id"])
            h = self.digest({"id": str(workload_id), "reason": reason, "revision": revision})
            action = f"cancel:{workload_id}"
            previous = u.operations.replay(a, w["project_id"], action, key, h)
            if previous is not None:
                return previous
            w = u.workloads.get(a, workload_id, lock=True)
            if w["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "자원 revision이 변경되었습니다.")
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
                "execution_mode": "fake",
                "links": {"operation": f"/api/v1/operations/{op}"},
            }
            u.operations.remember(a, w["project_id"], action, key, h, response)
            u.operations.audit(a, w["project_id"], "cancel", workload_id)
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
