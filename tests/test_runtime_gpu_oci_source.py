"""Actual local peer/framing + explicit TEST execution/current/lease inputs.

No native/cluster allocation/fence/return authority is fabricated. Unit ports
are deliberately patched only in this fixture; the real renderer is exercised.
"""

import base64
import hashlib
import json
import os
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_gpu_host_execution as host_execution_f
import test_runtime_original_gpu_oci as f
from gpu_platform_agent import runtime_daemon_enrollment as enrollment
from gpu_platform_agent import runtime_gpu_oci as module
from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin, receive, send
from gpu_platform_agent.runtime_gpu_create_rpc import OriginalGPUCreateRPC
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
)
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_contracts.workload_bindings import ObjectRef
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_allocation import FIELDS, INTENT
from gpu_platform_evidence.runtime_cri_wire import bind_create_template
from test_runtime_cri import class_target

inputs = f.inputs
target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native


@pytest.fixture
def source(inputs, image_native, tmp_path, monkeypatch, request):
    pending, kw, *_ = inputs
    pending = replace(
        class_target(pending),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        allocation_binding_profile=INTENT,
    )
    pending = replace(
        pending,
        binding=pending.binding.model_copy(
            update={
                "queue": ObjectRef(name="test-queue", uid="11111111-1111-4111-8111-111111111111")
            }
        ),
    )
    mapping = replace(kw["mapping"], scope=pending.scope)
    planned = {k: kw["allocation"][k] for k in FIELDS.split() if k != "container_id"}
    planned["boot_id"] = pending.boot_id
    e = object.__new__(OriginalGPUHostExecution)
    e.target = SandboxMemberTarget(
        pending.binding,
        pending.group_id,
        pending.generation,
        pending.rank,
        pending.boot_id,
        pending.pod_uid,
        pending.start_before,
    )
    e.raw = b"explicit TEST installation"
    e.value = dict(
        gpu=dict(
            runtime_environment=json.loads(kw["program"].runtime_environment_json),
            mounts=kw["mounts"],
        ),
        native=dict(anchor_sha256=kw["anchor_sha256"]),
        rpc=dict(pod_name="original-pod"),
    )
    if getattr(request, "param", False):
        from gpu_platform_agent.runtime_device_plugin_environment import independent_environment

        e.value["gpu"]["runtime_environment"] |= independent_environment(
            dict(gdrcopy_enabled=True, gds_enabled=True, mofed_enabled=True)
        )  # TEST independent input BEFORE the original producer identity is pinned.
    controls = dict(live=True, fail=False, calls=0, central=0, pod_drift=False)

    def current():
        assert controls["live"], "TEST current loss"

    e.current = current
    lease = object.__new__(OriginalGPUPlanCreationLease)
    lease.sha256 = "a" * 64
    lease.target = object()
    lease._bound = None
    lease._created = None
    lease.owner = SimpleNamespace(active_member=lease.sha256, active_thread=threading.get_ident())
    monkeypatch.setattr(
        OriginalGPUPlanCreationLease, "__call__", lambda _self, _target: nullcontext()
    )
    monkeypatch.setattr(OriginalGPUPlanCreationLease, "check_plan", lambda *_a: None)
    e.gpu_lease = lease
    image = SandboxImageApproval.from_archive(
        image_native[-1], kw["image"].reference, kw["image"].architecture
    )
    e.application_image = image
    network = dict(
        profile="gpu-platform-original-sandbox-network/v1",
        namespace="k8s.io",
        container_id="e" * 64,
        runtime="io.containerd.gpu-platform.v1",
        pod_namespace=pending.binding.namespace.name,
        pod_name="original-pod",
        pod_uid=pending.pod_uid,
        network_namespace=kw["network_namespace"],
        sandbox_record_sha256="f" * 64,
    )
    e.network = object.__new__(OriginalSandboxCNI)
    e.network.container_id = "e" * 64
    e.network.receipt = canonical(network)
    e.network.bound_path = lambda cid: (
        kw["network_namespace"] if cid == "e" * 64 else pytest.fail("foreign CNI")
    )
    e.sandbox_target = SimpleNamespace(container_id="e" * 64)
    pod = dict(
        metadata=dict(
            name="original-pod", namespace=pending.binding.namespace.name, uid=pending.pod_uid
        ),
        spec=dict(TEST=True),
    )
    e.preparation = object.__new__(OriginalSandboxMemberPreparation)
    e.preparation.current = current
    e.preparation.prepared = object()
    reads = []

    def observed(_name):
        reads.append(True)
        return (
            canonical(pod | {"spec": dict(TEST=True, drift=True)})
            if controls["pod_drift"] and len(reads) % 2 == 0
            else canonical(pod)
        )

    e.preparation.observed_pod = observed
    # Use the REAL closed CRI wire binder, including its keyword-only policy.
    # A permissive two-positional-argument stub masked a production call defect.
    wire_declaration = host_execution_f.declaration.__wrapped__(pending)
    sandbox_wire = base64.b64decode(wire_declaration["rpc"]["sandbox_request_base64"])
    create_template = base64.b64decode(wire_declaration["rpc"]["create_template_base64"])
    e.sandbox_wire = lambda: sandbox_wire
    e.create_template = lambda: create_template
    request = bind_create_template(
        create_template,
        sandbox_id="e" * 64,
        **host_execution_f.module._rpc_policy(e.target, sandbox_wire),
    )
    validated = []
    monkeypatch.setattr(module, "validate_requests", lambda *_a, **_kw: validated.append(True))

    def prepare(actual, env, *, current):
        controls["central"] += 1
        current()
        return ServingProgram.prepare(
            actual,
            kw["program"].draft,
            options_sha256=kw["program"].options_sha256,
            runtime_environment=env,
        )

    e.remote = SimpleNamespace(prepare_program=prepare)
    e.upstream = kw["api"]
    builder = object.__new__(OriginalGPUHostMemberBuilder)
    builder.builder = SimpleNamespace(
        handoff=dict(
            api=e.upstream,
            network_namespace=e.network,
            mapping=mapping,
            mounts=kw["mounts"],
            anchor_sha256=kw["anchor_sha256"],
        )
    )
    builder.current = current
    producer = module.OriginalGPUOCIApproval(e)
    with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as handle:
        plan = enrollment.OriginalDaemonMemberPlan(
            pending.binding,
            planned,
            pending.start_before,
            build_member=builder,
            creation_lease=lease,
            creator=handle,
            daemon_handle=handle,
            source_root=str(tmp_path),
            producer=producer,
        )
        e.gpu = SimpleNamespace(plan=plan, assembly=builder.builder)
        client = object.__new__(OriginalGPUCreateRPC)
        client.plan = plan
        client.attempted = True
        client.request = request
        client.request_sha256 = hashlib.sha256(request).hexdigest()
        client.sandbox_request = e.sandbox_wire()
        client.sandbox_id = "e" * 64
        client.current = current
        lease._create_rpc = client
        image_input = dict(
            profile="gpu-platform-original-sandbox-image/v1",
            architecture=image.architecture,
            target_digest=image.reference.rsplit("@", 1)[1],
            config_digest="sha256:" + image.config_sha256,
        )
        user = dict(
            profile="gpu-platform-original-sandbox-user/v1",
            image_user=json.loads(image.config).get("config", {}).get("User", ""),
            run_as_user=pending.binding.run_as_user,
            run_as_group=pending.binding.run_as_group,
            supplemental_groups=[],
        )
        args = (
            pending.container_id,
            network,
            image_input,
            user,
            dict(request_sha256=client.request_sha256),
        )
        original = producer.original

        def counted(*arguments):
            controls["calls"] += 1
            if controls["fail"]:
                raise ValueError("TEST first failure")
            return original(*arguments)

        producer.original = counted
        yield plan, producer, e, controls, args, validated


