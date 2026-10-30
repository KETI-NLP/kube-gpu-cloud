"""Fixed-address OIDC and v2 control policy; local/mocked routing is not cluster proof."""

import copy
import hashlib
import json
import socket
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from gpu_platform.adapters.oidc import OidcConfig, OidcVerifier
from gpu_platform.adapters.serving_gateway_network import policies
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime
from gpu_platform.adapters.user_serving_catalog import UserServingCatalog
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.serving_gateway import (
    ServingControlGatewayBindingV2,
    serving_gateway_binding,
)
from pydantic import ValidationError
from test_oidc_verifier import AUDIENCE, ISSUER, access_token, jwk
from test_oidc_verifier import signing_keys as signing_keys
from test_pilot_user_lws_tls import tls_material as tls_material
from test_serving_control_network import control_case
from test_workload_compiler import NOW


def case():
    group, api, route = control_case()
    binding = group["binding"]["user_gateway"]
    binding["contract"] = "user-serving-control-gateway-binding-v2"
    control = binding["control_plane"]
    control["contract"] = "user-serving-control-plane-v2"
    control["identity"] = {
        "address": "10.42.1.30",
        "port": 443,
        "server_name": "identity.example.test",
        "ca_sha256": control["ca_sha256"],
    }
    _, client = policies(
        group,
        binding,
        gateway_name="engine",
        client_name="client",
        dns_pod_labels=route["dns_pod_labels"],
    )
    api.objects["/apis/networking.k8s.io/v1/namespaces/gateway-test/networkpolicies"]["items"][0][
        "spec"
    ] = client["spec"]
    return group, api, route


def test_v2_allows_only_one_additional_identity_IP_and_exact_HTTPS_port():
    group, api, route = case()
    assert isinstance(
        serving_gateway_binding(group["binding"]["user_gateway"]), ServingControlGatewayBindingV2
    )
    assert UserLwsRuntime(api, route, clock=lambda: NOW).check(group)["live_verified"]
    entries = api.objects["/apis/networking.k8s.io/v1/namespaces/gateway-test/networkpolicies"][
        "items"
    ]
    assert entries[0]["spec"]["egress"][-1] == {
        "to": [{"ipBlock": {"cidr": "10.42.1.30/32"}}],
        "ports": [{"protocol": "TCP", "port": 443}],
    }


@pytest.mark.parametrize(
    "fault", ("missing", "broad-IP", "all-ports", "wrong-port", "extra-policy", "route-downgrade")
)
def test_identity_policy_or_route_drift_rejected_before_create(fault):
    group, api, route = case()
    entries = api.objects["/apis/networking.k8s.io/v1/namespaces/gateway-test/networkpolicies"][
        "items"
    ]
    rule = entries[0]["spec"]["egress"][-1]
    if fault == "missing":
        entries[0]["spec"]["egress"].pop()
    elif fault == "broad-IP":
        rule["to"][0]["ipBlock"]["cidr"] = "0.0.0.0/0"
    elif fault == "all-ports":
        del rule["ports"]
    elif fault == "wrong-port":
        rule["ports"][0]["port"] = 8443
    elif fault == "extra-policy":
        entries.append({})
    else:
        route["contract"] = "user-serving-gateway-route-v1"
    with pytest.raises(Problem):
        UserLwsRuntime(api, route, clock=lambda: NOW).check(group)
    assert all(call[0] == "GET" for call in api.calls)


def test_old_control_contract_is_not_silently_extended_with_identity():
    group, _, _ = case()
    value = copy.deepcopy(group["binding"]["user_gateway"])
    value["contract"] = "user-serving-control-gateway-binding-v1"
    value["control_plane"]["contract"] = "user-serving-control-plane-v1"
    with pytest.raises(ValidationError):
        serving_gateway_binding(value)


def test_v2_placement_requires_exact_local_control_binding():
    group, _, _ = case()
    binding = group["binding"]["user_gateway"]
    cluster = str(uuid4())
    transport = SimpleNamespace(
        http=SimpleNamespace(base_url="https://10.1.92.12:6443/"), ca_sha256="f" * 64
    )
    catalog = UserServingCatalog({cluster: transport})
    profile = {"runtime": {"cluster_uid": cluster}, "gateway": binding}
    with pytest.raises(Problem) as unavailable:
        catalog.placement_stamp(profile)
    assert unavailable.value.code == "UserServingPlacementCatalogChanged"
    catalog.control_binding = copy.deepcopy(binding)
    first = catalog.placement_stamp(profile)
    assert len(first) == 64
    catalog.control_binding["control_plane"]["identity"]["port"] = 8443
    with pytest.raises(Problem):
        catalog.placement_stamp(profile)


