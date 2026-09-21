"""Graceful stop waits for existing calls, but never delays security stops or extends leases."""

from gpu_platform_contracts.serving_drain import ServingDrainInput

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving_groups import stop_group
from gpu_platform.application.user_serving_routes import UserServingRouteService
from gpu_platform.domain.models import Problem


def drain_view(u, group, deployment):
    row = u.serving_drains.get(group["id"])
    if row is None:
        raise Problem("NotFound", 404, "등록된 drain 요청이 없습니다.")
    state = (
        "ApiAbsent"
        if group["state"] == "ApiAbsent"
        else "Stopped"
        if group["state"] in {"Stopped", "Settled"}
        else "Stopping"
        if deployment["state"] != "Submitted"
        else "DeadlineElapsed"
        if u.credit_management.now() >= row["deadline"]
        else "Draining"
    )
    return public(
        {
            **row,
            "state": state,
            "deployment_state": deployment["state"],
            "new_invocations_allowed": False,
            "release_verified": group["state"] == "Settled",
        }
    )


def reconcile_drain(u, actor, deployment, group):
    drain = u.serving_drains.get(group["id"])
    if drain and (
        u.credit_management.now() >= drain["deadline"]
        or not u.serving_drains.unresolved(group["id"])
    ):
        stop_group(u, actor, deployment, "Cancelled")
        return True
    return False


class ServingDrainService:
    def __init__(self, uow):
        self.uow = uow

    def get(self, credential, deployment_id):
        with self.uow() as u:
            _, d, g = UserServingRouteService.access(u, credential, deployment_id)
            return drain_view(u, g, d)

    def request(self, credential, deployment_id, values, revision, key):
        body = ServingDrainInput.model_validate(values)
        action = f"user-serving.drain:{deployment_id}"
        digest = Service.digest({"body": body.model_dump(), "revision": revision})
        with self.uow() as u:
            actor, d, g = UserServingRouteService.access(u, credential, deployment_id)
            if u.operations.replay(actor, d["project_id"], action, key, digest) is not None:
                return drain_view(u, g, d)
            if d["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            if u.serving_drains.get(g["id"]):
                raise Problem(
                    "UserServingDrainExists", 409, "이미 drain이 요청되었으며 연장할 수 없습니다."
                )
            if d["state"] != "Submitted" or g["state"] != "Submitted":
                raise Problem("UserServingDrainUnavailable", 409, "제출된 실행 그룹이 필요합니다.")
            now = u.credit_management.now()
            if now >= g["deadline"]:
                raise Problem("UserServingDrainUnavailable", 409, "실행 기한이 지났습니다.")
            row = u.serving_drains.create(actor, g, d, body, now)
            reconcile_drain(u, actor, d, g)
            u.operations.audit(
                actor,
                d["project_id"],
                "user-serving.drain",
                g["id"],
                {"deadline": row["deadline"].isoformat(), "reason": body.reason},
            )
            u.operations.remember(actor, d["project_id"], action, key, digest, {"id": str(g["id"])})
            u.commit()
            return drain_view(
                u,
                u.serving_groups.get(actor.tenant_id, deployment_id),
                u.serving.get(actor, deployment_id),
            )
