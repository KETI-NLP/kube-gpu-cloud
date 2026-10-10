"""First Run with no future Run protobuf; Go/Unix/pidfd + real S1 custody.

Central/native/Pod/positive authority ports are explicitly TEST. No actual
cluster/kubelet/GPU/fence/return/accounting acceptance is claimed.
"""

import base64
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace

import grpc
import pytest
import test_runtime_host_cri_ingress as custody
import test_runtime_kubelet_queries as native_queries
from gpu_platform_agent import runtime_gpu_host_execution as module
from gpu_platform_agent import runtime_member_requests as contract
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_cri_queries as queries
from gpu_platform_evidence.runtime_cri_domains import DomainScope, select
from gpu_platform_evidence.runtime_cri_pending import PendingSandboxIdentity
from gpu_platform_evidence.runtime_cri_views import compose
from gpu_platform_evidence.runtime_cri_wire import message, sandbox_opaque, sandbox_opaque_policy
from test_runtime_cri_request_order import reordered

target = custody.target
image = custody.image
case = custody.case
bridge_binary = custody.bridge_binary
pipeline = custody.pipeline
wire = custody.deferred.wire
METHODS = custody.deferred.ingress.module.METHODS


@pytest.fixture
def declaration(target, case, tmp_path_factory):
    value = custody.declaration.__wrapped__(target, case)
    del value["rpc"]["sandbox_request_base64"], value["rpc"]["sandbox_request_sha256"]
    value["rpc"].update(
        sandbox_mode=module.DEFERRED_RUN,
        sandbox_opaque_base64=base64.b64encode(sandbox_opaque(case["pair"][0])).decode(),
    )
    parent = tmp_path_factory.mktemp("run") / "state"
    parent.mkdir(mode=0o700)
    value["rpc"].update(
        path=str(parent / "containerd.sock"),
        parent_pin=asdict(DirectoryPin.capture(str(parent))),
    )
    value["network"]["directory"] = str(parent / "netns")
    return value


@pytest.fixture
def coordinator(declaration, case, image, tmp_path, monkeypatch):
    fixture = custody.coordinator.__wrapped__(declaration, case, image, tmp_path, monkeypatch)
    result = next(fixture)
    result[1].process.prefix = declaration["rpc"]["path"].removesuffix("/state/containerd.sock")
    Port = result[-1]
    original = Port.before_store

    def before_store(port, name):
        result = original(port, name)
        return canonical(case["pod"]) if port.name == "preparation" else result

    monkeypatch.setattr(Port, "before_store", before_store)
    try:
        yield result
    finally:
        fixture.close()


@pytest.fixture
def native_reads(coordinator, declaration, monkeypatch):
    """Real disposable Unix gRPC TEST daemon; not real node authority."""
    frame = coordinator[0]
    calls = []

    class Service(grpc.GenericRpcHandler):
        def service(self, detail):
            if detail.method not in queries.METHODS:
                return None

            def reply(raw, context):
                calls.append((detail.method, raw))
                kind = detail.method.rsplit("/", 1)[1]
                value = native_queries.reply(
                    kind, raw, frame.query_scope(None, None), {"ready": False}
                )
                if kind == "ImageStatus":
                    ref = message("ImageStatusRequest").FromString(raw).image.image
                    value.image.id = "sha256:" + hashlib.sha256(ref.encode()).hexdigest()
                return wire(value)

            return grpc.unary_unary_rpc_method_handler(reply)

    with ThreadPoolExecutor(max_workers=4) as pool:
        server = grpc.server(pool)
        server.add_generic_rpc_handlers((Service(),))
        assert server.add_insecure_port("unix:" + declaration["rpc"]["path"])
        os.chmod(declaration["rpc"]["path"], 0o600)
        server.start()
        monkeypatch.setattr(DaemonGRPCSocketPin, "capture", native_queries.REAL_CAPTURE)
        try:
            yield calls
        finally:
            server.stop(0).wait(10)


@pytest.fixture
def read_pipeline(native_reads, coordinator, bridge_binary, tmp_path):
    fixture = pipeline.__wrapped__(coordinator, bridge_binary, tmp_path)
    try:
        yield next(fixture), native_reads
    finally:
        fixture.close()


