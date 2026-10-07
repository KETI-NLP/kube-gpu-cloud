"""Real loopback TLS only, not actual pilot rights/GPU/settlement acceptance."""

import hashlib
import ssl
import urllib.error

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig
from gpu_platform_agent.observation_remote import ObservationRemote
from gpu_platform_agent.pinned_https import PinnedHTTPSConnection
from gpu_platform_agent.runtime_gpu_host_bootstrap import transport_inputs
from test_nri_s1_pilot_transport import tls_files
from test_nri_s1_preflight import pilot_fixture
from test_observation_remote import tls_origin as tls_origin
from test_runtime_gpu_host_bootstrap import inputs


def transport(origin, tmp_path, *, wrong_name=False):
    url, ca, state = origin
    state["receipt"] = {"items": []}
    _, target, _ = pilot_fixture()
    target["server"] = (
        url.replace("observation.pilot.test", "wrong.pilot.test") if wrong_name else url
    )
    target["ca_sha256"] = hashlib.sha256(ca.read_bytes()).hexdigest()
    token = tmp_path / "pilot-token"
    token.write_text("scoped-token")
    token.chmod(0o600)
    return PilotKubernetesHTTPS(
        PilotTLSConfig(target, ca_file=str(ca), token_file=str(token), connect_address="127.0.0.1")
    )


def test_literal_dial_preserves_sni_hostname_host_and_blocks_ambient_proxy(
    tls_origin, tmp_path, monkeypatch
):
    monkeypatch.setenv("https_proxy", "http://credential-leak.invalid:1")
    url, _, state = tls_origin
    port = transport(tls_origin, tmp_path)
    assert port.request("GET", "/api/v1/TEST/receipts/1") == {"items": []}
    assert state["sni"] == ["observation.pilot.test"]
    assert state["requests"] == [("GET", "/api/v1/TEST/receipts/1", url.removeprefix("https://"))]
    assert port.scope_verified is False
    with pytest.raises(ProtocolError, match="scope not verified"):
        port.request("POST", "/api/v1/namespaces", {})
    assert len(state["requests"]) == 1


def test_literal_destination_cannot_bypass_hostname_certificate(tls_origin, tmp_path):
    port = transport(tls_origin, tmp_path, wrong_name=True)
    with pytest.raises(urllib.error.URLError) as result:
        port.request("GET", "/api/v1/TEST/receipts/1")
    assert isinstance(result.value.reason, ssl.SSLCertVerificationError)
    assert tls_origin[2]["requests"] == []


def test_literal_destination_cannot_bypass_CA(tls_origin, tmp_path):
    port = transport(tls_origin, tmp_path)
    other = tmp_path / "other-CA"
    other.mkdir()
    ca, _ = tls_files(other)
    target = port.target | dict(ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest())
    port = PilotKubernetesHTTPS(
        PilotTLSConfig(
            target,
            ca_file=str(ca),
            token_file=port.config["token_file"],
            connect_address="127.0.0.1",
        )
    )
    with pytest.raises(urllib.error.URLError) as result:
        port.request("GET", "/api/v1/TEST/receipts/1")
    assert isinstance(result.value.reason, ssl.SSLCertVerificationError)
    assert tls_origin[2]["requests"] == []


def test_literal_destination_never_follows_credential_redirect(tls_origin, tmp_path):
    port = transport(tls_origin, tmp_path)
    tls_origin[2]["status"] = 302
    with pytest.raises(KubernetesError) as result:
        port.request("GET", "/api/v1/TEST/receipts/1")
    assert result.value.status == 302 and len(tls_origin[2]["requests"]) == 1


@pytest.mark.parametrize(
    "address",
    [
        "localhost",
        "127.1",
        "127.00.0.1",
        " 127.0.0.1",
        "::",
        "0.0.0.0",
        "224.0.0.1",
        "ff02::1",
        "fe80::1%eth0",
        1,
        True,
    ],
)
def test_nonliteral_or_unsafe_destination_rejected_before_IO(tmp_path, address):
    value = inputs(tmp_path)
    with pytest.raises(ProtocolError, match="literal pilot TLS destination"):
        transport_inputs(
            value["bootstrap_credentials"] | dict(connect_address=address),
            value["journal"]["host_bootstrap"],
        )


@pytest.mark.parametrize("address", ["10.1.92.12", "127.0.0.1", "::1", "2001:db8::1"])
def test_explicit_literal_pin_is_detached_and_in_existing_bootstrap_config_hash(tmp_path, address):
    value = inputs(tmp_path)
    credentials = value["bootstrap_credentials"] | dict(connect_address=address)
    declared = value["journal"]["host_bootstrap"]
    detached = transport_inputs(credentials, declared)
    credentials["connect_address"] = "10.1.92.99"
    config = PilotTLSConfig(declared["target"], **detached)
    assert config["connect_address"] == address and detached["connect_address"] == address


def test_observation_relay_remains_loopback_only_after_shared_helper_extraction(tls_origin):
    url, ca, _ = tls_origin
    with pytest.raises(ValueError, match="ObservationLoopbackAddressRequired"):
        ObservationRemote(
            url,
            "TEST",
            connect_address="10.1.92.12",
            ca_file=ca,
            ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        )


def test_connection_rejects_proxy_tunnel_before_socket():
    port = PinnedHTTPSConnection(
        "pilot.test", connect_address="127.0.0.1", context=ssl.create_default_context()
    )
    port.set_tunnel("credential-leak.invalid")
    with pytest.raises(ValueError, match="PinnedHTTPSProxyRejected"):
        port.connect()
