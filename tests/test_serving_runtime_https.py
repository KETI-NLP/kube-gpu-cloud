"""Real local TLS transport; no cluster resources or credentials."""

import json

import httpx
import pytest
from gpu_platform.adapters.lws_runtime import LwsHTTPS
from gpu_platform.domain.models import Problem
from test_reader_provider_https import tls as tls


def client(tls):
    v = tls.values
    return LwsHTTPS(v["server"], v["ca_file"], v["ca_sha256"], v["token_file"])


def test_tls_fixed_origin_ignores_ambient_proxy_and_does_not_follow_redirect(tls, monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://outside.invalid:1")
    monkeypatch.setenv("SSL_CERT_FILE", "/missing")
    api = client(tls)
    try:
        assert api.request("GET", "/api/v1/namespaces")[0] == 200
        tls.fault = "redirect"
        assert api.request("POST", "/apis/fixture/v1/items", {}) == (302, {})
        assert len(tls.calls) == 2
        tls.token.chmod(0o644)
        with pytest.raises(ValueError, match="private"):
            api.request("GET", "/api/v1/namespaces")
        assert len(tls.calls) == 2
    finally:
        api.close()


@pytest.mark.parametrize(
    "fault", ["invalid-json", "array", "large", "chunked-large", "gzip", "html"]
)
def test_tls_rejects_malformed_and_unbounded_upstream(tls, fault):
    api = client(tls)
    try:
        tls.fault = fault
        with pytest.raises((Problem, ValueError)):
            api.request("GET", "/api/v1/namespaces")
    finally:
        api.close()


def test_tls_ca_pin_and_origin_fail_before_io(tls):
    v = tls.values
    with pytest.raises(ValueError, match="CA pin"):
        LwsHTTPS(v["server"], v["ca_file"], "0" * 64, v["token_file"])
    with pytest.raises(ValueError, match="HTTPS origin"):
        LwsHTTPS("https://user:password@localhost/", v["ca_file"], v["ca_sha256"], v["token_file"])
    assert not tls.calls


@pytest.mark.parametrize("structured", [False, True])
def test_get_retains_structured_object_not_found(tls, structured):
    status = {
        "apiVersion": "v1",
        "kind": "Status",
        "reason": "NotFound",
        "details": {
            "group": "leaderworkerset.x-k8s.io",
            "kind": "leaderworkersets",
            "name": "fixture",
        },
    }
    content_type = "application/json" if structured else "text/plain"
    content = json.dumps(status).encode() if structured else b"404 page not found"
    response = httpx.Response(
        404, headers={"Content-Type": content_type}, stream=httpx.ByteStream(content)
    )
    api = client(tls)
    api.close()
    api.http = httpx.Client(
        base_url="https://fixture.invalid/", transport=httpx.MockTransport(lambda _: response)
    )
    try:
        path = "/apis/leaderworkerset.x-k8s.io/v1/namespaces/demo/leaderworkersets/fixture"
        assert api.request("GET", path) == (404, status if structured else {})
    finally:
        api.close()
