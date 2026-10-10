"""Actual local Go/Unix/pidfd authenticated ingress + real S1 custody.

Privileged/native/Pod ports explicitly TEST. Concrete original RPC custody is
tested separately; no actual kubelet/GPU/allocation/settlement claim here.
"""

import os

import pytest
import test_runtime_deferred_create as deferred
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_host_cri_custody import PROFILE
from gpu_platform_evidence.runtime_cri_wire import message
from runtime_gpu_reference_fixture import retained
from test_runtime_cri_request_order import reordered

target = deferred.target
image = deferred.image
case = deferred.case
bridge_binary = deferred.bridge_binary
pipeline = deferred.pipeline


@pytest.fixture
def declaration(target, case):
    value = deferred.declaration.__wrapped__(target, case)
    value["rpc"]["request_custody"] = PROFILE
    return value


@pytest.fixture
def coordinator(declaration, case, image, tmp_path, monkeypatch):
    fixture = deferred.coordinator.__wrapped__(declaration, case, image, monkeypatch)
    result = next(fixture)
    frame, runtime, _, _, Port = result
    journal, plan = retained(tmp_path, frame.target.scope, ShimIdentity.inspect_kernel(os.getpid()))
    runtime.host.journal, runtime.host.plan = journal, plan
    original_run, original_start = Port.run, Port.start

    def run(port):
        cap = port.kwargs.get("cri_capture")
        operation = {
            "sandbox-rpc": "RunPodSandbox",
            "create": "CreateContainer",
            "start": "StartContainer",
        }.get(port.name)
        if cap is not None and operation is not None:
            cap.begin(operation, port.kwargs["request"], port.kwargs.get("received_request"))
        result = original_run(port)  # Explicit TEST privileged/native effect.
        if cap is not None and operation is not None:
            response = (
                b""
                if port.name == "start"
                else deferred.wire(
                    message(operation + "Response")(
                        **{
                            "pod_sandbox_id" if port.name == "sandbox-rpc" else "container_id": "1"
                            * 64
                            if port.name == "sandbox-rpc"
                            else "2" * 64
                        }
                    )
                )
            )
            cap.result(operation, response)
        return result

    def start(port, **kwargs):
        result = original_start(port, **kwargs)
        if port.name == "create":
            result.kwargs.update(
                cri_capture=port.kwargs["cri_capture"],
                request=deferred.wire(message("StartContainerRequest")(container_id="2" * 64)),
            )
        return result

    monkeypatch.setattr(Port, "run", run)
    monkeypatch.setattr(Port, "start", start)
    try:
        yield result
    finally:
        fixture.close()
        journal.close()


def test_authenticated_actual_first_ordered_wire_not_normalized_history_or_duplicate_effect(
    pipeline, case
):
    ingress, frame, events, _, _, query, *_ = pipeline
    first = reordered(case["pair"][0], message("RunPodSandboxRequest").DESCRIPTOR)
    assert first != case["pair"][0]
    assert "raw" in query(deferred.ingress.module.METHODS[0], first)
    create = deferred.actual_create(frame, case, resolved=True)
    first_create = reordered(create, message("CreateContainerRequest").DESCRIPTOR)
    assert "raw" in query(deferred.ingress.module.METHODS[1], first_create)
    start = deferred.wire(message("StartContainerRequest")(container_id=frame.created_id))
    assert "raw" in query(deferred.ingress.module.METHODS[2], start)
    cap = frame.cri_capture
    before = cap.journal.host_read()
    assert cap.journal.host_cri_wire(cap.execution, "RunPodSandbox", "HostCRIIntent") == first
    assert (
        cap.journal.host_cri_wire(cap.execution, "CreateContainer", "HostCRIIntent") == first_create
    )
    assert ingress.responses[deferred.ingress.module.METHODS[0]][0] == first
    assert "raw" in query(deferred.ingress.module.METHODS[1], create)
    assert cap.journal.host_read() == before and not before["unknown_request_outcome"]
    assert (
        events.count("create.run")
        == events.count("sandbox-rpc.run")
        == events.count("start.run")
        == 1
    )


def test_invalid_first_wire_before_journal_effect_or_member_adoption(pipeline, case):
    _, frame, events, _, _, query, *_ = pipeline
    before = frame.cri_capture.journal.host_read()
    invalid = case["pair"][0] + b"\x98\x06\x01"
    assert query(deferred.ingress.module.METHODS[0], invalid) == {"error": "INVALID_ARGUMENT"}
    assert frame.cri_capture.journal.host_read() == before
    assert "sandbox-rpc.run" not in events
    assert "raw" in query(deferred.ingress.module.METHODS[0], case["pair"][0])