def test_closed_declaration_no_full_Run_or_IO(declaration, monkeypatch):
    monkeypatch.setattr(module.os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    assert canonical(module.inputs(declaration)) == canonical(declaration)
    assert "sandbox_request_base64" not in declaration["rpc"]
    for change in (
        {"sandbox_request_base64": ""},
        {"sandbox_request_sha256": "a" * 64},
        {"sandbox_mode": "foreign"},
        {"sandbox_opaque_base64": "%%%"},
        {"sandbox_opaque_base64": base64.b64encode(b"\x1a\x01x").decode()},
        {"request_custody": "foreign"},
    ):
        bad = deepcopy(declaration)
        bad["rpc"].update(change)
        with pytest.raises(module.GPUHostExecutionError):
            module.inputs(bad)
    for field in ("request_custody", "create_mode"):
        bad = deepcopy(declaration)
        del bad["rpc"][field]
        with pytest.raises(module.GPUHostExecutionError):
            module.inputs(bad)


@pytest.mark.parametrize("field", ["metadata", "labels", "annotations", "handler"])
def test_projection_only_removes_current_identity_not_authorizes_it(case, field):
    value = message("RunPodSandboxRequest").FromString(case["pair"][0])
    if field == "metadata":
        value.config.metadata.uid = "foreign"
    elif field == "handler":
        value.runtime_handler = "foreign"
    else:
        getattr(value.config, field)["foreign"] = "private"
    if field in {"labels", "annotations"}:
        assert sandbox_opaque(wire(value)) != sandbox_opaque(case["pair"][0])
    else:
        assert sandbox_opaque(wire(value)) == sandbox_opaque(case["pair"][0])


@pytest.mark.parametrize(
    "field", ["hostname", "log", "dns", "port", "cpu", "security", "labels", "annotations"]
)
def test_opaque_fields_not_adopted_or_dropped(case, field):
    value = message("RunPodSandboxRequest").FromString(case["pair"][0])
    if field == "hostname":
        value.config.hostname = "foreign"
    elif field == "log":
        value.config.log_directory = "/foreign"
    elif field == "dns":
        value.config.dns_config.servers.append("192.0.2.1")
    elif field == "port":
        value.config.port_mappings.add(container_port=42)
    elif field == "cpu":
        value.config.linux.resources.cpu_quota += 1
    elif field == "security":
        value.config.linux.security_context.seccomp.profile_type = 1
    else:
        getattr(value.config, field)["runtime.setting"] = "foreign"
    opaque = sandbox_opaque(wire(value))
    assert opaque != sandbox_opaque(case["pair"][0])
    assert sandbox_opaque_policy(opaque) == opaque
    with pytest.raises(ValueError):
        sandbox_opaque(wire(value) + b"\x98\x06\x01")


def test_empty_opaque_not_a_sandbox_config():
    assert sandbox_opaque_policy(b"") == b""
    raw = wire(message("RunPodSandboxRequest")(runtime_handler="foreign"))
    with pytest.raises(ValueError):
        sandbox_opaque_policy(raw)
    with pytest.raises(ValueError):
        sandbox_opaque(raw + raw)


@pytest.mark.parametrize(
    "field", ["name", "uid", "namespace", "attempt", "handler", "labels", "annotations"]
)
@pytest.mark.parametrize("bad", [None, "", "\0", "a" * 32769])
def test_pending_identity_closed_and_bounded(coordinator, field, bad):
    frame, *_ = coordinator
    frame.prepare()
    scope = frame.query_scope(None, None)
    identity = scope.pending_sandbox
    assert identity is not None
    if field == "handler":
        identity = replace(identity, runtime_handler=bad)
    elif field in {"labels", "annotations"}:
        identity = replace(
            identity,
            config=replace(identity.config, **{field[:-1] + "_items": (("key", bad),)}),
        )
    else:
        identity = replace(
            identity,
            config=replace(
                identity.config, metadata=replace(identity.config.metadata, **{field: bad})
            ),
        )
    if field in {"labels", "annotations"} and bad == "":
        # Empty map values are valid, unlike an empty identity or runtime handler.
        replace(scope, pending_sandbox=identity).original()
    else:
        with pytest.raises(ValueError):
            replace(scope, pending_sandbox=identity).original()


def test_actual_preRun_Status_images_lists_without_future_Run_or_journal_effect(
    read_pipeline, case
):
    current, calls = read_pipeline
    _, frame, events, _, _, query, *_ = current
    before = frame.cri_capture.journal.host_read()
    scope = frame.query_scope(None, None)
    for kind in ("Version", "Status", "ImageStatus", "ListPodSandbox", "ListContainers"):
        method = (queries.IMAGE if kind == "ImageStatus" else queries.RUNTIME) + kind
        result = query(method, native_queries.query_wire(kind, scope))
        assert "raw" in result
        value = message(kind + "Response").FromString(base64.b64decode(result["raw"]))
        if kind == "Status":
            assert all(not item.status for item in value.status.conditions)
        if kind in {"ListPodSandbox", "ListContainers"}:
            assert not value.ListFields()
    assert len(calls) == 3
    assert frame.sandbox_wire() is frame.materialized_sandbox is None
    assert frame.cri_capture.journal.host_read() == before
    assert events.count("sandbox-rpc.run") == 0
    assert "raw" in query(METHODS[0], case["pair"][0])


def test_pending_queries_identity_without_synthetic_protobuf_or_positive_native(coordinator):
    frame, *_ = coordinator
    frame.prepare()
    scope = frame.query_scope(None, None)
    pending, create = scope.original()
    assert type(pending) is PendingSandboxIdentity and create is None
    assert scope.sandbox_raw is scope.create_raw is scope.sandbox_id is scope.container_id is None
    assert not hasattr(pending, "SerializeToString")
    assert frame.materialized_sandbox is None
    labels = pending.config.labels
    labels["foreign"] = "mutation"
    assert "foreign" not in pending.config.labels
    for name in ("ListPodSandbox", "ListContainers", "ListPodSandboxStats", "ListContainerStats"):
        plan = queries.prepare(scope, queries.RUNTIME + name, wire(message(name + "Request")()))
        assert plan.requests == ()
    with pytest.raises(ValueError):
        queries.sandbox_record(message("PodSandbox")(id="1" * 64), scope)
    with pytest.raises(ValueError):
        replace(scope, sandbox_id="1" * 64).original()
    with pytest.raises(ValueError):
        replace(scope, create_raw=b"").original()
    with pytest.raises(ValueError):
        replace(scope, pending_sandbox=object()).original()


def test_pending_domain_and_image_union_no_full_Run_no_primary_fallback(coordinator, case):
    frame, *_ = coordinator
    frame.prepare()
    original = frame.query_scope(None, None)
    aliases = ("sha256:" + "a" * 64, "sha256:" + frame.application_image.config_sha256)
    scope = DomainScope(original, aliases)
    assert select(scope, METHODS[0], case["pair"][0]).kind == "scoped"
    protected = message("RunPodSandboxRequest").FromString(case["pair"][0])
    protected.runtime_handler = "foreign"
    assert select(scope, METHODS[0], wire(protected)).kind == "scoped"
    method = queries.IMAGE + "ListImages"
    raw = wire(message("ListImagesRequest")())
    own = message("ListImagesResponse")()
    for ref, alias in zip(
        (original.sandbox_image, original.application_image().image), aliases, strict=True
    ):
        own.images.add(id=alias, repo_digests=[ref], size=1)
    result = compose(scope, method, raw, b"", wire(own))
    assert len(message("ListImagesResponse").FromString(result).images) == 2
    assert frame.materialized_sandbox is None
    with pytest.raises(ValueError):
        compose(scope, method, raw, b"", wire(own) + b"\x98\x06\x01")


@pytest.mark.parametrize("resolved", [False, True])
def test_first_actual_authenticated_Run_then_Create_Start_raw_custody_and_replay(
    pipeline, case, resolved
):
    ingress, frame, events, _, _, query, *_ = pipeline
    assert frame.sandbox_wire() is frame.materialized_sandbox is None
    first = reordered(case["pair"][0], message("RunPodSandboxRequest").DESCRIPTOR)
    assert "raw" in query(METHODS[0], first)
    assert frame.materialized_sandbox == case["pair"][0]
    assert (
        frame.cri_capture.journal.host_cri_wire(
            frame.cri_capture.execution, "RunPodSandbox", "HostCRIIntent"
        )
        == first
    )
    assert ingress.responses[METHODS[0]][0] == first
    assert "raw" in query(METHODS[0], case["pair"][0])
    create = custody.deferred.actual_create(frame, case, resolved=resolved)
    assert "raw" in query(METHODS[1], create)
    assert "raw" in query(
        METHODS[2], wire(message("StartContainerRequest")(container_id=frame.created_id))
    )
    frame.restart_workers()
    assert "raw" in query(METHODS[0], first)
    assert (
        events.count("sandbox-rpc.run")
        == events.count("create.run")
        == events.count("start.run")
        == 1
    )
    assert frame.query_scope("1" * 64, "2" * 64).pending_sandbox is None


@pytest.mark.parametrize(
    "field", ["uid", "handler", "opaque", "privileged", "unknown", "labels", "annotations"]
)
def test_bad_actual_Run_rejected_without_journal_effect_or_poison(pipeline, case, field):
    _, frame, events, _, _, query, *_ = pipeline
    before = frame.cri_capture.journal.host_read()
    request = message("RunPodSandboxRequest").FromString(case["pair"][0])
    if field == "uid":
        request.config.metadata.uid = "foreign"
    elif field == "handler":
        request.runtime_handler = "foreign"
    elif field == "opaque":
        request.config.log_directory = "/foreign"
    elif field == "privileged":
        request.config.linux.security_context.privileged = True
    elif field in {"labels", "annotations"}:
        getattr(request.config, field)["runtime.setting"] = "foreign"
    raw = wire(request) + (b"\x98\x06\x01" if field == "unknown" else b"")
    assert query(METHODS[0], raw) == {"error": "INVALID_ARGUMENT"}
    assert frame.materialized_sandbox is None and not frame.failed
    assert frame.cri_capture.journal.host_read() == before and "sandbox-rpc.run" not in events
    assert "raw" in query(METHODS[0], case["pair"][0])


@pytest.mark.parametrize("field", ["labels", "annotations"])
def test_current_Pod_map_equality_is_not_independent_runtime_opaque_approval(pipeline, case, field):
    _, frame, events, _, _, query, *_ = pipeline
    case["pod"]["metadata"].setdefault(field, {})["runtime.setting"] = "foreign"
    request = message("RunPodSandboxRequest").FromString(case["pair"][0])
    getattr(request.config, field)["runtime.setting"] = "foreign"
    before = frame.cri_capture.journal.host_read()
    assert query(METHODS[0], wire(request)) == {"error": "INVALID_ARGUMENT"}
    assert frame.materialized_sandbox is None and not frame.failed
    assert events.count("sandbox-rpc.run") == 0 and frame.cri_capture.journal.host_read() == before


def test_current_Pod_race_between_real_validation_and_effect_denies(pipeline, case, monkeypatch):
    _, frame, events, _, _, query, *_ = pipeline
    original = contract.validate_sandbox_request

    def validate(*args, **kw):
        original(*args, **kw)
        case["pod"]["metadata"]["annotations"] = {"raced": "changed"}

    monkeypatch.setattr(contract, "validate_sandbox_request", validate)
    before = frame.cri_capture.journal.host_read()
    assert "error" in query(METHODS[0], case["pair"][0])
    assert frame.failed and frame.materialized_sandbox is None
    assert events.count("sandbox-rpc.run") == 0 and frame.cri_capture.journal.host_read() == before


@pytest.mark.parametrize("field", ["uid", "deletion", "annotations", "command"])
def test_current_Pod_revocation_after_prepare_denied_before_Run(pipeline, case, field):
    _, frame, events, _, _, query, *_ = pipeline
    if field == "uid":
        case["pod"]["metadata"]["uid"] = "00000000-0000-0000-0000-000000000099"
    elif field == "deletion":
        case["pod"]["metadata"]["deletionTimestamp"] = "2026-10-11T00:00:00Z"
    elif field == "annotations":
        case["pod"]["metadata"]["annotations"] = {"foreign": "changed"}
    else:
        case["pod"]["spec"]["containers"][0]["command"] = ["foreign"]
    before = frame.cri_capture.journal.host_read()
    assert "error" in query(METHODS[0], case["pair"][0])
    assert frame.failed and frame.materialized_sandbox is None
    assert events.count("sandbox-rpc.run") == 0 and frame.cri_capture.journal.host_read() == before


def test_32_authenticated_dispatch_race_one_native_attempt(pipeline, case):
    ingress, frame, events, *_ = pipeline
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _: ingress.dispatch(METHODS[0], case["pair"][0]), range(32)))
    assert len(set(results)) == 1
    assert frame.materialized_sandbox == case["pair"][0]
    assert events.count("sandbox-rpc.run") == 1 and not frame.failed


