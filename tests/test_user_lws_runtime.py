"""Operator route, current dependencies and at-most-once lifecycle; synthetic Kubernetes."""

import copy
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.lws_runtime import DIGEST, SCOPE
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime, digest, isolated_network_policy
from gpu_platform.application.serving_groups import ServingGroupWorker
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import group_name
from gpu_platform_contracts.serving_routes import UserServingRoute
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from pydantic import ValidationError
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_groups import Cluster, group_row
from test_user_lws_compiler import example
from test_user_serving import draft, prepare
from test_workload_compiler import NOW, ref, snapshots


def configured(group, spec, now=NOW):
    b = group["binding"]["user_runtime"]
    api = Cluster(group["binding"])
    for obj in snapshots(spec, b):
        kind, meta = obj["kind"], obj["metadata"]
        plural = {
            "Namespace": "namespaces",
            "Node": "nodes",
            "ServiceAccount": "serviceaccounts",
            "PersistentVolumeClaim": "persistentvolumeclaims",
            "PersistentVolume": "persistentvolumes",
            "Secret": "secrets",
            "Queue": "queues",
        }[kind]
        path = "/api/v1" if obj["apiVersion"] == "v1" else "/apis/" + obj["apiVersion"]
        if meta.get("namespace"):
            path += "/namespaces/" + meta["namespace"]
        if kind == "Namespace" and meta["name"] == b["namespace"]["name"]:
            meta["annotations"] = {SCOPE: b["scope_id"]}
        if kind == "Node":
            meta["uid"] = next(n["uid"] for n in b["nodes"] if n["name"] == meta["name"])
        api.objects[path + "/" + plural + "/" + meta["name"]] = obj
    if runtime_class := b.get("runtime_class"):
        ref_object = runtime_class["object"]
        api.objects["/apis/node.k8s.io/v1/runtimeclasses/" + ref_object["name"]] = {
            "apiVersion": "node.k8s.io/v1",
            "kind": "RuntimeClass",
            "metadata": ref_object,
            "handler": runtime_class["handler"],
        }
    pins = []
    for role in ("lws", "volcano-scheduler", "volcano-controller", "volcano-admission"):
        ns, dep = ref("controllers"), ref(role)
        api.objects["/api/v1/namespaces/controllers"] = {"metadata": ns}
        spec = {
            "replicas": 1,
            "template": {"spec": {"containers": [{"name": role, "image": "controller:pinned"}]}},
        }
        api.objects["/apis/apps/v1/namespaces/controllers/deployments/" + role] = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {**dep, "namespace": ns["name"], "generation": 1},
            "spec": spec,
            "status": {
                "observedGeneration": 1,
                "replicas": 1,
                "updatedReplicas": 1,
                "readyReplicas": 1,
                "availableReplicas": 1,
            },
        }
        pins.append({"role": role, "namespace": ns, "deployment": dep, "spec_sha256": digest(spec)})
    net = isolated_network_policy(group, "isolate", dns_pod_labels={"k8s-app": "kube-dns"})
    net["metadata"]["uid"] = ref("isolate")["uid"]
    api.objects[
        "/apis/networking.k8s.io/v1/namespaces/" + b["namespace"]["name"] + "/networkpolicies"
    ] = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicyList",
        "metadata": {},
        "items": [net],
    }
    dns = {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {**ref("dns"), "namespace": "kube-system"},
        "spec": {
            "clusterIPs": b["network"]["dns_addresses"],
            "selector": {"k8s-app": "kube-dns"},
            "type": "ClusterIP",
            "ports": [{"protocol": p, "port": 53} for p in ("TCP", "UDP")],
        },
    }
    api.objects["/api/v1/namespaces/kube-system/services/dns"] = dns
    webhooks = []
    for prefix in ("Mutating", "Validating"):
        name = prefix.lower() + "-lws"
        obj = {
            "apiVersion": "admissionregistration.k8s.io/v1",
            "kind": prefix + "WebhookConfiguration",
            "metadata": ref(name),
            "webhooks": [
                {
                    "name": "lws.example.com",
                    "failurePolicy": "Fail",
                    "rules": [
                        {
                            "apiGroups": ["", "leaderworkerset.x-k8s.io"],
                            "apiVersions": ["v1"],
                            "operations": ["CREATE"],
                            "resources": ["pods", "leaderworkersets"],
                        }
                    ],
                }
            ],
        }
        api.objects[
            "/apis/admissionregistration.k8s.io/v1/"
            + prefix.lower()
            + "webhookconfigurations/"
            + name
        ] = obj
        webhooks.append(
            {"kind": obj["kind"], "object": ref(name), "webhooks_sha256": digest(obj["webhooks"])}
        )
    route = {
        "contract": "user-serving-isolated-route-v1",
        **{k: str(group[k]) for k in ("tenant_id", "project_id", "attempt_id")},
        "pool_id": group["binding"]["pool_id"],
        "group_id": str(group["id"]),
        "runtime_sha256": digest(WorkloadBinding.model_validate(b).model_dump(mode="json")),
        "manifest_sha256": group["compiled_manifest"]["metadata"]["annotations"][DIGEST],
        "controllers": pins,
        "lws_webhooks": webhooks,
        "network_policy": ref("isolate"),
        "dns_service": ref("dns"),
        "dns_spec_sha256": digest(dns["spec"]),
        "dns_pod_labels": dns["spec"]["selector"],
        "issued_at": now.isoformat(),
        "expires_at": group["deadline"].isoformat(),
    }
    return api, route