def test_original_GPU_source_generates_same_bytes_without_member_store_or_native_target(source):
    plan, producer, e, controls, args, validated = source
    first = plan.original_oci(*args)
    second = plan.original_oci(*args)
    assert first == second and first["member_sha256"] == e.gpu_lease.sha256
    raw = base64.b64decode(first["original_oci"])
    body = json.loads(raw)
    assert first["spec_sha256"] == hashlib.sha256(raw).hexdigest()
    assert body["root"] == dict(path="rootfs", readonly=True) and "hooks" not in body
    assert controls["central"] == controls["calls"] == len(validated) == 2
    assert plan.target is plan.receipt is plan.member is plan.source is e.gpu_lease._bound is None
    assert not plan.attempted and plan.original_attempted
    assert repr(producer) == "OriginalGPUOCIApproval()"


@pytest.mark.parametrize("source", [True], indirect=True)
def test_independent_device_plugin_controls_enter_original_OCI_without_hooks_or_authority(source):
    from gpu_platform_agent.runtime_device_plugin_environment import independent_environment

    plan, producer, execution, counters, args, validated = source
    declared = independent_environment(
        dict(gdrcopy_enabled=True, gds_enabled=True, mofed_enabled=True)
    )
    result = plan.original_oci(*args)
    body = json.loads(base64.b64decode(result["original_oci"]))
    assert set(f"{k}={v}" for k, v in declared.items()) <= set(body["process"]["env"])
    assert "hooks" not in body and body["root"]["readonly"] is True
    assert plan.target is plan.receipt is plan.member is plan.source is None
    assert not plan.attempted and counters["central"] == len(validated) == 1
    execution.value["gpu"]["runtime_environment"]["NVIDIA_MOFED"] = "disabled"
    with pytest.raises(ValueError):
        plan.original_oci(*args)
    assert plan.target is plan.receipt is plan.member is plan.source is None


