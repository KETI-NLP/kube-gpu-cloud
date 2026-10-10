"""Real signed S1/native custody, Unix gRPC and independent-process flocks.

Joint fixture host/native/current positives and its daemon mapping are TEST.
No actual cluster/GPU/frontend restart/physical return/settlement acceptance.
"""

import os
import socket
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace

import grpc
import pytest
import test_runtime_host_cri_owned as original
from gpu_platform_agent import runtime_host_owned_cri as broker
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_host_cri_custody import encoded
from gpu_platform_agent.runtime_kubelet_owned import METHODS, READS
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import digest
from gpu_platform_evidence.runtime_cri_queries import wire
from gpu_platform_evidence.runtime_cri_wire import message
from test_runtime_host_cri_custody import EXECUTION

target = original.target
elf = original.elf
native_setup = original.native_setup
native_os = original.native_os
head = original.head
handler_setup = original.handler_setup
gpu_setup = original.gpu_setup
image_native = original.image_native
inputs = original.inputs
prepared = original.prepared
setup = original.setup
retained = original.retained
joint = original.joint
declared = original.declared


@pytest.fixture
def rpc_server(joint, monkeypatch):
    s = joint
    root = Path(tempfile.mkdtemp(prefix="owned-cri-TEST-"))
    path = str(root / "native.sock")
    port = dict(calls=[], hook=lambda *_: None, reply=b"", abort=False)
    references = [
        *s["member_refs"],
        s["s"]["s1"].host_read()["operations"]["sandbox_reference"]["response"],
    ]
    locks = [str(Path(r["directory"]) / "writer.lock") for r in references]

    def handler(method):
        def call(raw, context):
            # A DIFFERENT process proves all original dispatch flocks are free
            # during the RPC. This would fail with restore's lifetime retained.
            child = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "import fcntl,os,sys\nfor p in sys.argv[1:]:\n f=os.open(p,os.O_RDWR);fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);os.close(f)",
                    *locks,
                ],
                capture_output=True,
            )
            assert child.returncode == 0, child.stderr
            port["calls"].append((method, raw))
            port["hook"](method, raw)
            if port["abort"]:
                context.abort(grpc.StatusCode.UNAVAILABLE, "TEST response lost")
            return port["reply"]

        return grpc.unary_unary_rpc_method_handler(call)

    pool = ThreadPoolExecutor(max_workers=2)
    server = grpc.server(pool)
    server.add_generic_rpc_handlers(
        [
            grpc.method_handlers_generic_handler(
                "runtime.v1.RuntimeService",
                {method.rsplit("/", 1)[1]: handler(method) for method in METHODS + READS},
            )
        ]
    )
    assert server.add_insecure_port("unix:" + path)
    server.start()
    os.chmod(path, 0o600)
    parent = DirectoryPin.capture(str(root))
    leaf = DaemonGRPCSocketPin.capture(path, parent)
    rpc = dict(
        parent_pin=asdict(parent), socket_pin=asdict(leaf), sandbox_image="TEST/pause", timeout=2
    )

    class TESTDaemonTransport:
        """Only TEST signed-daemon/OS mapping. Real socket metadata and RPC."""

        def __init__(self, stack, snapshot, plan, value):
            assert snapshot == s["s"]["s1"].host_read()
            self.path = path
            self.current()

        def current(self):
            with broker.opened(str(root), directory=True) as fd:
                parent.matches(fd)
                leaf.matches(fd, "native.sock")

    monkeypatch.setattr(broker, "_Transport", TESTDaemonTransport)
    value = dict(
        actor=s["actor"],
        permission_remotes={r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]},
        sandbox_permission_remote=s["cpu"]["remote"],
        clock=s["s"]["factory"]["clock"],
        expected_snapshot_sha256=digest(s["s"]["s1"].host_read()),
        execution_sha256=EXECUTION,
        rpc=rpc,
    )
    port.update(value=value, joint=s, path=path)
    try:
        yield port
    finally:
        server.stop(0).wait(5)
        pool.shutdown(wait=True)
        Path(path).unlink(missing_ok=True)
        root.rmdir()


def invoke(port, method, raw=b""):
    s = port["joint"]["s"]
    return broker.invoke(s["s1"], s["host_plan"], **port["value"], method=method, raw=raw)


