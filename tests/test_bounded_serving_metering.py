"""Canonical bounded Pod resources and original central accounting; TEST authority only."""

import copy
from uuid import uuid4

import pytest
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import resources
from gpu_platform_contracts.user_serving import serving_plan
from test_quota_accounting import query
from test_serving_scope_resource_contract import case
from test_user_serving_metering import metered_user as metered_user
from test_user_serving_metering import (
    test_user_release_keeps_unknown_without_current_full_evidence as reject_release,
)
from test_user_serving_metering import (
    test_user_report_and_final_approval_roll_back_with_audit as audit_rollback,
)
from test_user_serving_metering import (
    test_user_resource_usage_settlement_restart_and_concurrent_replay as settle,
)
from test_workload_compiler import NOW


@pytest.mark.parametrize("cpu", [True, False])
def test_current_bounded_compiler_output_is_accepted_by_central_metering(cpu):
    group, draft, *_ = case(cpu)
    deployment = {"profile": "user-lws-v1", "plan": serving_plan(draft, now=NOW)}
    value = draft["spec"]["resources"]
    assert resources(group, deployment) == {
        "gpu": value["gpu_per_node"],
        "cpu": value["cpu_millicores_per_node"],
        "memory": value["memory_bytes_per_node"],
    }


@pytest.mark.parametrize("cpu", [True, False])
@pytest.mark.parametrize("role", ["leaderTemplate", "workerTemplate"])
@pytest.mark.parametrize("section", ["requests", "limits"])
@pytest.mark.parametrize(
    "fault", ["ephemeral-missing", "ephemeral-changed", "gpu-missing", "gpu-changed", "extra"]
)
def test_bounded_quantities_still_require_exact_two_rank_manifest(cpu, role, section, fault):
    group, draft, *_ = case(cpu)
    deployment = {"profile": "user-lws-v1", "plan": serving_plan(draft, now=NOW)}
    quantities = group["compiled_manifest"]["spec"]["leaderWorkerTemplate"][role]["spec"][
        "containers"
    ][0]["resources"][section]
    if fault == "extra":
        quantities["example.com/device"] = "1"
    else:
        key = "ephemeral-storage" if fault.startswith("ephemeral") else "nvidia.com/gpu"
        if fault.endswith("missing"):
            del quantities[key]
        else:
            quantities[key] = str(int(quantities[key]) + 1)
    with pytest.raises(Problem, match="ServingResourcePlanMismatch"):
        resources(group, deployment)


@pytest.mark.parametrize(
    "fault",
    [
        "budget-missing",
        "budget-partial",
        "default-bool",
        "default-drift",
        "budget-exceeded",
        "gpu-resource",
        "extra-binding",
        "bool-plan",
        "cpu-too-large",
        "memory-too-large",
        "gpu-too-large",
        "sidecar",
        "init",
    ],
)
def test_invalid_binding_or_plan_cannot_be_hidden_by_bounded_quantities(fault):
    group, draft, *_ = case()
    deployment = {"profile": "user-lws-v1", "plan": serving_plan(draft, now=NOW)}
    binding = group["binding"]["user_runtime"]
    budget = binding["scope_resource_budget"]
    if fault == "budget-missing":
        del binding["scope_resource_budget"]
    elif fault == "budget-partial":
        del budget["quota"]
    elif fault == "default-bool":
        budget["pod_defaults"]["ephemeral_storage_bytes"] = True
    elif fault == "default-drift":
        budget["pod_defaults"]["ephemeral_storage_bytes"] += 1
    elif fault == "budget-exceeded":
        budget["resources"]["cpu_millicores"] = 500
        deployment["plan"]["resources"]["cpu_millicores_per_node"] = 375
    elif fault == "gpu-resource":
        binding["gpu_resource"] = "example.com/gpu"
    elif fault == "extra-binding":
        binding["unapproved"] = True
    elif fault in {"bool-plan", "cpu-too-large", "memory-too-large", "gpu-too-large"}:
        key, value = {
            "bool-plan": ("gpu_per_node", False),
            "cpu-too-large": ("cpu_millicores_per_node", 1_000_001),
            "memory-too-large": ("memory_bytes_per_node", 2**50 + 1),
            "gpu-too-large": ("gpu_per_node", 257),
        }[fault]
        deployment["plan"]["resources"][key] = value
    else:
        pod = group["compiled_manifest"]["spec"]["leaderWorkerTemplate"]["workerTemplate"]["spec"]
        if fault == "sidecar":
            pod["containers"].append(copy.deepcopy(pod["containers"][0]))
        else:
            pod["initContainers"] = [copy.deepcopy(pod["containers"][0])]
    with pytest.raises(Problem, match="ServingResourcePlanMismatch"):
        resources(group, deployment)


