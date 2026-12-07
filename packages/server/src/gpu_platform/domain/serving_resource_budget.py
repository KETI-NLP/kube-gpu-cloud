"""Pure admission-budget snapshot calculation; never a quota or Credit ledger."""

from decimal import Decimal

from gpu_platform_contracts.serving_scopes import DRA_QUOTA, DRA_TEMPLATE

from gpu_platform.domain.serving_scopes import _QUANTITY, _QUANTITY_MULTIPLIER


def check(condition, code):
    if not condition:
        raise ValueError(code)


def quantity(value):
    check(type(value) is str and len(value) <= 64, "ResourceBudgetQuantityInvalid")
    match = _QUANTITY.fullmatch(value)
    check(match is not None, "ResourceBudgetQuantityInvalid")
    assert match is not None
    suffix = match.group(2)
    exponent = suffix.startswith(("e", "E")) and len(suffix) > 1
    check(not exponent or abs(int(suffix[1:])) <= 18, "ResourceBudgetQuantityInvalid")
    factor = Decimal(10) ** int(suffix[1:]) if exponent else _QUANTITY_MULTIPLIER[suffix]
    result = Decimal(match.group(1)) * factor
    check(result.is_finite() and 0 <= result <= 2**60, "ResourceBudgetQuantityInvalid")
    return result


def assess_pods(intent, pods, quota, limit_range):
    rules, hard = limit_range["spec"]["limits"], quota["spec"]["hard"]
    check(len(rules) == 1 and rules[0]["type"] == "Container", "ResourceBudgetLimitsInvalid")
    check(len(pods) == 2, "ResourceBudgetContainerShapeUnsupported")
    required = {
        prefix + key
        for prefix in ("requests.", "limits.")
        for key in ("cpu", "memory", "ephemeral-storage")
    }
    dra = DRA_QUOTA in hard
    if dra:
        check(
            intent.gpu_per_node == 1 and quantity(hard["requests.nvidia.com/gpu"]) == 0,
            "ResourceBudgetIntentMismatch",
        )
    required.update(
        {"requests.nvidia.com/gpu", "pods", "count/leaderworkersets.leaderworkerset.x-k8s.io"}
    )
    check(required <= set(hard), "ResourceBudgetUnbounded")
    used = quota.get("status", {}).get("used")
    check(isinstance(used, dict), "ResourceBudgetUsageUnknown")
    rule, roles, reasons = rules[0], [], []
    totals: dict[str, Decimal] = {}
    for role, pod in zip(("leaderTemplate", "workerTemplate"), pods, strict=True):
        check(
            len(pod["containers"]) == 1 and not pod.get("initContainers"),
            "ResourceBudgetContainerShapeUnsupported",
        )
        container, effective = pod["containers"][0], {}
        check(
            pod.get("resourceClaims", [])
            == ([{"name": "gpu", "resourceClaimTemplateName": DRA_TEMPLATE}] if dra else [])
            and container["resources"].get("claims", []) == ([{"name": "gpu"}] if dra else []),
            "ResourceBudgetClaimMismatch",
        )
        raw_limits: dict[str, str] = {}
        for field in ("limits", "requests"):
            defaults = rule.get("default" if field == "limits" else "defaultRequest", {})
            resources = {**defaults, **container["resources"].get(field, {})}
            if field == "requests":
                resources = {**raw_limits, **resources}
            else:
                raw_limits = resources
            effective[field] = {k: quantity(v) for k, v in resources.items()}
            check(
                {"cpu", "memory", "ephemeral-storage"} <= set(effective[field]),
                "ResourceBudgetUnbounded",
            )
            for resource, amount in effective[field].items():
                key = field + "." + resource
                totals[key] = totals.get(key, Decimal(0)) + amount
        for resource in set(effective["limits"]) | set(effective["requests"]):
            maximum, minimum = rule.get("max", {}).get(resource), rule.get("min", {}).get(resource)
            if maximum is not None and effective["limits"].get(resource, 0) > quantity(maximum):
                reasons.append("ContainerLimitExceeded:" + resource)
            if minimum is not None and effective["requests"].get(resource, 0) < quantity(minimum):
                reasons.append("ContainerRequestBelowMinimum:" + resource)
            if effective["requests"].get(resource, 0) > effective["limits"].get(resource, 0):
                reasons.append("RequestExceedsLimit:" + resource)
            if "/" in resource and (
                resource != "nvidia.com/gpu"
                or effective["limits"].get(resource, 0) != intent.gpu_per_node
                or effective["requests"].get(resource, 0) != intent.gpu_per_node
            ):
                reasons.append("UnexpectedExtendedResourceDefault:" + resource)
        for field in ("limits", "requests"):
            if effective[field].get("nvidia.com/gpu", 0) != (0 if dra else intent.gpu_per_node):
                reasons.append("UnexpectedExtendedResourceDefault:nvidia.com/gpu")
            check(
                effective[field]["cpu"] == Decimal(intent.cpu_millicores_per_node) / 1000
                and effective[field]["memory"] == intent.memory_bytes_per_node,
                "ResourceBudgetIntentMismatch",
            )
        roles.append(
            {
                "role": role,
                "effective": {
                    f: {k: str(v) for k, v in values.items()} for f, values in effective.items()
                },
            }
        )
    totals["pods"], totals["count/leaderworkersets.leaderworkerset.x-k8s.io"] = (
        Decimal(2),
        Decimal(1),
    )
    if dra:
        totals[DRA_QUOTA] = Decimal(len(pods))
    for key, maximum in hard.items():
        check(key in used, "ResourceBudgetUsageUnknown")
        if quantity(used[key]) + totals.get(key, Decimal(0)) > quantity(maximum):
            reasons.append("AggregateQuotaExceeded:" + key)
    return {
        "two_rank_budget_fits": not reasons,
        "reasons": sorted(set(reasons)),
        "roles": roles,
        "aggregate": {k: str(v) for k, v in totals.items()},
        "snapshot_is_not_reservation": True,
        "admission_authority": False,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
        "cluster_mutation_performed": False,
    }
