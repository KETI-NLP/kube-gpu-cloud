"""Real local certificate/mutual TLS tests, not cluster or native authority."""

from contextlib import ExitStack
from datetime import UTC, datetime, timedelta

import pytest
from cryptography import x509
from cryptography.x509.oid import ExtendedKeyUsageOID
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_evidence import canonical
from test_runtime_original_observation_frame import writer

from scripts import runtime_original_native_frame as frame
from scripts import runtime_original_operating_tls as module

NOW = datetime(2026, 11, 18, tzinfo=UTC)


def test_fresh_keys_separate_purposes_bounded_validity_and_no_private_receipt(monkeypatch):
    import os
    import subprocess

    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("file IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("external IO"))
    checks = []
    value, public = module.create(
        "test-node", NOW + timedelta(hours=1), current=lambda: checks.append(1), clock=lambda: NOW
    )
    other, _ = module.create(
        "test-node", NOW + timedelta(hours=1), current=lambda: None, clock=lambda: NOW
    )
    assert len(checks) == 4 and value["ca_hex"] != other["ca_hex"]
    assert value["server_key_hex"] != other["server_key_hex"] != value["controller_key_hex"]
    assert not public["source_or_execution_or_accounting_authority"]
    assert public.keys() == {
        "profile",
        "hostname",
        "expires_at",
        "server_sha256",
        "peer_sha256",
        "loopback_only",
        "source_or_execution_or_accounting_authority",
    }
    assert frame.observation_tls_inputs(value, operating=True) == value
    ca = x509.load_pem_x509_certificate(bytes.fromhex(value["ca_hex"]))
    assert ca.extensions.get_extension_for_class(
        x509.BasicConstraints
    ).value == x509.BasicConstraints(ca=True, path_length=0)
    for role, purpose in (
        ("server", ExtendedKeyUsageOID.SERVER_AUTH),
        ("controller", ExtendedKeyUsageOID.CLIENT_AUTH),
    ):
        cert = x509.load_pem_x509_certificate(bytes.fromhex(value[role + "_certificate_hex"]))
        assert list(cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value) == [
            purpose
        ]
        assert cert.not_valid_after_utc == NOW + timedelta(hours=1)
        assert cert.issuer == ca.subject


def test_generated_pair_uses_original_real_TLS_preflight_and_loopback_only(tmp_path):
    now = datetime.now(UTC)
    material, _ = module.create("test-node", now + timedelta(minutes=10), current=lambda: None)
    original = canonical(material)
    with ExitStack() as stack:
        result, client, retained = frame.bind_original_operating(
            dict(bound_profile="gpu-platform-original-gpu-host-execution/v4"),
            material,
            stage=tmp_path,
            write=writer(tmp_path),
            stack=stack,
            custody=_Custody(stack),
            current=lambda: None,
        )
        assert result["operating_control"]["listener"]["address"][0] == "127.0.0.1"
        assert client is not None and retained.operating
    assert canonical(material) == original


@pytest.mark.parametrize(
    "fault",
    ["node", "naive", "expired", "long", "bool", "backwards", "during", "revoked", "return"],
)
def test_rejected_inputs_and_generation_current_loss_return_no_material(fault, monkeypatch):
    node, expiry, times = "test-node", NOW + timedelta(hours=1), [NOW] * 5
    calls = []
    if fault == "node":
        node = "../other"
    elif fault == "naive":
        expiry = NOW.replace(tzinfo=None)
    elif fault == "expired":
        expiry = NOW
    elif fault == "long":
        expiry = NOW + timedelta(hours=4, seconds=1)
    elif fault == "bool":
        expiry = True
    elif fault == "backwards":
        times[-1] = NOW - timedelta(seconds=1)
    elif fault == "during":
        times[-1] = expiry

    def current():
        calls.append(1)
        if fault == "revoked" and len(calls) == 3:
            raise PermissionError("TEST revoked")
        return True if fault == "return" else None

    with pytest.raises((ValueError, PermissionError)):
        module.create(node, expiry, current=current, clock=lambda: times.pop(0))
    assert not times or fault not in {"backwards", "during"}


def test_original_mutual_TLS_rejects_different_generation_controller_before_listener(
    tmp_path, monkeypatch
):
    from scripts.runtime_original_operating_tls import create

    expires = datetime.now(UTC) + timedelta(minutes=10)
    material, _ = create("test-node", expires, current=lambda: None)
    stranger, _ = create("test-node", expires, current=lambda: None)
    material.update(
        {
            k: stranger[k]
            for k in ("controller_certificate_hex", "controller_key_hex", "peer_sha256")
        }
    )
    monkeypatch.setattr(
        frame.socket, "socket", lambda *_a, **_kw: pytest.fail("listener before mutual trust")
    )
    with ExitStack() as stack:
        with pytest.raises((ValueError, OSError)):
            frame.bind_original_operating(
                dict(bound_profile="gpu-platform-original-gpu-host-execution/v4"),
                material,
                stage=tmp_path,
                write=writer(tmp_path),
                stack=stack,
                custody=_Custody(stack),
                current=lambda: None,
            )