def sample():
    g, d, p, b = example()
    for key in ("tenant_id", "project_id"):
        g[key] = uuid4()
    g["binding"]["pool_id"] = str(uuid4())
    g["binding"]["user_runtime"] = b
    g["compiled_manifest"] = compile_user_group(g, d, p, b, now=NOW)
    g["start_before"] = NOW + timedelta(seconds=30)
    g["lws_uid"] = None
    api, route = configured(g, d["spec"])
    return g, api, route


def test_route_matches_live_refs_network_controllers_and_creates_once():
    g, api, route = sample()
    r = UserLwsRuntime(api, route, clock=lambda: NOW)
    report = r.check(g)
    assert report["live_verified"] and not report["admitted"]
    assert "c2VjcmV0" not in str(report)
    receipt = r.create(g)
    assert len([c for c in api.calls if c[0] == "POST"]) == 1
    g["lws_uid"] = receipt["lws_uid"]
    with pytest.raises(Problem, match="ServingNameOccupied"):
        r.create(g)
    assert len([c for c in api.calls if c[0] == "POST"]) == 1
    # An expired route and unhealthy launch dependencies do not disable owned cleanup.
    r.clock = lambda: g["deadline"] + timedelta(seconds=1)
    api.objects["/api/v1/nodes/" + g["binding"]["ranks"][0]["node_name"]]["spec"][
        "unschedulable"
    ] = True
    assert r.delete(g) == {"api_absent": True}
    (delete,) = [body for method, _, body in api.calls if method == "DELETE"]
    assert delete["preconditions"]["uid"] == receipt["lws_uid"]
    assert api.calls[-2:] == [
        ("GET", "/api/v1/namespaces/kube-system", None),
        ("GET", "/api/v1/namespaces/" + g["binding"]["namespace"], None),
    ]


@pytest.mark.parametrize("changed", [False, True])
def test_create_receipt_accepts_only_equal_API_cpu_quantity_not_changed_amount(changed):
    from gpu_platform.domain.serving_resource_budget import quantity

    g, api, route = sample()
    before = copy.deepcopy(g["compiled_manifest"])
    original = api.request

    def serialized(method, path, body=None):
        status, value = original(method, path, body)
        if method == "POST" and status == 201:
            value = copy.deepcopy(value)
            for role in ("leaderTemplate", "workerTemplate"):
                resources = value["spec"]["leaderWorkerTemplate"][role]["spec"]["containers"][0][
                    "resources"
                ]
                for field in ("requests", "limits"):
                    resources[field]["cpu"] = str(quantity(resources[field]["cpu"]) + int(changed))
        return status, value

    api.request = serialized
    runtime = UserLwsRuntime(api, route, clock=lambda: NOW)
    if changed:
        with pytest.raises(Problem, match="ServingManifestChanged"):
            runtime.create(g)
    else:
        assert runtime.create(g)["lws_uid"]
    assert g["compiled_manifest"] == before
    assert len([c for c in api.calls if c[0] == "POST"]) == 1  # Never retry CREATE.


@pytest.mark.parametrize(
    "fault",
    [
        "tenant",
        "project",
        "pool",
        "group",
        "attempt",
        "runtime",
        "manifest",
        "scope",
        "expired",
        "future",
        "start-window",
    ],
)
def test_route_drift_rejected_before_network(fault):
    g, api, route = sample()
    if fault in ("tenant", "project", "pool", "group", "attempt"):
        route[fault + "_id"] = str(uuid4())
    elif fault == "runtime":
        route["runtime_sha256"] = "0" * 64
    elif fault == "manifest":
        g["compiled_manifest"]["spec"]["replicas"] = 2
    elif fault == "scope":
        g["binding"]["namespace_uid"] = str(uuid4())
    elif fault == "expired":
        route["issued_at"] = (NOW - timedelta(seconds=20)).isoformat()
        route["expires_at"] = NOW.isoformat()
    elif fault == "future":
        route["issued_at"] = (NOW + timedelta(seconds=1)).isoformat()
    else:
        g["start_before"] = NOW
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).create(g)
    assert api.calls == []


