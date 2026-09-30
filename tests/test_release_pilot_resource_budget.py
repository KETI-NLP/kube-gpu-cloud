import copy

import pytest
from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform_evidence import digest
from test_user_lws_compiler import example

from scripts.preflight_release_pilot_resource_budget import assess, quantity


def fixture():
    from gpu_platform.adapters.user_lws import compile_user_group
    from test_workload_compiler import NOW

    group, draft, policy, binding = example()
    draft = copy.deepcopy(draft)
    draft["spec"]["resources"].update(gpu_per_node=0, gpu_class=None)
    binding.update(gpu_class=None, gpu_resource=None)
    from gpu_platform_contracts.planning import plan_workload

    binding["revision_sha256"] = plan_workload(draft["spec"], policy, now=NOW)["revision_sha256"]
    manifest = compile_user_group(group, draft, policy, binding, now=NOW)
    hard = {
        "requests.cpu": "32",
        "limits.cpu": "32",
        "requests.memory": "64Gi",
        "limits.memory": "64Gi",
        "requests.ephemeral-storage": "2Gi",
        "limits.ephemeral-storage": "2Gi",
        "requests.nvidia.com/gpu": "2",
        "pods": "12",
        "count/leaderworkersets.leaderworkerset.x-k8s.io": "2",
    }
    quota = {"spec": {"hard": hard}, "status": {"used": dict.fromkeys(hard, "0")}}
    defaults = {"ephemeral-storage": "128Mi", "nvidia.com/gpu": "0"}
    limits = {
        "spec": {
            "limits": [
                {
                    "type": "Container",
                    "default": defaults,
                    "defaultRequest": dict(defaults),
                    "max": {"ephemeral-storage": "2Gi", "nvidia.com/gpu": "2"},
                }
            ]
        }
    }
    return draft, manifest, quota, limits


def test_two_rank_bounded_defaults_fit_but_grant_no_authority():
    args = fixture()
    before = copy.deepcopy(args)
    result = assess(*args)
    assert args == before
    assert result["two_rank_budget_fits"] and result["aggregate"][
        "requests.ephemeral-storage"
    ] == str(256 * 1024**2)
    assert result["snapshot_is_not_reservation"]
    assert not any(
        result[k]
        for k in (
            "admission_authority",
            "allocation_or_fence_authority",
            "accounting_or_credit_authority",
            "cluster_mutation_performed",
        )
    )


@pytest.mark.parametrize(
    "fault",
    [
        "whole-budget-default",
        "used-quota",
        "gpu-default",
        "container-max",
        "minimum",
        "requests-above-limits",
    ],
)
def test_actual_default_and_shared_budget_fail_before_reservation(fault):
    draft, manifest, quota, limits = fixture()
    rule = limits["spec"]["limits"][0]
    if fault == "whole-budget-default":
        rule["default"]["ephemeral-storage"] = rule["defaultRequest"]["ephemeral-storage"] = "2Gi"
    elif fault == "used-quota":
        quota["status"]["used"]["requests.ephemeral-storage"] = "2Gi"
    elif fault == "gpu-default":
        rule["default"]["nvidia.com/gpu"] = rule["defaultRequest"]["nvidia.com/gpu"] = "2"
    elif fault == "container-max":
        rule["max"]["ephemeral-storage"] = "64Mi"
    elif fault == "minimum":
        rule["min"] = {"ephemeral-storage": "256Mi"}
    else:
        rule["defaultRequest"]["ephemeral-storage"] = "256Mi"
    result = assess(draft, manifest, quota, limits)
    assert not result["two_rank_budget_fits"] and result["reasons"]
    if fault == "gpu-default":
        assert "UnexpectedExtendedResourceDefault:nvidia.com/gpu" in result["reasons"]


@pytest.mark.parametrize(
    "fault", ["tamper", "unknown-usage", "unbounded", "extra-container", "intent"]
)
def test_incomplete_or_changed_snapshot_is_not_accepted(fault):
    draft, manifest, quota, limits = fixture()
    if fault == "tamper":
        manifest["spec"]["replicas"] = 2
    elif fault == "unknown-usage":
        quota["status"]["used"].pop("requests.cpu")
    elif fault == "unbounded":
        for field in ("default", "defaultRequest"):
            limits["spec"]["limits"][0][field].pop("ephemeral-storage")
    elif fault == "extra-container":
        manifest["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"]["containers"].append({})
    else:
        draft["spec"]["resources"]["cpu_millicores_per_node"] += 1
    if fault != "tamper":
        manifest["metadata"]["annotations"].pop(DIGEST)
        manifest["metadata"]["annotations"][DIGEST] = digest(manifest)
    with pytest.raises(ValueError):
        assess(draft, manifest, quota, limits)


@pytest.mark.parametrize("value", ["-1", "NaN", "1e999", "1e-999", "1'Gi", "9" * 65])
def test_quantity_parser_is_nonnegative_finite_bounded(value):
    with pytest.raises(ValueError):
        quantity(value)


def test_request_omitted_by_template_and_default_request_inherits_limit():
    args = fixture()
    args[3]["spec"]["limits"][0].pop("defaultRequest")
    result = assess(*args)
    assert result["two_rank_budget_fits"]
    assert (
        result["aggregate"]["requests.ephemeral-storage"]
        == result["aggregate"]["limits.ephemeral-storage"]
    )


