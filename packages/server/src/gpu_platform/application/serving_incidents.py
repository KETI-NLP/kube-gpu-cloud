"""Capture a current administrative recovery target without inventing evidence."""

from uuid import uuid4

from gpu_platform_contracts.serving_incidents import (
    EVENT,
    POLICY,
    PROFILE,
    REPLAN_EVENT,
    ServingIncidentInput,
    ServingIncidentReplanInput,
    pending_authority,
)
from gpu_platform_evidence import canonical, digest

from gpu_platform.application.credits import public
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import context


class ServingIncidentService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def device_baseline(plan, previous=None):
        scope = plan["target"]["registered_device_scope"]
        current = scope["candidates"] if scope["ready_for_host_verification"] else None
        if previous is not None and current is not None:

            def identity(rows):
                return [(r["rank"], r["node_uid"], sorted(r["device_uuids"])) for r in rows]

            if identity(previous) != identity(current):
                raise Problem(
                    "ServingIncidentDeviceChanged",
                    409,
                    "같은 사고의 장치·노드 범위를 바꿀 수 없습니다.",
                )
        return previous if previous is not None else current

    @staticmethod
    def plan(u, deployment, group, workload):
        if (
            deployment["profile"] != "user-lws-v1"
            or deployment["state"] != "ExecutionUnknown"
            or group["state"] != "ApiAbsent"
            or group["lws_uid"] is None
            or workload["desired"] != "Cancel"
            or workload["release_state"] != "ReleaseUnknown"
        ):
            raise Problem(
                "ServingIncidentNotReady", 409, "중지된 UID 확정 사용자 Unknown이 필요합니다."
            )
        exposure = u.serving_incidents.snapshot(group)
        commands = exposure["commands"]
        if (
            exposure["reservation"]["state"] == "Released"
            or exposure["credit_hold"]["state"] == "Released"
            or len(commands) != 2
            or {c["action"] for c in commands} != {"Create", "Delete"}
            or any(c["state"] != "Done" for c in commands)
        ):
            raise Problem(
                "ServingIncidentNotReady", 409, "원래 생성·삭제 완료와 미해제 노출이 필요합니다."
            )
        runtime = group["binding"]["user_runtime"]
        target = public(
            dict(
                profile=PROFILE,
                tenant_id=group["tenant_id"],
                project_id=group["project_id"],
                deployment_id=deployment["id"],
                revision=deployment["revision"],
                group_id=group["id"],
                workload_id=workload["id"],
                attempt_id=group["attempt_id"],
                generation=workload["generation"],
                context_sha256=context(group),
                binding_sha256=digest(group["binding"]),
                lws_uid=group["lws_uid"],
                cluster_uid=runtime["cluster_uid"],
                namespace=runtime["namespace"],
                nodes=runtime["nodes"],
                **exposure,
            )
        )
        if len(canonical(target)) > 65536:
            raise Problem(
                "ServingIncidentTargetTooLarge", 409, "사고 대상 자료 상한을 초과했습니다."
            )
        return dict(
            target=target,
            plan_sha256=digest(target),
            policy=POLICY,
            required_evidence=[
                "independent-current-launch-fence",
                "positive-runtime-termination",
                "device-identity-and-ownership-reacceptance",
                "current-independent-central-review",
            ],
            device_scope_resolved=False,
            **pending_authority(),
        )

    def read(self, credential, deployment_id):
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            resolved = u.serving_incidents.resolution(group["id"])
            if resolved:
                return dict(
                    incident=u.serving_incidents.latest(group["id"])["body"],
                    resolution=resolved["body"],
                    historical_receipt=True,
                    execution_enabled=False,
                    execution_retirement=u.serving_incidents.execution_retirement(group),
                    launch_quarantine=u.serving_incidents.launch_quarantine(
                        group["binding"]["user_runtime"]
                    ),
                )
            plan = self.plan(u, deployment, group, workload)
            recorded = u.serving_incidents.latest(group["id"])
            incident = recorded["body"] if recorded else None
            return dict(
                **plan,
                incident=incident,
                incident_current=bool(incident and incident["plan_sha256"] == plan["plan_sha256"]),
                execution_retirement=u.serving_incidents.execution_retirement(group),
                launch_quarantine=u.serving_incidents.launch_quarantine(
                    group["binding"]["user_runtime"]
                ),
            )

    def request(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentInput.model_validate(values)
        action = f"user-serving.incident-request:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                return cached  # Historical request receipt, never current fence authority.
            if deployment["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            u.serving_incidents.lock_launch_scope(group["binding"]["user_runtime"])
            plan = self.plan(u, deployment, group, workload)
            if body.plan_sha256 != plan["plan_sha256"]:
                raise Problem(
                    "ServingIncidentPlanChanged", 409, "사고 대상이 변경되어 새 계획이 필요합니다."
                )
            if u.serving_incidents.latest(group["id"]) is not None:
                raise Problem(
                    "ServingIncidentExists", 409, "원래 사고 요청을 조회·재개해야 합니다."
                )
            response = public(
                dict(
                    id=uuid4(),
                    request_revision=1,
                    registered_device_baseline=self.device_baseline(plan),
                    requester_id=actor.id,
                    state="AwaitingFencing",
                    plan_sha256=plan["plan_sha256"],
                    target=plan["target"],
                    policy=body.policy,
                    reason=body.reason,
                    **pending_authority(),
                )
            )
            u.serving_groups.event(group["id"], EVENT, response)
            u.operations.audit(
                actor,
                deployment["project_id"],
                action,
                group["id"],
                {
                    "incident_id": response["id"],
                    "plan_sha256": plan["plan_sha256"],
                    "policy": body.policy,
                    "reason": body.reason,
                },
            )
            u.operations.remember(actor, deployment["project_id"], action, key, operation, response)
            u.commit()
            return response

    def replan(self, credential, deployment_id, values, revision, key):
        body = ServingIncidentReplanInput.model_validate(values)
        action = f"user-serving.incident-replan:{deployment_id}"
        operation = digest(dict(revision=revision, body=body.model_dump(mode="json")))
        with self.uow() as u:
            actor, deployment, group, workload = UserServingRecoveryService.locked(
                u, credential, deployment_id
            )
            cached = u.operations.replay(actor, deployment["project_id"], action, key, operation)
            if cached is not None:
                return cached
            if deployment["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            recorded = u.serving_incidents.latest(group["id"])
            old = recorded["body"] if recorded else None
            if (
                old is None
                or old["id"] != str(body.incident_id)
                or digest(old) != body.previous_request_sha256
            ):
                raise Problem(
                    "ServingIncidentRequestChanged", 409, "원래 사고 요청이 변경되었습니다."
                )
            if (
                old["state"] != "AwaitingFencing"
                or old["policy"] != body.policy
                or any(old[k] for k in pending_authority())
                or u.serving_incidents.maintenance(group["id"]) is not None
            ):
                raise Problem(
                    "ServingIncidentReplanUnavailable",
                    409,
                    "차단 심사 전 같은 사고만 재계획할 수 있습니다.",
                )
            plan = self.plan(u, deployment, group, workload)
            if body.plan_sha256 != plan["plan_sha256"]:
                raise Problem(
                    "ServingIncidentPlanChanged", 409, "현재 계획을 다시 조회해야 합니다."
                )
            if old["plan_sha256"] == body.plan_sha256:
                raise Problem(
                    "ServingIncidentPlanUnchanged",
                    409,
                    "같은 대상은 원래 요청을 재조회해야 합니다.",
                )
            response = {
                **old,
                "request_revision": old.get("request_revision", 1) + 1,
                "replan_actor_id": str(actor.id),
                "previous_request_sha256": digest(old),
                "plan_sha256": body.plan_sha256,
                "target": plan["target"],
                "reason": body.reason,
                "registered_device_baseline": self.device_baseline(
                    plan, old.get("registered_device_baseline")
                ),
            }
            u.serving_groups.event(group["id"], REPLAN_EVENT, response)
            u.operations.audit(
                actor,
                deployment["project_id"],
                action,
                group["id"],
                {
                    "incident_id": old["id"],
                    "previous_request_sha256": digest(old),
                    "plan_sha256": body.plan_sha256,
                    "reason": body.reason,
                },
            )
            u.operations.remember(actor, deployment["project_id"], action, key, operation, response)
            u.commit()
            return response
