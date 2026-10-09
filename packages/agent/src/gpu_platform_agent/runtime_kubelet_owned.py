"""Same retained members' Owned CRI reads/cleanup, not fresh creation/current.

No restore/discovery/default permissions, accounting, journal or physical proof.
Existing native handlers still hold their original dispatch leases through IO.
Do NOT hold those leases while calling containerd: its BinaryName worker needs
the same lease. Outer checks are fresh central Owned reviews, not native grants.
"""

import os
import time
from typing import Any

import grpc
from gpu_platform_evidence.runtime_cri_queries import (
    QueryScope,
    closed,
    metric_definitions,
    result,
    wire,
)
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE

from gpu_platform_agent.runtime_bootstrap import RestoredRuntime
from gpu_platform_agent.runtime_cri_control import PreCreateControl
from gpu_platform_agent.runtime_cri_peer import CRIFirstCreateAuthorizer
from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
from gpu_platform_agent.runtime_daemon_supply import OriginalDaemonMember
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution, _bytes, _pin
from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.runtime_handler import RuntimeHandler, SandboxRuntimeHandler
from gpu_platform_agent.runtime_kubelet_outcome import cleanup_request, owned_review, query_request
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_agent.runtime_sandbox_service import OriginalSandboxService
from gpu_platform_agent.runtime_sandbox_source import (
    OriginalDaemonSandboxMember,
    OriginalSandboxSourcePlan,
)
from gpu_platform_agent.scoped_runc import opened

RUNTIME = "/runtime.v1.RuntimeService/"
METHODS = tuple(
    RUNTIME + n for n in ("StopContainer", "RemoveContainer", "StopPodSandbox", "RemovePodSandbox")
)
READS = tuple(
    RUNTIME + n for n in ("PodSandboxStatus", "ListPodSandbox", "ContainerStatus", "ListContainers")
)
WHOLE_READS = tuple(
    RUNTIME + n
    for n in (
        "Status",
        "ContainerStats",
        "PodSandboxStats",
        "ListContainerStats",
        "ListPodSandboxStats",
        "ListMetricDescriptors",
        "ListPodSandboxMetrics",
    )
)
STREAM_READS = (RUNTIME + "GetContainerEvents",)


def _pod_read(name):
    return name in {
        "PodSandboxStatus",
        "ListPodSandbox",
        "PodSandboxStats",
        "ListPodSandboxStats",
        "Status",
        "ListMetricDescriptors",
        "ListPodSandboxMetrics",
        "GetContainerEvents",
    }


def check(value):
    if not value:
        raise ValueError("RuntimeKubeletOwnedUnavailable")


def members(frame):
    """Only original retained signed nodes, even when an original reply was lost.

    No node yet after consumed enrollment is NOT proof of unissued/clean. Keep
    that uncertainty for existing signed whole-owner recovery, not an empty list.
    """
    found: list[tuple[Any, ...] | None] = []
    for service, service_type, plan_type, member_type, node_type in (
        (
            frame.sandbox,
            OriginalSandboxService,
            OriginalSandboxSourcePlan,
            OriginalDaemonSandboxMember,
            RestoredRuntime,
        ),
        (
            frame.gpu,
            OriginalGPUHostService,
            OriginalDaemonMemberPlan,
            OriginalDaemonMember,
            GPUNode,
        ),
    ):
        check(type(service) is service_type and not service.closed)
        if service_type is OriginalGPUHostService:
            service._local()
        else:
            check(service.pid == os.getpid() and service.policy == service._policy())
        plan = service.plan
        check(type(plan) is plan_type and plan.pid == os.getpid())
        check(plan.policy == plan._policy())
        member = plan.member
        if member is None:
            check(not plan.attempted and plan.receipt is None and plan.target is None)
            found.append(None)
            continue
        check(type(member) is member_type and member.target == plan.target)
        check(member.creator is frame.runtime.owner.creator)
        control = member.control
        check(type(control) is PreCreateControl and control.target == member.target)
        first = control.first
        check(type(first) is CRIFirstCreateAuthorizer and first.target == member.target)
        node = first.node
        check(type(node) is node_type)
        h = node.handler
        check(
            type(h) is (SandboxRuntimeHandler if node_type is RestoredRuntime else RuntimeHandler)
        )
        check(h.native.target.container_id == member.target.container_id)
        check(h.native.target.scope == frame.target.scope)
        target = h.native.target
        check(target.binding == frame.target.binding)
        identity = target.member if node_type is RestoredRuntime else target
        check(
            (identity.group_id, identity.generation, identity.rank)
            == (frame.target.group_id, frame.target.generation, frame.target.rank)
        )
        check(
            (target.member.pod_uid if node_type is RestoredRuntime else target.pod_uid)
            == frame.target.pod_uid
        )
        p = h.authority.current_reader
        check(type(p) is CentralRuntimePermissions and p.remote is frame.remote)
        check(p.authority is h.authority and p.target == h.native.target)
        check(p.ref["custody_sha256"] == h.custody_sha256)
        h._binding()  # Existing signed journal/native/installation transport binding.
        found.append((service, plan, member, control, first, node, h, p))
    check(found[1] is None or found[0] is not None)
    return tuple(found)


