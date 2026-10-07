"""Real /tmp source/signature/loopback TLS; central/native/GPU positives TEST.

No actual pilot object/source/permission, fence, physical return or settlement.
"""

import hashlib
import http.client
import ssl
import urllib.error
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError, KubernetesHTTPS
from gpu_platform_agent.runtime_allocation_source import (
    AllocationSourceError,
    RuntimeAllocationSource,
)
from gpu_platform_agent.runtime_allocation_source import (
    inputs as source_inputs,
)
from gpu_platform_evidence import digest
from test_allocation_outbox import Remote
from test_nri_s1_pilot_transport import tls_files
from test_observation_remote import tls_origin as tls_origin
from test_runtime_allocation_source import original as original
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target


def config(origin, tmp_path, *, proxy=False):
    url, ca, state = origin
    token = tmp_path / "TLS-token"
    token.write_text("scoped-token")
    token.chmod(0o600)
    state["TEST_protocol"] = lambda method, path, body: (200, {"items": []})
    return dict(
        server=url + ("/k8s/clusters/local" if proxy else ""),
        ca_file=str(ca),
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        token_file=str(token),
        connect_address="127.0.0.1",
    )


@pytest.mark.parametrize("kind", ["allocation", "release", "kubernetes"])
def test_concrete_ports_use_literal_destination_and_original_TLS_origin(
    tls_origin, tmp_path, monkeypatch, kind
):
    value = config(tls_origin, tmp_path, proxy=kind == "kubernetes")
    monkeypatch.setenv("https_proxy", "http://credential-leak.invalid:1")
    if kind == "kubernetes":
        port = KubernetesHTTPS(value)
        assert port.request("GET", "/api/v1/nodes") == {"items": []}
        path = "/k8s/clusters/local/api/v1/nodes"
    else:
        port = AuthorityRemote(
            kind,
            value.pop("server"),
            "scoped-token",
            **{k: v for k, v in value.items() if k != "token_file"},
        )
        assert port.list_sessions() == {"items": []}
        path = f"/internal/v1/{kind}-authority-sessions"
    url, _, state = tls_origin
    assert state["sni"] == ["observation.pilot.test"]
    assert state["requests"] == [("GET", path, url.removeprefix("https://"))]


@pytest.mark.parametrize("bad", ["hostname", "CA", "redirect"])
@pytest.mark.parametrize("kind", ["authority", "kubernetes"])
def test_literal_pin_never_disables_certificate_or_redirect_guards(tls_origin, tmp_path, bad, kind):
    value = config(tls_origin, tmp_path)
    if bad == "hostname":
        value["server"] = value["server"].replace("observation.pilot.test", "wrong.pilot.test")
    elif bad == "CA":
        other = tmp_path / "other"
        other.mkdir()
        ca, _ = tls_files(other)
        ca.chmod(0o600)  # TEST artifact must meet the unchanged authority file policy.
        value.update(ca_file=str(ca), ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest())
    else:
        tls_origin[2]["TEST_protocol"] = lambda *_: (302, {})
    if kind == "authority":
        port = AuthorityRemote(
            "allocation",
            value.pop("server"),
            "scoped-token",
            **{k: v for k, v in value.items() if k != "token_file"},
        )
        call = port.list_sessions
    else:
        port = KubernetesHTTPS(value)

        def call():
            return port.request("GET", "/api/v1/nodes")

    if bad == "redirect":
        with pytest.raises(RuntimeError if kind == "authority" else KubernetesError):
            call()
        assert len(tls_origin[2]["requests"]) == 1
    else:
        with pytest.raises(urllib.error.URLError) as result:
            call()
        assert isinstance(result.value.reason, ssl.SSLCertVerificationError)
        assert tls_origin[2]["requests"] == []


def test_actual_TLS_lost_ack_existing_source_restart_lookup_not_duplicate_POST(
    tls_origin, original, tmp_path
):
    declared, registered, item = original
    transport = config(tls_origin, tmp_path)
    declared["transport"] = transport
    backend = Remote(registered)  # Explicit TEST central receipt, all authority false.
    lost = [False]

    def protocol(method, path, body):
        prefix = "/internal/v1/allocation-authority-sessions"
        if method == "POST":
            assert path == "/internal/v1/allocation-authority-snapshots" and not lost[0]
            backend.append_snapshot(body)
            lost[0] = True
            return 0, None
        if path == prefix:
            return 200, backend.list_sessions()
        suffix = path.removeprefix(prefix + "/").split("/")
        result = (
            backend.get_receipt(suffix[0], int(suffix[2]))
            if len(suffix) == 3
            else backend.get_session(suffix[0])
        )
        return (200, result) if result is not None else (404, {})

    tls_origin[2]["TEST_protocol"] = protocol
    source = RuntimeAllocationSource(declared)
    with pytest.raises(http.client.RemoteDisconnected):
        source.box.flush(source.remote)
    assert source.box.status()["acknowledged"] == 0
    raw_before = source.box.c.execute("SELECT raw,envelope FROM snapshots").fetchall()
    source.close()
    restarted = RuntimeAllocationSource(declared)
    try:
        result = restarted.box.flush(restarted.remote)
        assert result["acknowledged"] == result["retained"] == 1 and result["delivered"] == 1
        assert not any(
            result[k] for k in ("accounting_eligible", "release_verified", "execution_enabled")
        )
        assert (
            restarted.box.c.execute("SELECT raw,envelope FROM snapshots").fetchall() == raw_before
        )
        assert restarted.box.flush(restarted.remote)["delivered"] == 0
        assert sum(method == "POST" for method, *_ in tls_origin[2]["requests"]) == 1
        assert backend.get_session(item["session_id"])["head_hash"] == digest(item)
    finally:
        restarted.close()


