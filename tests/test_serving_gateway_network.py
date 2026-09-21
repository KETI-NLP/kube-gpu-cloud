"""Explicit gateway ingress, immutable TLS mount and complete policy-set validation."""

import base64
import copy
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform.adapters.serving_gateway_network import check_gateway, policies
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime, digest
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.serving_gateway import GATEWAY_LABEL, TLS_ROOT, serving_route
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from test_user_lws_compiler import example
from test_user_lws_runtime import configured
from test_workload_compiler import NOW


def gateway_case():
    g, d, p, runtime = example()
    g.update(
        tenant_id=uuid4(),
        project_id=uuid4(),
        lws_uid=None,
        start_before=NOW + timedelta(seconds=30),
    )
    g["binding"].update(pool_id=str(uuid4()), user_runtime=runtime)

    def ref(name):
        return {"name": name, "uid": str(uuid4())}

    gw = {
        "contract": "user-serving-gateway-binding-v1",
        "gateway_id": str(uuid4()),
        "namespace": ref("gateway-test"),
        "service_account": ref("caller"),
        "pod": ref("gateway"),
        "pod_spec_sha256": "0" * 64,
        "tls_secret": ref("engine-tls"),
        "tls_resource_version": "1",
        "tls_server_name": "engine.unit.internal",
        "ca_sha256": __import__("hashlib").sha256(b"unit-ca").hexdigest(),
        "port": 8080,
    }
    spec = {
        "serviceAccountName": "caller",
        "automountServiceAccountToken": False,
        "containers": [{"name": "caller", "image": "unit:pinned"}],
    }
    gw["pod_spec_sha256"] = digest(spec)
    g["binding"]["user_gateway"] = gw
    g["compiled_manifest"] = compile_user_group(g, d, p, runtime, now=NOW, gateway=gw)
    api, route = configured(g, d["spec"])
    base = "/api/v1/namespaces/gateway-test"
    api.objects[base] = {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {**gw["namespace"], "labels": {"kubernetes.io/metadata.name": "gateway-test"}},
        "status": {"phase": "Active"},
    }
    api.objects[base + "/serviceaccounts/caller"] = {
        "metadata": {**gw["service_account"], "namespace": "gateway-test"},
        "automountServiceAccountToken": False,
    }
    pod = {
        "metadata": {
            **gw["pod"],
            "namespace": "gateway-test",
            "labels": {GATEWAY_LABEL: gw["gateway_id"]},
        },
        "spec": spec,
        "status": {"phase": "Running", "containerStatuses": [{"ready": True, "restartCount": 0}]},
    }
    api.objects[base + "/pods?limit=128"] = {
        "apiVersion": "v1",
        "kind": "PodList",
        "metadata": {},
        "items": [pod],
    }
    secret_path = "/api/v1/namespaces/" + runtime["namespace"]["name"] + "/secrets/engine-tls"
    api.objects[secret_path] = {
        "metadata": {
            **gw["tls_secret"],
            "namespace": runtime["namespace"]["name"],
            "resourceVersion": "1",
        },
        "type": "kubernetes.io/tls",
        "immutable": True,
        "data": {
            k: base64.b64encode(b"unit-ca" if k == "ca.crt" else b"private").decode()
            for k in ("tls.crt", "tls.key", "ca.crt")
        },
    }
    route.update(
        contract="user-serving-gateway-route-v1",
        gateway_policy=ref("gateway-ingress"),
        client_policy=ref("client-isolation"),
    )
    engine, client = policies(
        g,
        gw,
        gateway_name="gateway-ingress",
        client_name="client-isolation",
        dns_pod_labels=route["dns_pod_labels"],
    )
    engine["metadata"]["uid"] = route["gateway_policy"]["uid"]
    client["metadata"]["uid"] = route["client_policy"]["uid"]
    path = (
        "/apis/networking.k8s.io/v1/namespaces/" + runtime["namespace"]["name"] + "/networkpolicies"
    )
    api.objects[path]["items"].append(engine)
    api.objects["/apis/networking.k8s.io/v1/namespaces/gateway-test/networkpolicies"] = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicyList",
        "metadata": {},
        "items": [client],
    }
    return g, api, route


