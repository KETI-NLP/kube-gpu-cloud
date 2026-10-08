"""Original coordinator stages with TEST ports, not a live kubelet/GPU proof."""

import base64
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_gpu_host_execution as fixtures
from gpu_platform_agent import runtime_gpu_host_execution as module
from gpu_platform_evidence.runtime_cri_wire import bind_create_template, message
from test_runtime_gpu_host_execution import policy, wire

coordinator = fixtures.coordinator
declaration = fixtures.declaration
target = fixtures.target


def requests(frame):
    rpc = frame.value["rpc"]
    sandbox = base64.b64decode(rpc["sandbox_request_base64"])
    create = bind_create_template(
        base64.b64decode(rpc["create_template_base64"]),
        sandbox_id="1" * 64,
        **policy(frame.value),
    )
    start = wire(message("StartContainerRequest")(container_id="2" * 64))
    return sandbox, create, start


def advance(frame, stage):
    sandbox, create, start = requests(frame)
    frame.prepare()
    if stage >= 1:
        frame.run_sandbox(sandbox)
    if stage >= 2:
        frame.create_container(create)
    if stage >= 3:
        frame.start_container(start)


def test_stages_retain_same_owners_socket_source_and_no_early_rpc(coordinator):
    frame, runtime, events, objects, _ = coordinator
    sandbox, create, start = requests(frame)
    frame.prepare()
    retained = frame.resources_pin
    assert frame.stage == "prepared" and frame.attempted and not frame.failed
    assert not any(e.endswith(".run") for e in events)
    assert frame.application_target is frame.sandbox_target is None
    frame.run_sandbox(sandbox)
    assert frame.stage == "sandbox" and "create.run" not in events
    assert frame.create_container(create) == "2" * 64
    assert frame.stage == "created" and "start.run" not in events
    assert frame.start_container(start) is frame.application_target
    assert frame.stage == "started" and runtime.execution is frame
    assert frame.resources_pin[: len(retained)] == retained
    assert frame.sandbox_rpc.kwargs["socket_pin"] is frame.rpc_socket
    assert frame.create_rpc.kwargs["socket_pin"] is frame.rpc_socket
    assert len(objects["source"]) == len(objects["gpu-lease"]) == 1
    before = [e for e in events if e.endswith(".run")]
    frame.restart_workers()
    assert [e for e in events if e.endswith(".run")] == before
    assert frame.status()["execution_authority_verified"] is False


@pytest.mark.parametrize("stage", range(3))
@pytest.mark.parametrize("change", ["empty", "unknown", "mutable", "foreign"])
def test_foreign_requests_reject_before_io_without_consuming_original(coordinator, stage, change):
    frame, _, events, _, _ = coordinator
    advance(frame, stage)
    original = requests(frame)[stage]
    changed = {
        "empty": b"",
        "unknown": original + b"\x98\x06\x01",
        "mutable": bytearray(original),
        "foreign": b"TEST foreign",
    }[change]
    method = (frame.run_sandbox, frame.create_container, frame.start_container)[stage]
    count, retained = len(events), frame.resources_pin
    with pytest.raises(module.GPUHostExecutionError):
        method(changed)
    assert not frame.failed and len(events) == count and frame.resources_pin == retained
    method(original)


@pytest.mark.parametrize(
    "stage,operation",
    [
        (stage, operation)
        for stage in range(4)
        for operation in ("prepare", "start", "run_sandbox", "create_container", "start_container")
        if operation != {0: "run_sandbox", 1: "create_container", 2: "start_container"}.get(stage)
    ],
)
def test_out_of_order_and_duplicate_stages_never_replay_or_poison(coordinator, stage, operation):
    frame, _, events, _, _ = coordinator
    advance(frame, stage)
    count = len(events)
    args = (
        ()
        if operation in {"prepare", "start"}
        else (
            requests(frame)[
                ["run_sandbox", "create_container", "start_container"].index(operation)
            ],
        )
    )
    with pytest.raises(module.GPUHostExecutionError):
        getattr(frame, operation)(*args)
    assert not frame.failed and len(events) == count


@pytest.mark.parametrize("stage,name", [(0, "sandbox-rpc"), (1, "create"), (2, "start")])
def test_response_loss_latches_original_and_retains_objects_without_replay(
    coordinator, stage, name
):
    frame, _, events, _, port = coordinator
    advance(frame, stage)
    original_run = port.run

    def lost(self):
        result = original_run(self)
        if self.name == name:
            raise TimeoutError("TEST private response lost")
        return result

    port.run = lost
    method = (frame.run_sandbox, frame.create_container, frame.start_container)[stage]
    with pytest.raises(module.GPUHostExecutionError) as error:
        method(requests(frame)[stage])
    assert "private" not in str(error.value) and frame.failed
    count, retained = len(events), frame.resources_pin
    with pytest.raises(module.GPUHostExecutionError):
        method(requests(frame)[stage])
    assert len(events) == count and frame.resources_pin == retained
    assert events.count(name + ".run") == 1


