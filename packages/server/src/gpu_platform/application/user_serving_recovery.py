"""Recover only original logical UID for cancellation; preserve Unknown exposure."""

from gpu_platform_contracts.serving_recovery import ServingObjectRecoveryInput

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving_groups import stop_group
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem


class UserServingRecoveryService:
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    @staticmethod
    def locked(u, credential, deployment_id):
        actor = UserWorkloadService.actor(u, credential, exclusive=True)
        return UserServingRecoveryService.locked_actor(u, actor, deployment_id)

    @staticmethod
    def locked_actor(u, actor, deployment_id):
        """Same lock order for an already authenticated current delegated issuer."""
        u.identity.require_admin(actor)
        u.credit_execution.lock(actor.tenant_id)
        deployment = u.serving.get(actor, deployment_id, lock=True)
        group = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
        workload = u.workloads.get(actor, group["workload_id"], lock=True)
        u.policy.lock_reservation(workload["attempt_id"])
        return actor, deployment, group, workload

    @staticmethod
    def snapshot(u, deployment, group, workload, body, revision):
        if deployment["revision"] != revision:
            raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
        if (
            deployment["profile"] != "user-lws-v1"
            or deployment["state"] != "ExecutionUnknown"
            or group["state"] != "Unknown"
            or group["lws_uid"] is not None
            or workload["desired"] != "Cancel"
        ):
            raise Problem(
                "UserServingRecoveryCleanupRequired",
                409,
                "취소된 미확정 사용자 실행만 정리할 수 있습니다.",
            )
        command = u.serving_groups.unknown_create(group["id"])
        if (
            command is None
            or str(command["id"]) != str(body.command_id)
            or command["lease_epoch"] != body.lease_epoch
        ):
            raise Problem(
                "UserServingRecoveryCommandChanged", 409, "원래 미확정 명령/lease가 다릅니다."
            )
        route = u.user_serving_routes.latest(group["tenant_id"], group["id"])
        if route is None:
            raise Problem("UserServingRouteInactive", 409, "원래 실행 경로 기록이 필요합니다.")
        return command, route

    def recover(self, credential, deployment_id, values, revision, key):
        body = ServingObjectRecoveryInput.model_validate(values)
        action = f"user-serving.object-recovery:{deployment_id}"
        operation = Service.digest({"revision": revision, "body": body.model_dump(mode="json")})
        with self.uow() as u:
            actor, deployment, group, workload = self.locked(u, credential, deployment_id)
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                return cached
            command, route = self.snapshot(u, deployment, group, workload, body, revision)
        if self.catalog is None:
            raise Problem(
                "UserServingCatalogUnavailable", 503, "고정 cluster transport가 필요합니다."
            )
        catalog = self.catalog
        runtime = catalog.resolve(route["route"], group)
        stamp = catalog.placement_stamp({"runtime": group["binding"]["user_runtime"]})
        receipt = runtime.recover_object(group)
        with self.uow() as u:
            current_actor, current_deployment, current_group, current_workload = self.locked(
                u, credential, deployment_id
            )
            cached = u.operations.replay(
                current_actor, current_deployment["project_id"], action, key, operation
            )
            if cached is not None:
                return cached
            current_command, current_route = self.snapshot(
                u, current_deployment, current_group, current_workload, body, revision
            )
            if (
                current_actor != actor
                or current_deployment != deployment
                or current_group != group
                or current_workload != workload
                or current_command != command
                or current_route != route
                or self.catalog is not catalog
                or catalog.transports.get(group["binding"]["cluster_uid"]) is not runtime.api
                or catalog.placement_stamp({"runtime": group["binding"]["user_runtime"]}) != stamp
            ):
                raise Problem(
                    "UserServingRecoveryStale",
                    409,
                    "조회 중 권한/실행/명령/transport가 변경되었습니다.",
                )
            # Do NOT complete/reissue Create or transition to Submitted. The
            # original Unknown command and exposure remain. Existing stop path
            # queues UID-conditional Delete and preserves current accounting.
            u.serving_groups.bind_uid(current_group, receipt["lws_uid"])
            u.serving_groups.event(
                group["id"],
                "ObjectUidRecovered",
                {
                    "command_id": str(command["id"]),
                    "lease_epoch": command["lease_epoch"],
                    "lws_uid": receipt["lws_uid"],
                    "object_sha256": receipt["object_sha256"],
                    "purpose": "cleanup-only",
                    "physical_return_verified": False,
                },
            )
            updated = stop_group(u, current_actor, current_deployment, "ObjectUidRecovered")
            response = public(
                dict(
                    deployment_id=deployment["id"],
                    group_id=group["id"],
                    command_id=command["id"],
                    lease_epoch=command["lease_epoch"],
                    lws_uid=receipt["lws_uid"],
                    revision=updated["revision"],
                    purpose="cleanup-only",
                    create_outcome="Unknown",
                    execution_enabled=False,
                    physical_return_verified=False,
                    reservation_released=False,
                )
            )
            u.operations.audit(
                current_actor,
                deployment["project_id"],
                "user-serving.object-recovery",
                group["id"],
                {
                    "command_id": str(command["id"]),
                    "lease_epoch": command["lease_epoch"],
                    "lws_uid": receipt["lws_uid"],
                    "object_sha256": receipt["object_sha256"],
                    "purpose": "cleanup-only",
                    "reason": body.reason,
                },
            )
            u.operations.remember(
                current_actor, deployment["project_id"], action, key, operation, response
            )
            u.commit()
            return response
