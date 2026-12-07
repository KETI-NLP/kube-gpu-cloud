"""Real local inherited FD/TLS/drain; original service/central/GPU are TEST ports."""

# ruff: noqa: F401,F811
import hashlib
import os
import signal
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as execution_module
from gpu_platform_agent import runtime_gpu_host_runtime as runtime_module
from gpu_platform_agent import runtime_observation_lifetime as lifetime
from gpu_platform_agent.runtime_control_transport import RuntimeControlClient, RuntimeControlError
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_runtime_control_owner import wait_for
from test_runtime_control_transport import contexts
from test_runtime_gpu_host_execution import coordinator, declaration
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


def descriptor(listener, certificates):
    info = os.fstat(listener.fileno())
    return dict(
        profile=lifetime.PROFILE,
        listener=dict(
            fd=listener.fileno(),
            device=info.st_dev,
            inode=info.st_ino,
            address=list(listener.getsockname()),
        ),
        **{
            name: dict(path=path, sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
            for name, path in (
                ("ca", certificates["ca"]),
                ("certificate", certificates["server"][0]),
                ("key", certificates["server"][1]),
            )
        },
        peer_sha256=certificates["controller"][2],
        workers=2,
    )


@pytest.fixture
def transport(certificates):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))  # TEST installation only.
        listener.listen(8)
        listener.setblocking(False)
        obj = lifetime.OriginalObservationLifetime(descriptor(listener, certificates))
        try:
            yield obj, listener
        finally:
            obj.close()


@pytest.mark.parametrize(
    "fault", ["fd", "device", "inode", "address", "key", "ca", "certificate", "blocking"]
)
def test_invalid_inherited_descriptor_or_TLS_fails_once_without_leaking_owned_FDs(transport, fault):
    obj, listener = transport
    value = descriptor(
        listener,
        {  # Reuse detached inputs without reading any secret in assertions.
            "ca": obj.value["ca"]["path"],
            "server": (obj.value["certificate"]["path"], obj.value["key"]["path"]),
            "controller": (None, None, obj.value["peer_sha256"]),
        },
    )
    if fault in {"fd", "device", "inode"}:
        value["listener"][fault] += 1000000
    elif fault == "address":
        value["listener"]["address"][1] = 1
    elif fault == "blocking":
        listener.setblocking(True)
    else:
        value[fault]["sha256"] = "0" * 64
    bad = lifetime.OriginalObservationLifetime(value)
    before = set(os.listdir("/proc/self/fd"))
    try:
        with pytest.raises((ValueError, OSError)):
            bad.open()
        assert bad.failed and bad.attempted
        with pytest.raises(ValueError):
            bad.open()
    finally:
        bad.close()
        listener.setblocking(False)
    assert set(os.listdir("/proc/self/fd")) == before and listener.fileno() >= 0


def test_only_owned_duplicates_close_and_no_FD_leak_before_or_after_open(transport):
    obj, listener = transport
    before = set(os.listdir("/proc/self/fd"))
    obj.open()
    obj.current()
    assert obj.listener.fileno() != listener.fileno()
    assert not obj.listener.getblocking() and not listener.getblocking()
    obj.close()
    obj.close()
    assert set(os.listdir("/proc/self/fd")) == before and listener.fileno() >= 0
    with pytest.raises(ValueError):
        obj.open()


@pytest.mark.parametrize("operating", [False, True])
def test_child_handoff_relocates_the_retained_control_mode(certificates, operating):
    from gpu_platform_agent.runtime_operating_control import PROFILE as OPERATING

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.setblocking(False)
        value = descriptor(listener, certificates)
        if operating:
            value["profile"] = OPERATING
        name = "operating_control" if operating else "observation_control"
        obj = lifetime.OriginalObservationLifetime(value, operating=operating)
        try:
            obj.open()
            child = {name: deepcopy(value)}
            destination = obj.listener.fileno()
            obj.relocate(child, destination)
            expected = deepcopy(value)
            expected["listener"]["fd"] = destination
            assert child == {name: expected}
            assert obj.value == value and value["listener"]["fd"] == listener.fileno()
            with pytest.raises(ValueError):
                obj.relocate({name: expected}, destination)
        finally:
            obj.close()


@pytest.mark.parametrize(
    "fault", ["extra", "fd-bool", "workers-bool", "relative", "peer", "address-port"]
)
def test_closed_private_declaration_rejects_unknown_or_malformed_policy_without_IO(
    transport, fault
):
    obj, _ = transport
    value = lifetime.inputs(obj.value)
    if fault == "extra":
        value["provider"] = "TEST imported callback"
    elif fault == "fd-bool":
        value["listener"]["fd"] = True
    elif fault == "workers-bool":
        value["workers"] = True
    elif fault == "relative":
        value["key"]["path"] = "TEST/key"
    elif fault == "peer":
        value["peer_sha256"] = "bad"
    else:
        value["listener"]["address"][1] = True
    with pytest.raises(ValueError):
        lifetime.inputs(value)
    assert not obj.attempted and obj.listener is None


