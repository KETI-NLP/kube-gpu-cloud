"""Local TLS and borrowed CPU pipes; no actual host/native/GPU acceptance."""

# ruff: noqa: F811

import os
import time
from contextlib import ExitStack
from types import SimpleNamespace

import pytest
import test_runtime_original_installer_port as peer
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_operating_control import EXECUTION_PROFILE, PROFILE
from gpu_platform_evidence import canonical
from test_runtime_control_transport import certificates  # noqa: F401
from test_runtime_original_observation_frame import material, writer

from scripts import runtime_original_installer_startup as startup
from scripts import runtime_original_native_frame as frame

factory = peer.factory


def test_bootstrap_journal_does_not_require_replaced_kubelet_to_be_alive():
    calls = []
    kubelet = SimpleNamespace(inspect=lambda: calls.append("original-live"))
    driver = SimpleNamespace(
        activation_attempted=True, _activation_owner=lambda: calls.append("retained-pidfd")
    )

    frame.bootstrap_kubelet_current(kubelet, driver, False)
    frame.bootstrap_kubelet_current(kubelet, driver, True)

    assert calls == ["original-live", "retained-pidfd"]
    with pytest.raises(ValueError):
        frame.bootstrap_kubelet_current(kubelet, None, True)


def operating_material(certificates):
    value = material(certificates)
    value["profile"] = frame.OPERATING_TLS
    return value


def execution():
    return dict(bound_profile=EXECUTION_PROFILE)


def test_operating_TLS_is_separate_explicit_packet_and_rejects_old_profile(certificates):
    value = operating_material(certificates)
    supplied = dict(operating_tls=value, template=dict(execution=execution()))
    raw = startup.packet(supplied)
    assert raw.count(b"\n") == 2 and value["server_key_hex"].encode() in raw
    assert canonical(supplied) == canonical(
        dict(operating_tls=value, template=dict(execution=execution()))
    )
    for bad in (
        {**supplied, "observation_tls": material(certificates)},
        {**supplied, "operating_tls": material(certificates)},
        {**supplied, "template": {"execution": {"bound_profile": "unknown"}}},
    ):
        with pytest.raises(ValueError):
            startup.packet(bad)
    with pytest.raises(ValueError):
        frame.observation_tls_inputs(value)


def test_no_option_creates_no_listener_or_files_and_rejects_supplied_FD():
    value = execution()
    result, client, retained = frame.bind_original_operating(
        value, None, stage=None, write=None, stack=None, custody=None, current=None
    )
    assert result == value and result is not value and client is retained is None
    value["operating_control"] = {}
    with pytest.raises(ValueError):
        frame.bind_original_operating(
            value, None, stage=None, write=None, stack=None, custody=None, current=None
        )


@pytest.mark.parametrize(
    "fault",
    ["profile", "physical", "capture", "observation", "server-key", "controller-key", "revoked"],
)
def test_bad_or_mixed_operating_policy_never_binds(certificates, tmp_path, monkeypatch, fault):
    value, tls = execution(), operating_material(certificates)
    if fault == "profile":
        tls["profile"] = frame.OBSERVATION_TLS
    elif fault == "physical":
        value["bound_profile"] = "gpu-platform-original-gpu-host-execution/v3"
    elif fault == "capture":
        value["target_driver_observation"] = "TEST"
    elif fault == "observation":
        value["observation_control"] = {}
    elif fault.endswith("-key"):
        tls[fault.split("-")[0] + "_key_hex"] = open(certificates["stranger"][1], "rb").read().hex()

    def current():
        if fault == "revoked":
            raise PermissionError("TEST revoked")

    monkeypatch.setattr(
        frame.socket,
        "socket",
        lambda *_a, **_kw: pytest.fail("listener before full policy/TLS/current"),
    )
    with ExitStack() as stack:
        with pytest.raises((ValueError, OSError)):
            frame.bind_original_operating(
                value,
                tls,
                stage=tmp_path,
                write=writer(tmp_path),
                stack=stack,
                custody=_Custody(stack),
                current=current,
            )


