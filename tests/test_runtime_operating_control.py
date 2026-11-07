"""Local TLS/FD and original S1 flow; host/kernel/GPU positives are TEST only."""

# ruff: noqa: F401,F811
import os
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent import runtime_observation_lifetime as lifetime
from gpu_platform_agent import runtime_operating_control as module
from gpu_platform_agent.runtime_control_owner import RuntimeControlOwner
from gpu_platform_agent.runtime_control_transport import RuntimeControlClient, RuntimeControlError
from gpu_platform_agent.runtime_cri_control import PreCreateControl
from gpu_platform_agent.runtime_cri_peer import CRIFirstCreateAuthorizer, CRIShimAuthorizer
from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
from gpu_platform_agent.runtime_daemon_supply import OriginalDaemonMember, OriginalDaemonOwner
from gpu_platform_agent.runtime_gpu_host_assembly import OriginalGPUHostMemberAssembly
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService
from gpu_platform_agent.runtime_gpu_operating_sources import OriginalGPUOperatingSources
from gpu_platform_agent.runtime_gpu_operational_fact import OriginalGPUOperationalReleaseFactIssuer
from gpu_platform_evidence import canonical
from test_runtime_control_transport import certificates, contexts
from test_runtime_gpu_host_execution import declaration
from test_runtime_gpu_operating_sources import v4
from test_runtime_gpu_operational_fact import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    native_os,
    native_setup,
    operating,
    prepared,
    selected_source,
    setup,
    target,
)
from test_runtime_observation_lifetime import descriptor


@pytest.fixture
def transport(certificates):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(8)
        listener.setblocking(False)
        value = descriptor(listener, certificates)
        value["profile"] = module.PROFILE
        obj = lifetime.OriginalObservationLifetime(value, operating=True)
        try:
            obj.open()
            yield obj, listener
        finally:
            obj.close()


def request(node, operation, **extra):
    if operation == "observation-reference":
        return dict(operation=operation)
    return dict(
        operation=operation,
        target_sha256=node.target_sha256,
        custody_sha256=node.custody_sha256,
        **extra,
    )


def test_v4_prospective_control_survives_all_binding_stages_without_GSP_or_IO(
    declaration, transport
):
    from gpu_platform_agent.runtime_member_compile import prepare_template
    from test_runtime_member_resolution_startup import pending

    obj, _ = transport
    value = v4(declaration)
    value["operating_control"] = obj.value
    original = canonical(value)
    assert canonical(execution.inputs(value)) == canonical(value)
    planned, member = pending(value)
    assert resolution.declaration(planned)["operating_control"] == obj.value
    independent = {key: val for key, val in planned.items() if key != "member_selector"}
    independent["rpc"] = {key: val for key, val in independent["rpc"].items() if key != "pod_name"}
    assert resolution.independent_declaration(independent)["operating_control"] == obj.value
    assert canonical(value) == original


@pytest.mark.parametrize(
    "fault",
    ["legacy-mode", "physical-mode", "old-control", "GSP", "old-profile", "extra", "changed-mode"],
)
def test_operating_control_cannot_mix_modes_or_promote_old_observation(
    declaration, transport, fault
):
    obj, _ = transport
    value = v4(declaration)
    value["operating_control"] = deepcopy(obj.value)
    if fault == "legacy-mode":
        value["profile"] = execution.INFRASTRUCTURE_PROFILE
        del value["operating_release"]
    elif fault == "physical-mode":
        value["profile"] = execution.RELEASE_PROFILE
    elif fault == "old-control":
        value["observation_control"] = descriptor(
            transport[1],
            {
                "ca": obj.value["ca"]["path"],
                "server": (obj.value["certificate"]["path"], obj.value["key"]["path"]),
                "controller": (None, None, obj.value["peer_sha256"]),
            },
        )
    elif fault == "GSP":
        value["gsp_origin_observation"] = "test"
    elif fault == "old-profile":
        value["operating_control"]["profile"] = lifetime.PROFILE
    elif fault == "extra":
        value["operating_control"]["provider"] = True
    else:
        obj.operating = False
    if fault == "changed-mode":
        with pytest.raises(ValueError):
            obj.current()
        obj.operating = True
    else:
        with pytest.raises(ValueError):
            execution.inputs(value)


