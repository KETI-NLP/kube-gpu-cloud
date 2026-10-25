"""Real local TLS/Node/S1/API; native frame/root/source authority remain TEST."""

# ruff: noqa: F401,F811
import inspect
import os
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path

import pytest
from gpu_platform_agent.runtime_gsp_origin import PROFILE as ORIGIN
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_observation_lifetime import retain_installation
from gpu_platform_agent.runtime_rm_history_capture import CLIENT_STORAGE_PROFILE
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence.runtime_target_driver import V6
from test_gsp_official_observer import descriptor
from test_runtime_service_observation_control import (
    certificates,
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    linked,
    native_os,
    native_setup,
    prepared,
    remote,
    request,
    service,
    setup,
    target,
    terminal,
    window,
)

from scripts import runtime_original_installer_startup as startup
from scripts import runtime_original_native_frame as frame


def material(certificates):
    return dict(
        profile=frame.OBSERVATION_TLS,
        ca_hex=Path(certificates["ca"]).read_bytes().hex(),
        **{
            role + "_" + name + "_hex": Path(certificates[cert][index]).read_bytes().hex()
            for role, cert in (("server", "server"), ("controller", "controller"))
            for name, index in (("certificate", 0), ("key", 1))
        },
        server_sha256=certificates["server"][2],
        peer_sha256=certificates["controller"][2],
        hostname="node.invalid",
        workers=2,
    )


def execution():
    return dict(
        target_driver_observation=V6,
        gsp_origin_observation=ORIGIN,
        gsp_observer=descriptor(),
        rm_history_observation=CLIENT_STORAGE_PROFILE,
    )


def writer(directory):
    def write(leaf, raw):
        path = directory / leaf
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(0o600)  # TEST stage only, not the product tmpfs writer.

    return write


@pytest.mark.parametrize(
    "fault",
    [
        "profile",
        "extra",
        "workers-bool",
        "workers-zero",
        "server-pin",
        "peer-pin",
        "hex",
        "large",
        "hostname",
    ],
)
def test_closed_private_material_rejected_before_write_or_listener(certificates, fault):
    value = material(certificates)
    if fault == "profile":
        value["profile"] = "unknown"
    elif fault == "extra":
        value["address"] = "0.0.0.0"
    elif fault == "workers-bool":
        value["workers"] = True
    elif fault == "workers-zero":
        value["workers"] = 0
    elif fault in {"server-pin", "peer-pin"}:
        value["server_sha256" if fault == "server-pin" else "peer_sha256"] = "e" * 64
    elif fault == "hex":
        value["ca_hex"] += " "
    elif fault == "large":
        value["server_key_hex"] = "00" * 65537
    else:
        value["hostname"] = "node.invalid/private"
    with pytest.raises(ValueError):
        frame.observation_tls_inputs(value)
    with pytest.raises(ValueError):
        startup.packet({"observation_tls": value})


def test_no_option_is_pure_detached_and_cannot_adopt_a_caller_FD():
    value = execution()
    result, client, retained = frame.bind_original_observation(
        value, None, stage=None, write=None, stack=None, custody=None, current=None
    )
    assert result == value and result is not value and client is retained is None
    value["observation_control"] = {}
    with pytest.raises(ValueError):
        frame.bind_original_observation(
            value, None, stage=None, write=None, stack=None, custody=None, current=None
        )


@pytest.mark.parametrize("role", ["server", "controller"])
def test_mismatched_key_is_rejected_before_bind(certificates, tmp_path, monkeypatch, role):
    value = material(certificates)
    value[role + "_key_hex"] = Path(certificates["stranger"][1]).read_bytes().hex()
    monkeypatch.setattr(
        frame.socket, "socket", lambda *_a, **_kw: pytest.fail("bind before TLS key check")
    )
    with ExitStack() as stack:
        custody = _Custody(stack)  # TEST native identity port; no root authority.
        with pytest.raises((ValueError, OSError)):
            frame.bind_original_observation(
                execution(),
                value,
                stage=tmp_path,
                write=writer(tmp_path),
                stack=stack,
                custody=custody,
                current=lambda: None,
            )


@pytest.mark.parametrize(
    "missing", ["gsp_observer", "rm_history_observation", "gsp_origin_observation"]
)
def test_full_original_observation_policy_required_before_staging(certificates, tmp_path, missing):
    value = execution()
    del value[missing]
    before = list(tmp_path.iterdir())
    with pytest.raises(ValueError):
        frame.bind_original_observation(
            value,
            material(certificates),
            stage=tmp_path,
            write=lambda *_: pytest.fail("stage write"),
            stack=ExitStack(),
            custody=None,
            current=lambda: None,
        )
    assert list(tmp_path.iterdir()) == before


