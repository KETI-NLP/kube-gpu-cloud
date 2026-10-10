"""Actual local Go/gRPC/pidfd and original validators; authority/native are TEST.

No real kubelet, GPU, physical return, Credit or cluster acceptance is claimed.
Only TEST code generates packets. Production never synthesizes future Create.
"""

import base64
import hashlib
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
import test_runtime_gpu_host_execution as host
import test_runtime_kubelet_ingress as ingress
import test_runtime_member_requests as packets
import test_runtime_sandbox_image as images
from gpu_platform_agent import runtime_gpu_host_execution as module
from gpu_platform_agent import runtime_member_requests as contract
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_cri_queries as queries
from gpu_platform_evidence.runtime_cri_wire import create_opaque, create_opaque_policy, message
from runtime_member_fixture import member_fixture

target = host.target
bridge_binary = ingress.bridge_binary
pipeline = ingress.pipeline


def wire(value):
    return value.SerializeToString(deterministic=True)


def approved_case(value, image):
    """Explicit TEST central template/current Pod, no real approval rebasing."""
    target = module._target(value)
    graph, *_ = member_fixture(target)
    record = graph.prepared.record()
    template = deepcopy(record["template"])
    template["spec"].update(packets.case()["prepared"].record()["template"]["spec"])
    template["spec"]["runtimeClassName"] = target.binding.runtime_class.object.name
    template["spec"]["securityContext"].update(
        runAsUser=target.binding.run_as_user, runAsGroup=target.binding.run_as_group
    )
    container = template["spec"]["containers"][0]
    container["image"] = image.reference
    container["env"] = [v for v in container["env"] if "valueFrom" not in v]
    record.update(template=template, template_sha256=digest(template))
    prepared = PreparedRuntimeMember(target.sha256, canonical(record).decode())
    return packets.build(target, prepared)


@pytest.fixture
def image(tmp_path):
    return images.approved(tmp_path)


@pytest.fixture
def case(target, image):
    return approved_case(ingress.declaration.__wrapped__(target), image)


@pytest.fixture
def declaration(target, case):
    value = ingress.declaration.__wrapped__(target)
    raw = case["pair"][0]
    rpc = value["rpc"]
    del rpc["create_template_base64"], rpc["create_template_sha256"]
    rpc.update(
        sandbox_request_base64=host.encoded(raw),
        sandbox_request_sha256=hashlib.sha256(raw).hexdigest(),
        create_mode=module.DEFERRED_CREATE,
        create_opaque_base64=host.encoded(create_opaque(case["pair"][1])),
    )
    value["gpu"]["runtime_environment"] = case["runtime"]
    return value


@pytest.fixture
def coordinator(declaration, case, image, monkeypatch):
    fixture = host.coordinator.__wrapped__(declaration, monkeypatch)
    result = next(fixture)
    original = module.OriginalSandboxMemberPreparation

    def prepare(*args, **kw):
        obj = original(*args, **kw)
        obj.prepared, obj.graph = case["prepared"], case["graph"]
        # Explicit TEST already accepted Run receipt port. Full production
        # observed_pod receipt/lease checks are tested separately.
        obj.observed_pod = lambda name: canonical(case["pod"])
        return obj

    monkeypatch.setattr(module, "OriginalSandboxMemberPreparation", prepare)
    monkeypatch.setattr(module.SandboxImageApproval, "from_archive", lambda *_: image)
    try:
        yield result
    finally:
        fixture.close()


def actual_create(frame, case, *, resolved=False):
    value = message("CreateContainerRequest").FromString(case["pair"][1])
    value.pod_sandbox_id = frame.sandbox_target.container_id
    if resolved:
        value.config.image.image = "sha256:" + frame.application_image.config_sha256
        value.config.image.user_specified_image = frame.application_image.reference
    return wire(value)


def started(pipeline, case, *, resolved=False):
    _, frame, _, _, _, query, *_ = pipeline
    assert "raw" in query(ingress.module.METHODS[0], case["pair"][0])
    raw = actual_create(frame, case, resolved=resolved)
    assert "raw" in query(ingress.module.METHODS[1], raw)
    start = message("StartContainerRequest")()
    start.container_id = frame.created_id
    assert "raw" in query(ingress.module.METHODS[2], wire(start))
    return raw


