"""Real in-memory TLS; TEST stage/current, no host, GPU or source authority."""

# ruff: noqa: F811
import hashlib
import json
import os
import ssl
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.serialization import Encoding
from gpu_platform_agent.runtime_host_owned_command import _Custody
from test_runtime_control_transport import certificates, contexts  # noqa: F401
from test_runtime_original_observation_frame import execution, material, writer

from scripts import runtime_original_native_frame as frame
from scripts.release_pilot_kubernetes_bundle import _certificate


def invalid_material(certificates, fault):
    value = material(certificates)
    if fault == "hostname":
        value["hostname"] = "wrong.invalid"
    elif fault == "untrusted-ca":
        _, ca = _certificate("other-ca", ["other.invalid"], ca=True)
        value["ca_hex"] = ca.public_bytes(Encoding.PEM).hex()
    else:
        role, certificate = {
            "expired-controller": ("controller", "expired"),
            "server-purpose": ("server", "controller"),
            "controller-purpose": ("controller", "server"),
        }[fault]
        value[role + "_certificate_hex"] = Path(certificates[certificate][0]).read_bytes().hex()
        value[role + "_key_hex"] = Path(certificates[certificate][1]).read_bytes().hex()
        value["server_sha256" if role == "server" else "peer_sha256"] = certificates[certificate][2]
    # Shape, keys and DER pins alone cannot establish a usable mutual TLS pair.
    assert frame.observation_tls_inputs(value) == value
    return value


@pytest.mark.parametrize(
    "fault",
    ["hostname", "untrusted-ca", "expired-controller", "server-purpose", "controller-purpose"],
)
def test_unusable_pair_rejected_before_listener_and_native_effects(
    certificates, tmp_path, monkeypatch, fault
):
    value = invalid_material(certificates, fault)
    monkeypatch.setattr(
        frame.socket, "socket", lambda *_a, **_kw: pytest.fail("listener before mutual TLS check")
    )
    before = set(os.listdir("/proc/self/fd"))
    with ExitStack() as stack:
        with pytest.raises((ssl.SSLError, ValueError)):
            frame.bind_original_observation(
                execution(),
                value,
                stage=tmp_path,
                write=writer(tmp_path),
                stack=stack,
                custody=_Custody(stack),
                current=lambda: None,
            )
    assert set(os.listdir("/proc/self/fd")) == before
    # Partial private staging is retained, not interpreted as cleanup permission.
    assert len(list(tmp_path.iterdir())) == 5
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in tmp_path.iterdir())


def test_pair_handshake_has_no_network_FD_or_application_dispatch(certificates, monkeypatch):
    server, client = contexts(certificates)
    value = material(certificates)
    before = deepcopy(value)
    monkeypatch.setattr(
        frame.socket, "socket", lambda *_a, **_kw: pytest.fail("network during TLS preflight")
    )
    descriptors = set(os.listdir("/proc/self/fd"))
    checks = []
    assert (
        frame.observation_tls_preflight(server, client, value, current=lambda: checks.append(True))
        is None
    )
    assert len(checks) > 2 and value == before
    assert set(os.listdir("/proc/self/fd")) == descriptors


@pytest.mark.parametrize("role", ["server", "peer"])
def test_both_exact_DER_pins_rechecked_after_full_mutual_handshake(certificates, role):
    value = material(certificates)
    value[role + "_sha256"] = "e" * 64
    server, client = contexts(certificates)
    with pytest.raises(ValueError):
        frame.observation_tls_preflight(server, client, value, current=lambda: None)


@pytest.mark.parametrize("boundary", ["before", "during", "after"])
def test_current_loss_before_during_or_after_handshake_never_succeeds(certificates, boundary):
    value = material(certificates)
    server, client = contexts(certificates)
    observed = []
    frame.observation_tls_preflight(server, client, value, current=lambda: observed.append(True))
    at = {"before": 1, "during": 3, "after": len(observed)}[boundary]
    checked = []

    def current():
        checked.append(True)
        if len(checked) == at:
            raise PermissionError("TEST original current lost")

    with pytest.raises(PermissionError):
        frame.observation_tls_preflight(server, client, value, current=current)
    assert len(checked) == at


@pytest.mark.parametrize("side", ["server", "client"])
def test_existing_TLS_policy_is_not_weakened_for_preflight(certificates, side):
    server, client = contexts(certificates)
    chosen = server if side == "server" else client
    chosen.minimum_version = ssl.TLSVersion.TLSv1_2
    with pytest.raises(ValueError):
        frame.observation_tls_preflight(
            server, client, material(certificates), current=lambda: None
        )


def test_shared_context_competitors_have_independent_memory_handshakes(certificates, monkeypatch):
    server, client = contexts(certificates)
    value = material(certificates)
    monkeypatch.setattr(
        frame.socket, "socket", lambda *_a, **_kw: pytest.fail("network during TLS preflight")
    )
    before = set(os.listdir("/proc/self/fd"))

    def check_pair(_):
        return frame.observation_tls_preflight(server, client, value, current=lambda: None)

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(check_pair, range(32))) == [None] * 32
    assert set(os.listdir("/proc/self/fd")) == before


def test_fresh_interpreters_recheck_pair_without_cached_receipt_or_network(certificates):
    paths = {
        "ca": certificates["ca"],
        "server": certificates["server"][:2],
        "controller": certificates["controller"][:2],
        "expired": certificates["expired"][:2],
    }
    before = {
        p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
        for p in (paths["ca"], *paths["server"], *paths["controller"], *paths["expired"])
    }
    code = """
import hashlib,json,os,socket,ssl,sys
from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding
from pathlib import Path
from scripts.runtime_original_native_frame import observation_tls_preflight
v=json.loads(sys.stdin.buffer.read())
def context(server):
    c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    c.minimum_version=ssl.TLSVersion.TLSv1_3
    c.verify_mode=ssl.CERT_REQUIRED
    c.load_verify_locations(v['ca'])
    c.load_cert_chain(*v['server' if server else v['caller']])
    if server: c.num_tickets=0
    return c
server,client=context(True),context(False)
def pin(name):
    cert=x509.load_pem_x509_certificate(Path(v[name][0]).read_bytes())
    return hashlib.sha256(cert.public_bytes(Encoding.DER)).hexdigest()
tls=dict(hostname='node.invalid',server_sha256=pin('server'),peer_sha256=pin(v['caller']))
def forbidden(*a,**k): raise AssertionError('network not allowed')
socket.socket=forbidden
before=set(os.listdir('/proc/self/fd'))
try:
    observation_tls_preflight(server,client,tls,current=lambda:None)
    accepted=True
except ssl.SSLError:
    accepted=False
assert set(os.listdir('/proc/self/fd'))==before
print(json.dumps(dict(accepted=accepted)))
"""
    for caller, expected in (("controller", True), ("expired", False), ("controller", True)):
        child = subprocess.run(
            [sys.executable, "-B", "-c", code],
            input=json.dumps(dict(paths, caller=caller)).encode(),
            capture_output=True,
            timeout=30,
            check=True,
        )
        assert json.loads(child.stdout) == {"accepted": expected}
        assert not child.stderr
    assert before == {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