@pytest.mark.parametrize("method", [READS[1], READS[3], *METHODS])
def test_signed_original_scoped_RPC_without_dispatch_flocks_no_creation(rpc_server, method):
    p = rpc_server
    s = p["joint"]
    before = deepcopy(s["s"]["s1"].host_read())
    name = method.rsplit("/", 1)[1]
    raw = b""
    if method in METHODS:
        sid, cid = s["cri_pair"][1][:2]
        identifier = (
            message("RunPodSandboxResponse").FromString(sid).pod_sandbox_id
            if name.endswith("PodSandbox")
            else message("CreateContainerResponse").FromString(cid).container_id
        )
        field = "pod_sandbox_id" if name.endswith("PodSandbox") else "container_id"
        raw = wire(message(name + "Request")(**{field: identifier}))
    assert invoke(p, method, raw) == b""
    assert len(p["calls"]) == 1 and p["calls"][0][0] == method
    assert s["s"]["s1"].host_read() == before
    assert b"TEST-not-a-real-secret" not in p["calls"][0][1]
    if method == READS[3]:
        # Reopen with a non-empty original scoped record, not just absence.
        create = message("CreateContainerRequest").FromString(s["cri_pair"][0][1])
        value = message("ListContainersResponse")()
        record = value.containers.add(
            id=message("CreateContainerResponse").FromString(s["cri_pair"][1][1]).container_id,
            pod_sandbox_id=create.pod_sandbox_id,
            created_at=1,
        )
        record.metadata.CopyFrom(create.config.metadata)
        record.image.CopyFrom(create.config.image)
        record.labels.update(create.config.labels)
        record.annotations.update(create.config.annotations)
        p["reply"] = wire(value)
        assert invoke(p, method, raw) == p["reply"]
        assert len(p["calls"]) == 2


@pytest.mark.parametrize("joint", ["pending"], indirect=True)
def test_lost_Start_ACK_can_read_original_signed_CIDs_but_stays_Unknown(rpc_server):
    p = rpc_server
    j = p["joint"]["s"]["s1"]
    before = j.host_read()
    assert before["unknown_request_outcome"]
    assert invoke(p, READS[3]) == b""
    cid = message("CreateContainerResponse").FromString(p["joint"]["cri_pair"][1][1]).container_id
    assert invoke(p, METHODS[0], wire(message("StopContainerRequest")(container_id=cid))) == b""
    assert j.host_read() == before and j.host_read()["unknown_request_outcome"]
    with pytest.raises(ValueError):
        with original.original.restore(p["joint"]) as owner:
            owner.cri_view(EXECUTION)  # Original strict inspection unchanged.


@pytest.mark.parametrize(
    "failure",
    ["foreign-id", "foreign-execution", "snapshot", "creation", "unknown-field", "revoked"],
)
def test_denial_before_RPC_no_discovery_or_effect(rpc_server, failure):
    p = rpc_server
    method, raw = READS[3], b""
    if failure == "foreign-id":
        method = METHODS[0]
        raw = wire(message("StopContainerRequest")(container_id="f" * 64))
    elif failure == "foreign-execution":
        p["value"]["execution_sha256"] = "f" * 64
    elif failure == "snapshot":
        p["value"]["expected_snapshot_sha256"] = "f" * 64
    elif failure == "creation":
        method = "/runtime.v1.RuntimeService/StartContainer"
    elif failure == "unknown-field":
        raw = b"\x98\x06\x01"
    else:
        remote = p["joint"]["cpu"]["remote"]
        inspect = remote.inspect
        remote.inspect = lambda *a, **kw: inspect(*a, **kw) | {"permission_current": False}
    with pytest.raises(ValueError):
        invoke(p, method, raw)
    assert not p["calls"]


@pytest.mark.parametrize(
    "failure", ["revoked", "lost-response", "unknown-reply", "foreign-reply", "socket-mode"]
)
def test_after_effect_failure_never_replays_or_publishes_success(rpc_server, failure):
    p = rpc_server
    j = p["joint"]["s"]["s1"]
    before = j.host_read()
    if failure == "revoked":
        remote = p["joint"]["remote"]
        inspect = remote.inspect
        p["hook"] = lambda *_: setattr(
            remote, "inspect", lambda *a, **kw: inspect(*a, **kw) | {"ownership_current": False}
        )
    elif failure == "lost-response":
        p["abort"] = True
    elif failure == "unknown-reply":
        p["reply"] = b"\x98\x06\x01"
    elif failure == "socket-mode":
        # Explicit TEST path available only through the test transport.
        p["hook"] = lambda *_: os.chmod(p["path"], 0o644)
    else:
        value = message("ListContainersResponse")()
        value.containers.add(id="f" * 64)
        p["reply"] = wire(value)
    with pytest.raises((ValueError, grpc.RpcError)):
        invoke(p, READS[3])
    assert len(p["calls"]) == 1 and j.host_read() == before


