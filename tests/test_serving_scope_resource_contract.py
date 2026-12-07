"""Local contracts and fake admission snapshots; not actual allocation/fence evidence."""

import copy
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.adapters.serving_scope_resources import MARKER
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime
from gpu_platform.adapters.user_serving_placement import resolve_placement
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_scopes import (
    DIGEST,
    OWNER,
    desired_digest,
    plan_digest,
    render,
    resource_policy,
    verify_stored_plan,
)
from gpu_platform_contracts.planning import DraftError, plan_workload
from gpu_platform_contracts.serving_scopes import ServingScopePlanInput
from gpu_platform_contracts.user_serving import UserServingDraft
from pydantic import ValidationError
from test_quota_accounting import query
from test_serving_scope_provisioning import FakeKubernetes, apply, change, drain, plan, request
from test_user_lws_runtime import configured
from test_user_lws_scope_baseline import scoped
from test_workload_compiler import NOW, ref

DEFAULTS = {
    "cpu_millicores": 250,
    "memory_bytes": 256 * 1024**2,
    "ephemeral_storage_bytes": 128 * 1024**2,
    "gpu": 0,
}


def v2(**values):
    return request(
        contract="user-serving-scope-plan-v2", pod_defaults=copy.deepcopy(DEFAULTS), **values
    )


def case(cpu=True, *, gpu_per_node=None):
    group, old_api, _, draft, policy, baseline = scoped()
    b = group["binding"]["user_runtime"]
    if gpu_per_node is not None:
        draft["spec"]["resources"]["gpu_per_node"] = gpu_per_node
        b["revision_sha256"] = plan_workload(draft["spec"], policy, now=NOW)["revision_sha256"]
    if cpu:
        draft["spec"]["resources"].update(gpu_per_node=0, gpu_class=None)
        b.update(gpu_class=None, gpu_resource=None)
        b["revision_sha256"] = plan_workload(draft["spec"], policy, now=NOW)["revision_sha256"]
    b["scope_resource_budget"] = {
        "contract": "user-serving-scope-resources-v1",
        "quota": ref("user-serving"),
        "limit_range": ref("user-serving"),
        "resources": {
            "cpu_millicores": 32000,
            "memory_bytes": 64 * 1024**3,
            "gpu": 4,
            "ephemeral_storage_bytes": 2 * 1024**3,
            "pods": 12,
            "groups": 2,
        },
        "pod_defaults": copy.deepcopy(DEFAULTS),
    }
    group["compiled_manifest"] = compile_user_group(group, draft, policy, b, now=NOW)
    api, route = configured(group, draft["spec"])
    namespace = api.objects["/api/v1/namespaces/" + b["namespace"]["name"]]
    namespace["metadata"]["annotations"] = copy.deepcopy(
        old_api.objects["/api/v1/namespaces/" + b["namespace"]["name"]]["metadata"]["annotations"]
    )
    namespace["metadata"]["annotations"][MARKER] = "bounded-v1"
    np = f"/apis/networking.k8s.io/v1/namespaces/{b['namespace']['name']}/networkpolicies"
    api.objects[np]["items"].append(copy.deepcopy(baseline))
    quota, limits = resource_policy(
        b["scope_id"],
        namespace["metadata"]["annotations"][OWNER],
        b["namespace"]["name"],
        b["scope_resource_budget"]["resources"],
        b["scope_resource_budget"]["pod_defaults"],
    )
    for kind, obj, pin in (
        ("resourcequotas", quota, "quota"),
        ("limitranges", limits, "limit_range"),
    ):
        obj["metadata"]["annotations"][DIGEST] = desired_digest(obj)
        obj["metadata"]["uid"] = b["scope_resource_budget"][pin]["uid"]
        api.objects[f"/api/v1/namespaces/{b['namespace']['name']}/{kind}/user-serving"] = obj
    quota["status"] = {
        "hard": copy.deepcopy(quota["spec"]["hard"]),
        "used": dict.fromkeys(quota["spec"]["hard"], "0"),
    }
    profile = {
        "contract": "user-serving-placement-v1",
        "profile_id": str(uuid4()),
        "deployment_id": str(uuid4()),
        "revision": 2,
        "runtime": b,
        **{k: str(group[k]) for k in ("tenant_id", "project_id")},
        "pool_id": group["binding"]["pool_id"],
    }
    deployment = {
        "id": profile["deployment_id"],
        "revision": 2,
        **{k: profile[k] for k in ("tenant_id", "project_id", "pool_id")},
        "plan": {"revision_sha256": b["revision_sha256"]},
    }
    return group, draft, api, route, profile, deployment, quota, limits


def resolve(values):
    _, draft, api, _, profile, deployment, _, _ = values
    return resolve_placement(
        {profile["runtime"]["cluster_uid"]: api},
        profile,
        deployment,
        UserServingDraft.model_validate(draft),
        {"policy_sha256": profile["runtime"]["policy_sha256"]},
        clock=lambda: NOW,
    )


