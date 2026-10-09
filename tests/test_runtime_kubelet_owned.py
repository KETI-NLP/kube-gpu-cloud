"""Real local Go/Unix/kernel IO; native nodes/central permissions are TEST only."""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from types import SimpleNamespace as S

import grpc
import pytest
import test_runtime_kubelet_queries as queries
from gpu_platform_agent import runtime_kubelet_owned as owned
from gpu_platform_agent.runtime_kubelet_outcome import KubeletOwnedPermissionDenied
from gpu_platform_evidence.runtime_cri_wire import message

target = queries.target
declaration = queries.declaration
bridge_binary = queries.bridge_binary
pipeline = queries.pipeline
coordinator = queries.coordinator


@pytest.fixture
def daemon(declaration):
    scope = queries.scope(declaration)
    calls, permissions = [], []
    state = dict(fail=None, entered=None, release=None, permission=True, ownership=True)

    def serve(method, raw, context):
        assert state.get("lease_active", 0) == 0  # BinaryName needs original native lease.
        calls.append((method, raw))
        if state["entered"] is not None:
            state["entered"].set()
            assert state["release"].wait(10)
        kind = method.rsplit("/", 1)[1]
        q = owned.closed(raw, kind + "Request")
        value = (
            message(kind + "Response")()
            if method in owned.METHODS
            else queries.reply(kind, raw, scope, dict(ready=False, sandbox=1, container=3))
        )
        assert q is not None
        if state["fail"] is not None:
            return state["fail"](value, context)
        return owned.wire(value)

    class Service(grpc.GenericRpcHandler):
        def service(self, detail):
            if detail.method in owned.METHODS + queries.wire.METHODS:
                return grpc.unary_unary_rpc_method_handler(
                    lambda raw, ctx: serve(detail.method, raw, ctx)
                )

    with ThreadPoolExecutor(max_workers=4) as pool:
        server = grpc.server(pool)
        server.add_generic_rpc_handlers((Service(),))
        assert server.add_insecure_port("unix:" + declaration["rpc"]["path"])
        os.chmod(declaration["rpc"]["path"], 0o600)
        server.start()
        try:
            yield state, calls, permissions
        finally:
            server.stop(0).wait(10)


@pytest.fixture
def retained(pipeline, daemon, monkeypatch):
    ingress, frame, query = queries.started(pipeline)
    state, calls, events = daemon
    original = []

    @contextmanager
    def lease(*_):
        state["lease_active"] = state.get("lease_active", 0) + 1
        try:
            yield
        finally:
            state["lease_active"] -= 1

    for cid in ("1" * 64, "2" * 64):

        def inspect(operation, cid=cid):
            events.append((cid, operation, "Owned"))
            return dict(
                permission_current=state["permission"], ownership_current=state["ownership"]
            )

        permissions = S(_inspect=inspect)
        target = S(container_id=cid)
        handler = S(
            native=S(target=target),
            _binding=lambda: None,
            authority=S(lease=lease),
        )
        original.append((None, None, None, None, None, None, handler, permissions))
    original = tuple(original)
    monkeypatch.setattr(owned, "members", lambda _: original)  # Explicit TEST signed/native ports.
    frame.runtime.owner.daemon_handle = S(inspect=lambda: None)
    frame.runtime.owner.creator = S(inspect=lambda: None)
    # Creator/native ports are TEST; ingress kubelet/frontend pidfds are real.
    return ingress, frame, query, state, calls, events, original


def request(method, timeout=0, cid=None):
    name = method.rsplit("/", 1)[1]
    q = message(name + "Request")()
    if name.endswith("PodSandbox"):
        q.pod_sandbox_id = cid or "1" * 64
    else:
        q.container_id = cid or "2" * 64
    if name == "StopContainer":
        q.timeout = timeout
    return owned.wire(q)


def test_original_stream_state_review_after_revoke_never_issues_or_releases_native(retained):
    ingress, frame, _, state, calls, permissions, _ = retained
    method = "/runtime.v1.RuntimeService/GetContainerEvents"
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
    before = ingress.responses_pin
    owned.review_read(frame, method)
    assert {cid for cid, _, _ in permissions} == {"1" * 64, "2" * 64}
    assert all(operation == "state" for _, operation, _ in permissions)
    state["permission"] = False
    with pytest.raises(KubeletOwnedPermissionDenied):
        owned.review_read(frame, method)
    assert not calls and before == ingress.responses_pin and not frame.retiring


