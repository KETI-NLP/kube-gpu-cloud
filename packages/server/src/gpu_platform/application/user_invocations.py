"""Current authorization, durable one-send intent and model-independent JSON results."""

import logging
import re
from datetime import timedelta

from gpu_platform_contracts.user_invocations import (
    UserBackendDescriptor,
    UserInvocationInput,
    UserInvocationWitness,
    bounded_json,
)

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving_backends import ServingBackendService
from gpu_platform.application.serving_invocations import ServingInvocationService, invocation_view
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.user_serving import user_intent_revoked
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_backends import EngineHTTPStatusError, backend_revision
from gpu_platform.domain.serving_metering import (
    context,
    invocation_metering_blocker,
    requires_nvidia_metering,
)


def live_user(u, actor, deployment, group, invocation=None):
    u.serving_drains.admissible(group, u.credit_management.now(), invocation)
    u.serving_placements.active_for_group(group, u.credit_management.now())
    owner = u.identity.for_admission(actor.tenant_id, deployment["owner_id"])
    u.identity.authorize(owner, deployment["project_id"], "submit")
    workload = u.workloads.get(owner, group["workload_id"])
    route = u.user_serving_routes.latest(actor.tenant_id, group["id"])
    u.user_serving_routes.active(route, u.credit_management.now())
    start = u.user_serving_routes.started(group["id"])
    if (
        deployment["profile"] != "user-lws-v1"
        or deployment["state"] != "Submitted"
        or group["state"] != "Submitted"
        or group["lws_uid"] is None
        or workload["desired"] != "Run"
        or u.identity.workload_revoked(workload)
        or group["deadline"] <= u.credit_management.now()
        or start is None
        or start["route_id"] != route["id"]
        or user_intent_revoked(u, owner, deployment, group["binding"].get("user_runtime"))
    ):
        raise Problem(
            "UserServingNotInvocable", 409, "현재 호출 가능한 사용자 실행 그룹이 없습니다."
        )


def witness(value, group, now):
    try:
        w = UserInvocationWitness.model_validate(value)
    except (ValueError, TypeError):
        raise Problem(
            "UserServingWitnessChanged", 409, "유효한 사용자 실행 신원 증거가 필요합니다."
        ) from None
    if (
        str(w.group_id) != str(group["id"])
        or str(w.lws_uid) != str(group["lws_uid"])
        or not 0 <= (now - w.observed_at).total_seconds() <= 5
    ):
        raise Problem(
            "UserServingWitnessChanged", 409, "현재 그룹의 신선한 양 rank 증거가 필요합니다."
        )
    return w.model_dump(mode="json")


def current_open_allocations(report, candidate, heads):
    if candidate is None or candidate["body_hash"] != report["body_hash"] or len(heads) != 2:
        return False
    pinned = {
        p["rank"]: p for p in candidate["snapshot"]["provenance"] if p["kind"] == "allocation"
    }
    ranks = {r["rank"]: r for r in report["body"]["ranks"]}
    if set(pinned) != {0, 1} or {r["rank"] for r, _ in heads} != {0, 1}:
        return False
    for row, _ in heads:
        previous = pinned[row["rank"]]
        allocation = ranks[row["rank"]]
        raw = row["raw"]
        if (
            row["ended_at"] is not None
            or any(row[k] != previous[k] for k in ("allocation_id", "generation"))
            or any(
                raw[k] != previous[k] for k in ("session_id", "registration_digest", "source_id")
            )
            or raw["sequence"] < previous["sequence"]
            or (
                raw["sequence"] == previous["sequence"]
                and raw["head_hash"] != previous["head_hash"]
            )
            or any(
                row[k] != allocation[k]
                for k in ("node_uid", "pod_uid", "started_at", "gpu", "cpu", "memory")
            )
            or "containerd://" + row["container_id"] != allocation["container_id"]
        ):
            return False
    return True


def check_invocation_metering(u, actor, group, observed):
    runtime = group["binding"]["user_runtime"]
    if not requires_nvidia_metering(runtime):
        return
    sources = u.serving_metering.sources(group["id"])
    meter = {
        "group_id": str(group["id"]),
        "context_hash": context(group),
        "sources": sources,
        "latest_report": u.serving_metering.latest(group["id"]),
    }
    leader = observed["leader_uid"]
    worker = next(uid for uid in observed["pod_uids"] if uid != leader)
    reason = invocation_metering_blocker(
        group, (leader, worker), u.serving_observations.assessment(group), meter
    )
    if not reason:
        report = meter["latest_report"]
        candidate = u.serving_metering.candidate(group["id"], report["sequence"])
        heads = u.allocation_authority.project_heads(group, lock=True)
        if not current_open_allocations(report, candidate, heads):
            reason = "SignedAllocationChanged"
    if reason:
        raise Problem(
            "UserServingMeteringNotReady",
            409,
            "두 노드의 GPU 사용 기록을 기다립니다.",
            details={"reason": reason},
        )
    for source in sources:
        ServingMeteringService.active(u, actor, source)


