"""Read-only two-rank scope budget diagnostic, never reservation/release authority."""

from __future__ import annotations

import argparse
import copy
import json
from datetime import UTC, datetime

from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform.domain.serving_resource_budget import assess_pods
from gpu_platform.domain.serving_resource_budget import quantity as quantity
from gpu_platform.domain.serving_scopes import (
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


def assess(draft, manifest, quota, limit_range):
    """Validate immutable compilation, then use the shared product budget calculator."""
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
    pods = [
        body["spec"]["leaderWorkerTemplate"][role]["spec"]
        for role in ("leaderTemplate", "workerTemplate")
    ]
    return {"contract": CONTRACT, **assess_pods(d.spec.resources, pods, quota, limit_range)}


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
    _check(scope.pod_defaults == plan.get("pod_defaults"), "ResourceBudgetScopePlanChanged")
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