def test_declaration_is_closed_opaque_only_no_future_Create_or_IO(declaration, monkeypatch):
    monkeypatch.setattr(module.os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    assert canonical(module.inputs(declaration)) == canonical(declaration)
    assert "create_template_base64" not in declaration["rpc"]
    assert create_opaque_policy(base64.b64decode(declaration["rpc"]["create_opaque_base64"]))
    for change in (
        {"create_template_base64": ""},
        {"create_template_sha256": "a" * 64},
        {"create_mode": "foreign"},
        {"create_opaque_base64": "%%%"},
        {"create_opaque_base64": host.encoded(case_full(declaration))},
    ):
        bad = deepcopy(declaration)
        bad["rpc"].update(change)
        with pytest.raises(module.GPUHostExecutionError):
            module.inputs(bad)


def case_full(declaration):
    value = message("CreateContainerRequest")()
    value.pod_sandbox_id = "1" * 64
    return wire(value)


@pytest.mark.parametrize("field", ["cid", "sandbox", "image", "metadata", "command", "env", "cpu"])
def test_projection_removes_only_existing_validated_fields(case, field):
    value = message("CreateContainerRequest").FromString(case["pair"][1])
    old = create_opaque(wire(value))
    if field == "cid":
        value.pod_sandbox_id = "1" * 64
    elif field == "sandbox":
        value.sandbox_config.metadata.uid = "foreign"
    elif field == "image":
        value.config.image.image = "foreign"
    elif field == "metadata":
        value.config.metadata.name = "foreign"
    elif field == "command":
        value.config.command.append("foreign")
    elif field == "env":
        value.config.envs.add(key="FOREIGN", value="private")
    else:
        value.config.linux.resources.cpu_quota += 1
    assert create_opaque(wire(value)) == old  # NOT approval: real validators still reject.


@pytest.mark.parametrize(
    "field", ["mount", "security", "device", "annotation", "log", "resource", "image-extra"]
)
def test_opaque_fields_are_exact_not_dropped_or_adopted(case, field):
    value = message("CreateContainerRequest").FromString(case["pair"][1])
    if field == "mount":
        value.config.mounts.add(host_path="/foreign", container_path="/foreign")
    elif field == "security":
        value.config.linux.security_context.seccomp.profile_type = 1
    elif field == "device":
        value.config.devices.add(host_path="/dev/foreign", container_path="/dev/foreign")
    elif field == "annotation":
        value.config.annotations["foreign"] = "private"
    elif field == "log":
        value.config.log_path = "foreign"
    elif field == "resource":
        value.config.linux.resources.oom_score_adj = 42
    else:
        value.config.image.annotations["foreign"] = "private"
    assert create_opaque(wire(value)) != create_opaque(case["pair"][1])
    with pytest.raises(ValueError):
        create_opaque(wire(value) + b"\x98\x06\x01")


def test_empty_opaque_is_canonical_but_program_fields_not_policy():
    assert create_opaque_policy(b"") is not None
    value = message("CreateContainerRequest")()
    value.config.command.append("foreign")
    with pytest.raises(ValueError):
        create_opaque_policy(wire(value))


@pytest.mark.parametrize("resolved", [False, True])
def test_actual_authenticated_ingress_without_future_Create_exact_once_restart_replay(
    pipeline, case, resolved
):
    ingress_obj, frame, events, _, _, query, *_ = pipeline
    assert frame.materialized_request is frame.materialized_template is None
    before = frame.query_scope(None, None)
    assert before.original()[1] is None and before.create_raw is None
    raw = started(pipeline, case, resolved=resolved)
    assert frame.materialized_request == raw and frame.stage == "started"
    view = message("CreateContainerRequest").FromString(raw)
    view.ClearField("pod_sandbox_id")
    assert frame.materialized_template == wire(view)
    assert frame.create_rpc.kwargs["request"] == raw
    assert (
        frame.query_scope("1" * 64, "2" * 64).application_image().image
        == frame.application_image.reference
    )
    frame.restart_workers()
    prior = events.count("create.run")
    assert "raw" in query(ingress.module.METHODS[1], raw)
    assert events.count("create.run") == prior == 1
    assert events.count("sandbox-rpc.run") == events.count("start.run") == 1
    assert ingress_obj.responses_pin and not frame.failed
    assert frame.status()["execution_authority_verified"] is False


@pytest.mark.parametrize("change", ["command", "args", "workdir", "env", "cpu", "image"])
def test_actual_semantically_wrong_Create_denied_by_current_program_not_opaque(
    pipeline, case, change
):
    _, frame, events, _, _, query, *_ = pipeline
    assert "raw" in query(ingress.module.METHODS[0], case["pair"][0])
    value = message("CreateContainerRequest").FromString(actual_create(frame, case))
    if change in {"command", "args"}:
        getattr(value.config, change).append("foreign")
    elif change == "env":
        value.config.envs.add(key="FOREIGN", value="private")
    elif change == "cpu":
        value.config.linux.resources.cpu_quota += 1
    elif change == "image":
        value.config.image.image = "foreign@sha256:" + "b" * 64
    else:
        value.config.working_dir = "/foreign"
    raw = wire(value)
    assert create_opaque(raw) == base64.b64decode(frame.value["rpc"]["create_opaque_base64"])
    assert "error" in query(ingress.module.METHODS[1], raw)
    assert frame.failed and events.count("create.run") == 0
    assert frame.materialized_request is frame.materialized_template is None
    assert "error" in query(ingress.module.METHODS[1], raw)
    assert events.count("create.run") == 0


def test_opaque_change_rejects_before_current_Pod_IO_does_not_poison(pipeline, case):
    _, frame, events, _, _, query, *_ = pipeline
    assert "raw" in query(ingress.module.METHODS[0], case["pair"][0])
    value = message("CreateContainerRequest").FromString(actual_create(frame, case))
    value.config.log_path = "foreign"
    before = list(case["calls"])
    assert "error" in query(ingress.module.METHODS[1], wire(value))
    assert case["calls"] == before and not frame.failed and events.count("create.run") == 0
    assert "raw" in query(ingress.module.METHODS[1], actual_create(frame, case))


def test_current_Pod_race_across_real_validation_blocks_first_Create(pipeline, case, monkeypatch):
    _, frame, events, _, _, query, *_ = pipeline
    assert "raw" in query(ingress.module.METHODS[0], case["pair"][0])
    original = contract.validate_requests

    def validate(*args, **kw):
        original(*args, **kw)  # REAL program/image/env/mount check.
        case["pod"]["metadata"]["annotations"] = {"raced": "changed"}

    monkeypatch.setattr(contract, "validate_requests", validate)
    assert "error" in query(ingress.module.METHODS[1], actual_create(frame, case))
    assert events.count("create.run") == 0 and frame.failed


def test_32_Create_race_one_materialization_and_native_attempt(coordinator, case):
    frame, _, events, _, _ = coordinator
    frame.prepare()
    frame.run_sandbox(case["pair"][0])
    raw = actual_create(frame, case)

    def create(_):
        try:
            return frame.create_container(raw)
        except module.GPUHostExecutionError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(create, range(32)))
    assert sum(v is not None for v in results) == events.count("create.run") == 1
    assert frame.materialized_request == raw and not frame.failed