@pytest.mark.parametrize("method", owned.METHODS)
def test_owned_cleanup_after_source_revoke_uses_original_transport_and_fresh_permissions(
    retained, method
):
    ingress, frame, query, _, calls, permissions, _ = retained
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
    before = tuple(ingress.responses_pin)
    assert query(method, request(method)) == {"raw": ""}
    assert frame.retiring and not frame.failed
    assert frame.status()["retiring"] is True
    assert calls == [(method, request(method))] and permissions
    assert {p[2] for p in permissions} == {"Owned"}
    assert tuple(ingress.responses_pin) == before and method not in ingress.responses
    assert frame.status()["settlement_authorized"] is False


@pytest.mark.parametrize("method", owned.METHODS)
def test_explicit_idempotent_rpc_repetition_checks_permissions_even_after_removed(retained, method):
    _, frame, query, state, calls, permissions, _ = retained
    raw = request(method)
    assert query(method, raw) == query(method, raw) == {"raw": ""}
    before = len(permissions)
    assert len(calls) == 2 and frame.retiring
    state["permission"] = False
    assert query(method, raw) == {"error": "PERMISSION_DENIED"}
    assert len(calls) == 2 and len(permissions) > before


@pytest.mark.parametrize("method", owned.READS)
@pytest.mark.parametrize("mode", ["revoked", "unknown", "retiring"])
def test_owned_status_after_revocation_unknown_or_cleanup_is_fresh_not_physical(
    retained, method, mode
):
    ingress, frame, query, _, calls, permissions, _ = retained
    if mode == "revoked":
        frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
    elif mode == "unknown":
        frame.failed = frame.failed_pin = True
    else:
        frame.retiring = frame.retiring_pin = True
    kind = method.rsplit("/", 1)[1]
    raw = queries.query_wire(kind, queries.scope(frame.value))
    for _ in range(2):
        assert "raw" in query(method, raw)
    assert len(calls) == 2 and permissions and method not in ingress.responses
    assert frame.status()["physical_release_verified"] is False


@pytest.mark.parametrize("method", owned.METHODS)
@pytest.mark.parametrize("change", ["foreign", "unknown-wire"])
def test_foreign_or_unknown_cleanup_never_retires_or_calls_native(retained, method, change):
    _, frame, query, _, calls, _, _ = retained
    raw = (
        request(method, cid="f" * 64) if change == "foreign" else request(method) + b"\x98\x06\x01"
    )
    assert query(method, raw) == {"error": "INVALID_ARGUMENT"}
    assert not calls and not frame.retiring and not frame.failed


@pytest.mark.parametrize("timeout", [-1, 61, 2**63 - 1])
def test_stop_timeout_bound_never_retires_or_calls_native(retained, timeout):
    _, frame, query, _, calls, _, _ = retained
    assert query(owned.METHODS[0], request(owned.METHODS[0], timeout)) == {
        "error": "INVALID_ARGUMENT"
    }
    assert not calls and not frame.retiring


def test_grace_stop_reviews_terminate_and_kill_not_new_admission(retained):
    _, _, query, _, _, permissions, _ = retained
    assert query(owned.METHODS[0], request(owned.METHODS[0], 60)) == {"raw": ""}
    assert {p[1] for p in permissions} == {"terminate", "kill"}


@pytest.mark.parametrize("method", owned.READS)
def test_final_read_review_checks_existing_owned_permissions_without_native_IO(retained, method):
    _, frame, _, state, calls, permissions, _ = retained
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-source-gone"))
    owned.review_read(frame, method)
    assert permissions and not calls and not frame.retiring
    state["permission"] = False
    with pytest.raises(KubeletOwnedPermissionDenied):
        owned.review_read(frame, method)
    assert not calls


@pytest.mark.parametrize("method", owned.METHODS)
def test_original_owned_response_loss_no_automatic_retry_and_no_relaunch(retained, method):
    ingress, frame, query, state, calls, _, _ = retained

    def lose(_, context):
        context.abort(grpc.StatusCode.UNAVAILABLE, "TEST-private")

    state["fail"] = lose
    assert query(method, request(method)) == {"error": "UNAVAILABLE"}
    assert len(calls) == 1 and frame.retiring and not frame.failed
    assert query(queries.ingress_tests.module.METHODS[0], queries.requests(frame)[0]) == {
        "error": "FAILED_PRECONDITION"
    }
    state["fail"] = None
    assert query(method, request(method)) == {"raw": ""} and len(calls) == 2
    assert method not in ingress.responses


