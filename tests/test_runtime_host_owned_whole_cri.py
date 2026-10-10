"""Real original signed joint journals and Unix gRPC; positive native/OS TEST.

Exact signed image aliases and existing query verifier, not GPU/return authority.
"""

import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace
from types import SimpleNamespace

import grpc
import pytest
import test_runtime_host_cri_owned as original
import test_runtime_host_owned_cri_worker as native
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_host_owned_cri as broker
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import digest
from gpu_platform_evidence.runtime_cri_queries import ALL_METHODS, wire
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
declared = original.declared
ready = native.ready
R = "/runtime.v1.RuntimeService/"


@pytest.fixture
def joint(retained, tmp_path, elf, monkeypatch):
    pair = original.packet_pair

    def exact_pair(*args):
        requests, responses = pair(*args)
        create = message("CreateContainerRequest").FromString(requests[1])
        create.config.image.image = retained["s"]["bundle"].gpu_spec.image.reference
        return (requests[0], wire(create), requests[2]), responses

    monkeypatch.setattr(original, "packet_pair", exact_pair)
    gen = original.joint.__wrapped__(
        retained, tmp_path, elf, monkeypatch, SimpleNamespace(param=None)
    )
    try:
        yield next(gen)
    finally:
        gen.close()


@pytest.fixture
def server(joint, monkeypatch):
    s = joint
    cpu = s["s"]["s1"].host_read()["operations"]["sandbox_reference"]["response"]
    image = bootstrap.load(cpu["directory"], cpu["bootstrap_sha256"])[2].sandbox_spec.image
    with tempfile.TemporaryDirectory(prefix="owned-whole-TEST-") as directory:
        path = directory + "/native.sock"
        port = dict(calls=[], hook=lambda *_: None, abort=False, native=None)

        class Backend(grpc.GenericRpcHandler):
            def service(self, detail):
                def invoke(raw, context):
                    # Independent-process check across all original native locks.
                    check = dict(s=s)
                    assert native.flocks_free(check)
                    port["calls"].append((detail.method, raw))
                    port["hook"](detail.method, raw)
                    if port["abort"]:
                        context.abort(grpc.StatusCode.UNAVAILABLE, "TEST lost reply")
                    if port["native"] is not None:
                        port["native"](detail.method, raw)
                    name = detail.method.rsplit("/", 1)[1]
                    value = message(name + "Response")()
                    if name == "Version":
                        value.version = "0.1.0"
                        value.runtime_name = "TEST-containerd"
                        value.runtime_version = "2.2.3-TEST"
                        value.runtime_api_version = "v1"
                    elif name == "Status":
                        for kind in ("RuntimeReady", "NetworkReady"):
                            value.status.conditions.add(type=kind, status=False)
                    elif name in {"PodSandboxStatus", "ContainerStatus"}:
                        sandbox = name == "PodSandboxStatus"
                        request = message(
                            "RunPodSandboxRequest" if sandbox else "CreateContainerRequest"
                        ).FromString(s["cri_pair"][0][0 if sandbox else 1])
                        response = message(
                            "RunPodSandboxResponse" if sandbox else "CreateContainerResponse"
                        ).FromString(s["cri_pair"][1][0 if sandbox else 1])
                        value.status.id = (
                            response.pod_sandbox_id if sandbox else response.container_id
                        )
                        value.status.created_at = 1
                        value.status.state = 1 if sandbox else 3
                        value.status.metadata.CopyFrom(request.config.metadata)
                        value.status.labels.update(request.config.labels)
                        value.status.annotations.update(request.config.annotations)
                        if sandbox:
                            value.status.runtime_handler = request.runtime_handler
                        else:
                            value.status.image.CopyFrom(request.config.image)
                    elif name in {"ContainerStats", "PodSandboxStats"}:
                        before = s["s"]["s1"].host_read()
                        cid = (
                            message("CreateContainerResponse")
                            .FromString(s["cri_pair"][1][1])
                            .container_id
                        )
                        sid = (
                            message("RunPodSandboxResponse")
                            .FromString(s["cri_pair"][1][0])
                            .pod_sandbox_id
                        )
                        template = (
                            message("RunPodSandboxRequest").FromString(s["cri_pair"][0][0]).config
                            if name == "PodSandboxStats"
                            else message("CreateContainerRequest")
                            .FromString(s["cri_pair"][0][1])
                            .config
                        )
                        value.stats.attributes.id = sid if name == "PodSandboxStats" else cid
                        value.stats.attributes.metadata.CopyFrom(template.metadata)
                        value.stats.attributes.labels.update(template.labels)
                        value.stats.attributes.annotations.update(template.annotations)
                        (
                            value.stats.linux.cpu if name == "PodSandboxStats" else value.stats.cpu
                        ).timestamp = 1
                        assert s["s"]["s1"].host_read() == before
                    return wire(value)  # Empty lists/images are metadata, not physical return.

                return grpc.unary_unary_rpc_method_handler(invoke)

        backend = grpc.server(ThreadPoolExecutor(max_workers=4))
        backend.add_generic_rpc_handlers((Backend(),))
        assert backend.add_insecure_port("unix:" + path)
        backend.start()
        os.chmod(path, 0o600)
        parent = DirectoryPin.capture(directory)
        leaf = DaemonGRPCSocketPin.capture(path, parent)
        rpc = dict(
            parent_pin=asdict(parent),
            socket_pin=asdict(leaf),
            sandbox_image=image.reference,
            timeout=60,
        )

        class TESTTransport:
            def __init__(self, stack, snapshot, plan, value):
                self.path = path
                self.current()

            def current(self):
                with broker.opened(directory, directory=True) as fd:
                    parent.matches(fd)
                    leaf.matches(fd, "native.sock")

        monkeypatch.setattr(
            broker, "_Transport", TESTTransport
        )  # TEST daemon mapping, actual Unix gRPC.
        value = dict(
            actor=s["actor"],
            permission_remotes={
                r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]
            },
            sandbox_permission_remote=s["cpu"]["remote"],
            clock=s["s"]["factory"]["clock"],
            expected_snapshot_sha256=digest(s["s"]["s1"].host_read()),
            execution_sha256=EXECUTION,
            rpc=rpc,
        )
        port.update(s=s, value=value)
        try:
            yield port
        finally:
            backend.stop(0).wait(5)