def descriptor(catalog, profile_id, group):
    if catalog is None:
        raise Problem(
            "UserServingBackendUnavailable", 503, "명시적인 사용자 HTTPS backend가 필요합니다."
        )
    try:
        value, engine = catalog.engine(str(profile_id), group)
        value = UserBackendDescriptor.model_validate(value).model_dump(
            mode="json", exclude_none=True
        )
    except Exception:
        raise Problem(
            "UserServingBackendUnavailable", 503, "고정 사용자 backend 구성을 확인하지 못했습니다."
        ) from None
    if any(
        value[k] != str(v)
        for k, v in {
            "profile_id": profile_id,
            "group_id": group["id"],
            "lws_uid": group["lws_uid"],
            "cluster_uid": group["binding"]["cluster_uid"],
            "namespace_uid": group["binding"]["namespace_uid"],
        }.items()
    ):
        raise Problem("UserServingBackendChanged", 409, "backend 실행 신원이 다릅니다.")
    return value, engine


def current_backend(u, catalog, group, previous=None):
    row = u.serving_backends.latest(group["tenant_id"], group["deployment_id"])
    u.serving_backends.active(row)
    value, engine = descriptor(catalog, row["descriptor"].get("profile_id"), group)
    if value != row["descriptor"] or previous is not None and row["id"] != previous["id"]:
        raise Problem("UserServingBackendChanged", 409, "backend 등록 세대가 변경되었습니다.")
    return row, engine


def user_backend_view(row):
    return public(
        {
            **{k: row[k] for k in ("id", "generation", "descriptor", "created_at", "revoked_at")},
            "revision": backend_revision(row),
        }
    )


class UserBackendService:
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    def get(self, credential, deployment_id):
        with self.uow() as u:
            actor, _ = ServingInvocationService.access(u, credential, deployment_id)
            row = u.serving_backends.latest(actor.tenant_id, deployment_id)
            if row is None or row["descriptor"].get("contract") != "user-serving-json-backend-v1":
                raise Problem("NotFound", 404, "사용자 backend 등록이 없습니다.")
            return user_backend_view(row)

    def revoke(self, credential, deployment_id, revision, key):
        action = f"user-serving.backend-revoke:{deployment_id}"
        digest = Service.digest({"revision": revision})
        with self.uow() as u:
            actor, d = ServingBackendService.admin(u, credential, deployment_id)
            row = u.serving_backends.latest(actor.tenant_id, deployment_id)
            if row is None or row["descriptor"].get("contract") != "user-serving-json-backend-v1":
                raise Problem("NotFound", 404, "사용자 backend 등록이 없습니다.")
            replay = u.operations.replay(actor, d["project_id"], action, key, digest)
            if replay is not None:
                return user_backend_view(u.serving_backends.get(actor.tenant_id, replay["id"]))
            if replay is None:
                ServingBackendService.expected(row, revision)
                row = u.serving_backends.revoke(row)
                u.operations.audit(
                    actor, d["project_id"], "user-serving.backend-revoke", row["id"], {}
                )
                u.operations.remember(
                    actor, d["project_id"], action, key, digest, {"id": str(row["id"])}
                )
                u.commit()
            return user_backend_view(row)

    def register(
        self,
        credential,
        deployment_id,
        profile_id,
        revision,
        key,
        *,
        reason="operator registration",
    ):
        action = f"user-serving.backend:{deployment_id}"
        digest = Service.digest(
            {"profile_id": str(profile_id), "revision": revision, "reason": reason}
        )
        with self.uow() as u:
            actor, d = ServingBackendService.admin(u, credential, deployment_id)
            previous = u.serving_backends.latest(actor.tenant_id, deployment_id)
            replay = u.operations.replay(actor, d["project_id"], action, key, digest)
            if replay is not None:
                return user_backend_view(u.serving_backends.get(actor.tenant_id, replay["id"]))
            ServingBackendService.expected(previous, revision)
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            live_user(u, actor, d, group)
            value, engine = descriptor(self.catalog, profile_id, group)
        try:
            observed = engine.witness(group)
        except Exception:
            raise Problem(
                "UserServingWitnessUnavailable", 503, "현재 사용자 실행 신원을 확인할 수 없습니다."
            ) from None
        with self.uow() as u:
            actor, d = ServingBackendService.admin(u, credential, deployment_id)
            previous = u.serving_backends.latest(actor.tenant_id, deployment_id)
            replay = u.operations.replay(actor, d["project_id"], action, key, digest)
            if replay is not None:
                return user_backend_view(u.serving_backends.get(actor.tenant_id, replay["id"]))
            ServingBackendService.expected(previous, revision)
            current = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
            live_user(u, actor, d, current)
            after, _ = descriptor(self.catalog, profile_id, current)
            if after != value:
                raise Problem(
                    "UserServingBackendChanged", 409, "검증 중 backend 구성이 변경되었습니다."
                )
            observed = witness(observed, current, u.credit_management.now())
            row = u.serving_backends.register(actor, current, value, observed, previous)
            u.operations.audit(
                actor,
                d["project_id"],
                "user-serving.backend-register",
                row["id"],
                {"profile_id": str(profile_id), "reason": reason},
            )
            u.operations.remember(
                actor, d["project_id"], action, key, digest, {"id": str(row["id"])}
            )
            u.commit()
            return user_backend_view(row)