@pytest.mark.parametrize(
    "change",
    [
        "cid",
        "network",
        "image",
        "user",
        "create",
        "failed-current",
        "foreign-pid",
        "lost-owner",
        "foreign-active",
        "foreign-client",
        "already-created",
        "already-bound",
        "accepted-store",
        "pod-drift",
    ],
)
def test_original_GPU_source_mismatch_never_rebuilds_or_grants(source, change):
    plan, producer, e, controls, args, _ = source
    if change in {"cid", "network", "image", "user", "create", "failed-current", "foreign-pid"}:
        plan.original_oci(*args)
    values = list(args)
    if change == "cid":
        values[0] = "b" * 64
    elif change in {"network", "image", "user", "create"}:
        index = {"network": 1, "image": 2, "user": 3, "create": 4}[change]
        values[index] = values[index] | {"TEST": "foreign"}
    elif change in {"failed-current", "lost-owner"}:
        controls["live"] = False
    elif change == "foreign-pid":
        plan.pid += 1
    elif change == "foreign-active":
        e.gpu_lease.owner.active_member = "c" * 64
    elif change == "foreign-client":
        e.gpu_lease._create_rpc = object()
    elif change == "already-created":
        e.gpu_lease._created = (b"uncertain", "c" * 64)
    elif change == "already-bound":
        e.gpu_lease._bound = object()
    elif change == "accepted-store":
        plan.attempted = True
    elif change == "pod-drift":
        controls["pod_drift"] = True
    before = controls["calls"]
    with pytest.raises(enrollment.EnrollmentError):
        plan.original_oci(*values)
    assert plan.member is plan.source is None
    if change not in {
        "foreign-active",
        "foreign-client",
        "already-created",
        "already-bound",
        "pod-drift",
    }:
        assert controls["calls"] == before


def test_original_GPU_source_renderer_failure_burns_first_attempt_before_IO(source):
    plan, _, _, controls, args, _ = source
    controls["fail"] = True
    with pytest.raises(enrollment.EnrollmentError):
        plan.original_oci(*args)
    controls["fail"] = False
    with pytest.raises(enrollment.EnrollmentError):
        plan.original_oci(*args)
    assert controls["calls"] == 1 and plan.original_attempted and plan.original_bytes is None
    assert plan.member is plan.source is None


def test_original_GPU_source_32_same_competitors_only_replay_original_bytes(source):
    plan, _, _, controls, args, _ = source
    with ThreadPoolExecutor(max_workers=8) as pool:
        replies = list(pool.map(lambda _: plan.original_oci(*args), range(32)))
    assert all(reply == replies[0] for reply in replies) and controls["calls"] == 32
    assert plan.member is plan.source is None


@pytest.mark.parametrize(
    "field", ["original_request", "original_inputs", "original_bytes", "original_attempted"]
)
def test_original_GPU_source_does_not_adopt_changed_retained_state(source, field):
    plan, _, _, _, args, _ = source
    plan.original_oci(*args)
    setattr(plan, field, not plan.original_attempted if field == "original_attempted" else None)
    with pytest.raises(enrollment.EnrollmentError):
        plan.original_oci(*args)


def test_original_GPU_source_real_fork_rejects_before_inherited_lock_or_producer(source):
    plan, _, _, controls, args, _ = source
    plan.original_oci(*args)
    before = controls["calls"]

    class InheritedLock:
        def __enter__(self):
            raise AssertionError("inherited mutex entered")

    plan.mutex = InheritedLock()
    child = os.fork()
    if child == 0:
        try:
            plan.original_oci(*args)
        except enrollment.EnrollmentError:
            os._exit(0)
        except BaseException:
            os._exit(2)
        os._exit(3)
    _, status = os.waitpid(child, 0)
    assert os.waitstatus_to_exitcode(status) == 0 and controls["calls"] == before


@pytest.mark.parametrize("foreign", [None, {}, True, "reference-only", object()])
def test_GPU_source_declaration_alone_cannot_construct_original_owner(foreign, monkeypatch):
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    with pytest.raises(module.GPUOCIError):
        module.OriginalGPUOCIApproval(foreign)


