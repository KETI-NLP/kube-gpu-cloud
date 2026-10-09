"""Named GET/DELETE delegation: local policy model, never cluster acceptance."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.serving_scope_provisioner import KubernetesServingScopeProvisioner
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_scopes import render
from test_quota_accounting import query
from test_release_pilot_scope_operator import FakeProxy, private_file
from test_serving_scope_provisioning import FakeKubernetes, apply, change, drain, plan, request

from scripts import run_release_pilot_scope_operator as release


def descriptor():
    scope, project = uuid4(), uuid4()
    _, objects = render(scope, project, uuid4(), request())
    result = dict.fromkeys(release.IMMUTABLE_DESCRIPTOR_KEYS)
    result.update(
        scope_id=str(scope),
        project_id=str(project),
        namespace=f"gpu-platform-p-{project.hex[:8]}-{scope.hex[:12]}",
        queue=f"gp-serve-{scope.hex[:12]}",
        objects=[
            {
                key: item[key]
                for key in (
                    "logical_key",
                    "ordinal",
                    "kind",
                    "collection_path",
                    "object_path",
                    "desired_sha256",
                )
            }
            for item in objects
        ],
    )
    return result


def test_policy_has_only_exact_names_get_delete_and_no_execution_authority():
    core = descriptor()
    objects = release.worker_access_objects(core, "product-pilot")
    assert [v["kind"] for v in objects] == [
        "ClusterRole",
        "ClusterRoleBinding",
        "Role",
        "RoleBinding",
    ]
    assert objects[2]["metadata"]["namespace"] == core["namespace"]
    for binding in objects[1::2]:
        assert binding["subjects"] == [
            {
                "kind": "ServiceAccount",
                "name": release.WORKER_SERVICE_ACCOUNT,
                "namespace": "product-pilot",
            }
        ]
    rules = objects[0]["rules"] + objects[2]["rules"]
    assert len(rules) == 12
    assert rules[0] == {
        "apiGroups": [""],
        "resources": ["namespaces"],
        "resourceNames": ["kube-system"],
        "verbs": ["get"],
    }
    for rule in rules:
        assert set(rule) == {"apiGroups", "resources", "resourceNames", "verbs"}
        assert len(rule["resourceNames"]) == 1 and "*" not in json.dumps(rule)
        assert set(rule["verbs"]) <= {"get", "delete"}
        assert not set(rule["resources"]) & {
            "secrets",
            "pods",
            "nodes",
            "persistentvolumes",
            "leaderworkersets",
        }


@pytest.mark.parametrize(
    "field,value",
    [
        ("object_path", "/api/v1/namespaces/kube-system"),
        ("collection_path", "/api/v1/secrets"),
        ("kind", "Secret"),
        ("logical_key", "another"),
        ("ordinal", True),
        ("desired_sha256", "not-a-digest"),
    ],
)
def test_policy_rejects_untrusted_descriptor_paths_shapes(field, value):
    core = descriptor()
    core["objects"][0][field] = value
    with pytest.raises(ValueError, match="DescriptorInvalid"):
        release.worker_access_objects(core, "product-pilot")


@pytest.mark.parametrize("namespace", ["default", "kube-system", "Upper", "x/y", "x" * 64])
def test_policy_rejects_unbounded_worker_namespace(namespace):
    with pytest.raises(ValueError, match="NamespaceInvalid"):
        release.worker_access_objects(descriptor(), namespace)


@pytest.fixture
def ready(h, tmp_path, monkeypatch):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    kubeconfig = private_file(private, "kubeconfig", "TEST owner credential")
    database = private_file(private, "database", h.db.dsn)
    scope_id, value = plan(h)
    apply(h, scope_id, value["revision"])
    runtime = FakeKubernetes(value["cluster_uid"])
    proxies = []

    def proxy(path, subject, allowed):
        item = FakeProxy(runtime, subject, allowed)
        item.kubeconfig_fd = 99
        proxies.append(item)
        return item

    monkeypatch.setattr(release, "KubectlProxyAPI", proxy)
    monkeypatch.setattr(release, "_whoami", lambda fd, subject: subject)
    args = SimpleNamespace(
        directory=private / "owner",
        database_url_file=database,
        kubeconfig=kubeconfig,
        scope_id=scope_id,
        expected_subject="TEST://owner",
        expected_cluster_uid=value["cluster_uid"],
        expected_plan_sha256=value["plan_sha256"],
        max_turns=64,
        worker_namespace="product-pilot",
        worker_namespace_uid=uuid4(),
        worker_service_account_uid=uuid4(),
        worker_deployment_uid=uuid4(),
    )
    release.prepare(args)
    assert release.execute(args)["accepted"] is True
    paths = [
        ("/api/v1/namespaces/product-pilot", "Namespace", args.worker_namespace_uid),
        (
            "/api/v1/namespaces/product-pilot/serviceaccounts/" + release.WORKER_SERVICE_ACCOUNT,
            "ServiceAccount",
            args.worker_service_account_uid,
        ),
        (
            "/apis/apps/v1/namespaces/product-pilot/deployments/gpu-platform-serving-scope-worker",
            "Deployment",
            args.worker_deployment_uid,
        ),
    ]
    for path, kind, uid in paths:
        runtime.objects[path] = {"kind": kind, "metadata": {"uid": str(uid)}}
    runtime.objects[paths[2][0]]["spec"] = {
        "template": {"spec": {"serviceAccountName": release.WORKER_SERVICE_ACCOUNT}}
    }
    originals = {
        name: (args.directory / name).read_bytes()
        for name in (release.PLAN_FILE, release.RECEIPT_FILE)
    }
    return SimpleNamespace(
        args=args,
        runtime=runtime,
        scope_id=scope_id,
        proxies=proxies,
        paths=paths,
        originals=originals,
    )


def scope_snapshot(h, ready):
    with h.db.uow() as unit:
        return (
            unit.serving_scopes.any(ready.scope_id),
            unit.serving_scopes.objects(ready.scope_id),
        )


def test_render_is_private_read_only_and_retry_cannot_overwrite(h, ready):
    before = scope_snapshot(h, ready)
    ready.runtime.calls.clear()
    result = release.worker_access(ready.args)
    assert result["objects"] == 4
    assert all(
        result[key] is False
        for key in (
            "rbac_installed",
            "cluster_mutation_performed",
            "create_granted",
            "execution_or_release_or_accounting_authority",
        )
    )
    access = ready.args.directory / release.WORKER_ACCESS_FILE
    assert access.stat().st_mode & 0o777 == 0o600
    assert all(call[0] == "GET" for call in ready.runtime.calls)
    assert scope_snapshot(h, ready) == before
    for name, raw in ready.originals.items():
        assert (ready.args.directory / name).read_bytes() == raw
    original = access.read_bytes()
    calls = len(ready.runtime.calls)
    with pytest.raises(ValueError, match="AccessExists"):
        release.worker_access(ready.args)
    assert len(ready.runtime.calls) == calls and access.read_bytes() == original


def test_concurrent_publishers_preserve_one_original_frame(ready):
    def publish():
        try:
            return release.worker_access(ready.args)
        except (FileExistsError, ValueError) as error:
            return error

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: publish(), range(2)))
    assert sum(type(value) is dict for value in results) == 1
    access = json.loads((ready.args.directory / release.WORKER_ACCESS_FILE).read_text())
    assert access["kind"] == "List" and len(access["items"]) == 4
    for name, raw in ready.originals.items():
        assert (ready.args.directory / name).read_bytes() == raw


def test_restart_with_partial_frame_preserves_it_and_does_not_contact_cluster(ready):
    access = private_file(ready.args.directory, release.WORKER_ACCESS_FILE, '{"partial":')
    calls = len(ready.runtime.calls)
    with pytest.raises(ValueError, match="AccessExists"):
        release.worker_access(ready.args)
    assert access.read_text() == '{"partial":' and len(ready.runtime.calls) == calls


@pytest.mark.parametrize(
    "failure",
    [
        "revoked",
        "expired",
        "deleting",
        "scope_uid",
        "body",
        "worker_uid",
        "worker_account",
        "subject",
        "late_account",
        "late_revoke",
    ],
)
def test_fresh_and_late_changes_fail_closed_without_output(h, ready, monkeypatch, failure):
    namespace = json.loads((ready.args.directory / release.PLAN_FILE).read_text())["namespace"]
    if failure == "revoked":
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    elif failure == "expired":
        original = CreditManagement.now
        monkeypatch.setattr(
            CreditManagement, "now", lambda self: original(self) + timedelta(days=2)
        )
    elif failure == "deleting":
        current = ServingScopeService(h.db.uow).get(h.operator, PROJECT, ready.scope_id)
        change(h, ready.scope_id, current["revision"], "Delete")
    elif failure == "scope_uid":
        ready.runtime.objects["/api/v1/namespaces/" + namespace]["metadata"]["uid"] = str(uuid4())
    elif failure == "body":
        ready.runtime.objects["/api/v1/namespaces/" + namespace]["metadata"]["labels"] = {}
    elif failure == "worker_uid":
        ready.runtime.objects[ready.paths[1][0]]["metadata"]["uid"] = str(uuid4())
    elif failure == "worker_account":
        ready.runtime.objects[ready.paths[2][0]]["spec"]["template"]["spec"][
            "serviceAccountName"
        ] = "other"
    else:

        def whoami(fd, subject):
            if failure == "late_account":
                ready.runtime.objects[ready.paths[2][0]]["spec"]["template"]["spec"][
                    "serviceAccountName"
                ] = "other"
            if failure == "late_revoke":
                query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
            return "other" if failure == "subject" else subject

        monkeypatch.setattr(release, "_whoami", whoami)
    with pytest.raises((ValueError, Problem)):
        release.worker_access(ready.args)
    assert not (ready.args.directory / release.WORKER_ACCESS_FILE).exists()
    for name, raw in ready.originals.items():
        assert (ready.args.directory / name).read_bytes() == raw


class NamedPolicyAPI(FakeProxy):
    """TEST RBAC model only: resolves generated roles' exact resource names."""

    def __init__(self, runtime, core, objects):
        allowed = {release.CLUSTER_PATH: {"GET"}}
        roles = objects[0]["rules"] + objects[2]["rules"]
        for item in core["objects"]:
            path = item["object_path"]
            name, resource = path.rsplit("/", 2)[-2:]
            # The API group and namespace are also constrained by the role scope.
            group = path.split("/")[2] if path.startswith("/apis/") else ""
            namespaced = "/namespaces/" in item["collection_path"]
            matching = objects[2]["rules"] if namespaced else objects[0]["rules"]
            allowed[path] = {
                verb.upper()
                for rule in matching
                if rule["apiGroups"] == [group]
                and rule["resources"] == [name]
                and rule["resourceNames"] == [resource]
                for verb in rule["verbs"]
            }
        assert len(roles) == 12
        super().__init__(runtime, "TEST://worker", allowed)

    def request(self, method, path, body=None):
        if method not in self.allowed.get(path, set()):
            return 403, {}
        return super().request(method, path, body)