@pytest.mark.parametrize(
    "fault",
    [
        "sa-uid",
        "sa-token",
        "node-pressure",
        "node-uid",
        "queue",
        "pvc",
        "pv",
        "secret-uid",
        "secret-version",
        "secret-key",
        "secret-mutable",
        "network-uid",
        "network-extra",
        "network-wide",
        "network-pagination",
        "controller-uid",
        "controller-spec",
        "controller-generation",
        "controller-ready",
        "controller-namespace",
        "dns-uid",
        "dns-spec",
    ],
)
def test_changed_dependency_blocks_post(fault):
    g, api, route = sample()
    b = g["binding"]["user_runtime"]
    ns = "/api/v1/namespaces/" + b["namespace"]["name"]
    if fault.startswith("sa-"):
        obj = api.objects[ns + "/serviceaccounts/" + b["service_account"]["name"]]
        if fault == "sa-uid":
            obj["metadata"]["uid"] = str(uuid4())
        else:
            obj["automountServiceAccountToken"] = True
    elif fault.startswith("node-"):
        obj = api.objects["/api/v1/nodes/" + b["nodes"][0]["name"]]
        if fault == "node-uid":
            obj["metadata"]["uid"] = str(uuid4())
        else:
            obj["status"]["conditions"][1]["status"] = "True"
    elif fault == "queue":
        api.objects["/apis/scheduling.volcano.sh/v1beta1/queues/" + b["queue"]["name"]]["status"][
            "state"
        ] = "Closed"
    elif fault == "pvc":
        api.objects[ns + "/persistentvolumeclaims/" + b["storage"][0]["claim"]["name"]]["spec"][
            "volumeName"
        ] = "different"
    elif fault == "pv":
        api.objects["/api/v1/persistentvolumes/" + b["storage"][0]["volume"]["name"]]["spec"][
            "claimRef"
        ]["uid"] = str(uuid4())
    elif fault.startswith("secret-"):
        obj = api.objects[ns + "/secrets/" + b["secrets"][0]["object"]["name"]]
        if fault == "secret-uid":
            obj["metadata"]["uid"] = str(uuid4())
        elif fault == "secret-version":
            obj["metadata"]["resourceVersion"] = "99"
        elif fault == "secret-key":
            obj["data"] = {}
        else:
            obj["immutable"] = False
    elif fault.startswith("network-"):
        obj = next(v for k, v in api.objects.items() if k.endswith("/networkpolicies"))
        if fault == "network-extra":
            obj["items"].append(copy.deepcopy(obj["items"][0]))
        elif fault == "network-uid":
            obj["items"][0]["metadata"]["uid"] = str(uuid4())
        elif fault == "network-wide":
            obj["items"][0]["spec"]["egress"].append({})
        else:
            obj["metadata"]["continue"] = "next-page"
    elif fault.startswith("dns-"):
        obj = api.objects["/api/v1/namespaces/kube-system/services/dns"]
        if fault == "dns-uid":
            obj["metadata"]["uid"] = str(uuid4())
        else:
            obj["spec"]["clusterIPs"] = ["10.0.0.8"]
    elif fault == "controller-namespace":
        api.objects["/api/v1/namespaces/controllers"]["metadata"]["uid"] = str(uuid4())
    else:
        obj = api.objects["/apis/apps/v1/namespaces/controllers/deployments/lws"]
        if fault == "controller-uid":
            obj["metadata"]["uid"] = str(uuid4())
        elif fault == "controller-spec":
            obj["spec"]["template"]["spec"]["hostNetwork"] = True
        elif fault == "controller-generation":
            obj["metadata"]["generation"] = 2
        else:
            obj["status"]["readyReplicas"] = 0
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).create(g)
    assert all(c[0] == "GET" for c in api.calls)


def test_recheck_between_authority_and_post_and_clock_expiry():
    g, api, route = sample()
    r = UserLwsRuntime(api, route, clock=lambda: NOW)
    r.check(g)
    api.objects["/api/v1/namespaces/" + g["binding"]["namespace"]]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(Problem):
        r.create(g)
    assert all(c[0] == "GET" for c in api.calls)
    g, api, route = sample()
    clocks = iter([NOW, g["start_before"]])
    with pytest.raises(Problem, match="UserServingRouteExpired"):
        UserLwsRuntime(api, route, clock=lambda: next(clocks)).create(g)
    assert all(c[0] == "GET" for c in api.calls)