@pytest.mark.parametrize("stage", range(3))
def test_competing_stage_calls_issue_exactly_one_original_rpc(coordinator, stage):
    frame, _, events, _, _ = coordinator
    advance(frame, stage)
    method = (frame.run_sandbox, frame.create_container, frame.start_container)[stage]
    request = requests(frame)[stage]

    def invoke(_):
        try:
            method(request)
            return True
        except module.GPUHostExecutionError:
            return False

    with ThreadPoolExecutor(max_workers=16) as pool:
        assert sum(pool.map(invoke, range(32))) == 1
    assert not frame.failed
    assert events.count(("sandbox-rpc", "create", "start")[stage] + ".run") == 1


@pytest.mark.parametrize("stage", range(3))
def test_current_source_revocation_prevents_next_stage(coordinator, stage):
    frame, _, events, _, _ = coordinator
    advance(frame, stage)
    before = [e for e in events if e.endswith(".run")]
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST revoked"))
    with pytest.raises(module.GPUHostExecutionError):
        (frame.run_sandbox, frame.create_container, frame.start_container)[stage](
            requests(frame)[stage]
        )
    assert frame.failed and [e for e in events if e.endswith(".run")] == before


def test_close_waits_for_same_staged_rpc_and_does_not_cancel_native(coordinator):
    frame, _, events, _, port = coordinator
    advance(frame, 1)
    entered, released, drained = threading.Event(), threading.Event(), threading.Event()
    original = port.run

    def held(self):
        if self.name == "create":
            entered.set()
            assert released.wait(20)
        return original(self)

    port.run = held
    with ThreadPoolExecutor(max_workers=2) as pool:
        creating = pool.submit(frame.create_container, requests(frame)[1])
        assert entered.wait(20)

        def close():
            frame.close()
            drained.set()

        closing = pool.submit(close)
        assert not drained.wait(0.05)
        released.set()
        assert creating.result(20) == "2" * 64
        closing.result(20)
    assert drained.is_set() and frame.closed and frame.stage == "created"
    assert "start.run" not in events and not any("runtime.stop" in e for e in events)


def test_stage_tampering_rejected_without_io(coordinator):
    frame, _, events, _, _ = coordinator
    frame.prepare()
    frame.stage = "created"
    count = len(events)
    with pytest.raises(module.GPUHostExecutionError):
        frame.start_container(requests(frame)[2])
    assert len(events) == count


@pytest.mark.parametrize("stage", range(4))
def test_close_between_stages_cannot_resume_or_reopen_source(coordinator, stage):
    frame, runtime, events, objects, _ = coordinator
    advance(frame, stage)
    frame.close()
    count = len(events)
    method = (
        frame.run_sandbox,
        frame.create_container,
        frame.start_container,
        frame.start_container,
    )[stage]
    with pytest.raises(module.GPUHostExecutionError):
        method(requests(frame)[min(stage, 2)])
    with pytest.raises(module.GPUHostExecutionError):
        module.OriginalGPUHostExecution(runtime, frame.value)
    assert len(events) == count and len(objects["source"]) == 1


@pytest.mark.parametrize("stage", range(3))
def test_partial_stage_worker_restart_does_not_replay_or_replace(coordinator, stage):
    frame, _, events, _, _ = coordinator
    advance(frame, stage)
    retained = frame.resources_pin
    before = [e for e in events if e.endswith(".run")]
    with pytest.raises(module.GPUHostExecutionError):
        frame.restart_workers()
    assert not frame.failed and frame.resources_pin == retained
    assert [e for e in events if e.endswith(".run")] == before


def test_malformed_observed_create_id_latches_unknown_instead_of_start(coordinator):
    frame, _, events, _, port = coordinator
    advance(frame, 1)
    original = port.run

    def malformed(self):
        result = original(self)
        return "not-an-original-cid" if self.name == "create" else result

    port.run = malformed
    with pytest.raises(module.GPUHostExecutionError):
        frame.create_container(requests(frame)[1])
    assert frame.failed and frame.stage == "sandbox"
    assert events.count("create.run") == 1 and "start.run" not in events


def test_concurrent_prepare_and_original_start_share_one_attempt(coordinator):
    frame, _, events, _, _ = coordinator

    def invoke(index):
        try:
            (frame.prepare if index % 2 else frame.start)()
            return True
        except module.GPUHostExecutionError:
            return False

    with ThreadPoolExecutor(max_workers=16) as pool:
        assert sum(pool.map(invoke, range(32))) == 1
    assert not frame.failed and events.count("gpu.install") == 1
    assert frame.stage in {"prepared", "started"}