@pytest.mark.parametrize("change", ["permission", "ownership", "socket", "members"])
def test_post_effect_revoke_or_replacement_preserves_uncertainty_not_success(
    retained, monkeypatch, change
):
    _, frame, query, state, calls, _, original = retained

    def revoke(value, _):
        if change in {"permission", "ownership"}:
            state[change] = False
        elif change == "socket":
            monkeypatch.setattr(
                type(frame.rpc_socket),
                "matches",
                lambda *_: (_ for _ in ()).throw(ValueError("TEST-replaced")),
            )
        else:
            monkeypatch.setattr(owned, "members", lambda _: (original[0], None))
        return owned.wire(value)

    state["fail"] = revoke
    assert query(owned.METHODS[0], request(owned.METHODS[0])) == {
        "error": "PERMISSION_DENIED" if change in {"permission", "ownership"} else "UNAVAILABLE"
    }
    assert len(calls) == 1 and frame.retiring and not frame.failed


def test_32_owned_calls_serialized_without_holding_native_lease_across_daemon_io(retained):
    _, frame, _, _, calls, permissions, _ = retained
    # A real BinaryName uses its own original lease; these TEST leases record
    # permission only. There is no outer native journal lock through gRPC IO.
    with ThreadPoolExecutor(max_workers=16) as pool:
        replies = list(
            pool.map(
                lambda _: owned.invoke(frame, owned.METHODS[0], request(owned.METHODS[0])),
                range(32),
            )
        )
    assert replies == [b""] * 32 and len(calls) == 32 and permissions


def test_cleanup_holds_stage_lock_close_waits_and_native_handles_not_released(retained):
    _, frame, _, state, calls, _, _ = retained
    entered, release = threading.Event(), threading.Event()
    state.update(entered=entered, release=release)
    with ThreadPoolExecutor(max_workers=2) as pool:
        stopping = pool.submit(owned.invoke, frame, owned.METHODS[0], request(owned.METHODS[0]))
        assert entered.wait(5)
        closing = pool.submit(frame.close)
        assert not closing.done()
        release.set()
        assert stopping.result(10) == b""
        closing.result(10)
    assert frame.closed and len(calls) == 1


@pytest.mark.parametrize("method", owned.METHODS)
def test_malformed_cleanup_response_keeps_retiring_without_cached_success(retained, method):
    ingress, frame, query, state, calls, _, _ = retained
    state["fail"] = lambda *_: b"\x98\x06\x01"
    assert query(method, request(method)) == {"error": "UNAVAILABLE"}
    assert frame.retiring and len(calls) == 1 and method not in ingress.responses


def test_retirement_blocks_direct_creation_and_workers_but_not_owned_status(retained):
    _, frame, query, _, _, _, _ = retained
    assert query(owned.METHODS[0], request(owned.METHODS[0])) == {"raw": ""}
    with pytest.raises(ValueError):
        frame.restart_workers()
    with pytest.raises(ValueError):
        frame.create_container(queries.requests(frame)[1])
    assert "raw" in query(owned.READS[3], b"")


def test_retirement_latch_tamper_is_rejected_before_owned_io(retained):
    _, frame, query, _, calls, _, _ = retained
    frame.retiring = True
    # Transport rejects local tampering BEFORE reading a command, so no normal
    # gRPC reply can be manufactured. Exercise its pre-IO guard directly.
    with pytest.raises(ValueError):
        owned.invoke(frame, owned.METHODS[0], request(owned.METHODS[0]))
    assert not calls
    frame.retiring = frame.retiring_pin