class UserInvocationService(ServingInvocationService):
    def __init__(self, uow, catalog=None):
        self.uow, self.catalog = uow, catalog

    def get(self, credential, deployment_id, invocation_id):
        with self.uow() as u:
            actor, _ = self.access(u, credential, deployment_id)
            row = u.serving_invocations.get(actor, deployment_id, invocation_id)
            if row["engine_witness"].get("contract") != "user-serving-json-witness-v1":
                raise Problem("NotFound", 404, "사용자 추론 요청이 없습니다.")
            return invocation_view(row, u.credit_management.now())

    def complete(self, credential, deployment_id, values, key):
        body = UserInvocationInput.model_validate(values).model_dump()
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", key):
            raise Problem("InvalidIdempotencyKey", 400, "유효한 추론 요청 key가 필요합니다.")
        digest = Service.digest({"protocol": "user-serving-json-v1", **body})
        with self.uow() as u:
            actor, d = self.access(u, credential, deployment_id)
            replay = self.replay(u, actor, deployment_id, key, digest)
            if replay is not None:
                return replay
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            live_user(u, actor, d, group)
            registration, engine = current_backend(u, self.catalog, group)
            if u.serving_invocations.busy(group["id"]):
                raise Problem(
                    "ServingInvocationUnresolved", 409, "진행 중 또는 미확정 요청이 있습니다."
                )
        try:
            observe = getattr(engine, "invocation_witness", engine.witness)
            observed = observe(group)
        except Exception:
            raise Problem(
                "UserServingWitnessUnavailable",
                503,
                "현재 실행 신원과 준비 상태를 확인할 수 없습니다.",
            ) from None
        with self.uow() as u:
            actor, d = self.access(u, credential, deployment_id, lock=True)
            group = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
            replay = self.replay(u, actor, deployment_id, key, digest)
            if replay is not None:
                return replay
            live_user(u, actor, d, group)
            current_backend(u, self.catalog, group, registration)
            now = u.credit_management.now()
            observed = witness(observed, group, now)
            if any(
                observed[k] != registration["witness"].get(k)
                for k in ("group_id", "lws_uid", "pod_uids", "leader_uid", "leader_ip")
            ):
                raise Problem(
                    "UserServingBackendChanged", 409, "등록된 backend의 Pod 세대가 변경되었습니다."
                )
            if u.serving_invocations.busy(group["id"]):
                raise Problem(
                    "ServingInvocationUnresolved", 409, "진행 중 또는 미확정 요청이 있습니다."
                )
            check_invocation_metering(u, actor, group, observed)
            deadline = min(group["deadline"], now + timedelta(seconds=30))
            row = u.serving_invocations.issue(actor, group, key, digest, observed, deadline, now)
            u.serving_backends.bind(row["id"], registration["id"])
            u.operations.audit(
                actor,
                group["project_id"],
                "user-serving.invocation-issued",
                row["id"],
                {"group_id": str(group["id"])},
            )
            u.commit()
        phase = "backend_call"
        try:
            result = engine.complete(group, str(row["id"]), body["payload"], deadline, observed)
            phase = "response_validation"
            output = bounded_json(result, 65536)
            phase = "post_call_witness"
            after = engine.witness(group)
        except Exception as error:
            logging.getLogger(__name__).warning(
                "Invocation %s outcome unknown at %s (%s, HTTP %s)",
                row["id"],
                phase,
                type(error).__name__,
                error.status_code if isinstance(error, EngineHTTPStatusError) else "n/a",
            )
            return self.failed(credential, deployment_id, row, "Unknown", "RuntimeOutcomeUnknown")
        try:
            with self.uow() as u:
                actor, d = self.access(u, credential, deployment_id, lock=True)
                current = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
                live_user(u, actor, d, current, row)
                current_backend(u, self.catalog, current, registration)
                now = u.credit_management.now()
                after = witness(after, current, now)
                if now >= deadline or any(
                    after[k] != observed[k]
                    for k in ("group_id", "lws_uid", "pod_uids", "leader_uid", "leader_ip")
                ):
                    raise Problem(
                        "UserServingWitnessChanged",
                        409,
                        "호출 중 실행 신원 또는 기한이 변경되었습니다.",
                    )
                final = u.serving_invocations.finish(row["id"], "Succeeded", response=output)
                if final is None:
                    raise Problem("ServingInvocationChanged", 409, "요청 결과가 이미 확정됐습니다.")
                u.operations.audit(
                    actor,
                    current["project_id"],
                    "user-serving.invocation-succeeded",
                    row["id"],
                    {"group_id": str(current["id"])},
                )
                u.commit()
                return invocation_view(final, now)
        except Problem:
            self.failed(
                credential,
                deployment_id,
                row,
                "Withheld",
                "CurrentAuthorizationOrEngineChanged",
                read_result=False,
            )
            raise