@pytest.fixture
def bounded_prepare(monkeypatch):
    """Inject the bound scope before prepare; never rewrite immutable database history."""
    import test_user_serving
    import test_user_serving_metering
    from gpu_platform.adapters.serving_scope_resources import MARKER
    from gpu_platform.domain.serving_scopes import (
        DIGEST,
        OWNER,
        default_deny,
        desired_digest,
        resource_policy,
    )

    original_bound = test_user_serving.bound
    original_fixture = test_user_serving.fixture
    original_configured = test_user_serving_metering.configured
    budget = copy.deepcopy(case()[0]["binding"]["user_runtime"]["scope_resource_budget"])
    baseline_uid = str(uuid4())

    def bound(h):
        result = original_bound(h)
        result["namespace"] = "gpu-platform-p-fixture-bounded"
        return result

    def fixture(**kwargs):
        spec, policy, runtime = original_fixture(**kwargs)
        runtime["scope_baseline_policy"] = {"name": "default-deny", "uid": baseline_uid}
        runtime["scope_resource_budget"] = copy.deepcopy(budget)
        return spec, policy, runtime

    def configured(group, spec, now):
        api, route = original_configured(group, spec, now)
        b = group["binding"]["user_runtime"]
        namespace = api.objects["/api/v1/namespaces/" + b["namespace"]["name"]]
        owner = str(uuid4())
        namespace["metadata"]["annotations"].update({OWNER: owner, MARKER: "bounded-v1"})
        baseline = default_deny(b["scope_id"], owner, b["namespace"]["name"])
        baseline["metadata"]["annotations"][DIGEST] = desired_digest(baseline)
        baseline["metadata"]["uid"] = baseline_uid
        api.objects[
            f"/apis/networking.k8s.io/v1/namespaces/{b['namespace']['name']}/networkpolicies"
        ]["items"].append(baseline)
        quota, limits = resource_policy(
            b["scope_id"],
            owner,
            b["namespace"]["name"],
            budget["resources"],
            budget["pod_defaults"],
        )
        for plural, body, pin in (
            ("resourcequotas", quota, "quota"),
            ("limitranges", limits, "limit_range"),
        ):
            body["metadata"]["annotations"][DIGEST] = desired_digest(body)
            body["metadata"]["uid"] = budget[pin]["uid"]
            api.objects[f"/api/v1/namespaces/{b['namespace']['name']}/{plural}/user-serving"] = body
        quota["status"] = {
            "hard": copy.deepcopy(quota["spec"]["hard"]),
            "used": dict.fromkeys(quota["spec"]["hard"], "0"),
        }
        return api, route

    monkeypatch.setattr(test_user_serving, "bound", bound)
    monkeypatch.setattr(test_user_serving, "fixture", fixture)
    monkeypatch.setattr(test_user_serving_metering, "configured", configured)


@pytest.fixture
def bounded_user(bounded_prepare, metered_user):
    return metered_user


@pytest.mark.parametrize("metered_user", [(0, 375, 536870912), (1, 250, 268435456)], indirect=True)
def test_bounded_central_nonzero_settlement_replay_competition_restart(
    h, bounded_user, monkeypatch
):
    settle(h, bounded_user, monkeypatch)
    assert bounded_user["group"]["binding"]["user_runtime"]["scope_resource_budget"]
    assert len(query(h, "SELECT * FROM control.priced_usage")) == len(
        query(h, "SELECT * FROM control.ledger")
    )


@pytest.mark.parametrize("metered_user", [(0, 375, 536870912), (1, 250, 268435456)], indirect=True)
def test_bounded_central_usage_and_approval_audit_rollback(h, bounded_user, monkeypatch):
    audit_rollback(h, bounded_user, monkeypatch)


@pytest.mark.parametrize("metered_user", [(0, 375, 536870912), (1, 250, 268435456)], indirect=True)
@pytest.mark.parametrize("fault", ["rank", "fence", "process", "source", "new-report", "expiry"])
def test_bounded_release_requires_current_independent_full_evidence(
    h, bounded_user, monkeypatch, fault
):
    reject_release(h, bounded_user, monkeypatch, fault)