def test_bound_pending_and_independent_startup_keep_same_opt_in_without_opening_FD(
    declaration, transport, monkeypatch
):
    from gpu_platform_agent import runtime_gsp_origin as origin
    from gpu_platform_agent import runtime_member_resolution as resolution
    from gpu_platform_agent.runtime_rm_history_capture import CLIENT_STORAGE_PROFILE
    from gpu_platform_evidence.runtime_target_driver import V6
    from runtime_member_fixture import member_fixture
    from test_gsp_official_observer import descriptor as observer_descriptor
    from test_runtime_member_resolution_startup import pending, reader

    obj, _ = transport
    declaration.update(
        target_driver_observation=V6,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=CLIENT_STORAGE_PROFILE,
        gsp_observer=observer_descriptor(),
        observation_control=obj.value,
    )
    assert execution_module.inputs(declaration)["observation_control"] == obj.value
    value, member = pending(declaration)
    assert resolution.declaration(value)["observation_control"] == obj.value
    independent = {k: v for k, v in value.items() if k != "member_selector"}
    independent["rpc"] = {k: v for k, v in independent["rpc"].items() if k != "pod_name"}
    assert resolution.independent_declaration(independent)["observation_control"] == obj.value
    remote, _ = reader(member)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: member_fixture(member)[0].upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    assert execution_module.inputs(bound)["observation_control"] == obj.value
    assert not obj.attempted and obj.listener is None
    for missing in ("gsp_origin_observation", "gsp_observer", "rm_history_observation"):
        bad = dict(declaration)
        del bad[missing]
        with pytest.raises(ValueError):
            execution_module.inputs(bad)


@pytest.mark.parametrize("fault", ["context", "listener", "pid"])
def test_original_transport_inputs_are_not_replaced_before_first_Node(
    transport, certificates, monkeypatch, fault
):
    obj, listener = transport
    obj.open()
    with monkeypatch.context() as patch:
        if fault == "context":
            patch.setattr(obj, "context", contexts(certificates)[0])
        elif fault == "listener":
            patch.setattr(obj, "listener", listener)
        else:
            patch.setattr(obj, "pid", os.getpid() + 1)
        with pytest.raises(ValueError):
            obj.current()
    obj.current()


def test_cleanup_closes_retained_duplicate_not_a_replacement_installer_socket(transport):
    obj, listener = transport
    obj.open()
    owned = obj.listener
    obj.listener = listener  # TEST accidental pointer drift, not an adoption permission.
    obj.close()
    assert owned.fileno() == -1 and listener.fileno() >= 0


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_same_original_first_Node_TLS_delegation_current_revoke_and_drain(
    service, remote, transport, certificates, monkeypatch
):
    obj, listener = transport
    original, s, _ = service
    p = s["node"].handler.authority.current_reader
    assert type(p) is CentralRuntimePermissions
    original_peer = p.peer_sha256
    assert original_peer != certificates["controller"][2]
    live, calls = [True], []

    def authorize(peer, target, custody, operation):
        assert peer == original_peer and operation == "state"
        assert target == s["node"].target_sha256 and custody == s["node"].custody_sha256
        calls.append(operation)
        if not live[0]:
            raise ValueError("TEST private revoked operator")

    # Retain the fixture's EXISTING pre-Create Central/native composition.
    # Only the explicit controller scope callback is a TEST port here.
    monkeypatch.setattr(p, "authorize", authorize)
    try:
        obj.open()
        obj.start(original, p.remote)
        _, client_context = contexts(certificates)
        client = RuntimeControlClient(
            listener.getsockname(), "node.invalid", certificates["server"][2], client_context
        )
        assert not calls  # Idle does not poll central/graph/source.
        with p.authority.lease(p.target, "state"):
            pass  # TEST composition must satisfy the original lease, too.
        result = client.dispatch(request(s["node"], "observation-flush"))
        assert result["delivered"] > 0 and calls == ["state", "state"]
        live[0] = False
        with pytest.raises(RuntimeControlError, match="^RuntimeControlOutcomeUnavailable$"):
            client.dispatch(request(s["node"], "observation-flush"))
        assert calls == ["state"] * 3
        live[0] = True
        before = len(calls)
        _, stranger = contexts(certificates, client="stranger")
        foreign = RuntimeControlClient(
            listener.getsockname(), "node.invalid", certificates["server"][2], stranger
        )
        with pytest.raises(RuntimeControlError):
            foreign.dispatch(request(s["node"], "observation-flush"))
        assert len(calls) == before  # Same CA is not an installer delegation.
        old_remote = p.remote
        p.remote = object()
        with pytest.raises(RuntimeControlError):
            client.dispatch(request(s["node"], "observation-flush"))
        p.remote = old_remote
        assert len(calls) == before  # Never adopt a replacement central reader.
        entered, release = threading.Event(), threading.Event()
        original_dispatch = s["node"].dispatch

        def slow(req):
            entered.set()
            assert release.wait(10)
            return original_dispatch(req)

        with monkeypatch.context() as patch, ThreadPoolExecutor(2) as pool:
            patch.setattr(s["node"], "dispatch", slow)
            pending = pool.submit(client.dispatch, request(s["node"], "observation-flush"))
            assert entered.wait(5)
            close = pool.submit(obj.close)
            try:
                wait_for(obj.stop.is_set)
                assert not close.done() and obj.owner.active == 1 and not obj.closed
                assert not obj.owner.closed and obj.listener.fileno() >= 0
            finally:
                release.set()
            assert pending.result(timeout=10)["native_invoked"] is False
            close.result(timeout=10)
        assert obj.closed and not obj.thread.is_alive() and listener.fileno() >= 0
    finally:
        obj.close()