def test_missing_existing_source_not_created_by_fixed_TLS_declaration(
    tls_origin, original, tmp_path
):
    declared, *_ = original
    declared["transport"] = config(tls_origin, tmp_path)
    declared["directory"] += "-missing"
    with pytest.raises(AllocationSourceError):
        RuntimeAllocationSource(declared)
    assert not Path(declared["directory"]).exists() and tls_origin[2]["requests"] == []


def test_fixed_destination_change_rejected_before_network(tls_origin, tmp_path):
    value = config(tls_origin, tmp_path)
    port = AuthorityRemote(
        "allocation",
        value.pop("server"),
        "scoped-token",
        **{k: v for k, v in value.items() if k != "token_file"},
    )
    port.connect_address = "127.0.0.2"
    with pytest.raises(ValueError, match="AuthorityDestinationChanged"):
        port.list_sessions()
    assert tls_origin[2]["requests"] == []


@pytest.mark.parametrize(
    "bad",
    [None, "localhost", "127.1", " 127.0.0.1", "0.0.0.0", "::", "ff02::1", "fe80::1%eth0", True],
)
@pytest.mark.parametrize("part", ["source", "permission", "kubernetes"])
def test_invalid_optional_literal_in_closed_execution_rejected_before_IO(
    declaration, monkeypatch, bad, part
):
    value = declaration["source"]["transport"] if part == "source" else declaration[part]
    value["server"] = "https://central.invalid"
    value["ca_file"], value["ca_sha256"] = "/TEST/CA", "a" * 64
    value["connect_address"] = bad
    monkeypatch.setattr(__import__("os"), "open", lambda *_a, **_k: pytest.fail("IO"))
    with pytest.raises(execution.GPUHostExecutionError):
        execution.inputs(declaration)


@pytest.mark.parametrize("path", ["/k8s/clusters/local", "/k8s/clusters/c-m-abcdef", "", "/"])
def test_approved_fixed_proxy_path_preserves_closed_execution_and_distinct_credentials(
    declaration, path
):
    declaration["kubernetes"].update(
        server="https://rancher.pilot.test" + path, connect_address="10.1.92.12"
    )
    for transport in (declaration["source"]["transport"], declaration["permission"]):
        transport["connect_address"] = "10.1.92.1"
    detached = execution.inputs(declaration)
    assert detached["kubernetes"]["server"].endswith(path)
    assert (
        detached["permission"]["connect_address"]
        == detached["source"]["transport"]["connect_address"]
    )
    assert detached["permission"]["token_file"] != detached["source"]["transport"]["token_file"]
    declaration["permission"]["connect_address"] = "10.1.92.99"
    assert detached["permission"]["connect_address"] == "10.1.92.1"
    with pytest.raises(execution.GPUHostExecutionError):
        execution.inputs(declaration)


@pytest.mark.parametrize(
    "path",
    [
        "/other",
        "/k8s/clusters/",
        "/k8s/clusters/LOCAL",
        "/k8s/clusters/local/",
        "/k8s/clusters/local/api",
        "/k8s/clusters/%6cocal",
        "/k8s/clusters/../local",
        "/k8s/clusters/local?x=1",
        "/k8s/clusters/local#x",
    ],
)
def test_arbitrary_or_ambiguous_proxy_prefix_is_not_adopted(declaration, path):
    declaration["kubernetes"]["server"] = "https://rancher.pilot.test" + path
    with pytest.raises(execution.GPUHostExecutionError):
        execution.inputs(declaration)


def test_HTTP_literal_override_rejected_even_for_local_origins(original, monkeypatch):
    declared, *_ = original
    declared["transport"]["connect_address"] = "127.0.0.1"
    monkeypatch.setattr(__import__("os"), "open", lambda *_a, **_k: pytest.fail("IO"))
    with pytest.raises(AllocationSourceError):
        source_inputs(declared)
    with pytest.raises(ValueError, match="PinnedAuthorityTLSRequired"):
        AuthorityRemote("allocation", "http://127.0.0.1", "TEST", connect_address="127.0.0.1")
    with pytest.raises(ProtocolError, match="pinned Kubernetes HTTPS"):
        KubernetesHTTPS(dict(server="http://127.0.0.1", connect_address="127.0.0.1"))


def test_CA_replacement_after_read_cannot_substitute_SSL_trust(tls_origin, tmp_path, monkeypatch):
    value = config(tls_origin, tmp_path)
    original = ssl.create_default_context
    seen = []

    def context(*_args, **kwargs):
        assert set(kwargs) == {"cadata"}
        seen.append(hashlib.sha256(kwargs["cadata"].encode()).hexdigest())
        Path(value["ca_file"]).write_text("TEST replaced path after pinned read")
        return original(**kwargs)

    monkeypatch.setattr(ssl, "create_default_context", context)
    port = KubernetesHTTPS(value)
    assert port.request("GET", "/api/v1/nodes") == {"items": []} and seen == [value["ca_sha256"]]
