"""Original signed joint Owned CRI broker; never creation or endpoint adoption.

Restore/check -> release ALL dispatch flocks -> one scoped RPC -> restore/check.
The native worker needs those same flocks. Each re-open independently checks
original signatures/current central rights. No grant cache, replay, new store,
source admission, physical-return proof or accounting. Not a frontend listener.
"""

import json
import os
import socket
import struct
import time
from contextlib import ExitStack
from dataclasses import replace

import grpc
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape
from gpu_platform_evidence.runtime_cri_domains import DomainScope
from gpu_platform_evidence.runtime_cri_queries import (
    ALL_METHODS,
    QueryScope,
    closed,
    metric_definitions,
    result,
    wire,
)
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, decode

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import check, identity
from gpu_platform_agent.runtime_host_owned import restore_owned_host
from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_kubelet_outcome import cleanup_request, query_request
from gpu_platform_agent.runtime_kubelet_owned import METHODS, READS
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened


def rpc_inputs(value):
    """Independent operator metadata pins, NOT native/current authorization."""
    shape(value, "parent_pin socket_pin sandbox_image timeout")
    shape(value["parent_pin"], "device inode owner mode")
    shape(value["socket_pin"], "device inode owner group mode")
    parent = DirectoryPin(**value["parent_pin"])
    leaf = DaemonGRPCSocketPin(**value["socket_pin"])
    leaf.validate()
    check(type(value["sandbox_image"]) is str and 0 < len(value["sandbox_image"]) <= 4096)
    check(type(value["timeout"]) in {int, float} and 0 < value["timeout"] <= 60)
    return parent, leaf


def daemon_incarnation(original, current, init):
    """Same signed PID incarnation; allow only its ordinary PID1 reparenting.

    Parent metadata is NOT native ownership/fence authority. Every other signed
    field must match. A new daemon/PID reuse/foreign reparent is never accepted.
    The signed original record is not rewritten, and no process is discovered.
    """
    check(type(original) is type(current) is type(init) is ShimIdentity)
    check(current.parent_pid in {original.parent_pid, init.pid})
    check(replace(current, parent_pid=original.parent_pid) == original)
    return current


class _Transport:
    def __init__(self, stack, snapshot, plan, rpc):
        self.pid = os.getpid()
        daemon = snapshot["operations"]["daemon"]
        check(daemon["response"] is not None and not daemon["stop_requested"])
        original = identity(daemon["response"]["daemon"])
        current = daemon_incarnation(original, ShimIdentity.inspect_kernel(original.pid), plan.init)
        self.handle = KernelProcessHandle(current)
        stack.callback(self.handle.close)
        self.path = daemon["request"]["prefix"] + "/state/containerd.sock"
        self.parent, self.leaf = rpc_inputs(rpc)
        self.current()

    def current(self):
        check(self.pid == os.getpid())
        actor = self.handle.inspect()
        parent_path, name = self.path.rsplit("/", 1)
        with opened(parent_path, directory=True) as fd:
            self.parent.matches(fd)
            self.leaf.matches(fd, name)
            # This probe binds the current listener to the held signed daemon.
            # It does NOT attest the subsequent gRPC wire/native operation.
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as peer:
                peer.settimeout(1)
                peer.connect(self.path)
                pid, uid, gid = struct.unpack(
                    "3i", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
                )
                check((pid, uid, gid) == (actor.pid, actor.uid, actor.gid))
            self.parent.matches(fd)
            self.leaf.matches(fd, name)
        check(self.handle.inspect() == actor)


def invoke(
    journal,
    plan,
    *,
    actor,
    permission_remotes,
    sandbox_permission_remote,
    clock,
    expected_snapshot_sha256,
    execution_sha256,
    rpc,
    method,
    raw,
    link_pin_port=None,
):
    check(method in METHODS + READS)
    return _invoke(
        journal,
        plan,
        actor=actor,
        permission_remotes=permission_remotes,
        sandbox_permission_remote=sandbox_permission_remote,
        clock=clock,
        expected_snapshot_sha256=expected_snapshot_sha256,
        execution_sha256=execution_sha256,
        rpc=rpc,
        method=method,
        raw=raw,
        link_pin_port=link_pin_port,
        whole=False,
    )


def _scope(owner, execution_sha256, rpc, *, whole):
    view = owner.cri_view(execution_sha256, allow_unconfirmed_start=True)
    create = decode(view.create_raw, "CreateContainerRequest")
    create.ClearField("pod_sandbox_id")  # Projection only; original wire never changes.
    query = QueryScope(
        view.sandbox_raw, wire(create), rpc["sandbox_image"], view.sandbox_id, view.container_id
    )
    aliases = ()
    if whole:
        cpu = owner.sandbox.runtime.handler.native
        gpu = owner.gpu.root_node.handler.native
        check(cpu.sandbox_spec is not None and gpu.gpu_spec is not None)
        images = (cpu.sandbox_spec.image, gpu.gpu_spec.image)
        refs = (query.sandbox_image, query.application_image().image)
        for image, ref in zip(images, refs, strict=True):
            check(type(image) is ImageRootfs and image.reference == ref)
            check(image.architecture == gpu.target.binding.nodes[gpu.target.rank].architecture)
        aliases = tuple("sha256:" + image.config_sha256 for image in images)
        # Signed original metadata, never recheck vanished rootfs as admission.
    domain = DomainScope(query, aliases)
    domain.inspect()
    return view, domain