def test_legacy_scope_golden_plan_hash_and_v2_immutable_verification():
    values = request(
        cluster_uid="00000000-0000-0000-0000-000000000001", expires_at="2026-10-01T00:00:00Z"
    )
    ids = [UUID(f"00000000-0000-0000-0000-{i:012d}") for i in (2, 3, 4)]
    old, objects = render(*ids, values)
    assert (
        plan_digest(old, objects)
        == "76fdce5a6afced5a50c5a08e27fe1abe35c8666fc35edf866f43197623641a9c"
    )
    assert "pod_defaults" not in ServingScopePlanInput.model_validate(values).model_dump(
        mode="json"
    )
    values.update(contract="user-serving-scope-plan-v2", pod_defaults=DEFAULTS)
    new, objects = render(*ids, values)
    assert new["pod_defaults"] == DEFAULTS
    row = {
        "id": ids[0],
        "project_id": ids[1],
        "ownership_token": ids[2],
        "plan": new,
        "plan_sha256": plan_digest(new, objects),
        "cluster_uid": new["cluster_uid"],
        "namespace": new["namespace"],
        "queue": new["queue"],
    }
    assert verify_stored_plan(row, objects)["plan_sha256"] == row["plan_sha256"]
    corrupted = copy.deepcopy(row)
    corrupted["plan"]["pod_defaults"]["ephemeral_storage_bytes"] += 1
    with pytest.raises(ValueError, match="IntegrityChanged"):
        verify_stored_plan(corrupted, objects)


@pytest.mark.parametrize(
    "fault",
    [
        "v1-defaults",
        "v2-missing",
        "gpu-positive",
        "gpu-bool",
        "negative",
        "zero-ephemeral",
        "two-ephemeral",
        "two-cpu",
        "two-memory",
    ],
)
def test_contract_rejects_unsafe_defaults(fault):
    values = v2()
    if fault == "v1-defaults":
        values["contract"] = "user-serving-scope-plan-v1"
    elif fault == "v2-missing":
        del values["pod_defaults"]
    elif fault.startswith("gpu"):
        values["pod_defaults"]["gpu"] = True if fault == "gpu-bool" else 1
    elif fault == "negative":
        values["pod_defaults"]["ephemeral_storage_bytes"] = -1
    elif fault == "zero-ephemeral":
        values["pod_defaults"]["ephemeral_storage_bytes"] = 0
    else:
        key = {
            "two-ephemeral": "ephemeral_storage_bytes",
            "two-cpu": "cpu_millicores",
            "two-memory": "memory_bytes",
        }[fault]
        values["pod_defaults"][key] = values["resources"][key]
    with pytest.raises(ValidationError):
        ServingScopePlanInput.model_validate(values)


@pytest.mark.parametrize("cpu", [True, False])
def test_compiler_and_placement_explicit_ephemeral_gpu_and_get_only(cpu):
    values = case(cpu)
    group, draft, api, route, _, _, _, _ = values
    for role in ("leaderTemplate", "workerTemplate"):
        resources = group["compiled_manifest"]["spec"]["leaderWorkerTemplate"][role]["spec"][
            "containers"
        ][0]["resources"]
        assert resources["requests"] == resources["limits"]
        assert resources["requests"]["ephemeral-storage"] == str(
            DEFAULTS["ephemeral_storage_bytes"]
        )
        assert resources["requests"]["nvidia.com/gpu"] == str(
            draft["spec"]["resources"]["gpu_per_node"]
        )
    assert resolve(values)[1]["scope_resource_budget"]
    assert all(call[0] == "GET" for call in api.calls)
    assert UserLwsRuntime(api, route, clock=lambda: NOW).create(group)["lws_uid"]
    assert sum(call[0] == "POST" for call in api.calls) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "quota-uid",
        "range-uid",
        "owner",
        "marker",
        "default",
        "gpu-default",
        "extra-resource",
        "scope-selector",
        "used-missing",
        "hard-stale",
        "budget-full",
        "deleting",
        "range-extra-rule",
    ],
)
def test_current_budget_drift_blocks_placement_and_create_without_writes(fault):
    values = case()
    group, _, api, route, _, _, quota, limits = values
    rule = limits["spec"]["limits"][0]
    if fault == "quota-uid":
        quota["metadata"]["uid"] = str(uuid4())
    elif fault == "range-uid":
        limits["metadata"]["uid"] = str(uuid4())
    elif fault == "owner":
        quota["metadata"]["annotations"][OWNER] = str(uuid4())
    elif fault == "marker":
        del api.objects["/api/v1/namespaces/" + group["binding"]["namespace"]]["metadata"][
            "annotations"
        ][MARKER]
    elif fault == "default":
        rule["default"]["ephemeral-storage"] = "2Gi"
    elif fault == "gpu-default":
        rule["defaultRequest"]["nvidia.com/gpu"] = "4"
    elif fault == "extra-resource":
        rule["default"]["other.io/gpu"] = "1"
    elif fault == "scope-selector":
        quota["spec"]["scopeSelector"] = {"matchExpressions": []}
    elif fault == "used-missing":
        del quota["status"]["used"]["requests.ephemeral-storage"]
    elif fault == "hard-stale":
        quota["status"]["hard"]["pods"] = "11"
    elif fault == "budget-full":
        quota["status"]["used"]["requests.ephemeral-storage"] = "2Gi"
    elif fault == "deleting":
        quota["metadata"]["deletionTimestamp"] = NOW.isoformat()
    else:
        limits["spec"]["limits"].append({"type": "Pod", "max": {"cpu": "1"}})
    with pytest.raises(Problem):
        resolve(values)
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).create(group)
    assert all(call[0] == "GET" for call in api.calls)