def test_original_loopback_TLS_and_files_are_same_stage_and_owned_duplicates(
    certificates, tmp_path
):
    value = execution()
    before = canonical(value)
    descriptors = set(os.listdir("/proc/self/fd"))
    with ExitStack() as stack:
        result, client, retained = frame.bind_original_operating(
            value,
            operating_material(certificates),
            stage=tmp_path,
            write=writer(tmp_path),
            stack=stack,
            custody=_Custody(stack),
            current=lambda: None,
        )
        control = result["operating_control"]
        assert control["profile"] == PROFILE and control["listener"]["address"][0] == "127.0.0.1"
        assert retained.operating and retained.value == control
        assert retained.listener.fileno() != control["listener"]["fd"]
        assert all(
            path.name.startswith("operating-") and path.stat().st_mode & 0o777 == 0o600
            for path in tmp_path.iterdir()
        )
        assert canonical(value) == before and "observation_control" not in result
    assert set(os.listdir("/proc/self/fd")) == descriptors


@pytest.mark.parametrize("fault", ["before-write", "after-write", "after-retain"])
def test_current_loss_preserves_partial_record_without_listener_or_retry(
    certificates, tmp_path, monkeypatch, fault
):
    import gpu_platform_agent.runtime_observation_lifetime as lifetime

    active = [fault != "before-write"]
    descriptors = set(os.listdir("/proc/self/fd"))

    def current():
        if not active[0]:
            raise PermissionError("TEST revoked")

    original = lifetime.retain_installation

    def write(name, raw):
        writer(tmp_path)(name, raw)
        if fault == "after-write":
            active[0] = False

    def retain(*args):
        result = original(*args)
        active[0] = False
        return result

    if fault == "after-retain":
        monkeypatch.setattr(lifetime, "retain_installation", retain)
    with ExitStack() as stack:
        with pytest.raises(PermissionError):
            frame.bind_original_operating(
                execution(),
                operating_material(certificates),
                stage=tmp_path,
                write=write,
                stack=stack,
                custody=_Custody(stack),
                current=current,
            )
    assert set(os.listdir("/proc/self/fd")) == descriptors
    assert len(list(tmp_path.iterdir())) == (
        0 if fault == "before-write" else 1 if fault == "after-write" else 5
    )


@pytest.fixture
def operating_peer(factory, monkeypatch):
    assert peer.PEER.count("if op=='observation':") == 1
    monkeypatch.setattr(
        peer,
        "PEER",
        peer.PEER.replace("if op=='observation':", "if op in {'observation','operating'}:"),
    )
    return factory


def test_original_operating_pipe_keeps_pending_reply_and_never_reconstructs(operating_peer):
    port, child = operating_peer("delay", timeout=0.02)
    request = dict(operation="observation-reference")
    with pytest.raises(TimeoutError):
        port.operating(request)
    assert port.pending == "operating" and port.child is child
    with pytest.raises(ValueError):
        port.operating(request)
    time.sleep(0.2)  # This TEST peer's bounded delayed response, no native retry.
    port.timeout = 1
    response = port.receive_pending()
    assert response["result"]["operation"] == "observation-reference" and port.pending is None
    assert port.child is child and port.pending_observation is None
    port.close()


@pytest.mark.parametrize(
    "fault", ["observation-binding", "observation-target", "observation-authority", "failed", "EOF"]
)
def test_bad_original_operating_response_keeps_original_handles_no_new_attempt(
    operating_peer, fault
):
    port, child = operating_peer(fault)
    request = dict(operation="allocation-flush", target_sha256="a" * 64, custody_sha256="b" * 64)
    with pytest.raises((ValueError, EOFError)):
        port.operating(request)
    assert port.child is child and not port.close_attempted
    if fault != "failed":
        assert port.transport_rejected and port.pending == "operating"


@pytest.mark.parametrize(
    "operation", ["create", "start", "device-allow", "release-physical", "rm-history-finish-exited"]
)
def test_forbidden_request_rejected_before_original_pipe_write(operating_peer, operation):
    port, _ = operating_peer()
    with pytest.raises(ValueError):
        port.operating(dict(operation=operation, target_sha256="a" * 64, custody_sha256="b" * 64))
    assert port.pending is None and not port.effects
    assert port.current()["activation_attempted"] is False
    port.close()


def test_old_observation_request_cannot_use_operating_whitelist():
    request = dict(
        operation="allocation-close-operational", target_sha256="a" * 64, custody_sha256="b" * 64
    )
    with pytest.raises(ValueError):
        frame.observation_request(request)