@pytest.mark.parametrize(
    "operation",
    [
        "create",
        "start",
        "device-allow",
        "kill",
        "allocation-close",
        "allocation-close-retired",
        "release-physical",
        "release-fence",
        "deadline-anchor",
        "deadline-timer",
        "rm-history-finish-exited",
    ],
)
def test_bounded_operations_deny_new_launch_physical_and_capture(operation):
    with pytest.raises(ValueError):
        module.request(dict(operation=operation, target_sha256="a" * 64, custody_sha256="b" * 64))


@pytest.mark.parametrize("operation", sorted(module.OPERATIONS))
def test_operating_permission_mapping_keeps_exact_native_operation(operation):
    from gpu_platform_evidence.runtime_permissions import OPERATIONS

    assert module.permission_operation(operation) == (
        operation if operation in OPERATIONS else "state"
    )


def original_service(o, retained):
    """Concrete graph types, explicit TEST current ports; never host adoption."""
    node = o.node
    owner = o.setup[3]
    lease = o.issuer.creation_lease
    runtime = OriginalGPUHostRuntime.__new__(OriginalGPUHostRuntime)
    runtime.owner = owner
    member = OriginalDaemonMember.__new__(OriginalDaemonMember)
    member.target = node.handler.native.target
    member.factory = dict(creation_lease=lease)
    first = CRIFirstCreateAuthorizer.__new__(CRIFirstCreateAuthorizer)
    first.target, first.creation_lease, first.node = member.target, lease, node
    bound = CRIShimAuthorizer.__new__(CRIShimAuthorizer)
    bound.permissions = node.handler.authority.current_reader
    first.bound = bound
    first._current = lambda: None
    control = PreCreateControl.__new__(PreCreateControl)
    control.target, control.first = member.target, first
    control._current = lambda: None
    member.control = control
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
    live = [True]

    def current():
        if not live[0]:
            raise ValueError("TEST original unavailable")

    obj.current = current
    run = execution.OriginalGPUHostExecution.__new__(execution.OriginalGPUHostExecution)
    run.value = dict(profile=module.EXECUTION_PROFILE, operating_control=retained.value)
    run.gpu, run.observation = obj, retained
    run._local = current
    runtime.execution = run
    sources = OriginalGPUOperatingSources.__new__(OriginalGPUOperatingSources)
    sources.owner, sources.source = owner, o.source
    sources.current = current
    owner.gpu_release_sources = sources
    return obj, live


@contextmanager
def endpoint(o, transport, certificates, authorize=lambda *_: None):
    retained, listener = transport
    obj, live = original_service(o, retained)
    server = obj.observation_control(retained.context, authorize=authorize, operating=True)
    owner = RuntimeControlOwner(retained.listener, server, workers=4)
    stop = threading.Event()
    thread = threading.Thread(target=owner.run, args=(stop,))
    thread.start()
    assert owner.accept_ready.wait(3)
    _, client_context = contexts(certificates)
    client = RuntimeControlClient(
        listener.getsockname(), "node.invalid", certificates["server"][2], client_context
    )
    try:
        yield client, obj, live
    finally:
        stop.set()
        thread.join(5)
        assert not thread.is_alive()
        owner.close()


def test_real_TLS_operating_close_fact_and_no_accounting_release(
    operating, transport, certificates
):
    o = operating
    claims = dict(o.setup[3].gpu_claims)
    calls = []
    with endpoint(o, transport, certificates, lambda *args: calls.append(args)) as (client, _, _):
        ref = client.dispatch(dict(operation="observation-reference"))
        assert ref["target_sha256"] == o.node.target_sha256 and not ref["native_invoked"]
        answer = client.dispatch(request(o.node, "allocation-close-operational"))
        assert answer["retained"] == 2 and not answer["native_invoked"]
        OriginalGPUOperationalReleaseFactIssuer(
            o.node, o.source, session_id=o.session, bootstrap_sha256=o.bootstrap_sha256
        )
        result = client.dispatch(request(o.node, "release-operational"))
        assert result["retained"] == 1 and not result["settlement_authorized"]
        with pytest.raises(RuntimeControlError):
            client.dispatch(request(o.node, "create"))
        assert o.setup[3].gpu_claims == claims
    assert calls and o.issuer.driver_lifecycle is None


