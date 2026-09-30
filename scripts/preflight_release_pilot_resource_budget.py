"""Read-only two-rank scope budget diagnostic, never reservation/release authority."""

from __future__ import annotations

import argparse
import copy
import json
from datetime import UTC, datetime
from decimal import Decimal

from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform.domain.serving_scopes import (
    _QUANTITY,
    _QUANTITY_MULTIPLIER,
    plan_digest,
    projected,
    render,
)
from gpu_platform_contracts.serving_scopes import ServingScopeView
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import digest

from scripts.exact_artifact_files import read_private
from scripts.run_release_pilot_scope_operator import (
    CLUSTER_PATH,
    KubectlProxyAPI,
    _check,
    _plan,
    _unique_json,
    _whoami,
    _write_new,
)

CONTRACT = "gpu-platform-release-pilot-resource-budget/v1"
LIMIT = 1024 * 1024


def quantity(value):
    _check(type(value) is str and len(value) <= 64, "ResourceBudgetQuantityInvalid")
    match = _QUANTITY.fullmatch(value)
    _check(match is not None, "ResourceBudgetQuantityInvalid")
    assert match is not None
    suffix = match.group(2)
    exponent = suffix.startswith(("e", "E")) and len(suffix) > 1
    _check(
        not exponent or abs(int(suffix[1:])) <= 18,
        "ResourceBudgetQuantityInvalid",
    )
    factor = Decimal(10) ** int(suffix[1:]) if exponent else _QUANTITY_MULTIPLIER[suffix]
    result = Decimal(match.group(1)) * factor
    _check(result.is_finite() and 0 <= result <= 2**60, "ResourceBudgetQuantityInvalid")
    return result


