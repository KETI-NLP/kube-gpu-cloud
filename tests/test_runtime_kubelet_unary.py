"""Actual original Unix/Go/Python/peer IO, TEST central/member/native metadata."""

import base64
import os
from concurrent.futures import ThreadPoolExecutor

import grpc
import pytest
import test_runtime_cri_unary as pure
import test_runtime_kubelet_owned as old_owned
import test_runtime_kubelet_queries as old
import test_runtime_kubelet_routed as old_routed
from gpu_platform_agent import runtime_kubelet_domains as domains
from gpu_platform_agent import runtime_kubelet_owned as owned
from gpu_platform_agent import runtime_kubelet_queries as agent
from gpu_platform_evidence import runtime_cri_queries as wire
from gpu_platform_evidence import runtime_cri_views as views
from gpu_platform_evidence.runtime_cri_domains import DomainScope
from gpu_platform_evidence.runtime_cri_wire import message

target = old.target
declaration = old.declaration
bridge_binary = old.bridge_binary
pipeline = old.pipeline
coordinator = old.coordinator
prepared = old_routed.prepared
routed = old_routed.routed
retained = old_owned.retained
R = pure.R


@pytest.fixture
def daemon(declaration):
    scope = DomainScope(old.scope(declaration))
    state, calls, permissions = dict(permission=True, ownership=True), [], []

    class Backend(grpc.GenericRpcHandler):
        def service(self, detail):
            def invoke(raw, context):
                calls.append((detail.method, raw))
                name = detail.method.rsplit("/", 1)[1]
                if name in pure.NAMES or name == "Status":
                    value = pure.reply(scope, name, state.get("ready", True))
                elif detail.method in owned.METHODS:
                    value = message(name + "Response")()
                else:
                    value = old.reply(
                        name, raw, scope.original, dict(ready=False, sandbox=1, container=3)
                    )
                if state.get("modify"):
                    state["modify"](value, context)
                return wire.wire(value)

            return grpc.unary_unary_rpc_method_handler(invoke)

    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    server.add_generic_rpc_handlers((Backend(),))
    assert server.add_insecure_port("unix:" + declaration["rpc"]["path"])
    os.chmod(declaration["rpc"]["path"], 0o600)
    server.start()
    try:
        yield state, calls, permissions
    finally:
        server.stop(0).wait(5)


def request(frame, name):
    value = message(name + "Request")()
    if name == "ContainerStats":
        value.container_id = frame.created_id
    elif name == "PodSandboxStats":
        value.pod_sandbox_id = frame.sandbox_target.container_id
    return wire.wire(value)


@pytest.mark.parametrize("method", wire.ADDITIONAL_METHODS)
def test_original_scoped_query_real_socket_verifies_and_binds_native_request(
    pipeline, daemon, method
):
    _, frame, _ = old.started(pipeline)
    name = method.rsplit("/", 1)[1]
    result = agent.query(frame, method, request(frame, name))
    assert wire.closed(result, name + "Response") is not None
    assert len(daemon[1]) == (2 if name == "ListPodSandboxMetrics" else 1)
    if name.startswith("List") and name.endswith("Stats"):
        native = message(name + "Request").FromString(daemon[1][0][1])
        assert native.filter.id in {"1" * 64, "2" * 64}
    assert frame.status()["physical_release_verified"] is False


@pytest.mark.parametrize("method", owned.WHOLE_READS)
def test_owned_new_read_after_source_revoke_uses_fresh_existing_state_review(retained, method):
    ingress, frame, _, state, calls, checks, _ = retained
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
    name = method.rsplit("/", 1)[1]
    raw = request(frame, name)
    before = ingress.responses_pin
    assert wire.closed(ingress.dispatch(method, raw), name + "Response") is not None
    count = 2 if name == "ListPodSandboxMetrics" else 1
    assert len(calls) == count and checks and ingress.responses_pin == before
    state["permission"] = False
    with pytest.raises(old_owned.KubeletOwnedPermissionDenied):
        ingress.dispatch(method, raw)
    assert len(calls) == count and not frame.retiring