def test_original_worker_uid_delete_response_loss_restart_no_new_accounting(h, ready):
    release.worker_access(ready.args)
    full = json.loads((ready.args.directory / release.PLAN_FILE).read_text())
    core = {key: full[key] for key in release.IMMUTABLE_DESCRIPTOR_KEYS}
    access = json.loads((ready.args.directory / release.WORKER_ACCESS_FILE).read_text())
    api = NamedPolicyAPI(ready.runtime, core, access["items"])
    assert api.request("POST", "/api/v1/namespaces", {})[0] == 403
    assert api.request("DELETE", release.CLUSTER_PATH, {})[0] == 403
    assert api.request("GET", "/api/v1/namespaces/product-pilot/secrets/anything")[0] == 403
    old = scope_snapshot(h, ready)
    uid_map = {row["object_path"]: str(row["observed_uid"]) for row in old[1]}
    current = ServingScopeService(h.db.uow).get(h.operator, PROJECT, ready.scope_id)
    change(h, ready.scope_id, current["revision"], "Delete")
    ready.runtime.calls.clear()
    ready.runtime.lose_delete = set(uid_map)
    runtime = KubernetesServingScopeProvisioner(api, core["cluster_uid"])
    assert ServingScopeWorker(h.db.uow, runtime).once()
    # New worker instance reconciles the original command after every lost DELETE.
    drain(ServingScopeWorker(h.db.uow, runtime))
    final = ServingScopeService(h.db.uow).get(h.operator, PROJECT, ready.scope_id)
    assert final["state"] == "Absent" and all(v["state"] == "Absent" for v in final["objects"])
    deletes = [call for call in ready.runtime.calls if call[0] == "DELETE"]
    assert len(deletes) == 11 and all(call[2] == uid_map[call[1]] for call in deletes)
    assert not [call for call in ready.runtime.calls if call[0] == "POST"]
    assert all(
        row["desired_body"] == old[1][i]["desired_body"]
        for i, row in enumerate(scope_snapshot(h, ready)[1])
    )
    assert query(h, "SELECT count(*) n FROM control.workloads")[0]["n"] == 0