def test_v2_engine_cannot_bypass_local_control_binding_before_profile_lookup():
    group, _, _ = case()
    catalog = UserServingCatalog({})
    with pytest.raises(ValueError, match="locally approved control binding"):
        catalog.engine(str(uuid4()), group)
    catalog.control_binding = copy.deepcopy(group["binding"]["user_gateway"])
    catalog.control_binding["control_plane"]["identity"]["port"] = 8443
    with pytest.raises(ValueError, match="locally approved control binding"):
        catalog.engine(str(uuid4()), group)


@pytest.mark.parametrize(
    "address",
    (
        "127.0.0.1",
        "0.0.0.0",
        "169.254.169.254",
        "224.0.0.1",
        "::1",
        "fe80::1",
        "10.1.92.1/32",
        True,
    ),
)
def test_fixed_OIDC_address_is_specific_unicast_and_never_ambient(address, tls_material):
    ca = tls_material["GPU_PLATFORM_TLS_CA"]
    with pytest.raises((ValueError, TypeError)):
        OidcConfig(
            ISSUER,
            AUDIENCE,
            ISSUER + "/keys",
            ca_file=ca,
            ca_sha256=hashlib.sha256(Path(ca).read_bytes()).hexdigest(),
            connect_address=address,
        )


def test_fixed_address_requires_explicit_pinned_CA():
    with pytest.raises(ValueError, match="pinned CA"):
        OidcConfig(ISSUER, AUDIENCE, ISSUER + "/keys", connect_address="10.42.1.30")


def test_fixed_address_preserves_issuer_Host_SNI_path_and_never_sends_a_token(
    tls_material, signing_keys
):
    ca = tls_material["GPU_PLATFORM_TLS_CA"]
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(200, json={"keys": [jwk(signing_keys[0])]})

    config = OidcConfig(
        ISSUER,
        AUDIENCE,
        "https://engine.unit.internal:9443/keys",
        ca_file=ca,
        ca_sha256=hashlib.sha256(Path(ca).read_bytes()).hexdigest(),
        connect_address="10.42.1.30",
    )
    verifier = OidcVerifier(config, transport=httpx.MockTransport(respond))
    assert verifier.verify(access_token(signing_keys[0])) == (ISSUER, "external-alice")
    assert len(calls) == 1
    request = calls[0]
    assert str(request.url) == "https://10.42.1.30:9443/keys"
    assert request.headers["Host"] == "engine.unit.internal:9443"
    assert request.extensions["sni_hostname"] == "engine.unit.internal"
    assert not any(k in request.headers for k in ("Authorization", "Cookie"))


@pytest.mark.parametrize("hostname", ("engine.unit.internal", "wrong.invalid"))
def test_fixed_address_real_TLS_uses_DNS_identity_with_fixture_only_routing(
    tls_material, signing_keys, monkeypatch, hostname
):
    ca = tls_material["GPU_PLATFORM_TLS_CA"]
    calls = []
    names = []
    destinations = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            calls.append((self.path, dict(self.headers)))
            body = json.dumps({"keys": [jwk(signing_keys[0])]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(ca, tls_material["GPU_PLATFORM_TLS_KEY"])
    context.set_servername_callback(lambda _s, name, _c: names.append(name))
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    original = socket.create_connection

    def route(address, *args, **kwargs):
        assert address == ("10.42.1.30", server.server_port)
        destinations.append(address)
        return original(("127.0.0.1", server.server_port), *args, **kwargs)

    monkeypatch.setattr(socket, "create_connection", route)
    config = OidcConfig(
        ISSUER,
        AUDIENCE,
        f"https://{hostname}:{server.server_port}/keys",
        ca_file=ca,
        ca_sha256=hashlib.sha256(Path(ca).read_bytes()).hexdigest(),
        connect_address="10.42.1.30",
    )
    try:
        verifier = OidcVerifier(config)
        if hostname == "wrong.invalid":
            with pytest.raises(Problem) as failure:
                verifier.verify(access_token(signing_keys[0]))
            assert failure.value.code == "IdentityProviderUnavailable" and calls == []
        else:
            assert verifier.verify(access_token(signing_keys[0])) == (ISSUER, "external-alice")
            assert calls[0][0] == "/keys" and "Authorization" not in calls[0][1]
        assert destinations == [("10.42.1.30", server.server_port)] and names == [hostname]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        assert not thread.is_alive()