def test_official_CLI_retains_private_input_publishes_SHA_only(declared, rpc_server, capfd):
    d, p = declared, rpc_server
    # Both fixtures share exactly the same signed joint source.
    assert d["s"] is p["joint"]
    d["value"].update(
        cri_execution_sha256=EXECUTION,
        cri_rpc=dict(
            method=READS[3],
            request_base64=encoded(b""),
            transport=p["value"]["rpc"],
        ),
    )
    d["write"]()
    code, out, err = original.cli.call(d, "--invoke-owned-cri", capfd)
    assert code == 0 and not err
    value = original.cli.json.loads(out)
    assert value["current_owned_verified"] and len(p["calls"]) == 1
    assert (
        value["scoped_cri"]["response_sha256"]
        == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    assert "request_base64" not in out and "TEST_PRIVATE" not in out
    assert not value["physical_release_verified"] and not value["settlement_authorized"]


def test_32_competing_readers_fail_closed_then_fresh_reopen_succeeds(rpc_server):
    from threading import Barrier

    p = rpc_server
    barrier = Barrier(32)
    before = p["joint"]["s"]["s1"].host_read()

    def read(_):
        barrier.wait(timeout=10)
        try:
            return invoke(p, READS[3]) == b""
        except ValueError:
            return False  # Original exclusive dispatch custody, no new retry mutex.

    with ThreadPoolExecutor(max_workers=32) as pool:
        answers = list(pool.map(read, range(32)))
    assert len(answers) == 32 and all(type(a) is bool for a in answers)
    assert p["joint"]["s"]["s1"].host_read() == before
    assert invoke(p, READS[3]) == b""  # No leaked flock/Unknown synthetic receipt.


@pytest.mark.parametrize("file", ["input", "token"])
def test_official_private_file_change_after_RPC_does_not_publish_success(
    declared, rpc_server, capfd, file
):
    d, p = declared, rpc_server
    d["value"].update(
        cri_execution_sha256=EXECUTION,
        cri_rpc=dict(
            method=READS[3],
            request_base64=encoded(b""),
            transport=p["value"]["rpc"],
        ),
    )
    d["write"]()
    path = Path(d["path"]) if file == "input" else d["token"]
    p["hook"] = lambda *_: path.write_bytes(path.read_bytes() + b" ")
    code, out, err = original.cli.call(d, "--invoke-owned-cri", capfd)
    assert (code, out, err) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert len(p["calls"]) == 1


@pytest.mark.parametrize(
    "field",
    [
        "pid",
        "start_ticks",
        "boot_id",
        "uid",
        "gid",
        "executable_sha256",
        "cgroup",
        "namespaces",
        "parent_pid",
    ],
)
def test_same_daemon_reparenting_does_not_accept_other_incarnation(field):
    identity = ShimIdentity.inspect_kernel(os.getpid())
    init = replace(identity, pid=1, parent_pid=0)
    assert (
        broker.daemon_incarnation(identity, replace(identity, parent_pid=1), init).pid
        == identity.pid
    )
    changes = dict(
        pid=identity.pid + 1,
        start_ticks=identity.start_ticks + 1,
        boot_id="00000000-0000-0000-0000-000000000000",
        uid=identity.uid + 1,
        gid=identity.gid + 1,
        executable_sha256="f" * 64,
        cgroup="/foreign",
        namespaces=((0, 0), (0, 0), (0, 0)),
        parent_pid=2**30,
    )
    with pytest.raises(ValueError):
        broker.daemon_incarnation(identity, replace(identity, **{field: changes[field]}), init)


def test_real_kernel_pidfd_socket_metadata_and_listener_peer_without_authority(tmp_path):
    # TEST snapshot is not signed or passed to restore/invoke. This ONLY tests
    # real deny-only transport checks against the current Python Unix listener.
    peer = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    path = str(tmp_path / "state")
    Path(path).mkdir(mode=0o700)
    socket_path = path + "/containerd.sock"
    peer.bind(socket_path)
    peer.listen(8)
    os.chmod(socket_path, 0o600)
    actor = ShimIdentity.inspect_kernel(os.getpid())
    plan = SimpleNamespace(init=replace(actor, pid=1, parent_pid=0))
    snapshot = dict(
        operations=dict(
            daemon=dict(
                response=dict(daemon=asdict(actor)),
                stop_requested=False,
                request=dict(prefix=str(tmp_path)),
            )
        )
    )
    pin = DirectoryPin.capture(path)
    rpc = dict(
        parent_pin=asdict(pin),
        socket_pin=asdict(DaemonGRPCSocketPin.capture(socket_path, pin)),
        sandbox_image="TEST/pause",
        timeout=1,
    )
    try:
        with ExitStack() as stack:
            transport = broker._Transport(stack, snapshot, plan, rpc)
            transport.current()
            os.chmod(socket_path, 0o644)
            with pytest.raises(ValueError):
                transport.current()
    finally:
        peer.close()