def assess(draft, manifest, quota, limit_range):
    """Use API-stored defaults, not assumptions about Max-only LimitRange admission."""
    d = UserServingDraft.model_validate(draft)
    body = copy.deepcopy(manifest)
    marker = body["metadata"]["annotations"].pop(DIGEST)
    _check(digest(body) == marker, "ResourceBudgetManifestChanged")
    _check(
        body.get("apiVersion") == "leaderworkerset.x-k8s.io/v1"
        and body.get("kind") == "LeaderWorkerSet"
        and body["spec"]["replicas"] == 1
        and body["spec"]["leaderWorkerTemplate"]["size"] == 2,
        "ResourceBudgetManifestInvalid",
    )
    limits = limit_range["spec"]["limits"]
    _check(len(limits) == 1 and limits[0]["type"] == "Container", "ResourceBudgetLimitsInvalid")
    rule = limits[0]
    hard = quota["spec"]["hard"]
    _check(
        {
            "requests.cpu",
            "limits.cpu",
            "requests.memory",
            "limits.memory",
            "requests.ephemeral-storage",
            "limits.ephemeral-storage",
            "requests.nvidia.com/gpu",
            "pods",
            "count/leaderworkersets.leaderworkerset.x-k8s.io",
        }
        <= set(hard),
        "ResourceBudgetUnbounded",
    )
    used = quota.get("status", {}).get("used")
    _check(isinstance(used, dict), "ResourceBudgetUsageUnknown")
    totals: dict[str, Decimal] = {}
    reasons = []
    roles = []
    for role in ("leaderTemplate", "workerTemplate"):
        pod = body["spec"]["leaderWorkerTemplate"][role]["spec"]
        _check(
            len(pod["containers"]) == 1 and not pod.get("initContainers"),
            "ResourceBudgetContainerShapeUnsupported",
        )
        container = pod["containers"][0]
        effective: dict[str, dict[str, Decimal]] = {}
        raw_limits: dict[str, str] = {}
        for field in ("limits", "requests"):
            defaults = rule.get("default" if field == "limits" else "defaultRequest", {})
            resources = {**defaults, **container["resources"].get(field, {})}
            # A request omitted by both the template and defaultRequest inherits its limit.
            if field == "requests":
                resources = {**raw_limits, **resources}
            else:
                raw_limits = resources
            effective[field] = {k: quantity(v) for k, v in resources.items()}
            for resource in ("cpu", "memory", "ephemeral-storage"):
                _check(resource in effective[field], "ResourceBudgetUnbounded")
            for resource, amount in effective[field].items():
                key = field + "." + resource
                totals[key] = totals.get(key, Decimal(0)) + amount
        for resource in set(effective["limits"]) | set(effective["requests"]):
            maximum = rule.get("max", {}).get(resource)
            if maximum is not None and effective["limits"].get(resource, 0) > quantity(maximum):
                reasons.append("ContainerLimitExceeded:" + resource)
            minimum = rule.get("min", {}).get(resource)
            if minimum is not None and effective["requests"].get(resource, 0) < quantity(minimum):
                reasons.append("ContainerRequestBelowMinimum:" + resource)
            if effective["requests"].get(resource, 0) > effective["limits"].get(resource, 0):
                reasons.append("RequestExceedsLimit:" + resource)
            if "/" in resource and (
                resource != "nvidia.com/gpu"
                or effective["limits"].get(resource, 0) != d.spec.resources.gpu_per_node
                or effective["requests"].get(resource, 0) != d.spec.resources.gpu_per_node
            ):
                reasons.append("UnexpectedExtendedResourceDefault:" + resource)
        for field in ("limits", "requests"):
            if effective[field].get("nvidia.com/gpu", 0) != d.spec.resources.gpu_per_node:
                reasons.append("UnexpectedExtendedResourceDefault:nvidia.com/gpu")
            _check(
                effective[field]["cpu"] == Decimal(d.spec.resources.cpu_millicores_per_node) / 1000
                and effective[field]["memory"] == d.spec.resources.memory_bytes_per_node,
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
    totals["pods"] = Decimal(2)
    totals["count/leaderworkersets.leaderworkerset.x-k8s.io"] = Decimal(1)
    for key, maximum in hard.items():
        _check(key in used, "ResourceBudgetUsageUnknown")
        if quantity(used[key]) + totals.get(key, Decimal(0)) > quantity(maximum):
            reasons.append("AggregateQuotaExceeded:" + key)
    return {
        "contract": CONTRACT,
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


def read(path):
    return _unique_json(read_private(path, maximum=LIMIT), "ResourceBudgetInputInvalid")


def run(args):
    raw_scope = read(args.scope_view)
    extras = {
        "nodes",
        "permissions",
        "persistent_volume_claim_references",
        "persistent_volume_references",
    }
    _check(
        set(raw_scope) <= set(ServingScopeView.model_fields) | extras,
        "ResourceBudgetScopeViewInvalid",
    )
    scope = ServingScopeView.model_validate({k: v for k, v in raw_scope.items() if k not in extras})
    _check(
        scope.state == "Ready" and datetime.now(UTC) < scope.expires_at,
        "ResourceBudgetScopeNotCurrent",
    )
    descriptor = _plan(args.scope_descriptor)
    _check(
        descriptor["scope_id"] == str(scope.scope_id)
        and descriptor["project_id"] == str(scope.project_id)
        and descriptor["cluster_uid"] == str(scope.cluster_uid)
        and descriptor["plan_sha256"] == scope.plan_sha256,
        "ResourceBudgetScopeDescriptorChanged",
    )
    plan, expected = render(
        scope.scope_id, scope.project_id, descriptor["ownership_token"], read(args.scope_input)
    )
    _check(plan_digest(plan, expected) == scope.plan_sha256, "ResourceBudgetScopePlanChanged")
    _check(
        all(raw_scope[k] == plan[k] for k in extras if k in raw_scope),
        "ResourceBudgetScopePlanChanged",
    )
    manifest, draft = read(args.manifest), read(args.draft)
    _check(manifest["metadata"]["namespace"] == scope.namespace, "ResourceBudgetNamespaceChanged")
    selected = {}
    for key in ("namespace", "resource-quota", "limit-range"):
        observed = next(o for o in scope.objects if o.logical_key == key)
        desired = next(o for o in expected if o["logical_key"] == key)
        _check(
            observed.state == "Ready" and observed.observed_uid is not None,
            "ResourceBudgetUidUnknown",
        )
        selected[key] = (observed, desired)
    allowed = {
        CLUSTER_PATH: {"GET"},
        **{item[1]["object_path"]: {"GET"} for item in selected.values()},
    }
    api = KubectlProxyAPI(args.kubeconfig, args.expected_subject, allowed)
    try:

        def snapshot():
            _whoami(api.kubeconfig_fd, args.expected_subject)
            status, cluster = api.request("GET", CLUSTER_PATH)
            _check(
                status == 200 and cluster["metadata"]["uid"] == str(scope.cluster_uid),
                "ResourceBudgetClusterChanged",
            )
            values = {}
            for key, (observed, desired) in selected.items():
                status, obj = api.request("GET", desired["object_path"])
                _check(
                    status == 200
                    and obj["metadata"].get("uid") == str(observed.observed_uid)
                    and not obj["metadata"].get("deletionTimestamp")
                    and projected(desired["desired_body"], obj),
                    "ResourceBudgetScopeObjectChanged",
                )
                values[key] = obj
            return values

        before = snapshot()
        result = assess(draft, manifest, before["resource-quota"], before["limit-range"])
        _check(
            snapshot() == before and datetime.now(UTC) < scope.expires_at,
            "ResourceBudgetSnapshotChanged",
        )
        result.update(
            scope_id=str(scope.scope_id),
            plan_sha256=scope.plan_sha256,
            current_two_round_pins=True,
            snapshot_sha256=digest(before),
        )
        _write_new(args.output, result)
        return result
    finally:
        api.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "kubeconfig",
        "expected-subject",
        "scope-view",
        "scope-descriptor",
        "scope-input",
        "draft",
        "manifest",
        "output",
    ):
        parser.add_argument("--" + name, required=True)
    print(json.dumps(run(parser.parse_args()), sort_keys=True))


if __name__ == "__main__":
    main()