def invoke(s, method, raw=b""):
    return broker.invoke_whole(
        s["s"]["s"]["s1"], s["s"]["s"]["host_plan"], **s["value"], method=method, raw=raw
    )


@pytest.mark.parametrize("method", ALL_METHODS)
def test_whole_original_signed_alias_and_existing_unary_contract_without_native_locks(
    server, method
):
    s = server
    before = s["s"]["s"]["s1"].host_read()
    domain = broker.domain_scope(s["s"]["s"]["s1"], s["s"]["s"]["host_plan"], **s["value"])
    assert len(domain.image_aliases) == 2
    request = message(method.rsplit("/", 1)[1] + "Request")()
    if method.endswith("/Version"):
        request.version = "0.1.0"
    if method.endswith("/ContainerStatus") or method.endswith("/ContainerStats"):
        request.container_id = domain.original.container_id
    elif method.endswith("/PodSandboxStatus") or method.endswith("/PodSandboxStats"):
        request.pod_sandbox_id = domain.original.sandbox_id
    elif method.endswith("/ImageStatus"):
        request.image.image = domain.image_aliases[1]
    result = invoke(s, method, wire(request))
    assert type(result) is bytes and s["s"]["s"]["s1"].host_read() == before
    assert all(
        m not in (R + "RunPodSandbox", R + "CreateContainer", R + "StartContainer")
        for m, _ in s["calls"]
    )