def test_gateway_compile_route_and_network_are_exact_and_private():
    g, api, route = gateway_case()
    r = UserLwsRuntime(api, route, clock=lambda: NOW)
    assert r.check(g)["live_verified"]
    templates = g["compiled_manifest"]["spec"]["leaderWorkerTemplate"]
    leader, worker = [templates[k]["spec"] for k in ("leaderTemplate", "workerTemplate")]
    assert leader["volumes"][-1]["secret"]["defaultMode"] == 0o440
    assert leader["containers"][0]["volumeMounts"][-1]["mountPath"] == TLS_ROOT
    assert all(v["name"] != "serving-tls" for v in worker["volumes"])
    assert b"private" not in str(g["compiled_manifest"]).encode()
    receipt = r.create(g)
    assert receipt["lws_uid"] and len([m for m, _, _ in api.calls if m == "POST"]) == 1
    assert serving_route(route).contract == "user-serving-gateway-route-v1"
    assert route["runtime_sha256"] == digest(
        WorkloadBinding.model_validate(g["binding"]["user_runtime"]).model_dump(mode="json")
    )
    assert route["manifest_sha256"] == g["compiled_manifest"]["metadata"]["annotations"][DIGEST]


@pytest.mark.parametrize(
    "fault",
    [
        "namespace",
        "sa",
        "pod",
        "spec",
        "duplicate",
        "pagination",
        "restart",
        "secret-uid",
        "secret-version",
        "mutable",
        "ca",
        "ingress-wide",
        "extra-policy",
        "client-wide",
        "old-route",
    ],
)
def test_gateway_drift_blocks_before_post(fault):
    g, api, route = gateway_case()
    ns = "/api/v1/namespaces/gateway-test"
    pod = api.objects[ns + "/pods?limit=128"]["items"][0]
    secret = next(v for k, v in api.objects.items() if k.endswith("/secrets/engine-tls"))
    if fault == "namespace":
        api.objects[ns]["metadata"]["uid"] = str(uuid4())
    elif fault == "sa":
        api.objects[ns + "/serviceaccounts/caller"]["metadata"]["uid"] = str(uuid4())
    elif fault == "pod":
        pod["metadata"]["uid"] = str(uuid4())
    elif fault == "spec":
        pod["spec"]["hostNetwork"] = True
    elif fault == "duplicate":
        api.objects[ns + "/pods?limit=128"]["items"].append(copy.deepcopy(pod))
    elif fault == "pagination":
        api.objects[ns + "/pods?limit=128"]["metadata"]["continue"] = "next"
    elif fault == "restart":
        pod["status"]["containerStatuses"][0]["restartCount"] = 1
    elif fault == "secret-uid":
        secret["metadata"]["uid"] = str(uuid4())
    elif fault == "secret-version":
        secret["metadata"]["resourceVersion"] = "2"
    elif fault == "mutable":
        secret["immutable"] = False
    elif fault == "ca":
        secret["data"]["ca.crt"] = base64.b64encode(b"wrong").decode()
    elif fault == "old-route":
        route["contract"] = "user-serving-isolated-route-v1"
        del route["gateway_policy"], route["client_policy"]
    else:
        nets = [v for k, v in api.objects.items() if k.endswith("/networkpolicies")]
        engine = next(n for n in nets if len(n["items"]) == 2)
        if fault == "ingress-wide":
            engine["items"][1]["spec"]["ingress"][0]["from"] = [{}]
        elif fault == "extra-policy":
            engine["items"].append(copy.deepcopy(engine["items"][0]))
        else:
            next(n for n in nets if len(n["items"]) == 1)["items"][0]["spec"]["egress"] = [{}]
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).create(g)
    assert all(m == "GET" for m, _, _ in api.calls)


def test_gateway_secret_is_not_accepted_from_an_unbound_scope():
    g, api, _ = gateway_case()
    g["binding"]["user_gateway"]["namespace"]["name"] = g["binding"]["namespace"]
    with pytest.raises(Problem):
        check_gateway(lambda p: api.request("GET", p)[1], g)


def test_current_network_check_outlives_start_window_but_not_route():
    g, api, route = gateway_case()
    r = UserLwsRuntime(api, route, clock=lambda: g["start_before"] + timedelta(seconds=1))
    assert r.check_current(g)["live_verified"]
    with pytest.raises(Problem, match="UserServingRouteExpired"):
        r.check(g)
    values = next(v for k, v in api.objects.items() if k.endswith("gateway-test/networkpolicies"))
    values["items"][0]["spec"]["egress"] = [{}]
    with pytest.raises(Problem, match="UserServingNetworkChanged"):
        r.check_current(g)
    r.clock = lambda: g["deadline"]
    with pytest.raises(Problem, match="UserServingRouteExpired"):
        r.check_current(g)


def test_gateway_binding_and_mount_persist_atomically_in_prepared_group(h):
    from test_serving_groups import group_row
    from test_user_serving import prepare

    g, _, _ = gateway_case()
    gw = g["binding"]["user_gateway"]
    row, _, _, _ = prepare(h, gateway=gw)
    group = group_row(h, row)
    assert group["binding"]["user_gateway"] == gw
    leader = group["compiled_manifest"]["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"]
    assert leader["volumes"][-1]["secret"]["secretName"] == gw["tls_secret"]["name"]
