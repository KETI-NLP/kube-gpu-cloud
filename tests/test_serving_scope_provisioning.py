"""Durable local scope provisioning without touching a Kubernetes cluster."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
import pytest
import typer
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.service import Service
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import binding as execution_binding
from gpu_platform.domain.serving_scopes import projected, render
from gpu_platform.transport.api import create_app
from gpu_platform_cli.serving import register_serving_cli
from gpu_platform_client.client import Client
from test_quota_accounting import query
from typer.testing import CliRunner


def request(**overrides):
    value = {
        "contract": "user-serving-scope-plan-v1",
        "cluster_uid": str(uuid4()),
        "resources": {
            "cpu_millicores": 8000,
            "memory_bytes": 16 * 1024**3,
            "gpu": 2,
            "ephemeral_storage_bytes": 8 * 1024**3,
            "pods": 12,
            "groups": 2,
        },
        "gateway_namespace": "gpu-platform-gateway",
        "engine_port": 8080,
        "node_names": ["worker-a", "worker-b"],
        "secret_names": ["model-access"],
        "persistent_volume_claim_names": ["model-cache"],
        "persistent_volume_names": ["model-cache-pv"],
        "expires_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        "reason": "bounded team serving scope",
    }
    value.update(overrides)
    return value


def plan(h, scope_id=None, values=None, key="plan"):
    scope_id = scope_id or uuid4()
    result = ServingScopeService(h.db.uow).plan(
        h.operator, PROJECT, scope_id, values or request(), key
    )
    return scope_id, result


class FakeKubernetes:
    def __init__(self, cluster_uid):
        self.cluster_uid = str(cluster_uid)
        self.objects = {
            "/apis/apps/v1/namespaces/controllers/deployments/lws-controller": {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {"name": "lws-controller", "uid": str(uuid4())},
            },
            "/apis/admissionregistration.k8s.io/v1/mutatingwebhookconfigurations/lws": {
                "apiVersion": "admissionregistration.k8s.io/v1",
                "kind": "MutatingWebhookConfiguration",
                "metadata": {"name": "lws", "uid": str(uuid4())},
            },
        }
        self.calls = []
        self.post_number = 0
        self.reject_post = None
        self.lose_create = set()
        self.lose_delete = set()

    def assert_cluster(self, scope):
        assert str(scope["cluster_uid"]) == self.cluster_uid

    def post(self, path, body):
        self.post_number += 1
        self.calls.append(("POST", path))
        target = path + "/" + body["metadata"]["name"]
        if self.reject_post == self.post_number:
            return 403, {}
        if target in self.objects:
            return 409, {}
        value = copy.deepcopy(body)
        value["metadata"]["uid"] = str(uuid4())
        value["metadata"]["resourceVersion"] = str(self.post_number)
        self.objects[target] = value
        if self.post_number in self.lose_create:
            raise TimeoutError("response lost after create")
        return 201, copy.deepcopy(value)

    def get(self, path):
        self.calls.append(("GET", path))
        value = self.objects.get(path)
        return (404, {}) if value is None else (200, copy.deepcopy(value))

    def delete(self, path, uid):
        self.calls.append(("DELETE", path, str(uid)))
        value = self.objects.get(path)
        if value is None:
            return 404, {}
        if value["metadata"]["uid"] != str(uid):
            return 409, {}
        del self.objects[path]
        if path in self.lose_delete:
            raise TimeoutError("response lost after delete")
        return 200, {}


class UnavailableKubernetes(FakeKubernetes):
    def assert_cluster(self, scope):
        raise TimeoutError("cluster identity lookup unavailable")


def apply(h, scope_id, revision, key="apply"):
    return ServingScopeService(h.db.uow).action(
        h.operator, PROJECT, scope_id, revision, key, "Apply", "apply reviewed plan"
    )


def change(h, scope_id, revision, action, key=None):
    return ServingScopeService(h.db.uow).action(
        h.operator,
        PROJECT,
        scope_id,
        revision,
        key or action.lower(),
        action,
        action.lower() + " scope",
    )


def drain(worker, limit=100):
    turns = 0
    while turns < limit and worker.once():
        turns += 1
    assert turns < limit
    return turns


def test_current_operator_installs_rejected_scope_and_shared_worker_reconciles(
    h, monkeypatch, tmp_path
):
    from functools import partial
    from types import SimpleNamespace

    from scripts import install_approved_serving_scope as installer

    sid, view = plan(h)
    manager = ServingScopeService(h.db.uow)
    runtime = FakeKubernetes(view["cluster_uid"])
    runtime.reject_post = 1
    worker = ServingScopeWorker(h.db.uow, runtime)
    apply(h, sid, view["revision"])
    drain(worker)
    failed = manager.get(h.operator, PROJECT, sid)
    assert failed["state"] == "Failed"
    with pytest.raises(Problem) as stale:
        manager.installation(h.operator, PROJECT, sid, view["revision"])
    assert stale.value.code == "RevisionMismatch"
    handoff = manager.installation(h.operator, PROJECT, sid, failed["revision"])
    assert handoff["plan_sha256"] == failed["plan_sha256"]
    runtime.objects["/api/v1/namespaces/kube-system"] = {"metadata": {"uid": runtime.cluster_uid}}
    central = SimpleNamespace(
        serving_scope=partial(manager.get, h.operator),
        serving_scope_installation=partial(manager.installation, h.operator),
    )

    class Proxy:
        def __init__(self, kubeconfig, subject, allowed):
            self.allowed = allowed

        def request(self, method, path, body=None):
            assert method in self.allowed[path]
            return runtime.get(path) if method == "GET" else runtime.post(path, body)

        def close(self):
            pass

    monkeypatch.setattr(installer, "KubectlProxyAPI", Proxy)
    runtime.lose_create.add(runtime.post_number + 2)
    args = (central, tmp_path / "kubeconfig", "operator", PROJECT, sid, failed["revision"])
    with pytest.raises(TimeoutError):
        installer.install(*args)
    observed = installer.install(*args)
    posted = runtime.post_number
    assert installer.install(*args) == observed and runtime.post_number == posted
    change(h, sid, failed["revision"], "Reconcile")
    drain(worker)
    ready = manager.get(h.operator, PROJECT, sid)
    assert ready["state"] == "Ready"
    assert {item["logical_key"]: item["observed_uid"] for item in ready["objects"]} == observed
    assert runtime.post_number == posted
    with pytest.raises(Problem) as error:
        manager.installation(h.operator, PROJECT, sid, ready["revision"])
    assert error.value.code == "ServingScopeNotInstallable"


def test_kubernetes_canonical_resource_quantities_preserve_owned_projection():
    scope_id, project_id, owner = uuid4(), uuid4(), uuid4()
    _, objects = render(scope_id, project_id, owner, request())
    for logical_key, replacements in {
        "resource-quota": {
            ("spec", "hard", "requests.cpu"): "8",
            ("spec", "hard", "limits.cpu"): "8e0",
            ("spec", "hard", "requests.memory"): "16Gi",
            ("spec", "hard", "limits.ephemeral-storage"): "8Gi",
        },
        "limit-range": {
            ("spec", "limits", 0, "max", "cpu"): "8",
            ("spec", "limits", 0, "max", "memory"): "16Gi",
        },
    }.items():
        desired = next(
            item["desired_body"] for item in objects if item["logical_key"] == logical_key
        )
        observed = copy.deepcopy(desired)
        for path, value in replacements.items():
            target = observed
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
        assert projected(desired, observed)
        target = observed
        drift_path = next(iter(replacements))
        for key in drift_path[:-1]:
            target = target[key]
        target[drift_path[-1]] = "9"
        assert not projected(desired, observed)


def test_network_policy_empty_rules_may_be_api_omitted_but_isolation_may_not():
    scope_id, project_id, owner = uuid4(), uuid4(), uuid4()
    _, objects = render(scope_id, project_id, owner, request())
    desired = next(
        item["desired_body"] for item in objects if item["logical_key"] == "default-deny"
    )
    observed = copy.deepcopy(desired)
    observed["spec"].pop("ingress")
    observed["spec"].pop("egress")
    assert projected(desired, observed)
    observed["spec"].pop("policyTypes")
    assert not projected(desired, observed)


def test_scope_planner_namespace_is_a_dedicated_user_lws_binding():
    tenant, project, pool, scope = uuid4(), uuid4(), uuid4(), uuid4()
    plan_body, _ = render(scope, project, uuid4(), request())
    value = {
        "tenant_id": str(tenant),
        "project_id": str(project),
        "pool_id": str(pool),
        "cluster_uid": plan_body["cluster_uid"],
        "namespace": plan_body["namespace"],
        "namespace_uid": str(uuid4()),
        "queue": plan_body["queue"],
        "queue_uid": str(uuid4()),
        "scope_id": str(scope),
        "ranks": [
            {"node_name": f"node-{index}", "node_uid": str(uuid4()), "architecture": arch}
            for index, arch in enumerate(("amd64", "arm64"))
        ],
    }
    deployment = {"tenant_id": tenant, "project_id": project, "pool_id": pool}
    assert execution_binding(value, deployment) == value
    value["namespace"] = "default"
    with pytest.raises(Problem, match="ServingBindingInvalid"):
        execution_binding(value, deployment)


def test_plan_is_deterministic_bounded_and_contains_no_user_secret_data(h):
    values = request()
    scope_id, value = plan(h, values=values)
    assert value["state"] == "Planned" and value["revision"] == 1
    assert value["namespace"].endswith(scope_id.hex[:12])
    assert value["queue"] == "gp-serve-" + scope_id.hex[:12]
    assert value["resources"]["gpu"] == 2
    assert value["cleanup"] == {
        "product_owned_only": True,
        "uid_preconditions": True,
        "user_pvc_pv_secret_deleted": False,
        "unknown_retained": True,
    }
    assert value["permissions"]["credential_issue"] is False
    assert value["permissions"]["webhook_or_controller_mutation"] is False
    assert value["service_account"] == "workload"
    assert value["executor_service_account"] == "agent-execution"
    assert value["permissions"]["workload_api_permissions"] == []
    assert len(value["objects"]) == 11
    assert all("desired_body" not in item for item in value["objects"])
    bodies = query(
        h,
        "SELECT desired_body FROM control.user_serving_scope_objects WHERE scope_id=%s",
        (scope_id,),
    )
    raw = json.dumps(bodies, default=str)
    assert "model-access" in raw and "token" not in raw and "secretKey" not in raw
    manifests = [row["desired_body"] for row in bodies]
    namespace = next(body for body in manifests if body["kind"] == "Namespace")
    assert namespace["metadata"]["labels"]["pod-security.kubernetes.io/enforce"] == "restricted"
    bindings = [body for body in manifests if body["kind"].endswith("RoleBinding")]
    assert bindings and all(
        binding["subjects"]
        == [
            {
                "kind": "ServiceAccount",
                "name": "agent-execution",
                "namespace": value["namespace"],
            }
        ]
        for binding in bindings
    )
    replay = ServingScopeService(h.db.uow).plan(h.operator, PROJECT, scope_id, values, "plan")
    assert replay == value
    assert not query(h, "SELECT * FROM control.ledger")


def test_apply_response_loss_reconciles_after_worker_restart(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    runtime.lose_create = {1, 6, 11}
    apply(h, scope_id, value["revision"])
    turns = 0
    while turns < 50:
        assert ServingScopeWorker(h.db.uow, runtime).once()
        turns += 1
        current = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
        if current["state"] == "Ready":
            break
    assert current["state"] == "Ready"
    assert all(item["state"] == "Ready" and item["observed_uid"] for item in current["objects"])
    assert len([call for call in runtime.calls if call[0] == "POST"]) == 11
    assert any(
        row["kind"] == "ObjectRecovered"
        for row in query(
            h, "SELECT kind FROM control.user_serving_scope_events WHERE scope_id=%s", (scope_id,)
        )
    )


def test_expired_worker_lease_reconciles_before_retrying_create(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    with h.db.uow() as u:
        command = u.serving_scopes.claim()
        first = u.serving_scopes.objects(scope_id)[0]
        u.serving_scopes.object_begin(command, first, "Applying")
        u.commit()
    query(
        h,
        "UPDATE control.user_serving_scope_commands SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s",
        (command["id"],),
    )
    restarted = ServingScopeWorker(h.db.uow, runtime)
    assert restarted.once()  # GET 404, then the command returns to Apply.
    assert runtime.calls == [("GET", first["object_path"])]
    late = copy.deepcopy(first["desired_body"])
    late["metadata"]["uid"] = str(uuid4())
    with pytest.raises(Problem, match="ServingScopeWorkerLeaseLost"):
        restarted._accept(command, first, late, recovered=False)
    assert (
        query(
            h,
            "SELECT observed_uid FROM control.user_serving_scope_objects WHERE scope_id=%s AND logical_key=%s",
            (scope_id, first["logical_key"]),
        )[0]["observed_uid"]
        is None
    )
    drain(restarted)
    ready = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert ready["state"] == "Ready"
    assert ready["objects"][0]["create_attempts"] == 2
    assert len([call for call in runtime.calls if call[0] == "POST"]) == 11


def test_reconcile_transport_failure_is_bounded_and_remains_unknown(h):
    scope_id, value = plan(h)
    runtime = UnavailableKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    assert drain(ServingScopeWorker(h.db.uow, runtime)) == 9
    current = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert current["state"] == "Unknown"
    command = query(
        h,
        "SELECT state,lease_epoch,uncertain_attempts FROM control.user_serving_scope_commands WHERE scope_id=%s",
        (scope_id,),
    )[0]
    assert command == {"state": "Failed", "lease_epoch": 9, "uncertain_attempts": 9}
    assert not runtime.calls


@pytest.mark.parametrize("failure_step", range(1, 12))
def test_each_create_failure_is_durable_and_only_uid_owned_partial_objects_delete(h, failure_step):
    scope_id, value = plan(h, key=f"plan-{failure_step}")
    runtime = FakeKubernetes(value["cluster_uid"])
    runtime.reject_post = failure_step
    apply(h, scope_id, value["revision"], key=f"apply-{failure_step}")
    drain(ServingScopeWorker(h.db.uow, runtime))
    failed = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert failed["state"] == "Failed"
    assert failed["objects"][failure_step - 1]["error_code"] == "CreateRejected"
    runtime.reject_post = None
    deleting = change(h, scope_id, failed["revision"], "Delete", key=f"delete-{failure_step}")
    drain(ServingScopeWorker(h.db.uow, runtime))
    absent = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert deleting["state"] == "Deleting" and absent["state"] == "Absent"
    assert not any(
        path
        for path in runtime.objects
        if path.startswith(("/api/v1/namespaces/gpu-platform-p-", "/apis/rbac.authorization"))
        or path.startswith("/apis/scheduling.volcano.sh/v1beta1/queues/gp-serve-")
    )


def test_name_collision_and_owner_graph_drift_are_not_adopted_or_deleted(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    first = query(
        h,
        "SELECT * FROM control.user_serving_scope_objects WHERE scope_id=%s ORDER BY ordinal",
        (scope_id,),
    )[0]
    foreign = copy.deepcopy(first["desired_body"])
    foreign["metadata"]["annotations"]["gpu-platform.dev/provisioning-owner"] = str(uuid4())
    foreign["metadata"]["uid"] = str(uuid4())
    runtime.objects[first["object_path"]] = foreign
    apply(h, scope_id, value["revision"])
    drain(ServingScopeWorker(h.db.uow, runtime))
    current = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert current["state"] == "Failed"
    assert current["objects"][0]["error_code"] == "ObjectOwnershipOrSpecChanged"
    assert first["object_path"] in runtime.objects

    scope_id2, value2 = plan(h, key="drift-plan")
    runtime2 = FakeKubernetes(value2["cluster_uid"])
    apply(h, scope_id2, value2["revision"], key="drift-apply")
    drain(ServingScopeWorker(h.db.uow, runtime2))
    ready = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id2)
    binding = next(item for item in ready["objects"] if item["kind"] == "RoleBinding")
    runtime2.objects[binding["object_path"]]["subjects"][0]["name"] = "foreign"
    change(h, scope_id2, ready["revision"], "Reconcile", key="drift-reconcile")
    drain(ServingScopeWorker(h.db.uow, runtime2))
    changed = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id2)
    assert changed["state"] == "Failed"
    assert (
        next(x for x in changed["objects"] if x["kind"] == "RoleBinding")["error_code"]
        == "ObjectOwnershipOrSpecChanged"
    )


def test_delete_response_loss_reconciles_and_external_controllers_are_unchanged(h):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    external = copy.deepcopy(runtime.objects)
    apply(h, scope_id, value["revision"])
    drain(ServingScopeWorker(h.db.uow, runtime))
    ready = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    runtime.lose_delete = {item["object_path"] for item in ready["objects"][::3]}
    change(h, scope_id, ready["revision"], "Delete")
    drain(ServingScopeWorker(h.db.uow, runtime))
    result = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert result["state"] == "Absent"
    assert all(item["state"] == "Absent" for item in result["objects"])
    assert all(runtime.objects[path] == body for path, body in external.items())
    deletes = [call for call in runtime.calls if call[0] == "DELETE"]
    assert len(deletes) == 11 and all(len(call[2]) == 36 for call in deletes)


def test_current_approver_and_expiry_stop_apply_before_next_external_effect(h, monkeypatch):
    from gpu_platform.adapters.postgres.credit_management import CreditManagement

    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    assert ServingScopeWorker(h.db.uow, runtime).once()
    query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    drain(ServingScopeWorker(h.db.uow, runtime))
    current = ServingScopeService(h.db.uow).get("test-operator-token", PROJECT, scope_id)
    assert current["state"] == "Failed" and len(runtime.objects) == 3

    # A separately planned scope cannot begin after its durable TTL has elapsed.
    query(h, "UPDATE control.principals SET revision=revision-1 WHERE policy_admin")
    scope_id2, value2 = plan(h, key="expiry-plan")
    apply(h, scope_id2, value2["revision"], key="expiry-apply")
    original = CreditManagement.now
    monkeypatch.setattr(CreditManagement, "now", lambda self: original(self) + timedelta(days=2))
    runtime2 = FakeKubernetes(value2["cluster_uid"])
    drain(ServingScopeWorker(h.db.uow, runtime2))
    expired = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id2)
    assert expired["state"] == "Failed" and not [c for c in runtime2.calls if c[0] == "POST"]


def expired_scope(h):
    scope_id, owner = uuid4(), uuid4()
    expired_request = request(expires_at=(datetime.now(UTC) - timedelta(seconds=1)).isoformat())
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.operator, exclusive=True)
        u.identity.require_admin(actor)
        plan_body, objects = render(scope_id, PROJECT, owner, expired_request)
        plan_sha = Service.digest(
            {
                "plan": plan_body,
                "objects": [
                    {"logical_key": item["logical_key"], "sha256": item["desired_sha256"]}
                    for item in objects
                ],
            }
        )
        u.serving_scopes.insert(
            actor,
            PROJECT,
            scope_id,
            plan_body,
            plan_sha,
            owner,
            datetime.fromisoformat(expired_request["expires_at"]),
            objects,
        )
        u.commit()
    return scope_id, expired_request


def test_expired_unapplied_plan_is_cleaned_without_touching_accounting(h):
    scope_id, expired_request = expired_scope(h)
    runtime = FakeKubernetes(expired_request["cluster_uid"])
    drain(ServingScopeWorker(h.db.uow, runtime))
    result = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert result["state"] == "Absent"
    assert not [call for call in runtime.calls if call[0] in {"POST", "DELETE"}]
    assert (
        query(
            h,
            "SELECT count(*) AS n FROM control.user_serving_scope_events WHERE scope_id=%s AND kind='ExpiredCleanupRequested'",
            (scope_id,),
        )[0]["n"]
        == 1
    )
    assert not query(h, "SELECT * FROM control.ledger")


def test_expired_cleanup_exhaustion_cannot_mint_unbounded_retry_commands(h):
    scope_id, values = expired_scope(h)

    class Denied(FakeKubernetes):
        def assert_cluster(self, scope):
            raise PermissionError("synthetic access denied; no external request")

    runtime = Denied(values["cluster_uid"])
    worker = ServingScopeWorker(h.db.uow, runtime)
    assert drain(worker) == 9
    before = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)
    assert before["state"] == "Unknown"
    commands = query(
        h,
        "SELECT state,uncertain_attempts FROM control.user_serving_scope_commands WHERE scope_id=%s",
        (scope_id,),
    )
    assert commands == [{"state": "Failed", "uncertain_attempts": 9}]
    # Restart and concurrent pollers cannot reset that bounded budget. Recovery is
    # a separate, current-authorized manual command, not a TTL retry or SQL edit.
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: ServingScopeWorker(h.db.uow, runtime).once(), range(24)))
    assert results == [False] * 24
    assert ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id) == before
    assert (
        query(
            h,
            "SELECT count(*) AS n FROM control.user_serving_scope_commands WHERE scope_id=%s",
            (scope_id,),
        )[0]["n"]
        == 1
    )
    assert runtime.calls == []
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.reservations")


def test_plan_cas_api_cli_history_and_immutable_events(h, tmp_path):
    scope_id = uuid4()

    def create(number):
        try:
            return h.db.run(
                lambda: ServingScopeService(h.db.uow).plan(
                    h.operator, PROJECT, scope_id, request(), f"race-{number}"
                )
            )
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(create, [1, 2]))
    assert sum(isinstance(value, dict) for value in values) == 1
    assert "ServingScopeExists" in values
    assert len(query(h, "SELECT * FROM control.user_serving_scopes WHERE id=%s", (scope_id,))) == 1

    app = create_app(h.service, h.db.run, "scope-api-test-secret-over-32-bytes")
    fresh_id = uuid4()
    spec = tmp_path / "scope.json"
    spec.write_text(json.dumps(request()))
    base = f"/api/v1/projects/{PROJECT}/serving-scopes/{fresh_id}"
    with TestClient(app) as transport:
        assert transport.get(base, headers=h.headers).status_code == 403
        bad = request(arbitrary_manifest={"kind": "Pod"})
        assert (
            transport.put(
                base + "/plan",
                json=bad,
                headers={
                    "Authorization": "Bearer " + h.operator,
                    "Idempotency-Key": "bad",
                },
            ).status_code
            == 422
        )
        cli = typer.Typer()
        register_serving_cli(
            cli,
            lambda _: Client("http://testserver", h.operator, transport=transport._transport),
            lambda result: typer.echo(json.dumps(result)),
        )
        result = CliRunner().invoke(
            cli,
            [
                "serving",
                "scope-plan",
                str(PROJECT),
                str(fresh_id),
                str(spec),
                "--key",
                "cli-plan",
            ],
        )
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)["state"] == "Planned"
        events = transport.get(base + "/events", headers={"Authorization": "Bearer " + h.operator})
        assert events.status_code == 200 and events.json()["items"][0]["kind"] == "Planned"

    for statement in (
        "UPDATE control.user_serving_scope_events SET kind='rewrite'",
        "DELETE FROM control.user_serving_scope_events",
        "UPDATE control.user_serving_scope_objects SET desired_sha256=" + "'" + "0" * 64 + "'",
    ):
        with pytest.raises(psycopg.errors.RaiseException):
            query(h, statement)


def test_reconcile_after_refused_delete_confirms_original_objects_absent(h, monkeypatch):
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    service = ServingScopeService(h.db.uow)
    worker = ServingScopeWorker(h.db.uow, runtime)
    apply(h, scope_id, value["revision"])
    drain(worker)
    ready = service.get(h.operator, PROJECT, scope_id)
    monkeypatch.setattr(runtime, "delete", lambda path, uid: (403, {}))
    change(h, scope_id, ready["revision"], "Delete")
    drain(worker)
    failed = service.get(h.operator, PROJECT, scope_id)
    assert failed["state"] == "Failed"

    # The operator withdrew precisely the original UIDs after the refusal.
    for item in ready["objects"]:
        assert runtime.objects[item["object_path"]]["metadata"]["uid"] == item["observed_uid"]
        del runtime.objects[item["object_path"]]
    runtime.calls.clear()
    change(h, scope_id, failed["revision"], "Reconcile")
    drain(worker)
    result = service.get(h.operator, PROJECT, scope_id)
    assert result["state"] == "Absent"
    assert all(item["state"] == "Absent" for item in result["objects"])
    assert all(call[0] == "GET" for call in runtime.calls)