def test_health_uses_pins_but_does_not_double_count_its_own_pods():
    group, _, api, route, _, _, quota, _ = case()
    quota["status"]["used"] = copy.deepcopy(quota["spec"]["hard"])
    assert UserLwsRuntime(api, route, clock=lambda: NOW).check_current(group)["live_verified"]
    with pytest.raises(Problem) as error:
        UserLwsRuntime(api, route, clock=lambda: NOW).create(group)
    assert error.value.code == "UserServingScopeBudgetExceeded"


@pytest.mark.parametrize("where", ["placement", "dispatch"])
def test_used_changes_during_get_window_block_before_post(where):
    values = case()
    group, _, api, route, _, _, quota, _ = values
    original = api.request
    seen = 0

    def changing(method, path, body=None):
        nonlocal seen
        if path.endswith("/resourcequotas/user-serving"):
            seen += 1
            if seen == 2:
                quota["status"]["used"]["requests.ephemeral-storage"] = "1"
        return original(method, path, body)

    api.request = changing
    with pytest.raises(Problem) as error:
        if where == "placement":
            resolve(values)
        else:
            UserLwsRuntime(api, route, clock=lambda: NOW).create(group)
    assert error.value.code == "UserServingScopeBudgetChanged"
    assert all(call[0] == "GET" for call in api.calls)


def test_pure_compiler_refuses_aggregate_cpu_even_before_live_reads():
    group, draft, _, _, profile, _, _, _ = case()
    b = copy.deepcopy(profile["runtime"])
    b["scope_resource_budget"]["resources"]["cpu_millicores"] = 1000
    from test_user_lws_compiler import example

    _, _, policy, _ = example()
    with pytest.raises(DraftError) as error:
        compile_user_group(group, draft, policy, b, now=NOW)
    assert error.value.code == "ServingScopeResourceBudgetExceeded"


@pytest.mark.parametrize("lose", [False, True])
def test_v2_scope_restart_replay_and_uid_cleanup_keep_accounting_unchanged(h, lose):
    values = v2()
    scope_id, view = plan(h, values=values)
    runtime = FakeKubernetes(view["cluster_uid"])
    if lose:
        runtime.lose_create = {2, 3}
    apply(h, scope_id, view["revision"])
    for _ in range(60):
        assert ServingScopeWorker(h.db.uow, runtime).once()
        current = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
        if current["state"] == "Ready":
            break
    assert current["state"] == "Ready" and current["pod_defaults"] == DEFAULTS
    assert len([c for c in runtime.calls if c[0] == "POST"]) == 11
    quota, limits = [
        runtime.objects[f"/api/v1/namespaces/{view['namespace']}/{plural}/user-serving"]
        for plural in ("resourcequotas", "limitranges")
    ]
    assert quota["spec"]["hard"]["requests.ephemeral-storage"] == str(
        values["resources"]["ephemeral_storage_bytes"]
    )
    assert limits["spec"]["limits"][0]["default"]["ephemeral-storage"] == str(
        DEFAULTS["ephemeral_storage_bytes"]
    )
    assert limits["spec"]["limits"][0]["defaultRequest"]["nvidia.com/gpu"] == "0"
    change(h, scope_id, current["revision"], "Delete")
    drain(ServingScopeWorker(h.db.uow, runtime))
    assert ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)["state"] == "Absent"
    assert len([c for c in runtime.calls if c[0] == "DELETE"]) == 11
    for table in ("control.reservations", "control.usage_intervals", "control.credit_holds"):
        assert query(h, "SELECT count(*) AS n FROM " + table)[0]["n"] == 0


def test_v2_parallel_plan_cas_and_public_api_replay(h):
    values, scope_id = v2(), uuid4()

    def create(index):
        try:
            return h.db.run(
                lambda: ServingScopeService(h.db.uow).plan(
                    h.operator, PROJECT, scope_id, values, f"v2-race-{index}"
                )
            )
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(create, range(2)))
    assert sum(isinstance(item, dict) for item in result) == 1
    assert "ServingScopeExists" in result
    assert len(query(h, "SELECT id FROM control.user_serving_scopes WHERE id=%s", (scope_id,))) == 1
    new_id = uuid4()
    path = f"/api/v1/projects/{PROJECT}/serving-scopes/{new_id}/plan"
    headers = {"Authorization": "Bearer " + h.operator, "Idempotency-Key": "v2-public"}
    first = h.client.put(path, json=values, headers=headers)
    assert first.status_code in {200, 201}
    second = h.client.put(path, json=values, headers=headers)
    assert second.status_code == first.status_code and second.json() == first.json()
    assert first.json()["pod_defaults"] == DEFAULTS