def test_uncertain_native_Run_preserves_first_raw_no_resend(pipeline, case, monkeypatch):
    _, frame, events, _, Port, query, *_ = pipeline
    original = Port.run

    def run(port):
        if port.name != "sandbox-rpc":
            return original(port)
        cap = port.kwargs["cri_capture"]
        cap.begin("RunPodSandbox", port.kwargs["request"], port.kwargs.get("received_request"))
        events.append("sandbox-rpc.run")  # TEST dispatched native effect; response never observed.
        raise ValueError("TEST native response lost")

    monkeypatch.setattr(Port, "run", run)
    first = reordered(case["pair"][0], message("RunPodSandboxRequest").DESCRIPTOR)
    assert "error" in query(METHODS[0], first)
    assert frame.failed and frame.materialized_sandbox == case["pair"][0]
    assert frame.cri_capture.journal.host_read()["unknown_request_outcome"]
    assert (
        frame.cri_capture.journal.host_cri_wire(
            frame.cri_capture.execution, "RunPodSandbox", "HostCRIIntent"
        )
        == first
    )
    assert "error" in query(METHODS[0], first)
    assert events.count("sandbox-rpc.run") == 1
    with pytest.raises(module.GPUHostExecutionError):
        frame.restart_workers()


def test_eager_start_and_unbound_materialization_cannot_bypass_authentication(coordinator, case):
    frame, _, events, *_ = coordinator
    with pytest.raises(module.GPUHostExecutionError):
        frame.start()
    frame.prepare()
    with pytest.raises(module.GPUHostExecutionError):
        frame.run_sandbox(case["pair"][0])
    assert frame.failed and frame.materialized_sandbox is None
    assert events.count("sandbox-rpc.run") == 0
