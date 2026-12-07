"""Resolve approved references through a fixed transport, using GET only."""

from datetime import UTC, datetime

import httpx
from gpu_platform_contracts.dependencies import check_dependencies, check_runtime_class
from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.serving_resources import claim_references
from pydantic import ValidationError

from gpu_platform.adapters.lws_runtime import SCOPE, LwsRuntime
from gpu_platform.adapters.serving_gateway_network import check_gateway
from gpu_platform.adapters.serving_scope_resources import observe as observe_resources
from gpu_platform.adapters.user_lws import pod_resources
from gpu_platform.adapters.user_lws_runtime import dependency_paths, scope_baseline_policy
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import binding


def resolve_placement(transports, profile, deployment, draft, policy, *, clock=None):
    clock = clock or (lambda: datetime.now(UTC))
    try:
        p = ServingPlacementProfile.model_validate(profile)
        b = p.runtime
        assert b.queue is not None  # Required by the placement contract.
        if any(
            str(getattr(p, k)) != str(deployment[k]) for k in ("tenant_id", "project_id", "pool_id")
        ) or (str(p.deployment_id), p.revision) != (str(deployment["id"]), deployment["revision"]):
            raise Problem("UserServingPlacementScopeMismatch", 409, "승인된 배포 범위가 다릅니다.")
        if (
            b.revision_sha256 != deployment["plan"]["revision_sha256"]
            or b.policy_sha256 != policy["policy_sha256"]
        ):
            raise Problem("UserServingPlacementStale", 409, "승인된 명세/정책이 변경되었습니다.")
        if not b.issued_at <= clock() < b.expires_at:
            raise Problem("UserServingPlacementExpired", 409, "실행 위치 승인 기한이 아닙니다.")
        scope = binding(
            {
                **{k: str(getattr(p, k)) for k in ("tenant_id", "project_id", "pool_id")},
                "cluster_uid": str(b.cluster_uid),
                "namespace": b.namespace.name,
                "namespace_uid": str(b.namespace.uid),
                "scope_id": str(b.scope_id),
                "queue": b.queue.name,
                "queue_uid": str(b.queue.uid),
                "ranks": [
                    {"node_name": n.name, "node_uid": str(n.uid), "architecture": n.architecture}
                    for n in b.nodes
                ],
            },
            deployment,
        )
        api = transports.get(str(b.cluster_uid))
        if api is None:
            raise Problem(
                "UserServingCatalogUnavailable", 503, "고정 cluster transport가 없습니다."
            )
        reader = LwsRuntime(api)
        objects = []
        for path in dependency_paths(b):
            obj = reader.get(path)
            if obj.get("kind") == "Secret":
                obj = {**obj, "data": dict.fromkeys(obj.get("data", {}), "")}
            objects.append(obj)
        check_dependencies(draft.spec, b, objects, scope_annotation=SCOPE)
        namespace = next(
            o
            for o in objects
            if o.get("kind") == "Namespace" and o["metadata"]["name"] == b.namespace.name
        )
        resources = pod_resources(draft.spec, b)
        pod_claims, container_claims = claim_references(b)
        pods = [
            {
                **pod_claims,
                "containers": [
                    {"resources": {"requests": resources, "limits": resources, **container_claims}}
                ],
            }
        ] * 2
        if b.scope_baseline_policy is not None:
            namespace = next(
                o
                for o in objects
                if o.get("kind") == "Namespace" and o["metadata"]["name"] == b.namespace.name
            )
            scope_baseline_policy(
                b,
                namespace,
                reader.get(
                    f"/apis/networking.k8s.io/v1/namespaces/{b.namespace.name}/networkpolicies"
                ),
            )
        if b.namespace.name.startswith("gpu-platform-p-") and b.scope_resource_budget is None:
            raise Problem(
                "UserServingScopeResourcesRequired",
                409,
                "새 placement에는 명시 자원 정책 pin이 필요합니다.",
            )
        before_budget = observe_resources(
            reader.get, b, namespace, pods, draft.spec.resources, launch=True
        )
        gateway = p.gateway.model_dump(mode="json") if p.gateway else None
        if gateway:
            check_gateway(
                reader.get,
                {"deployment_id": p.deployment_id, "binding": {**scope, "user_gateway": gateway}},
            )
        if before_budget is not None:
            current_ns = reader.get("/api/v1/namespaces/" + b.namespace.name)
            if (
                observe_resources(
                    reader.get, b, current_ns, pods, draft.spec.resources, launch=True
                )
                != before_budget
            ):
                raise Problem(
                    "UserServingScopeBudgetChanged", 409, "자원 예산 조회 중 변경되었습니다."
                )
        if b.runtime_class is not None:
            check_runtime_class(
                b.runtime_class,
                reader.get("/apis/node.k8s.io/v1/runtimeclasses/" + b.runtime_class.object.name),
            )
        if not b.issued_at <= clock() < b.expires_at:
            raise Problem("UserServingPlacementExpired", 409, "실행 위치 확인 중 승인 만료입니다.")
        return scope, b.model_dump(mode="json"), gateway
    except (httpx.HTTPError, OSError):
        raise Problem(
            "UserServingPlacementUnavailable", 503, "실행 위치 조회에 실패했습니다."
        ) from None
    except (DraftError, ValidationError, KeyError, ValueError, TypeError, AttributeError):
        raise Problem(
            "UserServingPlacementInvalid", 409, "현재 실행 위치와 참조를 확인하지 못했습니다."
        ) from None