def test_current_graph_source_and_context_drift_deny_before_new_fact(
    operating, transport, certificates, monkeypatch
):
    o = operating
    with endpoint(o, transport, certificates) as (client, obj, live):
        before = canonical(o.node.handler.authority.journal.bundle())
        for name in ("source", "node", "context", "execution", "live"):
            with monkeypatch.context() as patch:
                if name == "source":
                    patch.setattr(obj.lease.owner.gpu_release_sources, "source", object())
                elif name == "node":
                    patch.setattr(obj.plan.member.control.first, "node", object())
                elif name == "context":
                    patch.setattr(
                        obj.runtime.execution.observation, "context", contexts(certificates)[0]
                    )
                elif name == "execution":
                    patch.setattr(obj.runtime.execution, "gpu", object())
                else:

                    def unavailable():
                        raise ValueError("TEST original unavailable")

                    patch.setattr(obj, "current", unavailable)
                with pytest.raises(RuntimeControlError):
                    client.dispatch(request(o.node, "allocation-close-operational"))
            assert canonical(o.node.handler.authority.journal.bundle()) == before


def test_concurrent_close_uses_original_journal_and_reopened_listener_cannot_select(
    operating, transport, certificates
):
    o = operating
    with endpoint(o, transport, certificates) as (client, _, _), ThreadPoolExecutor(4) as pool:
        results = list(
            pool.map(
                lambda _: client.dispatch(request(o.node, "allocation-close-operational")), range(8)
            )
        )
        assert all(row["retained"] == 2 for row in results)
    rows = o.node.handler.authority.journal.bundle()["records"]
    assert sum(row["body"]["kind"] == "GPUAllocationClose" for row in rows) == 1
    before = canonical(rows)
    bad = lifetime.OriginalObservationLifetime(transport[0].value, operating=True)
    try:
        bad.open()
        assert bad.owner is None  # A descriptor alone never reconstructs the original service.
    finally:
        bad.close()
    assert canonical(o.node.handler.authority.journal.bundle()["records"]) == before


def test_lost_TLS_close_reply_preserves_original_commit_without_a_second_close(
    operating, transport, certificates, monkeypatch
):
    from gpu_platform_agent import runtime_control_transport as control

    o = operating
    write = control.write_frame

    def lost(channel, result, limit, end):
        if "result" in result:
            raise OSError("TEST reply lost after original Close commit")
        return write(channel, result, limit, end)

    with endpoint(o, transport, certificates) as (client, _, _):
        with monkeypatch.context() as patch:
            patch.setattr(control, "write_frame", lost)
            with pytest.raises(RuntimeControlError):
                client.dispatch(request(o.node, "allocation-close-operational"))
        before = canonical(o.node.handler.authority.journal.bundle())
        assert o.node.handler.authority.journal.state()["gpu_allocation_close"] is not None
        assert client.dispatch(request(o.node, "allocation-close-operational"))["retained"] == 2
        assert canonical(o.node.handler.authority.journal.bundle()) == before


def test_unknown_settlement_cannot_release_original_claim(operating, transport, certificates):
    o = operating
    original = dict(o.setup[3].gpu_claims)
    with endpoint(o, transport, certificates) as (client, _, _):
        with pytest.raises(RuntimeControlError):
            client.dispatch(request(o.node, "claim-release", settlement_id=str(uuid4())))
    assert o.setup[3].gpu_claims == original
    assert o.node.handler.authority.journal.state().get("gpu_claim_release_result") is None


