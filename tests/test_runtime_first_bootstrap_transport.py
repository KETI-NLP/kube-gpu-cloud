"""Pure TLS destination admission, not native/cluster/physical authority."""

import ast
import inspect
import os
import socket
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_evidence import canonical

from scripts import runtime_original_installer_startup as startup
from scripts import runtime_original_native_frame as frame


@pytest.fixture
def value():
    return dict(
        stage="/var/lib/gpu-platform/runtime-first-stage-TEST",
        bootstrap_connect_address="10.1.92.12",
        target=dict(
            contract="gpu-platform-nri-s1-pilot-target/v3",
            context="TEST-local",
            server="https://rancher.TEST.invalid/k8s/clusters/local",
            ca_sha256="a" * 64,
            cluster_uid=str(uuid4()),
            system_namespace="test-system",
            system_namespace_uid=str(uuid4()),
            trial_namespace="test-user",
            trial_namespace_uid=str(uuid4()),
            node="test-node",
            node_uid=str(uuid4()),
            boot_id=str(uuid4()),
            architecture="arm64",
        ),
    )


def no_io(monkeypatch):
    def denied(*_a, **_kw):
        pytest.fail("pure transport input check attempted IO")

    monkeypatch.setattr(os, "open", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(socket, "create_connection", denied)


@pytest.mark.parametrize("address", ["10.1.92.12", "2001:db8::12"])
def test_literal_separate_from_original_server_SNI_CA_without_IO(value, monkeypatch, address):
    value["bootstrap_connect_address"] = address
    before = canonical(value)
    no_io(monkeypatch)
    result = frame.first_bootstrap_transport_inputs(value)
    assert result == dict(
        ca_file=value["stage"] + "/bootstrap-ca.pem",
        token_file=value["stage"] + "/bootstrap.token",
        connect_address=address,
    )
    assert canonical(value) == before
    assert startup.packet(value).count(b"\n") == 2


@pytest.mark.parametrize(
    "address",
    [
        "rancher.TEST.invalid",
        "10.1.92.12:443",
        "10.1.92.999",
        " 10.1.92.12",
        "10.1.92.12/24",
        "",
        None,
        True,
    ],
)
def test_invalid_destination_rejected_before_packet_or_credentials(value, monkeypatch, address):
    value["bootstrap_connect_address"] = address
    before = canonical(value)
    no_io(monkeypatch)
    with pytest.raises((ValueError, ProtocolError)):
        startup.packet(value)
    assert canonical(value) == before


@pytest.mark.parametrize(
    "fault", ["relative-stage", "stage-traversal", "target-UID", "target-CA", "namespace", "extra"]
)
def test_original_stage_and_target_policy_not_repaired(value, monkeypatch, fault):
    if fault == "relative-stage":
        value["stage"] = "relative"
    elif fault == "stage-traversal":
        value["stage"] += "/../other"
    elif fault == "target-UID":
        value["target"]["node_uid"] = value["target"]["cluster_uid"]
    elif fault == "target-CA":
        value["target"]["ca_sha256"] = "wrong"
    elif fault == "namespace":
        value["target"]["trial_namespace"] = value["target"]["system_namespace"]
    else:
        value["target"]["approved"] = True
    before = canonical(value)
    no_io(monkeypatch)
    with pytest.raises((ValueError, ProtocolError)):
        frame.first_bootstrap_transport_inputs(value)
    assert canonical(value) == before


def test_concurrent_checks_and_reconstructed_input_do_not_change_policy(value):
    before = canonical(value)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda _: frame.first_bootstrap_transport_inputs(value), range(32)))
    assert all(row == rows[0] for row in rows)
    assert frame.first_bootstrap_transport_inputs(deepcopy(value)) == rows[0]
    assert canonical(value) == before


def test_frame_checks_transport_before_private_write_and_unknown_has_no_effect_retry():
    tree = ast.parse(inspect.getsource(frame._main))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    checked = next(n.lineno for n in calls if n.func.id == "first_bootstrap_transport_inputs")
    assert checked < min(n.lineno for n in calls if n.func.id == "write")
    # Same public packet constructor: no restart or private-file write path.
    code = inspect.getsource(frame.first_bootstrap_transport_inputs)
    assert "getaddrinfo" not in code and "open(" not in code


def test_legacy_minimal_packet_fixture_unchanged():
    assert startup.packet(dict(TEST_only=True)).count(b"\n") == 2