@pytest.mark.parametrize("phase", ["normal", "start-failure", "drain-failure"])
def test_execution_binds_after_first_Create_and_drains_before_service_close(
    coordinator, monkeypatch, phase
):
    frame, _, events, _, _ = coordinator
    obj = lifetime.OriginalObservationLifetime.__new__(lifetime.OriginalObservationLifetime)
    obj.current = lambda: None  # Explicit TEST lifecycle/coordinator ports.
    closed = [False]

    def start(service, remote):
        assert service is frame.gpu and remote is frame.remote and frame.stage == "created"
        events.append("observation.start")
        if phase == "start-failure":
            raise ValueError("TEST start unavailable")

    def close():
        if closed[0]:
            return
        events.append("observation.drain")
        if phase == "drain-failure":
            raise ValueError("TEST cannot confirm drain")
        closed[0] = True

    obj.start, obj.close = start, close
    frame.observation = obj
    frame._retain("observation", obj)
    if phase == "start-failure":
        with pytest.raises(ValueError):
            frame.start()
    else:
        frame.start()
        assert (
            events.index("create.run")
            < events.index("observation.start")
            < events.index("start.run")
        )
    if phase == "drain-failure":
        with pytest.raises(ValueError):
            frame.close()
        assert not frame.closed and not frame.gpu.closed and not frame.source.closed
        phase = "normal"  # TEST restores drain port for fixture's same-object cleanup.
    frame.close()
    assert events.index("observation.drain") < events.index("gpu.close")


@pytest.mark.parametrize("failure", [False, True])
def test_actual_main_success_and_failure_drain_before_daemon_host_manager_journal(
    coordinator, monkeypatch, failure
):
    # The real main/execution lifecycle; host/daemon/CRI/central ports TEST only.
    frame, runtime, events, _, Port = coordinator
    observation = lifetime.OriginalObservationLifetime.__new__(lifetime.OriginalObservationLifetime)
    observation.current = lambda: None
    observation.start = lambda *_: events.append("observation.start")
    observation.close = lambda: events.append("observation.drain")
    frame.observation = observation
    frame._retain("observation", observation)
    runtime.status = lambda: {"execution_authority_verified": False}
    runtime.start = lambda **_: events.append("runtime.start")
    runtime.stop = lambda: events.append("runtime.stop")
    runtime.close = lambda: events.append("runtime.close")
    runtime.process.child = object()
    runtime.startup_stage = None
    original_start = frame.start

    def start():
        original_start()
        if failure:
            raise ValueError("TEST private startup failure")
        signal.raise_signal(signal.SIGTERM)  # Real installed main handler requests stop.

    monkeypatch.setattr(frame, "start", start)
    from gpu_platform_agent import nri_s1_pilot_admission

    monkeypatch.setattr(nri_s1_pilot_admission, "_private_json", lambda *_: {})
    value = dict(profile=runtime_module.EXECUTION_STARTUP_PROFILE, execution={})
    monkeypatch.setattr(runtime_module, "_startup_inputs", lambda _: (value, {}))
    monkeypatch.setattr(
        runtime_module,
        "_configured",
        lambda *_, **__: (
            Port("journal"),
            Port("manager"),
            Port("host"),
            {},
        ),
    )
    monkeypatch.setattr(runtime_module, "OriginalGPUHostRuntime", lambda *_: runtime)
    monkeypatch.setattr(execution_module, "OriginalGPUHostExecution", lambda *_: frame)
    assert runtime_module.main(["--serve-execution", "/TEST/private"]) == int(failure)
    for event in ("gpu.close", "runtime.stop", "host.close", "manager.close", "journal.close"):
        assert events.index("observation.drain") < events.index(event)
