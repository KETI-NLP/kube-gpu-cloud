"""Operator route approval is separate from user intent and from external dispatch."""

from gpu_platform_contracts.serving_gateway import serving_route

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving_groups import ServingGroupWorker, stop_group
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.user_serving import user_intent_revoked
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import requires_nvidia_metering


def route_view(row, started):
    if row is None:
        raise Problem("NotFound", 404, "등록된 사용자 실행 경로가 없습니다.")
    return public(
        {
            **{
                k: row[k]
                for k in (
                    "id",
                    "deployment_id",
                    "group_id",
                    "route_sha256",
                    "generation",
                    "created_at",
                    "revoked_at",
                )
            },
            "start_requested": started is not None,
            "dispatch_confirmed": False,
        }
    )


class UserServingRouteService:
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    @staticmethod
    def access(u, credential, deployment_id, *, admin=False):
        actor = UserWorkloadService.actor(u, credential, exclusive=admin)
        if admin:
            u.identity.require_admin(actor)
        row = u.serving.get(actor, deployment_id)
        if not admin:
            u.identity.authorize(actor, row["project_id"], "cancel", row["owner_id"])
        u.credit_execution.lock(actor.tenant_id)
        row = u.serving.get(actor, deployment_id, lock=True)
        if row["profile"] != "user-lws-v1":
            raise Problem("UserServingProfileRequired", 409, "사용자 추론 배포가 필요합니다.")
        group = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
        return actor, row, group

    def get(self, credential, deployment_id):
        with self.uow() as u:
            actor, _, g = self.access(u, credential, deployment_id)
            return route_view(
                u.user_serving_routes.latest(actor.tenant_id, g["id"]),
                u.user_serving_routes.started(g["id"]),
            )

    def register(self, credential, deployment_id, values, revision, key):
        route = serving_route(values).model_dump(mode="json")
        digest = Service.digest({"route": route, "revision": revision})
        action = f"user-serving.route:{deployment_id}"
        with self.uow() as u:
            actor, d, g = self.access(u, credential, deployment_id, admin=True)
            old = u.operations.replay(actor, d["project_id"], action, key, digest)
            previous = u.user_serving_routes.latest(actor.tenant_id, g["id"])
            if old is not None:
                return route_view(
                    u.user_serving_routes.get(actor.tenant_id, old["id"]),
                    u.user_serving_routes.started(g["id"]),
                )
            if (previous["generation"] if previous else 0) != revision:
                raise Problem("RevisionMismatch", 412, "실행 경로 revision이 변경되었습니다.")
            if g["state"] != "Pending" or u.user_serving_routes.started(g["id"]):
                raise Problem(
                    "UserServingAlreadyStarted", 409, "시작 전 그룹만 등록할 수 있습니다."
                )
            owner = u.identity.for_admission(actor.tenant_id, d["owner_id"])
            u.identity.authorize(owner, d["project_id"], "submit")
            if user_intent_revoked(u, owner, d, g["binding"]["user_runtime"]):
                raise Problem(
                    "PermissionRevoked", 403, "사용자 명세의 현재 권한/정책이 변경되었습니다."
                )
        if self.catalog is None:
            raise Problem(
                "UserServingCatalogUnavailable", 503, "명시적인 운영 실행 catalog가 필요합니다."
            )
        with self.uow() as u:
            u.serving_placements.active_for_group(g, u.credit_management.now())
        runtime = self.catalog.resolve(route, g)
        runtime.check(g)
        with self.uow() as u:
            actor, d, current = self.access(u, credential, deployment_id, admin=True)
            old = u.operations.replay(actor, d["project_id"], action, key, digest)
            previous = u.user_serving_routes.latest(actor.tenant_id, current["id"])
            if old is not None:
                return route_view(
                    u.user_serving_routes.get(actor.tenant_id, old["id"]),
                    u.user_serving_routes.started(current["id"]),
                )
            if (previous["generation"] if previous else 0) != revision:
                raise Problem("RevisionMismatch", 412, "실행 경로 revision이 변경되었습니다.")
            if (
                current["id"] != g["id"]
                or current["state"] != "Pending"
                or u.user_serving_routes.started(g["id"])
                or current["start_before"] <= u.credit_management.now()
            ):
                raise Problem(
                    "UserServingAlreadyStarted", 409, "시작 가능한 현재 그룹이 필요합니다."
                )
            owner = u.identity.for_admission(actor.tenant_id, d["owner_id"])
            u.identity.authorize(owner, d["project_id"], "submit")
            if user_intent_revoked(u, owner, d, current["binding"]["user_runtime"]):
                raise Problem(
                    "PermissionRevoked", 403, "사용자 명세의 현재 권한/정책이 변경되었습니다."
                )
            u.serving_placements.active_for_group(current, u.credit_management.now())
            if previous and previous["revoked_at"] is None:
                u.user_serving_routes.revoke(previous)
            row = u.user_serving_routes.register(
                actor, current, route, Service.digest(route), revision + 1
            )
            u.operations.audit(
                actor,
                d["project_id"],
                "user-serving.route-register",
                row["id"],
                {"route_sha256": row["route_sha256"]},
            )
            u.operations.remember(
                actor, d["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return route_view(row, None)

    def start(self, credential, deployment_id, revision, key):
        action = f"user-serving.start:{deployment_id}"
        digest = Service.digest({"revision": revision})
        with self.uow() as u:
            actor, d, g = self.access(u, credential, deployment_id)
            u.serving_placements.active_for_group(g, u.credit_management.now())
            owner = u.identity.for_admission(actor.tenant_id, d["owner_id"])
            u.identity.authorize(owner, d["project_id"], "submit")
            if user_intent_revoked(u, owner, d, g["binding"]["user_runtime"]):
                raise Problem(
                    "PermissionRevoked", 403, "사용자 명세의 현재 권한/정책이 변경되었습니다."
                )
            row = u.user_serving_routes.latest(actor.tenant_id, g["id"])
            replay = u.operations.replay(actor, d["project_id"], action, key, digest)
            if replay is not None:
                return {
                    **route_view(row, u.user_serving_routes.started(g["id"])),
                    "deployment_state": d["state"],
                }
            if d["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            u.serving_incidents.require_launch_allowed(g["binding"]["user_runtime"])
            u.user_serving_routes.active(row, u.credit_management.now())
            w = u.workloads.get(owner, g["workload_id"])
            if (
                d["state"] != "ExecutionPending"
                or g["state"] != "Pending"
                or g["start_before"] <= u.credit_management.now()
                or w["desired"] != "Run"
                or u.identity.workload_revoked(w)
            ):
                raise Problem(
                    "UserServingStartUnavailable", 409, "시작 가능한 미전송 그룹이 필요합니다."
                )
            if u.user_serving_routes.started(g["id"]):
                raise Problem("UserServingAlreadyStarted", 409, "이미 시작 의향이 기록되었습니다.")
            if requires_nvidia_metering(g["binding"]["user_runtime"]):
                sources = u.serving_metering.sources(g["id"])
                if {source["kind"] for source in sources} != {"usage", "release"}:
                    raise Problem(
                        "UserServingMeteringNotReady",
                        409,
                        "GPU 시작 전에 사용량과 반환 기록의 발급 주체를 등록해야 합니다.",
                        details={"reason": "MeterSourcesMissing"},
                    )
                for source in sources:
                    ServingMeteringService.active(u, actor, source)
            u.user_serving_routes.start(actor, g, row)
            u.operations.audit(
                actor, d["project_id"], "user-serving.start", g["id"], {"route_id": str(row["id"])}
            )
            u.operations.remember(
                actor, d["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return {**route_view(row, True), "deployment_state": d["state"]}

    def revoke(self, credential, deployment_id, revision, key):
        action = f"user-serving.route-revoke:{deployment_id}"
        digest = Service.digest({"revision": revision})
        with self.uow() as u:
            actor, d, g = self.access(u, credential, deployment_id, admin=True)
            row = u.user_serving_routes.latest(actor.tenant_id, g["id"])
            replay = u.operations.replay(actor, d["project_id"], action, key, digest)
            if replay is not None:
                return route_view(row, u.user_serving_routes.started(g["id"]))
            if row is None or row["generation"] != revision:
                raise Problem("RevisionMismatch", 412, "실행 경로 revision이 변경되었습니다.")
            row = u.user_serving_routes.revoke(row)
            if d["state"] not in {"Stopped", "Stopping"}:
                stop_group(u, actor, d, "PermissionRevoked")
            u.operations.audit(actor, d["project_id"], "user-serving.route-revoke", row["id"], {})
            u.operations.remember(
                actor, d["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return route_view(row, u.user_serving_routes.started(g["id"]))


class RegisteredUserServingWorker(ServingGroupWorker):
    def candidates(self):
        for group in super().candidates():
            if "user_runtime" in group["binding"]:
                yield group

    def eligible(self, group):
        with self.uow() as u:
            return (
                u.user_serving_routes.started(group["id"]) is not None
                and not (
                    u.serving_incidents.launch_quarantine(group["binding"]["user_runtime"])[
                        "blocked"
                    ]
                )
            )

    def reconcile(self):
        for candidate in self.candidates():
            with self.uow() as u:
                actor, d, g, w = self.lock(u, candidate)
                route = u.user_serving_routes.latest(actor.tenant_id, g["id"])
                if w["desired"] == "Run":
                    try:
                        u.serving_placements.active_for_group(g, u.credit_management.now())
                        if route is not None:
                            u.user_serving_routes.active(route, u.credit_management.now())
                    except Problem:
                        stop_group(u, actor, d, "PermissionRevoked")
                u.commit()
        # Local import keeps stop/drain services independent of transport composition.
        from gpu_platform.application.serving_drains import reconcile_drain
        from gpu_platform.application.user_serving_health import reconcile_health

        changed = super().reconcile()
        for candidate in self.candidates():
            with self.uow() as u:
                actor, d, g, w = self.lock(u, candidate)
                if w["desired"] == "Run":
                    changed += int(reconcile_drain(u, actor, d, g))
                u.commit()
        return changed + reconcile_health(self)