@pytest.mark.parametrize(
    "bad", ["sandbox-image", "snapshot", "execution", "permission-cpu", "permission-gpu"]
)
def test_foreign_or_revoked_original_domain_denies_before_backend_and_preserves_history(
    server, bad
):
    s = server
    before = deepcopy(s["s"]["s"]["s1"].host_read())
    kwargs = dict(s["value"], rpc=dict(s["value"]["rpc"]))
    if bad == "sandbox-image":
        kwargs["rpc"]["sandbox_image"] = "TEST/foreign@sha256:" + "a" * 64
    elif bad == "snapshot":
        kwargs["expected_snapshot_sha256"] = "f" * 64
    elif bad == "execution":
        kwargs["execution_sha256"] = "f" * 64
    else:
        remote = s["s"]["cpu"]["remote"] if bad == "permission-cpu" else s["s"]["remote"]
        inspect = remote.inspect
        remote.inspect = lambda *a, **kw: inspect(*a, **kw) | {"permission_current": False}
    with pytest.raises(ValueError):
        broker.domain_scope(s["s"]["s"]["s1"], s["s"]["s"]["host_plan"], **kwargs)
    assert not s["calls"] and s["s"]["s"]["s1"].host_read() == before


def test_endpoint_broker_and_original_native_worker_reopen_same_signed_Known_receipt(server, ready):
    assert server["s"] is ready["s"]
    with native.installed(ready) as (_, service, client, _):
        with native.running(service):

            def effect(method, raw):
                assert method == R + "StopContainer"
                response, _ = client.invoke(ready["argv"]["kill"])
                server.setdefault("effects", []).append(response["native_invoked"])

            server["native"] = effect
            cid = (
                message("CreateContainerResponse")
                .FromString(server["s"]["cri_pair"][1][1])
                .container_id
            )
            request = wire(message("StopContainerRequest")(container_id=cid))
            assert invoke(server, R + "StopContainer", request) == b""
            assert invoke(server, R + "StopContainer", request) == b""
            assert server["effects"] == [True, False]
        assert native.flocks_free(ready)


@pytest.mark.parametrize("changed", ["rootfs-current", "foreign-create-image", "missing-image"])
def test_metadata_domain_uses_original_signed_images_not_new_rootfs_admission(
    server, monkeypatch, changed
):
    s = server
    if changed == "rootfs-current":
        monkeypatch.setattr(
            broker.ImageRootfs, "current", lambda *_: pytest.fail("new rootfs admission on Owned")
        )
        domain = broker.domain_scope(s["s"]["s"]["s1"], s["s"]["s"]["host_plan"], **s["value"])
        assert len(domain.image_aliases) == 2 and not s["calls"]
        return
    recovery = {
        k: v
        for k, v in s["value"].items()
        if k not in {"rpc", "execution_sha256", "expected_snapshot_sha256"}
    }
    with broker.restore_owned_host(
        s["s"]["s"]["s1"], s["s"]["s"]["host_plan"], **recovery
    ) as owner:
        view = owner.cri_view(EXECUTION, allow_unconfirmed_start=True)
        proxy = SimpleNamespace(
            cri_view=lambda *a, **kw: view, sandbox=owner.sandbox, gpu=owner.gpu
        )
        if changed == "foreign-create-image":
            create = message("CreateContainerRequest").FromString(view.create_raw)
            create.config.image.image = "TEST/foreign@sha256:" + "f" * 64
            view = replace(view, create_raw=wire(create))
        else:
            proxy.gpu = SimpleNamespace(
                root_node=SimpleNamespace(
                    handler=SimpleNamespace(native=SimpleNamespace(gpu_spec=None))
                )
            )
        with pytest.raises(ValueError):
            broker._scope(proxy, EXECUTION, s["value"]["rpc"], whole=True)
    assert not s["calls"] and native.flocks_free(dict(s=s["s"]))
