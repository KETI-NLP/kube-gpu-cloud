"""Local safety contracts for the explicitly invoked live acceptance tool."""

import importlib
from pathlib import Path

import pytest


@pytest.fixture
def harness(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("validate_gateway_live")


def test_scope_permissions_and_cpu_budget_are_bounded(harness):
    scope = importlib.import_module("gateway_live_scope")
    namespace, tag = "gpu-platform-dev-p-access-test", "testing"
    manifests = scope.scope_manifests(namespace, tag)
    assert len(manifests) == 15
    for path, body in manifests:
        assert "*" not in str(body)
        if body["kind"] not in {"Namespace", "ClusterRole", "ClusterRoleBinding"}:
            assert "/namespaces/" + namespace + "/" in path
        if body["kind"] == "ClusterRole":
            assert all(
                rule.get("resourceNames") or rule["resources"] == ["selfsubjectreviews"]
                for rule in body["rules"]
            )
    quota = next(b for _, b in manifests if b["kind"] == "ResourceQuota")["spec"]["hard"]
    assert quota["requests.cpu"] == "500m" and quota["requests.memory"] == "512Mi"
    assert quota["requests.nvidia.com/gpu"] == "0" and quota["pods"] == "2"
    reader = next(
        b for _, b in manifests if b["kind"] == "Role" and b["metadata"]["name"] == "access-reader"
    )
    assert all(rule["verbs"] == ["get", "list"] for rule in reader["rules"])


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"metadata": {"uid": "other"}}],
        [{"metadata": {"uid": "allowed"}}, {"metadata": {"uid": "other"}}],
        [{"metadata": {"uid": "allowed"}, "spec": {"credential": "hidden"}}],
    ],
)
def test_isolation_acceptance_rejects_empty_other_extra_or_private_objects(harness, items):
    with pytest.raises(ValueError):
        harness.isolated_reply({"items": items}, "allowed")


def test_failed_journey_preserves_new_database_evidence_and_erases_credentials(harness, tmp_path):
    from types import SimpleNamespace

    scope = SimpleNamespace(here=tmp_path, namespace="gpu-platform-dev-p-test")
    journey = harness.Journey(scope)
    journey.pg.data.mkdir(parents=True)
    marker = journey.pg.data / "evidence"
    marker.write_text("unsettled")
    for name in ("alice.token", "bob.token", "operator.token", "gateway.key", "cluster.key"):
        (tmp_path / name).write_text("private")
    journey.close()
    assert marker.read_text() == "unsettled"
    assert journey.record["failure_database_retained_stopped"]
    assert not list(tmp_path.glob("*.token")) and not list(tmp_path.glob("*.key"))


def test_cleanup_retries_version_conflict_and_preserves_foreign_finalizer(harness):
    import httpx

    scope_module = importlib.import_module("gateway_live_scope")
    scope = object.__new__(scope_module.Scope)
    patches = []

    def handle(request):
        import json

        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "metadata": {
                        "uid": "owned",
                        "resourceVersion": str(len(patches) + 1),
                        "finalizers": ["foreign", "gpu-platform.dev/terminal-evidence"],
                    }
                },
            )
        patches.append(json.loads(request.content))
        return httpx.Response(409 if len(patches) == 1 else 200, json={})

    with httpx.Client(base_url="https://test/", transport=httpx.MockTransport(handle)) as client:
        scope.admin = client
        scope.release_finalizer("/pods/owned", "owned")
    assert len(patches) == 2
    assert patches[0][0]["value"] == patches[1][0]["value"] == "owned"
    assert patches[0][1]["value"] == "1" and patches[1][1]["value"] == "2"
    assert patches[1][2]["value"] == ["foreign"]


def test_replacement_from_real_list_item_is_suspended_and_has_explicit_job_type(harness):
    scope_module = importlib.import_module("gateway_live_scope")
    scope = object.__new__(scope_module.Scope)
    scope.namespace = "test"
    scope.record = {}
    scope.save = lambda: None
    original = {
        "metadata": {"name": "original", "uid": "old"},
        "spec": {
            "selector": {"uid": "old"},
            "manualSelector": False,
            "template": {"metadata": {"labels": {"uid": "old"}}, "spec": {"containers": []}},
        },
    }

    def create(method, path, body):
        assert method == "POST" and path == "/apis/batch/v1/namespaces/test/jobs"
        assert body["apiVersion"] == "batch/v1" and body["kind"] == "Job"
        assert body["spec"]["suspend"] is True
        assert "selector" not in body["spec"] and "manualSelector" not in body["spec"]
        assert body["spec"]["template"]["metadata"] == {}
        assert body["metadata"] == {"name": "original", "namespace": "test"}
        return {"metadata": {"name": "original", "uid": "new"}}

    scope.call = create
    assert scope.replace_job(original)["metadata"]["uid"] == "new"
    assert original["spec"]["selector"] == {"uid": "old"}
