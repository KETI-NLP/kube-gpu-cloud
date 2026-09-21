"""Versioned control gateway policy and fixed TLS configuration, no cluster mutations."""

import copy
import hashlib
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters.serving_control_tls import ServingControlTLS
from gpu_platform.adapters.serving_gateway_network import policies
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.serving_gateway import ServingControlGatewayBinding, serving_route
from psycopg.conninfo import conninfo_to_dict
from pydantic import ValidationError
from test_serving_gateway_network import gateway_case
from test_user_gateway_https import engine_tls as engine_tls
from test_workload_compiler import NOW


def control_case():
    g, api, route = gateway_case()
    b = g["binding"]["user_gateway"]
    b["contract"] = "user-serving-control-gateway-binding-v1"
    b["control_plane"] = {
        "contract": "user-serving-control-plane-v1",
        "frontend_address": "10.42.1.4",
        "listen_port": 8443,
        "server_name": "engine.unit.internal",
        "ca_sha256": b["ca_sha256"],
        "tls_secret": {"name": "api-tls", "uid": str(uuid4())},
        "tls_resource_version": "1",
        "database": {
            "address": "10.1.92.1",
            "port": 15432,
            "server_name": "db.unit.internal",
            "ca_sha256": b["ca_sha256"],
        },
        "kubernetes": {
            "address": "10.1.92.12",
            "port": 6443,
            "server_name": "10.1.92.12",
            "ca_sha256": b["ca_sha256"],
        },
    }
    c = b["control_plane"]
    secret = copy.deepcopy(
        api.objects["/api/v1/namespaces/" + g["binding"]["namespace"] + "/secrets/engine-tls"]
    )
    secret["metadata"].update(**c["tls_secret"], namespace=b["namespace"]["name"])
    api.objects["/api/v1/namespaces/gateway-test/secrets/api-tls"] = secret
    route["contract"] = "user-serving-control-route-v1"
    engine, client = policies(
        g,
        b,
        gateway_name="gateway-ingress",
        client_name="client-isolation",
        dns_pod_labels=route["dns_pod_labels"],
    )
    client["metadata"]["uid"] = route["client_policy"]["uid"]
    api.objects["/apis/networking.k8s.io/v1/namespaces/gateway-test/networkpolicies"]["items"] = [
        client
    ]
    return g, api, route


def test_control_route_requires_exact_host_ports_and_secret():
    g, api, route = control_case()
    assert serving_route(route).contract == "user-serving-control-route-v1"
    assert UserLwsRuntime(api, route, clock=lambda: NOW).check(g)["live_verified"]
    _, client = policies(
        g,
        g["binding"]["user_gateway"],
        gateway_name="engine",
        client_name="client",
        dns_pod_labels=route["dns_pod_labels"],
    )
    assert client["spec"]["ingress"] == [
        {
            "from": [{"ipBlock": {"cidr": "10.42.1.4/32"}}],
            "ports": [{"protocol": "TCP", "port": 8443}],
        }
    ]
    assert client["spec"]["egress"][2:] == [
        {
            "to": [{"ipBlock": {"cidr": "10.1.92.1/32"}}],
            "ports": [{"protocol": "TCP", "port": 15432}],
        },
        {
            "to": [{"ipBlock": {"cidr": "10.1.92.12/32"}}],
            "ports": [{"protocol": "TCP", "port": 6443}],
        },
    ]


@pytest.mark.parametrize(
    "fault",
    [
        "downgrade",
        "secret-uid",
        "secret-version",
        "extra-policy",
        "wide-ingress",
        "wide-egress",
        "wrong-port",
    ],
)
def test_drift_fails_closed(fault):
    g, api, route = control_case()
    spec = api.objects["/apis/networking.k8s.io/v1/namespaces/gateway-test/networkpolicies"][
        "items"
    ][0]["spec"]
    if fault == "downgrade":
        route["contract"] = "user-serving-gateway-route-v1"
    elif fault == "secret-uid":
        api.objects["/api/v1/namespaces/gateway-test/secrets/api-tls"]["metadata"]["uid"] = str(
            uuid4()
        )
    elif fault == "secret-version":
        api.objects["/api/v1/namespaces/gateway-test/secrets/api-tls"]["metadata"][
            "resourceVersion"
        ] = "2"
    elif fault == "extra-policy":
        api.objects["/apis/networking.k8s.io/v1/namespaces/gateway-test/networkpolicies"][
            "items"
        ].append({})
    elif fault == "wide-ingress":
        spec["ingress"][0]["from"] = [{"ipBlock": {"cidr": "0.0.0.0/0"}}]
    elif fault == "wide-egress":
        spec["egress"].append({})
    else:
        spec["egress"][2]["ports"][0]["port"] = 5432
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).check(g)
    assert all(x[0] == "GET" for x in api.calls)


@pytest.mark.parametrize(
    "address",
    [
        "0.0.0.0",
        "127.0.0.1",
        "169.254.169.254",
        "224.0.0.1",
        "::",
        "::1",
        "ff02::1",
        "fe80::1",
        "0.0.0.0/0",
    ],
)
def test_only_specific_unicast_peers(address):
    g, _, _ = control_case()
    b = g["binding"]["user_gateway"]
    for target in [b["control_plane"], b["control_plane"]["database"]]:
        changed = copy.deepcopy(b)
        if target is b["control_plane"]:
            changed["control_plane"]["frontend_address"] = address
        else:
            changed["control_plane"]["database"]["address"] = address
        with pytest.raises(ValidationError):
            ServingControlGatewayBinding.model_validate(changed)


def test_control_tls_constructs_verify_full_dsn_and_checks_transport(engine_tls, tmp_path):
    _, _, _, config, _ = engine_tls
    g, _, _ = control_case()
    b = g["binding"]["user_gateway"]
    c = b["control_plane"]
    ca = config["ca_file"]
    sha = hashlib.sha256(open(ca, "rb").read()).hexdigest()
    c["ca_sha256"] = c["database"]["ca_sha256"] = sha
    key = tmp_path / "key.pem"
    key.chmod(0o600)
    password = tmp_path / "password"
    password.write_text("private-db-secret")
    password.chmod(0o600)
    values = {
        "binding": b,
        "ca_file": ca,
        "cert_file": ca,
        "key_file": str(key),
        "database_ca_file": ca,
        "database_user": "api",
        "database_name": "platform",
        "database_password_file": str(password),
    }
    api = SimpleNamespace(
        http=SimpleNamespace(base_url="https://10.1.92.12:6443/"),
        ca_sha256=c["kubernetes"]["ca_sha256"],
    )
    catalog = SimpleNamespace(transports={"cluster": api})
    result = ServingControlTLS.load(values, catalog)
    dsn = conninfo_to_dict(result.database_url)
    assert (
        dsn["sslmode"] == "verify-full"
        and dsn["hostaddr"] == "10.1.92.1"
        and dsn["host"] == "db.unit.internal"
    )
    assert "private-db-secret" not in repr(result)
    for field in ["ca_file", "database_ca_file"]:
        bad = copy.deepcopy(values)
        bad[field] = str(password)
        with pytest.raises(ValueError):
            ServingControlTLS.load(bad, catalog)
    api.http.base_url = "https://10.1.92.12:6444/"
    with pytest.raises(ValueError):
        ServingControlTLS.load(values, catalog)
    api.http.base_url = "https://10.1.92.12:6443/"
    api.ca_sha256 = "f" * 64
    with pytest.raises(ValueError):
        ServingControlTLS.load(values, catalog)
    password.chmod(0o644)
    with pytest.raises(ValueError):
        ServingControlTLS.load(values, catalog)