def test_GPU_source_new_process_cannot_adopt_exported_scalar_reference(source):
    plan, _, _, _, args, _ = source
    plan.original_oci(*args)
    code = """import sys
from gpu_platform_agent.runtime_gpu_oci import OriginalGPUOCIApproval,GPUOCIError
try:OriginalGPUOCIApproval({"member_sha256":sys.argv[1]})
except GPUOCIError:sys.exit(0)
sys.exit(2)
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", code, plan.producer.member_sha256],
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0 and not result.stdout


@pytest.mark.parametrize("foreign", [False, True])
def test_original_GPU_source_store_handoff_pins_same_pre_store_hash(source, foreign):
    plan, producer, e, _, args, _ = source
    reply = plan.original_oci(*args)
    target, _ = plan._derive({"container_id": "b" * 64 if foreign else args[0]})
    plan.attempted = True
    plan.target = target
    e.gpu_lease._bound = target
    if foreign:
        with pytest.raises(module.GPUOCIError):
            producer.expected_spec(plan, target)
    else:
        assert producer.expected_spec(plan, target) == reply["spec_sha256"]
        assert producer.expected_spec(plan, target, reply["spec_sha256"]) == reply["spec_sha256"]
        with pytest.raises(module.GPUOCIError):
            producer.expected_spec(plan, target, "a" * 64)
        with pytest.raises(module.GPUOCIError):
            producer.expected_spec(plan, target, True)


@pytest.mark.parametrize(
    "bad",
    [
        "create-missing",
        "extra",
        "UID",
        "profile",
        "namespace",
        "operation",
        "image-type",
        "CID-shape",
        "role",
        "fd",
    ],
)
def test_original_GPU_source_closed_authenticated_packet_rejects_before_producer(
    source, tmp_path, bad
):
    plan, _, _, controls, args, _ = source
    path = str(tmp_path / "bad-packet-enroll")
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
        listener.bind(path)
        os.chmod(path, 0o600)
        listener.listen(8)
        listener.setblocking(False)
        owner = enrollment.OriginalDaemonEnrollmentOwner(
            plan, listener, path, DirectoryPin.capture(str(tmp_path)), SocketPin.capture(path)
        )
        query = dict(
            profile=enrollment.PROFILE,
            operation="original-oci",
            namespace="k8s.io",
            container_id=args[0],
            pod_uid=plan.pod_uid,
            original_network=args[1],
            original_image=args[2],
            original_user=args[3],
            original_create=args[4],
        )
        if bad == "create-missing":
            del query["original_create"]
        elif bad == "extra":
            query["TEST"] = "unknown"
        elif bad == "UID":
            query["pod_uid"] = "11111111-1111-4111-8111-111111111111"
        elif bad == "profile":
            query["profile"] = "unknown"
        elif bad == "namespace":
            query["namespace"] = "other"
        elif bad == "operation":
            query["operation"] = "unknown"
        elif bad == "image-type":
            query["original_image"] = True
        elif bad == "CID-shape":
            query["container_id"] = "not-a-CID"
        elif bad == "role":
            query["role"] = "cpu-sandbox"
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        with left, right, open(__file__, "rb") as own_file:
            send(left, query, enrollment.LIMIT, (own_file.fileno(),) if bad == "fd" else ())
            with pytest.raises(enrollment.EnrollmentError):
                owner.handle(right)
            assert not own_file.closed
        assert controls["calls"] == 0 and plan.member is plan.source is None


def test_original_GPU_source_v2_record_and_actual_authenticated_local_packet_reply_loss(
    source, tmp_path
):
    plan, _, _, _, args, _ = source
    path = str(tmp_path / "enroll")
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
        listener.bind(path)
        os.chmod(path, 0o600)
        listener.listen(8)
        listener.setblocking(False)
        owner = enrollment.OriginalDaemonEnrollmentOwner(
            plan, listener, path, DirectoryPin.capture(str(tmp_path)), SocketPin.capture(path)
        )
        record = owner.client_record("k8s.io")
        assert (
            record["profile"] == enrollment.PRODUCER_RECORD_PROFILE
            and record["member_sha256"] == plan.producer.member_sha256
        )
        query = dict(
            profile=enrollment.PROFILE,
            operation="original-oci",
            namespace="k8s.io",
            container_id=args[0],
            pod_uid=plan.pod_uid,
            original_network=args[1],
            original_image=args[2],
            original_user=args[3],
            original_create=args[4],
        )
        for lost in [True, False]:
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as peer:
                peer.connect(path)
                peer.settimeout(5)
                channel, _ = listener.accept()
                errors = []

                def serve(channel=channel, errors=errors):
                    try:
                        with channel:
                            owner.handle(channel)
                    except enrollment.EnrollmentError:
                        errors.append(True)

                thread = threading.Thread(target=serve)
                thread.start()
                send(peer, query, enrollment.LIMIT)
                if lost:
                    peer.close()
                else:
                    with receive(peer, enrollment.LIMIT) as (reply, fds):
                        assert not fds and reply["request_sha256"] == digest(query)
                        assert (
                            reply["spec_sha256"] == hashlib.sha256(plan.original_bytes).hexdigest()
                        )
                thread.join(5)
                assert not thread.is_alive()
                if not lost:
                    assert not errors
        assert plan.member is plan.source is None