@pytest.mark.parametrize(
    "method",
    [m for m in views.COMMON_METHODS if m not in views.METHODS and not m.endswith("ImageStatus")],
)
def test_whole_new_unary_view_uses_actual_original_scoped_query_not_stub(routed, daemon, method):
    s, _, _, primary_calls, call, _, _ = routed
    # First exact original stages, native effect ports remain explicitly TEST.
    for m, raw in zip(old.ingress_tests.module.METHODS[:3], old.requests(s["frame"]), strict=True):
        assert "raw" in call(m, raw)[0]
    name = method.rsplit("/", 1)[1]
    primary = pure.reply(s["view_scope"], name)
    s["primary_reply"] = lambda *args: wire.wire(primary)
    before = tuple(s["frame"].resources_pin)
    for _ in range(2):
        result, code = call(method, b"")
        assert code == 9 and base64.b64decode(result["raw"]) == wire.wire(primary)
        s["frame"].restart_workers()
    assert (
        len(primary_calls) == 2
        and len(daemon[1]) == (4 if name == "ListPodSandboxMetrics" else 2)
        and s["frame"].resources_pin == before
    )


@pytest.mark.parametrize("failure", ["primary", "scoped", "late-revoke"])
def test_whole_status_never_returns_primary_ready_on_side_failure(routed, daemon, failure):
    s, _, _, primary_calls, call, _, _ = routed
    value = pure.reply(s["view_scope"], "Status")

    def primary(method, raw, context):
        if failure == "primary":
            context.abort(grpc.StatusCode.UNAVAILABLE, "TEST-primary-loss")
        return wire.wire(value)

    s["primary_reply"] = primary
    if failure == "scoped":
        daemon[0]["modify"] = lambda value, ctx: ctx.abort(
            grpc.StatusCode.UNAVAILABLE, "TEST-scoped-loss"
        )
    elif failure == "late-revoke":
        daemon[0]["modify"] = lambda value, ctx: setattr(
            s["frame"].source, "current", lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
        )
    assert call(R + "Status", b"")[0] == {"error": "UNAVAILABLE"}
    assert len(primary_calls) == 1
    assert len(daemon[1]) == (0 if failure == "primary" else 1)


@pytest.mark.parametrize("name", ["ContainerStats", "PodSandboxStats"])
def test_whole_exact_stats_routes_only_to_existing_scoped_native_owner(routed, daemon, name):
    s, _, _, primary_calls, call, _, _ = routed
    for m, raw in zip(old.ingress_tests.module.METHODS[:3], old.requests(s["frame"]), strict=True):
        assert "raw" in call(m, raw)[0]
    result, code = call(R + name, request(s["frame"], name))
    assert code == 0 and wire.closed(base64.b64decode(result["raw"]), name + "Response")
    assert not primary_calls and len(daemon[1]) == 1


@pytest.mark.parametrize("name", ["ImageStatus", "ListImages"])
@pytest.mark.parametrize("failure", [None, "primary-conflict", "scoped-conflict"])
def test_whole_config_ID_read_uses_original_reference_and_rejects_shared_image_collision(
    routed, daemon, monkeypatch, name, failure
):
    s, _, _, primary_calls, call, _, _ = routed
    scope = s["view_scope"]
    image = old.reply("ImageStatus", pure.image_request(scope, "ImageStatus"), scope.original, {})
    aliases = (image.image.id, "sha256:" + "e" * 64)
    pinned = DomainScope(scope.original, aliases)
    monkeypatch.setattr(domains, "snapshot", lambda *a, **kw: (pinned, ("TEST-original-graph",)))
    raw = pure.image_request(pinned, name, aliases[0][7:15])
    response = image if name == "ImageStatus" else message("ListImagesResponse")()
    if name == "ListImages":
        response.images.add().CopyFrom(image.image)
    if failure == "primary-conflict":
        record = response.image if name == "ImageStatus" else response.images[0]
        record.size += 1
    elif failure == "scoped-conflict":

        def invalid(value, ctx):
            record = value.image if name == "ImageStatus" else value.images[0]
            record.id = "sha256:" + "f" * 64

        daemon[0]["modify"] = invalid
    s["primary_reply"] = lambda *args: wire.wire(response)
    result, code = call(pure.IMAGE + name, raw)
    if failure:
        assert result == {"error": "UNAVAILABLE"} and code == 1
    else:
        assert base64.b64decode(result["raw"]) == wire.wire(response) and code == 9
    assert primary_calls == [(pure.IMAGE + name, raw)] and len(daemon[1]) == 1
    native = message(name + "Request").FromString(daemon[1][0][1])
    assert (
        native.image if name == "ImageStatus" else native.filter.image
    ).image == scope.original.sandbox_image