@pytest.fixture
def original_nodes(declaration):
    """Typed retained graph with TEST binding functions; no signed/native grant."""
    remote, creator = object(), object()
    scope, pod = object(), declaration["allocation_plan"]["pod_uid"]
    frame = S(
        runtime=S(owner=S(creator=creator)),
        target=S(
            scope=scope,
            pod_uid=pod,
            binding=declaration["binding"],
            group_id="TEST-group",
            generation=1,
            rank=0,
        ),
        remote=remote,
    )
    for name, service_type, plan_type, member_type, node_type, handler_type, cid in (
        (
            "sandbox",
            owned.OriginalSandboxService,
            owned.OriginalSandboxSourcePlan,
            owned.OriginalDaemonSandboxMember,
            owned.RestoredRuntime,
            owned.SandboxRuntimeHandler,
            "1" * 64,
        ),
        (
            "gpu",
            owned.OriginalGPUHostService,
            owned.OriginalDaemonMemberPlan,
            owned.OriginalDaemonMember,
            owned.GPUNode,
            owned.RuntimeHandler,
            "2" * 64,
        ),
    ):
        service, plan, member = map(object.__new__, (service_type, plan_type, member_type))
        control, first, node = map(
            object.__new__, (owned.PreCreateControl, owned.CRIFirstCreateAuthorizer, node_type)
        )
        handler, permissions = map(object.__new__, (handler_type, owned.CentralRuntimePermissions))
        target = S(
            container_id=cid,
            scope=scope,
            pod_uid=pod,
            binding=frame.target.binding,
            group_id=frame.target.group_id,
            generation=1,
            rank=0,
            member=S(pod_uid=pod, group_id=frame.target.group_id, generation=1, rank=0),
        )
        handler.native, handler.custody_sha256 = S(target=target), "a" * 64
        handler._binding = lambda: None  # TEST-only signed journal/native port.
        handler.authority = S(current_reader=permissions)
        permissions.remote, permissions.authority = remote, handler.authority
        permissions.target, permissions.ref = target, dict(custody_sha256=handler.custody_sha256)
        node.handler, first.node = handler, node
        member.target, member.creator, member.control = target, creator, control
        control.target, control.first, first.target = target, first, target
        plan.pid, plan.policy, plan._policy = os.getpid(), (), lambda: ()
        plan.target, plan.member, plan.attempted, plan.receipt = (
            target,
            member,
            True,
            b"TEST-signed",
        )
        service.closed, service.pid, service.plan = False, os.getpid(), plan
        service.policy, service._policy, service._local = (), lambda: (), lambda: None
        setattr(frame, name, service)
    return frame


def test_resolver_only_retained_original_nodes_even_without_confirmed_rpc_reply(original_nodes):
    nodes = owned.members(original_nodes)
    assert nodes[0][5] is original_nodes.sandbox.plan.member.control.first.node
    assert nodes[1][5] is original_nodes.gpu.plan.member.control.first.node


@pytest.mark.parametrize(
    "change",
    [
        "remote",
        "custody",
        "scope",
        "pod",
        "workload-binding",
        "generation",
        "control",
        "first",
        "handler",
        "service",
        "policy",
        "member",
        "binding",
    ],
)
def test_resolver_foreign_or_replaced_retained_graph_denied(original_nodes, change):
    frame = original_nodes
    service, plan = frame.gpu, frame.gpu.plan
    member, node = plan.member, plan.member.control.first.node
    h, p = node.handler, node.handler.authority.current_reader
    if change == "remote":
        p.remote = object()
    elif change == "custody":
        p.ref["custody_sha256"] = "b" * 64
    elif change == "scope":
        h.native.target.scope = object()
    elif change == "pod":
        h.native.target.pod_uid = "foreign"
    elif change == "workload-binding":
        h.native.target.binding = {"TEST": "foreign"}
    elif change == "generation":
        h.native.target.generation = 2
    elif change == "control":
        member.control.target = object()
    elif change == "first":
        member.control.first.target = object()
    elif change == "handler":
        node.handler = S()
    elif change == "service":
        service.closed = True
    elif change == "policy":
        plan.policy = ("foreign",)
    elif change == "member":
        plan.member = S()
    else:
        h._binding = lambda: (_ for _ in ()).throw(ValueError("TEST-original-binding"))
    with pytest.raises(ValueError):
        owned.members(frame)


@pytest.mark.parametrize("attempted", [True, False])
def test_no_node_after_consumed_enrollment_is_not_unissued_or_empty(original_nodes, attempted):
    frame = original_nodes
    plan = frame.gpu.plan
    plan.member = plan.target = None
    plan.attempted, plan.receipt = attempted, None
    if attempted:
        with pytest.raises(ValueError):
            owned.members(frame)
    else:
        assert owned.members(frame)[1] is None
