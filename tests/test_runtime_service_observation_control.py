"""Real local mTLS/Node/S1/API; original host/service graph is an explicit TEST port.

Concrete production classes are used to test exact graph identity checks. The
__new__/current ports below are NOT a real daemon installation or GPU authority.
"""

# ruff: noqa: F401,F811
import multiprocessing
import os
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_control_transport as control
from gpu_platform_agent.runtime_cri_control import PreCreateControl
from gpu_platform_agent.runtime_cri_peer import CRIFirstCreateAuthorizer, CRIShimAuthorizer
from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
from gpu_platform_agent.runtime_daemon_supply import OriginalDaemonMember, OriginalDaemonOwner
from gpu_platform_agent.runtime_gpu_host_assembly import OriginalGPUHostMemberAssembly
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_runtime_control_transport import contexts, endpoint
from test_runtime_exited_history_control import (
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
    request,
    setup,
    target,
    terminal,
    window,
)
from test_runtime_observation_control import remote


@pytest.fixture
def service(terminal):
    s = terminal
    owner = s["capture"].owner
    lease = s["capture"].issuer.creation_lease
    runtime = OriginalGPUHostRuntime.__new__(OriginalGPUHostRuntime)
    runtime.owner = owner
    member = OriginalDaemonMember.__new__(OriginalDaemonMember)
    member.target = s["node"].handler.native.target
    member.factory = dict(creation_lease=lease)
    first = CRIFirstCreateAuthorizer.__new__(CRIFirstCreateAuthorizer)
    first.target, first.creation_lease, first.node = member.target, lease, s["node"]
    bound = CRIShimAuthorizer.__new__(CRIShimAuthorizer)
    bound.permissions = s["node"].handler.authority.current_reader
    first.bound = bound
    first._current = lambda: None  # TEST original factory/current port only.
    retained = PreCreateControl.__new__(PreCreateControl)
    retained.target, retained.first = member.target, first
    retained._current = lambda: None  # No actual original shim peer in this fixture.
    member.control = retained
    source = OriginalDaemonOwner.__new__(OriginalDaemonOwner)
    source.member = member
    assembly = OriginalGPUHostMemberAssembly.__new__(OriginalGPUHostMemberAssembly)
    assembly.member, assembly.source, assembly.lease = member, source, lease
    plan = OriginalDaemonMemberPlan.__new__(OriginalDaemonMemberPlan)
    plan.member, plan.target, plan.source, plan.creation_lease = (
        member,
        member.target,
        source,
        lease,
    )
    obj = OriginalGPUHostService.__new__(OriginalGPUHostService)
    obj.pid, obj.lease, obj.runtime = os.getpid(), lease, runtime
    obj.plan, obj.assembly, obj.owner = plan, assembly, SimpleNamespace(plan=plan)
    obj.installed = True
    state = dict(live=True, reads=0)

    def current():
        state["reads"] += 1
        if not state["live"]:
            raise ValueError("TEST original service unavailable")

    obj.current = current
    return obj, s, state


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_service_binds_same_Node_and_TLS_flush_without_extra_execution_operations(
    service, remote, certificates
):
    obj, s, state = service
    before = s["history"].recorder.journal.bundle()
    # No service/execution lock belongs in the original authority callback.
    with endpoint(s["node"], certificates, server_factory=obj.observation_control) as (
        client,
        server,
        calls,
        _,
    ):
        assert server.node is s["node"]
        result = client.dispatch(request(s["node"], "observation-flush"))
        assert result["delivered"] > 0 and len(calls) == 2 and state["reads"] >= 5
        with pytest.raises(control.RuntimeControlError):
            client.dispatch(request(s["node"], "create"))
        assert len(calls) == 2  # Deny before delegating peer scope or native work.
    assert s["history"].recorder.journal.bundle() == before
    assert "read" not in s["history"].recorder._entry(wire.CLIENT_STORAGE_MODE)


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize(
    "fault",
    [
        "plan",
        "assembly",
        "member",
        "source",
        "target",
        "control",
        "first",
        "bound",
        "lease",
        "current",
    ],
)
def test_service_rejects_changed_original_graph_after_server_binding_before_native_or_upload(
    service, certificates, monkeypatch, fault
):
    obj, s, state = service
    with endpoint(s["node"], certificates, server_factory=obj.observation_control) as (
        client,
        _,
        calls,
        _,
    ):
        with monkeypatch.context() as patch:
            if fault == "current":
                patch.setitem(state, "live", False)
            elif fault == "plan":
                patch.setattr(obj, "plan", None)
            elif fault == "assembly":
                patch.setattr(obj, "assembly", None)
            elif fault == "member":
                patch.setattr(obj.plan, "member", None)
            elif fault == "source":
                patch.setattr(obj.assembly, "source", None)
            elif fault == "target":
                patch.setattr(obj.plan, "target", None)
            elif fault == "control":
                patch.setattr(obj.plan.member, "control", None)
            elif fault == "first":
                patch.setattr(obj.plan.member.control, "first", None)
            elif fault == "bound":
                replacement = CRIShimAuthorizer.__new__(CRIShimAuthorizer)
                replacement.permissions = s["node"].handler.authority.current_reader
                patch.setattr(obj.plan.member.control.first, "bound", replacement)
            else:
                patch.setattr(obj.assembly, "lease", None)
            with pytest.raises(control.RuntimeControlError):
                client.dispatch(request(s["node"], "observation-flush"))
            assert not calls
    assert s["box"].status()["retained"] == 0


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_service_current_loss_during_network_preserves_ACK_but_denies_reply(
    service, remote, certificates, monkeypatch
):
    obj, s, state = service
    listing = remote[1].list_sessions

    def revoked():
        state["live"] = False
        return listing()

    with endpoint(s["node"], certificates, server_factory=obj.observation_control) as (
        client,
        _,
        calls,
        _,
    ):
        with monkeypatch.context() as patch:
            patch.setattr(remote[1], "list_sessions", revoked)
            with pytest.raises(control.RuntimeControlError):
                client.dispatch(request(s["node"], "observation-flush"))
        state["live"] = True
        assert len(calls) == 1 and s["box"].status()["acknowledged"] > 0
        assert client.dispatch(request(s["node"], "observation-flush"))["delivered"] == 0
    assert not s["history"].recorder.journal.state()["release_verified"]


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_inherited_service_binding_rejected_before_parent_metadata_lock(service, certificates):
    obj, s, _ = service
    context, _ = contexts(certificates)
    receiver, sender = multiprocessing.get_context("fork").Pipe(duplex=False)

    def child():
        try:
            obj.observation_control(context, authorize=lambda *_: None)
        except ValueError:
            sender.send(True)

    proc = multiprocessing.get_context("fork").Process(target=child)
    try:
        with s["capture"].owner.metadata:
            proc.start()
            assert receiver.poll(5) and receiver.recv() is True
            proc.join(5)
            assert proc.exitcode == 0
        assert obj._observation_node()[0] is s["node"]
    finally:
        if proc.is_alive():
            proc.terminate()  # Only this TEST child; never a user/host process.
            proc.join(5)
        receiver.close()
        sender.close()