def domain_scope(journal, plan, *, execution_sha256, rpc, expected_snapshot_sha256, **recovery):
    """Fresh original signed domain, no lifetime flock or cached permission bit."""
    rpc = json.loads(canonical(rpc))
    rpc_inputs(rpc)
    sha(execution_sha256)
    snapshot = journal.host_read()
    check(digest(snapshot) == expected_snapshot_sha256)
    recovery["clock"]()
    with restore_owned_host(journal, plan, **recovery) as owner:
        _, domain = _scope(owner, execution_sha256, rpc, whole=True)
        owner._permissions()
    check(journal.host_read() == snapshot)
    recovery["clock"]()
    return domain


def invoke_whole(journal, plan, **kwargs):
    """Same recovery engine, existing closed unary query/cleanup contracts only."""
    check(kwargs["method"] in METHODS + ALL_METHODS)
    return _invoke(journal, plan, **kwargs, whole=True)


def _invoke(
    journal,
    plan,
    *,
    actor,
    permission_remotes,
    sandbox_permission_remote,
    clock,
    expected_snapshot_sha256,
    execution_sha256,
    rpc,
    method,
    raw,
    link_pin_port=None,
    whole,
):
    """Return existing validated scoped protobuf; no raw template publication.

    No retry on response loss. Explicit subsequent read/stop is a NEW Owned
    review, not evidence the previous native operation completed. Dispatch
    receipts remain solely in the original native journals.
    """
    check(method in METHODS + (ALL_METHODS if whole else READS))
    rpc = json.loads(canonical(rpc))  # Detach immutable declaration from caller mutations.
    sha(expected_snapshot_sha256)
    sha(execution_sha256)
    rpc_inputs(rpc)
    snapshot = journal.host_read()
    check(digest(snapshot) == expected_snapshot_sha256)
    pid = os.getpid()
    original = None
    domain = None
    operations = ("state",)
    pod = method.rsplit("/", 1)[1].endswith("PodSandbox")

    def review():
        nonlocal original, domain
        check(os.getpid() == pid)
        clock()  # Existing private files/approved actor custody, not a grant.
        check(journal.host_read() == snapshot)
        with restore_owned_host(
            journal,
            plan,
            actor=actor,
            permission_remotes=permission_remotes,
            sandbox_permission_remote=sandbox_permission_remote,
            clock=clock,
            link_pin_port=link_pin_port,
        ) as owner:
            view, latest = _scope(owner, execution_sha256, rpc, whole=whole)
            if original is None:
                original = view
                domain = latest
            else:
                check(view == original and latest == domain)
            for op in operations:
                owner._permissions(gpu_operation=op, sandbox_operation=op if pod else "state")
        # The context MUST end before RPC; even its lifetime holds native flocks.
        check(journal.host_read() == snapshot)
        clock()

    review()
    assert original is not None
    assert domain is not None
    scope = domain.original
    mutating = method in METHODS
    if mutating:
        operations, requests = cleanup_request(scope, method, raw)
        query = None
    else:
        query = query_request(scope, method, raw, image_aliases=domain.image_aliases)
        requests = query.requests
    review()  # Requested operation rights, not just initial state rights.
    replies = []
    descriptors = None
    deadline = (
        time.monotonic() + rpc["timeout"] if method.endswith("/ListPodSandboxMetrics") else None
    )

    def timeout():
        remaining = rpc["timeout"] if deadline is None else deadline - time.monotonic()
        check(remaining > 0)
        return remaining

    with ExitStack() as stack:
        transport = _Transport(stack, snapshot, plan, rpc)
        with grpc.insecure_channel(
            "unix:" + transport.path,
            options=[
                ("grpc.enable_retries", 0),
                ("grpc.enable_http_proxy", 0),
                ("grpc.max_send_message_length", MAX_WIRE),
                ("grpc.max_receive_message_length", MAX_WIRE),
            ],
        ) as channel:
            call = channel.unary_unary(method)
            if method.endswith("/ListPodSandboxMetrics"):
                review()
                transport.current()
                descriptors = channel.unary_unary(
                    "/runtime.v1.RuntimeService/ListMetricDescriptors"
                )(b"", timeout=timeout(), wait_for_ready=False)
                transport.current()
                review()
            for request in requests:
                review()
                transport.current()
                replies.append(call(request, timeout=timeout(), wait_for_ready=False))
                transport.current()
                review()
        transport.current()
    if mutating:
        check(len(replies) == 1)
        check(wire(closed(replies[0], method.rsplit("/", 1)[1] + "Response")) == b"")
        output = b""  # Acknowledgment ONLY, not native completion/return/settlement.
    else:
        output = result(query, tuple(replies))
        if descriptors is not None:
            metric_definitions(output, descriptors)
    review()
    return output
