"""Named infrastructure GET policy/lifecycle TEST; no actual GPU authority."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_member_access as member_fixture
from test_quota_accounting import query
from test_scope_worker_access import scope_snapshot

from scripts import cleanup_release_pilot_route_rbac as route
from scripts import render_release_pilot_route_rbac as renderer
from scripts import serving_catalog_scope_access as access

member_env = member_fixture.env
catalog_env = member_fixture.catalog_env
ready = member_fixture.ready


def values(tmp_path):
    ns_uid = str(uuid4())
    return SimpleNamespace(
        output_directory=str(tmp_path / "render"),
        cluster_uid=str(uuid4()),
        product_namespace="project-execution",
        product_namespace_uid=ns_uid,
        execution_namespace="project-execution",
        execution_namespace_uid=ns_uid,
        route_service_account="agent-execution",
        route_service_account_uid=str(uuid4()),
        queue="project-queue",
        member_graph_only=True,
        runtime_class=None,
        infrastructure_namespace="gpu-operator=" + str(uuid4()),
        infrastructure_pod=[
            "gpu-operator/device-plugin-a=" + str(uuid4()),
            "gpu-operator/metrics-a=" + str(uuid4()),
        ],
        infrastructure_daemonset=[
            "gpu-operator/device-plugin=" + str(uuid4()),
            "gpu-operator/metrics=" + str(uuid4()),
        ],
    )


def test_named_GET_render_and_independent_reconstruction_no_runtime_or_secret_grant(tmp_path):
    args = values(tmp_path)
    result = renderer.render(args)
    receipt, objects = route._rendered(Path(args.output_directory))
    assert result["infrastructure_get_only"] and result["member_graph_only"]
    assert result["runtime_class_get_only"] is False
    assert len(objects) == 4 and len(access.dependency_pins(receipt)) == 5
    assert {obj["kind"] for obj in objects} == {
        "Role",
        "RoleBinding",
        "ClusterRole",
        "ClusterRoleBinding",
    }
    rules = [rule for obj in objects for rule in obj.get("rules", [])]
    assert {rule["resources"][0] for rule in rules} == {"pods", "daemonsets", "namespaces"}
    assert all(rule["verbs"] == ["get"] and rule["resourceNames"] for rule in rules)
    assert not any("*" in json.dumps(rule) for rule in rules)
    assert all(
        obj["subjects"]
        == [dict(kind="ServiceAccount", name="agent-execution", namespace=args.execution_namespace)]
        for obj in objects
        if "subjects" in obj
    )
    assert objects[0]["metadata"]["namespace"] == "gpu-operator"
    assert all(
        not receipt[key]
        for key in ("secret_read", "pod_exec", "pod_create_delete", "namespace_or_rbac_write")
    )


def test_infrastructure_pin_order_is_canonical_and_new_UID_cannot_reuse_old_role(tmp_path):
    args = values(tmp_path)
    original = renderer.render(args)
    first = route._read(Path(args.output_directory) / "route-rbac.json")
    args.output_directory = str(tmp_path / "reordered")
    args.infrastructure_pod.reverse()
    args.infrastructure_daemonset.reverse()
    assert renderer.render(args)["manifest_sha256"] == original["manifest_sha256"]
    args.output_directory = str(tmp_path / "changed")
    args.infrastructure_pod[0] = args.infrastructure_pod[0].split("=")[0] + "=" + str(uuid4())
    renderer.render(args)
    changed = route._read(Path(args.output_directory) / "route-rbac.json")
    assert first["items"][0]["metadata"]["name"] != changed["items"][0]["metadata"]["name"]


@pytest.mark.parametrize(
    "bad",
    [
        "subject",
        "namespace_uid",
        "mode",
        "runtime",
        "budget",
        "node",
        "namespace_missing",
        "empty",
        "foreign_namespace",
        "duplicate",
        "wildcard",
    ],
)
def test_infrastructure_rejects_mixed_or_unbounded_privileges_before_output(tmp_path, bad):
    args = values(tmp_path)
    if bad == "subject":
        args.route_service_account = "workload"
    elif bad == "namespace_uid":
        args.product_namespace_uid = str(uuid4())
    elif bad == "mode":
        args.member_graph_only = False
    elif bad == "runtime":
        args.runtime_class = "gpu-platform-scoped=" + str(uuid4())
    elif bad == "budget":
        args.resource_budget_reads = True
    elif bad == "node":
        args.node = ["node=" + str(uuid4())]
    elif bad == "namespace_missing":
        args.infrastructure_namespace = None
    elif bad == "empty":
        args.infrastructure_pod = []
    elif bad == "foreign_namespace":
        args.infrastructure_pod[0] = "foreign/pod=" + str(uuid4())
    elif bad == "duplicate":
        args.infrastructure_pod.append(
            args.infrastructure_pod[0].split("=")[0] + "=" + str(uuid4())
        )
    else:
        args.infrastructure_pod[0] = "gpu-operator/*=" + str(uuid4())
    with pytest.raises((ValueError, TypeError)):
        renderer.render(args)
    assert not Path(args.output_directory).exists()


@pytest.fixture
def env(member_env):
    e = member_env
    args = copy.deepcopy(e.render_values)
    args.runtime_class = None
    args.output_directory = str(e.args.directory.parent / "infra-render")
    args.infrastructure_namespace = "gpu-operator=" + str(uuid4())
    args.infrastructure_pod = ["gpu-operator/plugin=" + str(uuid4())]
    args.infrastructure_daemonset = ["gpu-operator/plugin=" + str(uuid4())]
    e.target = renderer.render(args)
    e.args.route_directory = Path(args.output_directory)
    e.args.directory = e.args.directory.parent / "infra-install"
    for pin in access.dependency_pins(e.target):
        e.runtime.objects[pin["path"]] = {"metadata": {"uid": pin["uid"]}}
    return e


def test_infrastructure_uses_existing_owner_journal_and_exact_replay_without_accounting(h, env):
    before = scope_snapshot(h, env.ready)
    assert access.prepare(env.args)["cluster_mutation_performed"] is False
    plan = access.read_plan(env.args.directory)
    assert plan["consumers"] == [] and len(plan["dependencies"]) == 3
    assert access.execute(env.args)["POST"] == 4
    before_files = {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert access.execute(env.args)["POST"] == 0
    assert before_files == {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert scope_snapshot(h, env.ready) == before


@pytest.mark.parametrize("kind", ["namespace", "pod", "daemonset", "SA"])
def test_replaced_dependency_or_executor_denies_before_any_grant(h, env, kind):
    access.prepare(env.args)
    plan = access.read_plan(env.args.directory)
    if kind == "SA":
        path = f"/api/v1/namespaces/{plan['core']['namespace']}/serviceaccounts/agent-execution"
    else:
        path = plan["dependencies"][["namespace", "pod", "daemonset"].index(kind)]["path"]
    env.runtime.objects[path]["metadata"]["uid"] = str(uuid4())
    before = copy.deepcopy(env.runtime.objects)
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert env.runtime.objects == before


def test_infrastructure_response_loss_reopens_original_intent_without_duplicate_grant(env):
    access.prepare(env.args)
    plan = access.read_plan(env.args.directory)
    env.runtime.lose_create = {env.runtime.post_number + 1}
    with pytest.raises(TimeoutError):
        access.execute(env.args)
    assert access.execute(env.args)["POST"] == 3
    assert access.execute(env.args)["POST"] == 0
    del env.runtime.objects[route._path(plan["objects"][0])]
    before = len(env.runtime.calls)
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert not any(call[0] == "POST" for call in env.runtime.calls[before:])


def test_infrastructure_revoke_after_approval_loss_uses_original_UID_not_current_scope(h, env):
    access.prepare(env.args)
    access.execute(env.args)
    query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    assert access.revoke(env.args)["DELETE"] == 4
    assert access.revoke(env.args)["DELETE"] == 0
    with pytest.raises(ValueError):
        access.execute(env.args)


def test_infrastructure_concurrent_install_reuses_original_lock_and_no_duplicate_POST(env):
    access.prepare(env.args)
    before = env.runtime.post_number

    def run(_):
        try:
            return access.execute(env.args)
        except BlockingIOError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, range(2)))
    assert any(result and result["POST"] == 4 for result in results)
    assert env.runtime.post_number == before + 4