def _current(frame, original, selected, operations):
    """Existing Owned check, shared with final common-view publication. No IO grant cache."""
    rpc = frame.value["rpc"]
    parent = _pin(rpc["parent_pin"])
    frame._local()
    frame.runtime._local()
    frame.runtime.owner.creator.inspect()
    frame.runtime.owner.daemon_handle.inspect()
    check(members(frame) == original)
    with opened(rpc["path"].rsplit("/", 1)[0], directory=True) as fd:
        parent.matches(fd)
        frame.rpc_socket.matches(fd, rpc["path"].rsplit("/", 1)[1])
    for item in selected:
        h, permissions = item[6:]
        for operation in operations:
            with h.authority.lease(h.native.target, operation):
                h._binding()
                snapshot = permissions._inspect(operation)
                owned_review(snapshot)
    frame._local()
    check(members(frame) == original)


def review_read(frame, method):
    """Fresh ORIGINAL Owned state review only; does not repeat any native query."""
    check(type(frame) is OriginalGPUHostExecution and method in READS + WHOLE_READS + STREAM_READS)
    check(frame.pid == os.getpid())
    with frame.lock:
        frame._local()
        original = members(frame)
        pod = _pod_read(method.rsplit("/", 1)[1])
        selected = (
            tuple(v for v in original if v is not None)
            if pod
            else (() if original[1] is None else (original[1],))
        )
        _current(frame, original, selected, ("state",))


def invoke(frame, method, raw):
    check(type(frame) is OriginalGPUHostExecution and method in METHODS + READS + WHOLE_READS)
    check(frame.pid == os.getpid())  # Before any potentially inherited lock.
    with frame.lock:
        frame._local()  # Failed/retiring allowed; no vanished source/image/admission.
        original = members(frame)
        sandbox, engine = original
        sid = None if sandbox is None else sandbox[6].native.target.container_id
        cid = None if engine is None else engine[6].native.target.container_id
        # Confirmed RPC metadata, when present, must be the SAME signed nodes.
        check(frame.sandbox_target is None or frame.sandbox_target.container_id == sid)
        check(frame.created_id is None or frame.created_id == cid)
        rpc = frame.value["rpc"]
        scope = QueryScope(
            _bytes(rpc["sandbox_request_base64"], MAX_WIRE),
            _bytes(rpc["create_template_base64"], MAX_WIRE),
            frame.value["sandbox"]["reference"],
            sid,
            cid,
        )
        name = method.rsplit("/", 1)[1]
        mutating = method in METHODS
        pod = name.endswith("PodSandbox") or _pod_read(name)
        selected = (
            tuple(v for v in original if v is not None)
            if pod
            else (() if engine is None else (engine,))
        )
        operations: tuple[str, ...] = ("state",)
        if mutating:
            operations, requests = cleanup_request(scope, method, raw)
            plan = None
        else:
            plan = query_request(scope, method, raw)
            requests = plan.requests

        def current():
            _current(frame, original, selected, operations)

        current()
        replies = []
        descriptor_raw = None
        deadline = (
            time.monotonic() + rpc["timeout"] if method.endswith("/ListPodSandboxMetrics") else None
        )

        def timeout():
            remaining = rpc["timeout"] if deadline is None else deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError("RuntimeKubeletOwnedUnavailable")
            return remaining

        if requests:
            if mutating:
                # Metadata safety latch only. Durable native outcomes stay in
                # ORIGINAL journals; no fresh creation after a cleanup attempt.
                frame.retiring = frame.retiring_pin = True
            with grpc.insecure_channel(
                "unix:" + rpc["path"],
                options=[
                    ("grpc.enable_retries", 0),
                    ("grpc.enable_http_proxy", 0),
                    ("grpc.max_send_message_length", MAX_WIRE),
                    ("grpc.max_receive_message_length", MAX_WIRE),
                ],
            ) as channel:
                call = channel.unary_unary(method)
                if method.endswith("/ListPodSandboxMetrics"):
                    current()
                    descriptor_raw = channel.unary_unary(RUNTIME + "ListMetricDescriptors")(
                        b"", timeout=timeout(), wait_for_ready=False
                    )
                    current()
                for request in requests:
                    current()
                    replies.append(call(request, timeout=timeout(), wait_for_ready=False))
                    current()
        if mutating:
            check(len(replies) == 1)
            response = closed(replies[0], name + "Response")
            check(wire(response) == b"")
            output = b""  # CRI acknowledgment, never native/physical/settlement proof.
        else:
            output = result(plan, tuple(replies))
            if descriptor_raw is not None:
                metric_definitions(output, descriptor_raw)
        current()
        return output  # No cache. Explicit repetition still performs Owned review.