def test_eager_start_is_rejected_before_first_effect(coordinator):
    frame, _, events, _, _ = coordinator
    with pytest.raises(module.GPUHostExecutionError):
        frame.start()
    assert not frame.attempted and not frame.failed
    assert not any(e.endswith(".run") for e in events)


def test_native_Create_uncertain_result_retains_request_and_never_resends(
    coordinator, case, monkeypatch
):
    frame, _, events, _, port = coordinator
    frame.prepare()
    frame.run_sandbox(case["pair"][0])
    raw = actual_create(frame, case)
    original = port.run

    def run(self):
        result = original(self)
        if self.name == "create":
            raise ValueError("TEST response lost after native attempt")
        return result

    monkeypatch.setattr(port, "run", run)
    with pytest.raises(module.GPUHostExecutionError):
        frame.create_container(raw)
    retained = frame.resources_pin
    assert frame.failed and frame.materialized_request == raw
    for action in (lambda: frame.create_container(raw), frame.restart_workers):
        with pytest.raises(module.GPUHostExecutionError):
            action()
    assert frame.resources_pin == retained and events.count("create.run") == 1


def test_pending_queries_no_invented_container_or_unfiltered_native_list(coordinator):
    frame, *_ = coordinator
    frame.prepare()
    scope = frame.query_scope(None, None)
    assert scope.original()[1] is None
    for name in ("ListContainers", "ListContainerStats"):
        plan = queries.prepare(scope, queries.RUNTIME + name, wire(message(name + "Request")()))
        assert plan.requests == ()
    request = message("ImageStatusRequest")()
    request.image.CopyFrom(scope.application_image())
    plan = queries.prepare(scope, queries.IMAGE + "ImageStatus", wire(request))
    assert plan.requests == (wire(request),)
    with pytest.raises(ValueError):
        frame.query_scope(None, "2" * 64).original()


def test_materialization_uses_real_current_program_validation(coordinator, case):
    frame, _, events, *_ = coordinator
    frame.prepare()
    assert events.count("preparation.before_store") == 2
    assert "preparation.current" not in events
    frame.run_sandbox(case["pair"][0])
    raw = actual_create(frame, case)
    template = frame.check_deferred_create(raw)
    frame._materialize_create(raw, template)
    assert frame.materialized_request == raw
