"""Real CRI binder and closed CPU signature. Authority/native ports are TEST."""

import base64
import hashlib
import os
import threading
from types import SimpleNamespace

import pytest
import test_runtime_gpu_oci_source as f
from gpu_platform_agent.runtime_daemon_enrollment import EnrollmentError
from gpu_platform_agent.runtime_sandbox_source import OriginalSandboxSourcePlan
from gpu_platform_evidence.runtime_cri_wire import create_request, message

inputs = f.inputs
target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
source = f.source


def test_original_GPU_source_uses_real_keyword_only_binding_with_current_target_policy(source):
    plan, _, execution, controls, args, validated = source
    client = execution.gpu_lease._create_rpc
    policy = f.host_execution_f.module._rpc_policy(execution.target, execution.sandbox_wire())
    parsed = create_request(client.request, sandbox_id=client.sandbox_id, **policy)
    assert parsed.pod_sandbox_id == execution.network.container_id
    reply = plan.original_oci(*args)
    assert (
        hashlib.sha256(base64.b64decode(reply["original_oci"])).hexdigest() == reply["spec_sha256"]
    )
    assert controls["calls"] == controls["central"] == len(validated) == 1
    assert plan.target is plan.receipt is plan.member is plan.source is None
    assert execution.gpu_lease._bound is None and not plan.attempted


@pytest.mark.parametrize(
    "bad", ["uid", "gid", "privileged", "rootfs", "new-privileges", "pod", "handler"]
)
def test_matching_but_unapproved_original_wires_fail_before_program_prepare_or_native(source, bad):
    plan, _, execution, controls, args, validated = source
    sandbox = message("RunPodSandboxRequest").FromString(execution.sandbox_wire())
    template = message("CreateContainerRequest").FromString(execution.create_template())
    context = template.config.linux.security_context
    if bad == "uid":
        context.run_as_user.value += 1
    elif bad == "gid":
        context.run_as_group.value += 1
    elif bad == "privileged":
        context.privileged = True
    elif bad == "rootfs":
        context.readonly_rootfs = False
    elif bad == "new-privileges":
        context.no_new_privs = False
    elif bad == "pod":
        original = sandbox.config.metadata.uid
        sandbox.config.metadata.uid = original[:-1] + ("0" if original[-1] != "0" else "1")
    else:
        sandbox.runtime_handler = "foreign-handler"
    template.sandbox_config.CopyFrom(sandbox.config)
    raw_sandbox = sandbox.SerializeToString(deterministic=True)
    raw_template = template.SerializeToString(deterministic=True)
    template.pod_sandbox_id = execution.sandbox_target.container_id
    raw_request = template.SerializeToString(deterministic=True)
    execution.sandbox_wire = lambda: raw_sandbox
    execution.create_template = lambda: raw_template
    client = execution.gpu_lease._create_rpc
    client.request, client.sandbox_request = raw_request, raw_sandbox
    client.request_sha256 = hashlib.sha256(raw_request).hexdigest()
    changed = (*args[:4], dict(request_sha256=client.request_sha256))
    # All bytes/hashes agree: only the REAL current-target privilege/identity
    # validator can reject them. No comparison-only stub can supply the result.
    with pytest.raises(EnrollmentError):
        plan.original_oci(*changed)
    assert controls["calls"] == 1 and controls["central"] == 0 and not validated
    assert plan.original_attempted and plan.original_bytes is None
    assert plan.member is plan.source is execution.gpu_lease._bound is None
    with pytest.raises(EnrollmentError):
        plan.original_oci(*changed)
    assert controls["calls"] == 1 and controls["central"] == 0


@pytest.mark.parametrize("style", ["positional", "keyword"])
@pytest.mark.parametrize("extra", [{}, {"request_sha256": "a" * 64}, True, b"bytes"])
def test_CPU_generic_method_denies_GPU_create_claim_before_metadata_latch_or_producer(style, extra):
    plan = object.__new__(OriginalSandboxSourcePlan)
    plan.pid, plan.mutex = os.getpid(), threading.RLock()
    plan.current = lambda: None  # Explicit TEST current port, no authority claim.
    plan.attempted = False
    plan.preparation = SimpleNamespace(graph=SimpleNamespace(receipt=None, attempted=False))
    plan.original_request = plan.original_bytes = None
    calls = []
    plan.producer = SimpleNamespace(
        bind_original_image=lambda *_: calls.append("image"),
        bind_original_user=lambda *_: calls.append("user"),
        bind_original_network=lambda *_: calls.append("network"),
        original=lambda *_: (calls.append("render"), b"{}")[1],
    )
    args = ("a" * 64, None, None, None)
    with pytest.raises(EnrollmentError):
        if style == "positional":
            plan.original_oci(*args, extra)
        else:
            plan.original_oci(*args, original_create=extra)
    assert not calls and plan.original_request is plan.original_bytes is None
