import copy
from uuid import uuid4

import pytest
from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime, digest
from gpu_platform.adapters.user_serving_placement import resolve_placement
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_scopes import DIGEST as SCOPE_DIGEST
from gpu_platform.domain.serving_scopes import OWNER, default_deny, desired_digest
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from pydantic import ValidationError
from test_user_lws_compiler import example
from test_user_lws_runtime import configured, sample
from test_workload_compiler import NOW, ref


def scoped():
    group, draft, policy, binding = example()
    for key in ("tenant_id", "project_id"):
        group[key] = uuid4()
    group["binding"]["pool_id"] = str(uuid4())
    namespace = "gpu-platform-p-12345678-abcdef123456"
    binding["namespace"]["name"] = group["binding"]["namespace"] = namespace
    binding["scope_baseline_policy"] = ref("default-deny")
    group["binding"]["user_runtime"] = binding
    group["compiled_manifest"] = compile_user_group(group, draft, policy, binding, now=NOW)
    from datetime import timedelta

    group["start_before"] = NOW + timedelta(seconds=30)
    group["lws_uid"] = None
    api, route = configured(group, draft["spec"])
    owner = str(uuid4())
    ns = api.objects["/api/v1/namespaces/" + namespace]
    ns["metadata"]["annotations"][OWNER] = owner
    body = default_deny(binding["scope_id"], owner, namespace)
    body["metadata"]["annotations"][SCOPE_DIGEST] = desired_digest(body)
    body["metadata"]["uid"] = binding["scope_baseline_policy"]["uid"]
    policies = api.objects[f"/apis/networking.k8s.io/v1/namespaces/{namespace}/networkpolicies"]
    policies["items"].append(body)
    return group, api, route, draft, policy, body


def test_product_scope_baseline_coexists_without_widening_network_permissions():
    group, api, route, _, _, body = scoped()
    runtime = UserLwsRuntime(api, route, clock=lambda: NOW)
    assert runtime.check(group)["live_verified"] is True
    # Kubernetes omits explicit empty ingress/egress; policyTypes remain pinned.
    del body["spec"]["ingress"]
    del body["spec"]["egress"]
    assert runtime.create(group)["lws_uid"]
    assert len([c for c in api.calls if c[0] == "POST"]) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "owner",
        "ingress",
        "egress",
        "selector",
        "digest",
        "deleting",
        "missing",
        "extra-policy",
        "pagination",
    ],
)
def test_baseline_drift_or_extra_allow_policy_blocks_dispatch(fault):
    group, api, route, _, _, body = scoped()
    ns = group["binding"]["namespace"]
    policies = api.objects[f"/apis/networking.k8s.io/v1/namespaces/{ns}/networkpolicies"]
    if fault == "uid":
        body["metadata"]["uid"] = str(uuid4())
    elif fault == "owner":
        api.objects["/api/v1/namespaces/" + ns]["metadata"]["annotations"][OWNER] = str(uuid4())
    elif fault in {"ingress", "egress"}:
        body["spec"][fault] = [{}]
    elif fault == "selector":
        body["spec"]["podSelector"] = {"matchLabels": {"other": "pod"}}
    elif fault == "digest":
        body["metadata"]["annotations"][SCOPE_DIGEST] = "f" * 64
    elif fault == "deleting":
        body["metadata"]["deletionTimestamp"] = NOW.isoformat()
    elif fault == "missing":
        policies["items"].pop()
    elif fault == "extra-policy":
        extra = copy.deepcopy(body)
        extra["metadata"]["name"] = "allow-all"
        extra["spec"]["egress"] = [{}]
        policies["items"].append(extra)
    else:
        policies["metadata"]["continue"] = "next"
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).create(group)
    assert not [c for c in api.calls if c[0] in {"POST", "DELETE"}]


def test_product_scope_requires_pin_but_legacy_serialization_and_digest_stay_stable():
    group, _, route = sample()
    binding = group["binding"]["user_runtime"]
    normalized = WorkloadBinding.model_validate(binding).model_dump(mode="json")
    assert "scope_baseline_policy" not in normalized
    assert digest(normalized) == route["runtime_sha256"]
    assert group["compiled_manifest"]["metadata"]["annotations"][DIGEST] == route["manifest_sha256"]
    invalid = {**binding, "namespace": {**binding["namespace"], "name": "gpu-platform-p-unit"}}
    with pytest.raises(ValidationError, match="pinned default-deny"):
        WorkloadBinding.model_validate(invalid)
    invalid["scope_baseline_policy"] = ref("allow-all")
    with pytest.raises(ValidationError, match="baseline policy"):
        WorkloadBinding.model_validate(invalid)


def test_placement_reads_and_rechecks_pinned_baseline_before_reservation_replacement():
    group, api, _, draft, policy, body = scoped()
    profile = {
        "contract": "user-serving-placement-v1",
        "profile_id": str(uuid4()),
        "deployment_id": str(uuid4()),
        "revision": 2,
        "tenant_id": str(group["tenant_id"]),
        "project_id": str(group["project_id"]),
        "pool_id": group["binding"]["pool_id"],
        "runtime": group["binding"]["user_runtime"],
    }
    deployment = {
        "id": profile["deployment_id"],
        "revision": 2,
        **{k: profile[k] for k in ("tenant_id", "project_id", "pool_id")},
        "plan": {"revision_sha256": profile["runtime"]["revision_sha256"]},
    }
    from gpu_platform_contracts.user_serving import UserServingDraft

    args = (
        {profile["runtime"]["cluster_uid"]: api},
        profile,
        deployment,
        UserServingDraft.model_validate(draft),
        {"policy_sha256": profile["runtime"]["policy_sha256"]},
    )
    # Historical v1 runtime remains usable for health/delete, not for new unsafe placement.
    with pytest.raises(Problem) as error:
        resolve_placement(*args, clock=lambda: NOW)
    assert error.value.code == "UserServingScopeResourcesRequired"
    body["metadata"]["uid"] = str(uuid4())
    with pytest.raises(Problem):
        resolve_placement(*args, clock=lambda: NOW)
    assert all(c[0] == "GET" for c in api.calls)
