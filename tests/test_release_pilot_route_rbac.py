import copy
import json
import stat
from argparse import Namespace

import pytest

from scripts.render_release_pilot_route_rbac import render


def args(tmp_path):
    return Namespace(
        output_directory=str(tmp_path / "rbac"),
        cluster_uid="6ed4093c-ef08-4bab-947c-d60283ac91d1",
        product_namespace="gpu-platform-pilot-release-v0235",
        product_namespace_uid="d663cd00-d4c0-4dec-8502-311aeafd33e9",
        route_service_account="gpu-platform-route",
        route_service_account_uid="76fcb6a9-43b2-49e8-a4e4-1d9e0d143d28",
        execution_namespace="gpu-platform-route-probe-v0237",
        execution_namespace_uid="33cac7c4-f665-46e7-9c52-77aab28f4dd7",
        queue="gp-serve-route-probe-v0237",
        node=[
            "workstation1=cc37d04e-4cc6-4613-b278-7b1f5ee6bea2",
            "spark-6bd6=3b7cf6ae-2634-45f6-9296-55f72f24035e",
        ],
        dns_service="kube-system/rke2-coredns-rke2-coredns=2fd15e62-c9f2-45f3-af35-c25a7fc25dfb",
        controller=[
            "lws-system/lws-controller-manager=1fcaea6e-988b-4ce1-9f6f-0211e3120a56",
            "volcano-system/volcano-admission=7a78ccda-08c3-4371-8a3c-4f4fcb65fac0",
            "volcano-system/volcano-controllers=f3e74108-0775-4221-8e39-c60282726ea4",
            "volcano-system/volcano-scheduler=f3616a92-eaa4-4251-8807-865978237067",
        ],
        webhook=[
            "lws-mutating-webhook-configuration=d42acd49-54e1-48a9-9963-9f38d0374786",
            "lws-validating-webhook-configuration=444a9bc2-f63a-48be-a57d-d965ca212758",
        ],
    )


def test_exact_route_scope_has_no_secret_exec_or_control_plane_write(tmp_path):
    result = render(args(tmp_path))
    root = tmp_path / "rbac"
    assert stat.S_IMODE(root.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in root.iterdir())
    document = json.loads((root / "route-rbac.json").read_text())
    assert [item["kind"] for item in document["items"]] == [
        "Role",
        "RoleBinding",
        "Role",
        "RoleBinding",
        "Role",
        "RoleBinding",
        "Role",
        "RoleBinding",
        "ClusterRole",
        "ClusterRoleBinding",
    ]
    binding_document = json.loads((root / "route-bindings.json").read_text())
    assert len(binding_document["items"]) == 5
    assert all(item["kind"].endswith("RoleBinding") for item in binding_document["items"])
    assert result["binding_manifest_sha256"]
    role = document["items"][0]
    assert role["metadata"]["namespace"] == "gpu-platform-route-probe-v0237"
    all_resources = {resource for rule in role["rules"] for resource in rule["resources"]}
    assert "secrets" not in all_resources
    assert "pods/exec" not in all_resources
    assert result["secret_read"] is False
    assert result["pod_exec"] is False
    assert result["namespace_or_rbac_write"] is False
    assert result["actual_apply_performed"] is False


def test_bindings_use_only_exact_cross_namespace_route_subject(tmp_path):
    render(args(tmp_path))
    items = json.loads((tmp_path / "rbac" / "route-rbac.json").read_text())["items"]
    bindings = [item for item in items if item["kind"].endswith("RoleBinding")]
    subject = {
        "kind": "ServiceAccount",
        "name": "gpu-platform-route",
        "namespace": "gpu-platform-pilot-release-v0235",
    }
    assert bindings and all(item["subjects"] == [subject] for item in bindings)
    cluster_role = next(item for item in items if item["kind"] == "ClusterRole")
    assert all(rule["verbs"] == ["get"] for rule in cluster_role["rules"])
    assert all("*" not in rule["resources"] for rule in cluster_role["rules"])


def test_rejects_bad_pin_before_output(tmp_path):
    values = args(tmp_path)
    values.node = ["workstation1=not-a-uuid"]
    with pytest.raises(ValueError):
        render(values)
    assert not (tmp_path / "rbac").exists()


def test_rejects_incomplete_controller_set_before_output(tmp_path):
    values = args(tmp_path)
    values.controller = values.controller[:2]
    with pytest.raises(ValueError, match="complete dependency pins required"):
        render(values)
    assert not (tmp_path / "rbac").exists()


def test_named_resource_budget_reads_are_opt_in_and_legacy_manifest_is_unchanged(tmp_path):
    legacy_args = args(tmp_path)
    legacy = render(legacy_args)
    original = json.loads((tmp_path / "rbac/route-rbac.json").read_text())
    explicit = copy.deepcopy(legacy_args)
    explicit.output_directory = str(tmp_path / "explicit-false")
    explicit.resource_budget_reads = False
    same = render(explicit)
    assert same == legacy
    fresh = copy.deepcopy(legacy_args)
    fresh.output_directory = str(tmp_path / "budget")
    fresh.resource_budget_reads = True
    result = render(fresh)
    body = json.loads((tmp_path / "budget/route-rbac.json").read_text())
    added = body["items"][0]["rules"].pop()
    assert added == {
        "apiGroups": [""],
        "resources": ["resourcequotas", "limitranges"],
        "resourceNames": ["user-serving"],
        "verbs": ["get"],
    }
    # Shared dependency reads must coexist with a retained Unknown scope's legacy RBAC.
    for item in body["items"]:
        for field in (item["metadata"], item.get("roleRef", {})):
            for prefix in ("gpu-platform-route-dns-read", "gpu-platform-route-controller-read"):
                if field.get("name", "").startswith(prefix + "-"):
                    assert len(field["name"]) == len(prefix) + 13
                    field["name"] = prefix
    assert body == original
    assert result["resource_budget_reads"] is True
    assert result["binding_manifest_sha256"] != legacy["binding_manifest_sha256"]
    assert result["secret_read"] is result["namespace_or_rbac_write"] is False


def test_budget_route_scopes_have_disjoint_dependency_rbac_names(tmp_path):
    first = args(tmp_path)
    first.resource_budget_reads = True
    a = render(first)
    second = copy.deepcopy(first)
    second.output_directory = str(tmp_path / "second-scope")
    second.execution_namespace = "gpu-platform-p-fresh-scope"
    second.execution_namespace_uid = "00000000-0000-0000-0000-000000000099"
    b = render(second)

    def shared_objects(receipt):
        return {
            (item["kind"], item["namespace"], item["name"])
            for item in receipt["objects"]
            if item["namespace"] != receipt["execution_namespace"]
        }

    assert shared_objects(a).isdisjoint(shared_objects(b))
    assert len(a["objects"]) == len(b["objects"]) == 10
