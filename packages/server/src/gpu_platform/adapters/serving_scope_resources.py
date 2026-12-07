"""Exact product scope resource pins and GET-only pre-admission budget checks."""

from uuid import UUID

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_resource_budget import assess_pods, quantity
from gpu_platform.domain.serving_scopes import (
    DIGEST,
    OWNER,
    SCOPE,
    desired_digest,
    dra_template,
    projected,
    resource_policy,
)

MARKER = "gpu-platform.dev/pod-resources"


def require(value):
    if not value:
        raise Problem(
            "UserServingScopeResourcesChanged", 409, "현재 자원 정책/예산을 확인하지 못했습니다."
        )


def observe(get, binding, namespace, pods, intent, *, launch):
    budget = binding.scope_resource_budget
    annotations = namespace["metadata"].get("annotations", {})
    if budget is None:
        require(annotations.get(MARKER) is None)
        return None
    dra = budget.claim_template is not None
    require(
        annotations.get(MARKER) == ("dra-v1" if dra else "bounded-v1")
        and namespace["metadata"].get("name") == binding.namespace.name
        and namespace["metadata"].get("uid") == str(binding.namespace.uid)
        and annotations.get(SCOPE) == str(binding.scope_id)
    )
    owner = str(UUID(annotations[OWNER]))
    expected = resource_policy(
        binding.scope_id,
        owner,
        binding.namespace.name,
        budget.resources.model_dump(mode="json"),
        budget.pod_defaults.model_dump(mode="json"),
        dra=dra,
    )
    objects = []
    for plural, ref, body in zip(
        ("resourcequotas", "limitranges"), (budget.quota, budget.limit_range), expected, strict=True
    ):
        body["metadata"]["annotations"][DIGEST] = desired_digest(body)
        value = get(f"/api/v1/namespaces/{binding.namespace.name}/{plural}/{ref.name}")
        maps = (
            [value["spec"]["hard"]]
            if plural == "resourcequotas"
            else [
                value["spec"]["limits"][0][field] for field in ("max", "default", "defaultRequest")
            ]
        )
        for values in maps:
            for amount in values.values():
                quantity(amount)
        require(
            value["metadata"].get("uid") == str(ref.uid)
            and not value["metadata"].get("deletionTimestamp")
            and projected(body, value)
        )
        objects.append(value)
    quota, limits = objects
    require(set(quota["spec"]) == {"hard"} and set(limits["spec"]) == {"limits"})
    require(set(quota["spec"]["hard"]) == set(expected[0]["spec"]["hard"]))
    rule, desired = limits["spec"]["limits"][0], expected[1]["spec"]["limits"][0]
    require(set(rule) == set(desired))
    for field in ("max", "default", "defaultRequest"):
        require(set(rule[field]) == set(desired[field]))
    if launch:
        status_hard = quota.get("status", {}).get("hard", {})
        require(
            set(status_hard) == set(quota["spec"]["hard"])
            and all(
                quantity(status_hard[k]) == quantity(v) for k, v in quota["spec"]["hard"].items()
            )
        )
        result = assess_pods(intent, pods, quota, limits)
        if not result["two_rank_budget_fits"]:
            raise Problem(
                "UserServingScopeBudgetExceeded", 409, "현재 두 Pod 자원 예산이 부족합니다."
            )
    if budget.claim_template:
        ref = budget.claim_template
        template = get(
            f"/apis/resource.k8s.io/v1/namespaces/{binding.namespace.name}/resourceclaimtemplates/{ref.name}"
        )
        desired_template = dra_template(binding.scope_id, owner, binding.namespace.name)
        desired_template["metadata"]["annotations"][DIGEST] = desired_digest(desired_template)
        require(
            template["metadata"].get("uid") == str(ref.uid)
            and not template["metadata"].get("deletionTimestamp")
            and projected(desired_template, template)
            and template["spec"]["spec"] == desired_template["spec"]["spec"]
            and template["spec"]["metadata"].get("annotations")
            == desired_template["spec"]["metadata"]["annotations"]
        )
        objects.append(template)
    return objects