@pytest.mark.parametrize("lose", [False, True])
def test_original_allocation_and_release_raw_flush_head_ACK_not_accounting(
    operating, transport, certificates, monkeypatch, lose
):
    from test_release_outbox import Remote

    o = operating
    remote = Remote(o.source.box.registered, lose=lose)
    for name in ("list_sessions", "get_session", "get_receipt", "append_fact"):
        monkeypatch.setattr(o.source.remote, name, getattr(remote, name))
    allocation = o.issuer.reader.remote
    allocation.lose = lose
    with endpoint(o, transport, certificates) as (client, _, _):
        client.dispatch(request(o.node, "allocation-close-operational"))
        OriginalGPUOperationalReleaseFactIssuer(
            o.node, o.source, session_id=o.session, bootstrap_sha256=o.bootstrap_sha256
        )
        client.dispatch(request(o.node, "release-operational"))
        for op in ("allocation-flush", "release-operational-flush"):
            if lose:
                with pytest.raises(RuntimeControlError):
                    client.dispatch(request(o.node, op))
            result = client.dispatch(request(o.node, op))
            assert (
                result["acknowledged"] == result["retained"] > 0
                and not result["settlement_authorized"]
            )
            assert client.dispatch(request(o.node, op))["delivered"] == 0
        assert len(allocation.values) == 2 and len(remote.values) == 1
        assert o.setup[3].gpu_claims


def test_operating_lifetime_exact_peer_current_native_scope_and_drain(
    operating, transport, certificates, monkeypatch
):
    from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

    o = operating
    retained, listener = transport
    central = CentralRuntimePermissions.__new__(CentralRuntimePermissions)
    central.remote = object()
    central.peer_sha256 = "a" * 64
    live = [True]
    calls = []
    entered = threading.Event()
    release = threading.Event()
    slow = [False]

    def authorize(peer, target, custody, operation):
        assert peer == central.peer_sha256
        assert target == o.node.target_sha256 and custody == o.node.custody_sha256
        calls.append(operation)
        if not live[0] or operation == "terminate":
            raise PermissionError("TEST current revoked")
        if slow[0]:
            entered.set()
            assert release.wait(10)

    central.authorize = (
        authorize  # TEST central callback, never an independent native/current proof.
    )
    monkeypatch.setattr(o.node.handler.authority, "current_reader", central)
    obj, _ = original_service(o, retained)
    retained.start(obj, central.remote)
    _, context = contexts(certificates)
    client = RuntimeControlClient(
        listener.getsockname(), "node.invalid", certificates["server"][2], context
    )
    assert client.dispatch(dict(operation="observation-reference"))["native_invoked"] is False
    assert calls == ["state", "state"]
    with pytest.raises(RuntimeControlError):
        client.dispatch(request(o.node, "terminate"))
    assert calls[-1] == "terminate"  # No state-only downgrade of native authorization.
    live[0] = False
    with pytest.raises(RuntimeControlError):
        client.dispatch(dict(operation="observation-reference"))
    live[0] = True
    _, stranger_context = contexts(certificates, client="stranger")
    stranger = RuntimeControlClient(
        listener.getsockname(), "node.invalid", certificates["server"][2], stranger_context
    )
    before = len(calls)
    with pytest.raises(RuntimeControlError):
        stranger.dispatch(dict(operation="observation-reference"))
    assert len(calls) == before
    slow[0] = True
    with ThreadPoolExecutor(2) as pool:
        pending = pool.submit(client.dispatch, dict(operation="observation-reference"))
        assert entered.wait(3)
        closing = pool.submit(retained.close)
        assert retained.stop.wait(3) and not closing.done()
        release.set()
        assert pending.result(timeout=10)["native_invoked"] is False
        closing.result(timeout=10)
    assert retained.closed and not retained.thread.is_alive() and listener.fileno() >= 0


def test_operating_listener_cannot_be_external_or_adopted_as_old_observation(transport):
    value = deepcopy(transport[0].value)
    value["listener"]["address"][0] = "0.0.0.0"
    with pytest.raises(ValueError):
        lifetime.inputs(value, operating=True)
    with pytest.raises(ValueError):
        lifetime.inputs(transport[0].value)