def test_valid_quantity_suffix_and_exponent_are_distinct():
    assert quantity("1E") == 10**18
    assert quantity("1e3") == quantity("1k") == 1000
    assert quantity("250m") == quantity("0.25")


@pytest.mark.parametrize(
    "fault", [None, "uid", "used-drift", "owner", "descriptor", "scope-expired", "subject"]
)
def test_live_read_only_preflight_checks_owner_and_two_current_snapshots(
    tmp_path, monkeypatch, fault
):
    from datetime import UTC, datetime, timedelta
    from types import SimpleNamespace
    from uuid import uuid4

    from gpu_platform.domain.serving_scopes import OWNER, plan_digest, render
    from test_serving_scope_provisioning import request

    from scripts import preflight_release_pilot_resource_budget as module
    from scripts.run_release_pilot_scope_operator import _write_new

    draft, manifest, _, _ = fixture()
    scope_id, project, owner, cluster = uuid4(), uuid4(), uuid4(), uuid4()
    inp = request()
    inp.update(
        cluster_uid=str(cluster), expires_at=(datetime.now(UTC) + timedelta(minutes=5)).isoformat()
    )
    inp["resources"].update(
        cpu_millicores=32000, memory_bytes=64 * 1024**3, ephemeral_storage_bytes=2 * 1024**3
    )
    plan, bodies = render(scope_id, project, owner, inp)
    objects = []
    current = {module.CLUSTER_PATH: {"metadata": {"uid": str(cluster)}}}
    for entry in bodies:
        uid = str(uuid4())
        objects.append(
            {
                **{k: v for k, v in entry.items() if k != "desired_body"},
                "state": "Ready",
                "create_attempts": 1,
                "observed_uid": uid,
                "uncertain_reason": None,
                "error_code": None,
            }
        )
        body = copy.deepcopy(entry["desired_body"])
        body["metadata"].update(uid=uid, resourceVersion="42")
        if entry["logical_key"] == "resource-quota":
            body["status"] = {"used": dict.fromkeys(body["spec"]["hard"], "0")}
        if entry["logical_key"] == "limit-range":
            body["spec"]["limits"][0].update(
                default={"ephemeral-storage": "128Mi", "nvidia.com/gpu": "0"},
                defaultRequest={"ephemeral-storage": "128Mi", "nvidia.com/gpu": "0"},
            )
        current[entry["object_path"]] = body
    descriptor = {
        "scope_id": str(scope_id),
        "project_id": str(project),
        "cluster_uid": str(cluster),
        "plan_sha256": plan_digest(plan, bodies),
        "ownership_token": str(owner),
    }
    scope = {
        "scope_id": str(scope_id),
        "tenant_id": str(uuid4()),
        "project_id": str(project),
        "revision": 3,
        "state": "Ready",
        "plan_sha256": descriptor["plan_sha256"],
        "cluster_uid": str(cluster),
        "namespace": plan["namespace"],
        "queue": plan["queue"],
        "service_account": plan["service_account"],
        "executor_service_account": plan["executor_service_account"],
        "approved_by": str(uuid4()),
        "approver_revision": 1,
        "expires_at": inp["expires_at"],
        "resources": plan["resources"],
        "network": plan["network"],
        "secret_references": [],
        "cleanup": plan["cleanup"],
        "objects": objects,
    }
    manifest["metadata"]["namespace"] = plan["namespace"]
    manifest["metadata"]["annotations"].pop(DIGEST)
    manifest["metadata"]["annotations"][DIGEST] = digest(manifest)
    if fault == "descriptor":
        descriptor["ownership_token"] = str(uuid4())
    if fault == "scope-expired":
        scope["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    args = SimpleNamespace(
        kubeconfig="private-kubeconfig",
        expected_subject="owner",
        scope_view=tmp_path / "scope.json",
        scope_input=tmp_path / "input.json",
        scope_descriptor=tmp_path / "descriptor.json",
        draft=tmp_path / "draft.json",
        manifest=tmp_path / "manifest.json",
        output=tmp_path / "result.json",
    )
    for path, value in (
        (args.scope_view, scope),
        (args.scope_input, inp),
        (args.draft, draft),
        (args.manifest, manifest),
    ):
        _write_new(path, value)
    monkeypatch.setattr(module, "_plan", lambda _: descriptor)
    calls = []

    class API:
        kubeconfig_fd = 42

        def __init__(self, *args):
            pass

        def request(self, method, path, body=None):
            assert method == "GET" and body is None
            calls.append(path)
            obj = copy.deepcopy(current[path])
            if obj.get("kind") == "ResourceQuota":
                if fault == "uid":
                    obj["metadata"]["uid"] = str(uuid4())
                if fault == "owner":
                    obj["metadata"]["annotations"][OWNER] = str(uuid4())
                if fault == "used-drift" and calls.count(path) == 2:
                    obj["status"]["used"]["pods"] = "1"
            return 200, obj

        def close(self):
            pass

    monkeypatch.setattr(module, "KubectlProxyAPI", API)

    def whoami(*args):
        if fault == "subject":
            raise ValueError("ScopeOperatorSubjectChanged")

    monkeypatch.setattr(module, "_whoami", whoami)
    if fault:
        with pytest.raises(ValueError):
            module.run(args)
        assert not args.output.exists()
    else:
        result = module.run(args)
        assert result["two_rank_budget_fits"] and result["current_two_round_pins"]
        assert len(calls) == 8 and args.output.exists()