def test_wrong_uid_never_deleted():
    g, api, route = sample()
    r = UserLwsRuntime(api, route, clock=lambda: NOW)
    g["lws_uid"] = r.create(g)["lws_uid"]
    target = r.path(g) + "/" + group_name(g["id"])
    api.objects[target]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(Problem, match="ServingUidChanged"):
        r.delete(g)
    assert not any(c[0] == "DELETE" for c in api.calls)


def test_network_typed_list_may_omit_item_type_but_not_conflict():
    g, api, route = sample()
    item = next(v for k, v in api.objects.items() if k.endswith("/networkpolicies"))["items"][0]
    item.pop("apiVersion")
    item.pop("kind")
    runtime = UserLwsRuntime(api, route, clock=lambda: NOW)
    assert runtime.check(g)["live_verified"]
    item["kind"] = "Service"
    with pytest.raises(Problem, match="UserServingNetworkChanged"):
        runtime.create(g)
    assert all(c[0] == "GET" for c in api.calls)


@pytest.mark.parametrize("fault", ["duplicate-role", "duplicate-deployment", "duration", "extra"])
def test_operator_route_contract(fault):
    _, _, route = sample()
    if fault == "duplicate-role":
        route["controllers"][1]["role"] = route["controllers"][0]["role"]
    elif fault == "duplicate-deployment":
        route["controllers"][1]["deployment"] = route["controllers"][0]["deployment"]
    elif fault == "duration":
        route["expires_at"] = (NOW + timedelta(seconds=901)).isoformat()
    else:
        route["backend_url"] = "http://untrusted"
    with pytest.raises(ValidationError):
        UserServingRoute.model_validate(route)


@pytest.mark.parametrize("lose_response", [False, True])
def test_user_runtime_journal_no_resend_and_no_api_absence_refund(h, lose_response):
    row, _, _, _ = prepare(h)
    group = group_row(h, row)
    with h.db.uow() as u:
        now = u.credit_management.now()
    api, route = configured(group, draft(h)["spec"], now)
    runtime = UserLwsRuntime(api, route)
    worker = ServingGroupWorker(h.db.uow, runtime, authority=runtime)
    api.lose_create = lose_response
    assert worker.once()
    assert group_row(h, row)["state"] == ("Unknown" if lose_response else "Submitted")
    assert not worker.once()
    assert len([c for c in api.calls if c[0] == "POST"]) == 1
    current = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],)
    )[0]
    assert stop(h, row, revision=current["revision"]).status_code == 200
    if not lose_response:
        assert worker.once()
        assert group_row(h, row)["state"] == "ApiAbsent"
    assert any(r["state"] == "Unknown" for r in query(h, "SELECT state FROM control.credit_holds"))
    assert not query(h, "SELECT * FROM control.ledger")


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "hash",
        "namespace-selector",
        "object-selector",
        "failure-policy",
        "condition",
        "pod-rule",
        "worker-selector",
    ],
)
def test_webhook_identity_and_actual_scope_before_post(fault):
    g, api, route = sample()
    obj = api.objects[
        "/apis/admissionregistration.k8s.io/v1/mutatingwebhookconfigurations/mutating-lws"
    ]
    webhook = obj["webhooks"][0]
    if fault == "uid":
        obj["metadata"]["uid"] = str(uuid4())
    elif fault == "hash":
        webhook["timeoutSeconds"] = 2
    elif fault == "namespace-selector":
        webhook["namespaceSelector"] = {"matchLabels": {"gpu-platform.dev/serving-test": "true"}}
    elif fault == "object-selector":
        webhook["objectSelector"] = {"matchExpressions": [{"key": "missing", "operator": "Exists"}]}
    elif fault == "failure-policy":
        webhook["failurePolicy"] = "Ignore"
    elif fault == "condition":
        webhook["matchConditions"] = [{"name": "exclude", "expression": "false"}]
    elif fault == "pod-rule":
        webhook["rules"][0]["resources"] = ["leaderworkersets"]
    else:
        # LWS is selected, but only the leader pod is selected by the pod webhook.
        webhook["rules"][0]["resources"] = ["leaderworkersets"]
        obj["webhooks"].append(
            {
                "failurePolicy": "Fail",
                "rules": [
                    {
                        "apiGroups": [""],
                        "apiVersions": ["v1"],
                        "operations": ["CREATE"],
                        "resources": ["pods"],
                    }
                ],
                "objectSelector": {"matchLabels": {"gpu-platform.dev/role": "leader"}},
            }
        )
    if fault != "hash":
        route["lws_webhooks"][0]["webhooks_sha256"] = digest(obj["webhooks"])
    with pytest.raises(Problem, match="UserServingWebhookChanged"):
        UserLwsRuntime(api, route, clock=lambda: NOW).create(g)
    assert all(c[0] == "GET" for c in api.calls)