@pytest.mark.parametrize("boundary", ["before-write", "after-write", "after-retain"])
def test_lost_current_retains_private_partial_files_but_closes_owned_FDs(
    certificates, tmp_path, monkeypatch, boundary
):
    import gpu_platform_agent.runtime_observation_lifetime as lifetime

    before = set(os.listdir("/proc/self/fd"))
    active = True

    def current():
        if not active:
            raise PermissionError("TEST original permission lost")

    def write(leaf, raw):
        nonlocal active
        writer(tmp_path)(leaf, raw)
        if boundary == "after-write":
            active = False

    def retain(*args):
        nonlocal active
        result = retain_installation(*args)
        active = False
        return result

    if boundary == "before-write":
        active = False
    if boundary == "after-retain":
        monkeypatch.setattr(lifetime, "retain_installation", retain)
    with pytest.raises(PermissionError), ExitStack() as stack:
        frame.bind_original_observation(
            execution(),
            material(certificates),
            stage=tmp_path,
            write=write,
            stack=stack,
            custody=_Custody(stack),
            current=current,
        )
    assert set(os.listdir("/proc/self/fd")) == before
    # Failure is not credential deletion permission or an implicit successful install.
    expected = {"before-write": 0, "after-write": 1, "after-retain": 5}[boundary]
    assert len(list(tmp_path.iterdir())) == expected


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("revoke", [False, True])
def test_same_original_lifetime_accepts_frame_generated_loopback_TLS_and_delivers_ACK(
    service, remote, certificates, tmp_path, revoke
):
    obj, s, _ = service
    value = execution()
    before = canonical(value)
    with ExitStack() as stack:
        custody = _Custody(stack)  # Explicit TEST installer current; product frame is root/tmpfs.
        result, client, retained = frame.bind_original_observation(
            value,
            material(certificates),
            stage=tmp_path,
            write=writer(tmp_path),
            stack=stack,
            custody=custody,
            current=lambda: None,
        )
        assert canonical(value) == before
        assert result["observation_control"]["listener"]["address"][0] == "127.0.0.1"
        assert all(canonical(result[k]) == canonical(v) for k, v in value.items())
        retained.start(obj, s["node"].handler.authority.current_reader.remote)
        reads = []

        def current():
            reads.append(True)
            if revoke and len(reads) == 2:
                raise PermissionError("TEST current lost after durable ACK")

        try:
            if revoke:
                with pytest.raises(PermissionError):
                    frame.dispatch_original_observation(
                        client, request(s["node"], "observation-flush"), current
                    )
                assert len(reads) == 2
                assert s["box"].status()["retained"] == s["box"].status()["acknowledged"] > 0
                return  # No result is published; committed ACK is not undone.
            answer = frame.dispatch_original_observation(
                client, request(s["node"], "observation-flush"), current
            )
            assert len(reads) == 2 and answer["result"]["delivered"] > 0
            assert answer["request_sha256"] == digest(request(s["node"], "observation-flush"))
            assert answer["result"]["native_invoked"] is False
            assert s["box"].status()["retained"] == s["box"].status()["acknowledged"] > 0
            after = frame.dispatch_original_observation(
                client, request(s["node"], "observation-flush"), lambda: None
            )
            assert after["result"]["delivered"] == 0
        finally:
            retained.close()


@pytest.mark.parametrize(
    "operation", ["create", "delete", "allocation-close", "release-fence", "claim-release"]
)
def test_frame_request_cannot_gain_native_or_physical_operations(operation):
    value = dict(operation=operation, target_sha256="a" * 64, custody_sha256="b" * 64)
    with pytest.raises(ValueError):
        frame.observation_request(value)


def test_packet_includes_closed_TLS_only_on_private_bootstrap_and_frame_has_fixed_branch(
    certificates,
):
    value = material(certificates)
    raw = startup.packet({"observation_tls": value})
    assert raw.count(b"\n") == 2 and value["server_key_hex"].encode() in raw
    code = inspect.getsource(frame)
    assert 'listener.bind(("127.0.0.1", 0))' in code
    assert (
        'elif op == "observation":' in code
        and "assert driver is not None and driver.start_attempted" in code
    )
    assert code.index("bind_original_observation(\n") < code.index(
        'probe_namespace["probe_template"]('
    )
