"""Local original Go/kernel + TEST gRPC only, never actual GPU/daemon proof."""

import hashlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import grpc
import pytest
import test_runtime_daemon_enrollment as enrollment
import test_runtime_gpu_rpc as start
from gpu_platform_agent import runtime_gpu_create_rpc as module
from gpu_platform_agent.runtime_gpu_rpc import GPUStartRPCError, OriginalGPUStartRPC
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence.runtime_cri_wire import create_request, create_response, message
from runtime_member_fixture import member_fixture

target = start.target
elf = start.elf
native_setup = start.native_setup
native_os = start.native_os
head = start.head
handler_setup = start.handler_setup
gpu_setup = start.gpu_setup
image_native = start.image_native
inputs = start.inputs
incoming = start.incoming
genesis = start.genesis
planned = start.planned
oracle = start.oracle
original_go_manager = start.original_go_manager


def approved(plan, receipt):
    sandbox = message("RunPodSandboxRequest")()
    sandbox.runtime_handler = plan.binding.runtime_class.handler
    sandbox.config.metadata.name = receipt["pod_name"]
    sandbox.config.metadata.uid = plan.pod_uid
    sandbox.config.metadata.namespace = plan.binding.namespace.name
    sandbox.config.linux.SetInParent()
    value = message("CreateContainerRequest")()
    value.pod_sandbox_id = receipt["sandbox_id"]
    value.sandbox_config.CopyFrom(sandbox.config)
    value.config.metadata.name = "engine"
    value.config.image.image = "fixture@sha256:" + "a" * 64
    context = value.config.linux.security_context
    context.readonly_rootfs = context.no_new_privs = True
    context.run_as_user.value = plan.binding.run_as_user
    context.run_as_group.value = plan.binding.run_as_group
    return sandbox, value


def wire(value):
    return value.SerializeToString(deterministic=True)


@contextmanager
def server(owner, planned, handler, *, start_handler=None, timeout=30):
    pool = ThreadPoolExecutor(max_workers=4)
    srv = grpc.server(pool)
    methods = {"CreateContainer": grpc.unary_unary_rpc_method_handler(handler)}
    if start_handler is not None:
        methods["StartContainer"] = grpc.unary_unary_rpc_method_handler(start_handler)
    srv.add_generic_rpc_handlers(
        (
            grpc.method_handlers_generic_handler(
                "runtime.v1.RuntimeService",
                methods,
            ),
        )
    )
    path = Path(owner.path).parent / "grpc.sock"
    assert srv.add_insecure_port("unix:" + str(path))
    srv.start()
    path.chmod(0o600)
    try:
        receipt = member_fixture(planned[0][0])[1]
        sandbox, request = approved(owner.plan, receipt)
        pin = DirectoryPin.capture(str(path.parent))
        yield (
            dict(
                owner=owner,
                sandbox_id=receipt["sandbox_id"],
                sandbox_request=wire(sandbox),
                request=wire(request),
                request_sha256=hashlib.sha256(wire(request)).hexdigest(),
                path=str(path),
                parent_pin=pin,
                socket_pin=module.DaemonGRPCSocketPin.capture(str(path), pin),
                timeout=timeout,
            ),
            receipt,
            path,
        )
    finally:
        srv.stop(0).wait(timeout=5)
        pool.shutdown()


def response(planned):
    return wire(message("CreateContainerResponse")(container_id=planned[0][0].container_id))


def test_original_Create_then_Start_same_custody_and_metadata_restart(planned):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        calls,
        *_,
    ):
        owner.publish()

        def create(raw, _):
            effects.append(raw)
            return response(planned)

        with server(
            owner, planned, create, start_handler=lambda *_: start.source(planned, records)
        ) as (values, _, _):
            with enrollment.supply_f.serving(owner):
                rpc = module.OriginalGPUCreateRPC(**values)
                assert rpc.run() == planned[0][0].container_id
                assert not plan.attempted and plan.target is None and not calls
                assert plan.creation_lease._created == (
                    response(planned),
                    planned[0][0].container_id,
                )
                with pytest.raises(module.GPUCreateRPCError):
                    rpc.run()
            # Restart only SAME metadata listener/owner; no new creator/adoption.
            with enrollment.supply_f.serving(owner):
                sender = rpc.start(timeout=30)
                assert sender.run() is plan.target and len(calls) == 1
                assert sender.creation is rpc and sender.lease is rpc.lease
                assert plan.member.begun and plan.member.control is None
                with pytest.raises(module.GPUCreateRPCError):
                    rpc.start(timeout=30)
                assert not rpc.lease.owner._lost
        assert effects == [values["request"]]


@pytest.mark.parametrize("lost", [None, "CreateContainer", "StartContainer", "intent"])
def test_concrete_Create_Start_same_private_first_wire_custody(
    planned, tmp_path, monkeypatch, lost
):
    import os

    from gpu_platform_agent.runtime_cri_peer import ShimIdentity
    from runtime_gpu_reference_fixture import retained
    from test_runtime_cri_request_order import reordered
    from test_runtime_host_cri_custody import capture_for

    effects = []
    from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

    native = planned[0][0]
    target = SandboxMemberTarget(
        native.binding,
        native.group_id,
        native.generation,
        native.rank,
        native.boot_id,
        native.pod_uid,
        native.start_before,
    )
    j, host_plan = retained(tmp_path, target.scope, ShimIdentity.inspect_kernel(os.getpid()))
    try:
        with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, records, *_):
            owner.publish()
            cap = capture_for(j, host_plan, target, gpu=SimpleNamespace(owner=owner))

            def create(raw, ctx):
                assert (
                    j.host_cri_wire(cap.execution, "CreateContainer", "HostCRIIntent") is not None
                )
                effects.append("CreateContainer")
                if lost == "CreateContainer":
                    ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST lost Create")
                return response(planned)

            def begin(raw, ctx):
                assert j.host_cri_wire(cap.execution, "StartContainer", "HostCRIIntent") == raw
                effects.append("StartContainer")
                if lost == "StartContainer":
                    ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST lost Start")
                return start.source(planned, records)

            with server(owner, planned, create, start_handler=begin) as (values, receipt, _):
                cap.begin("RunPodSandbox", values["sandbox_request"])
                cap.result(
                    "RunPodSandbox",
                    wire(message("RunPodSandboxResponse")(pod_sandbox_id=receipt["sandbox_id"])),
                )
                first = reordered(values["request"], message("CreateContainerRequest").DESCRIPTOR)
                values.update(cri_capture=cap, received_request=first)
                if lost == "intent":
                    monkeypatch.setattr(
                        j,
                        "host_cri_event",
                        lambda *_a, **_k: (_ for _ in ()).throw(OSError("TEST no store")),
                    )
                with enrollment.supply_f.serving(owner):
                    rpc = module.OriginalGPUCreateRPC(**values)
                    if lost in {"CreateContainer", "intent"}:
                        with pytest.raises(module.GPUCreateRPCError):
                            rpc.run()
                    else:
                        assert rpc.run() == native.container_id
                        sender = rpc.start(
                            timeout=30,
                            received_request=wire(
                                message("StartContainerRequest")(container_id=native.container_id)
                            ),
                        )
                        if lost == "StartContainer":
                            with pytest.raises(GPUStartRPCError):
                                sender.run()
                        else:
                            assert sender.run() is plan.target
                    with pytest.raises(module.GPUCreateRPCError):
                        rpc.run()
                    assert effects == (
                        []
                        if lost == "intent"
                        else ["CreateContainer"]
                        if lost == "CreateContainer"
                        else ["CreateContainer", "StartContainer"]
                    )
                    assert j.host_read()["unknown_request_outcome"] == (
                        lost in {"CreateContainer", "StartContainer"}
                    )
                    rpc.close()
    finally:
        j.close()


def test_32_Create_calls_two_clients_one_IO_no_coordinator_poison(planned):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()

        def handler(raw, _):
            effects.append(raw)
            return response(planned)

        with enrollment.supply_f.serving(owner), server(owner, planned, handler) as (values, _, _):
            clients = [module.OriginalGPUCreateRPC(**values) for _ in range(2)]

            def run(i):
                try:
                    return clients[i % 2].run()
                except module.GPUCreateRPCError:
                    return None

            with ThreadPoolExecutor(max_workers=32) as workers:
                results = list(workers.map(run, range(32)))
            assert sum(value is not None for value in results) == 1
            assert effects == [values["request"]] and not plan.attempted
            assert not plan.creation_lease.owner._lost


@pytest.mark.parametrize("bad", ["lost", "unknown", "duplicate", "empty", "invalid-CID"])
def test_uncertain_Create_never_replays_or_Starts_or_frees(planned, bad):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()

        def handler(raw, ctx):
            effects.append(raw)
            if bad == "lost":
                ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST private")
            return {
                "unknown": response(planned) + b"\x98\x06\x01",
                "duplicate": response(planned) * 2,
                "empty": b"",
                "invalid-CID": b"\x0a\x01x",
            }[bad]

        with enrollment.supply_f.serving(owner), server(owner, planned, handler) as (values, _, _):
            rpc = module.OriginalGPUCreateRPC(**values)
            with pytest.raises(module.GPUCreateRPCError):
                rpc.start(timeout=30)
            with pytest.raises(module.GPUCreateRPCError):
                rpc.run()
            assert rpc.attempted and rpc.lease.owner._lost and rpc.lease._created is None
            with pytest.raises(module.GPUCreateRPCError):
                rpc.run()
            with pytest.raises(module.GPUCreateRPCError):
                rpc.start(timeout=30)
            rpc.close()
            assert effects == [values["request"]] and plan.member is None


def test_worker_preflight_before_Create_is_no_IO_and_can_run_after_start(planned):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()

        def handler(raw, _):
            effects.append(raw)
            return response(planned)

        with server(owner, planned, handler) as (values, _, _):
            rpc = module.OriginalGPUCreateRPC(**values)
            with pytest.raises(module.GPUCreateRPCError):
                rpc.run()
            assert not rpc.attempted and rpc.lease._create_rpc is None and not effects
            assert not rpc.lease.owner._lost
            with enrollment.supply_f.serving(owner):
                assert rpc.run() == planned[0][0].container_id


@pytest.mark.parametrize("bad", ["unlinked", "CID", "destination"])
def test_Create_cannot_be_bypassed_by_legacy_Start_or_other_destination(planned, bad):
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()
        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, lambda *_: response(planned)) as (values, _, _),
        ):
            rpc = module.OriginalGPUCreateRPC(**values)
            rpc.run()
            cid = "f" * 64 if bad == "CID" else planned[0][0].container_id
            raw = wire(message("StartContainerRequest")(container_id=cid))
            with pytest.raises(GPUStartRPCError):
                OriginalGPUStartRPC(
                    owner=owner,
                    container_id=cid,
                    request=raw,
                    request_sha256=hashlib.sha256(raw).hexdigest(),
                    path=values["path"] + ".foreign" if bad == "destination" else values["path"],
                    parent_pin=values["parent_pin"],
                    socket_pin=values["socket_pin"],
                    timeout=30,
                    creation=None if bad == "unlinked" else rpc,
                )
            assert not rpc.lease.owner._lost and rpc.lease._start_rpc is None


@pytest.mark.parametrize("bad", ["sandbox", "pod-name", "CID"])
def test_original_store_after_Create_must_match_full_routing_origin(planned, bad):
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, records, *_):
        owner.publish()
        receipt = member_fixture(planned[0][0])[1]
        receipt[{"sandbox": "sandbox_id", "pod-name": "pod_name", "CID": "container_id"}[bad]] = (
            "foreign-pod" if bad == "pod-name" else "f" * 64
        )
        proof = []

        def handler(*_):
            # Synthetic foreign store input to the real typed guard. Successful
            # end-to-end source uses the original Go manager in the first test.
            try:
                plan.install(receipt)
            except enrollment.module.EnrollmentError:
                proof.append({"rejected": True})
            else:
                proof.append({"rejected": False})
            return b""

        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, lambda *_: response(planned), start_handler=handler) as (
                values,
                _,
                _,
            ),
        ):
            rpc = module.OriginalGPUCreateRPC(**values)
            rpc.run()
            with pytest.raises(GPUStartRPCError):
                rpc.start(timeout=30).run()
            assert proof == [{"rejected": True}] and plan.creation_lease.owner._lost


def test_close_during_Create_preserves_uncertainty_without_replay(planned):
    entered, leave = threading.Event(), threading.Event()
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()

        def handler(raw, _):
            effects.append(raw)
            entered.set()
            assert leave.wait(10)
            return response(planned)

        with enrollment.supply_f.serving(owner), server(owner, planned, handler) as (values, _, _):
            rpc = module.OriginalGPUCreateRPC(**values)
            with ThreadPoolExecutor(max_workers=1) as worker:
                future = worker.submit(rpc.run)
                try:
                    assert entered.wait(10)
                    rpc.close()
                finally:
                    leave.set()
                with pytest.raises(module.GPUCreateRPCError):
                    future.result(timeout=15)
            assert rpc.lease.owner._lost and rpc.lease._created is None
            assert effects == [values["request"]] and plan.member is None


@pytest.mark.parametrize(
    "bad",
    [
        "sandbox-id",
        "sandbox-config",
        "engine",
        "attempt",
        "image",
        "windows",
        "privileged",
        "readonly",
        "no-new-privs",
        "caps",
        "uid",
        "gid",
        "username",
        "network",
        "ipc",
        "pid",
        "target",
        "stdin",
        "tty",
        "unknown",
        "duplicate",
    ],
)
def test_closed_Create_wire_does_not_expand_user_privileges(bad):
    # Wire-only synthetic input: no Go/kernel fixture needed or claimed.
    plan = SimpleNamespace(
        pod_uid="original-pod-uid",
        binding=SimpleNamespace(
            namespace=SimpleNamespace(name="original-namespace"),
            runtime_class=SimpleNamespace(handler="original-handler"),
            run_as_user=65532,
            run_as_group=65532,
        ),
    )
    receipt = {"sandbox_id": "a" * 64, "pod_name": "original-pod"}
    sandbox, value = approved(plan, receipt)
    config, context = value.config, value.config.linux.security_context
    if bad == "sandbox-id":
        value.pod_sandbox_id = "f" * 64
    elif bad == "sandbox-config":
        value.sandbox_config.metadata.name = "foreign"
    elif bad == "engine":
        config.metadata.name = "foreign"
    elif bad == "attempt":
        config.metadata.attempt = 1
    elif bad == "image":
        config.ClearField("image")
    elif bad == "windows":
        config.windows.SetInParent()
    elif bad in {"readonly", "no-new-privs"}:
        setattr(
            context, {"readonly": "readonly_rootfs", "no-new-privs": "no_new_privs"}[bad], False
        )
    elif bad == "privileged":
        context.privileged = True
    elif bad == "caps":
        context.capabilities.add_capabilities.append("SYS_ADMIN")
    elif bad in {"uid", "gid"}:
        getattr(context, "run_as_user" if bad == "uid" else "run_as_group").value = 0
    elif bad == "username":
        context.run_as_username = "root"
    elif bad == "target":
        context.namespace_options.target_id = "foreign"
    elif bad in {"network", "ipc", "pid"}:
        setattr(context.namespace_options, bad, 2)
    elif bad in {"stdin", "tty"}:
        setattr(config, bad, True)
    raw = wire(value)
    if bad in {"unknown", "duplicate"}:
        raw += b"\x98\x06\x01" if bad == "unknown" else b"\x0a\x40" + value.pod_sandbox_id.encode()
    with pytest.raises(ValueError):
        create_request(
            raw,
            sandbox_raw=wire(sandbox),
            sandbox_id=receipt["sandbox_id"],
            pod_uid=plan.pod_uid,
            namespace=plan.binding.namespace.name,
            runtime_handler=plan.binding.runtime_class.handler,
            uid=plan.binding.run_as_user,
            gid=plan.binding.run_as_group,
        )


@pytest.mark.parametrize("bad", ["request", "hash", "timeout", "mode", "declaration"])
def test_changed_Create_installation_rejected_before_IO(planned, bad):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()

        def handler(raw, _):
            effects.append(raw)
            return response(planned)

        with (
            enrollment.supply_f.serving(owner, allow_rejection=bad == "declaration"),
            server(owner, planned, handler) as (values, _, path),
        ):
            rpc = module.OriginalGPUCreateRPC(**values)
            if bad == "request":
                rpc.request += b"\x98\x06\x01"
            elif bad == "hash":
                rpc.request_sha256 = "f" * 64
            elif bad == "timeout":
                rpc.timeout = float("nan")
            elif bad == "mode":
                path.chmod(0o644)
            else:
                Path(owner.published[0]).write_bytes(b"TEST changed declaration")
            with pytest.raises(module.GPUCreateRPCError):
                rpc.run()
            assert not effects and not rpc.attempted and rpc.lease._create_rpc is None


def test_retained_Create_response_cannot_be_replaced_for_Start(planned):
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()
        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, lambda *_: response(planned)) as (values, _, _),
        ):
            rpc = module.OriginalGPUCreateRPC(**values)
            rpc.run()
            rpc.lease._created = (
                wire(message("CreateContainerResponse")(container_id="f" * 64)),
                "f" * 64,
            )
            with pytest.raises(module.GPUCreateRPCError):
                rpc.start(timeout=30)
            assert rpc.lease._start_rpc is None and plan.member is None


def test_Create_timeout_keeps_original_effect_uncertain_no_Start_or_replay(planned):
    entered, leave = threading.Event(), threading.Event()
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()

        def handler(raw, _):
            effects.append(raw)
            entered.set()
            assert leave.wait(10)
            return response(planned)

        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, handler, timeout=0.1) as (values, _, _),
        ):
            rpc = module.OriginalGPUCreateRPC(**values)
            try:
                with pytest.raises(module.GPUCreateRPCError):
                    rpc.run()
                assert entered.is_set() and rpc.lease.owner._lost and rpc.lease._created is None
                with pytest.raises(module.GPUCreateRPCError):
                    rpc.start(timeout=30)
                assert effects == [values["request"]] and plan.member is None
            finally:
                leave.set()


def test_same_Create_Start_full_source_factory_before_TEST_native_denial(planned):
    proofs = []
    original = planned[0]
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        launch_records,
        calls,
        _,
        receipt,
    ):
        owner.publish()

        def handler(_raw, ctx):
            start.source(planned, records)
            assert enrollment.supply_f.command(original, "supply-publish") == {"rejected": False}
            assert enrollment.supply_f.command(original, "supply-finish") == {"rejected": False}
            enrollment.mount_f.mount(planned)  # TEST rename, not actual allocation/mount.
            enrollment.supply_f.command(
                original, "installed-control", root=str(launch_records), namespace="k8s.io"
            )
            enrollment.c.state(original[4], "prepared")
            enrollment.c.dispatch(original, receipt)
            until = time.monotonic() + 60
            while plan.member.control.owner.completed < 1:
                assert time.monotonic() < until
                plan.stop.wait(0.005)
            assert plan.member.control.first.node is not None
            assert plan.member.control.owner.rejected == 1
            assert plan.member.control.first.node.handler.authority.journal.state()["sequence"] == 0
            enrollment.supply_f.command(original, "finish")
            enrollment.c.state(original[4], "error")
            proofs.append("full-factory-denied")
            ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST no actual GPU authority")

        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, lambda *_: response(planned), start_handler=handler) as (
                values,
                _,
                _,
            ),
        ):
            rpc = module.OriginalGPUCreateRPC(**values)
            rpc.run()
            # Full TEST traversal has several bounded metadata exchanges.
            # Existing maximum only; actual native limits/negative caps stay.
            sender = rpc.start(timeout=60)
            with pytest.raises(GPUStartRPCError):
                sender.run()
            # OUTSIDE RPC redaction: early assertions cannot become a success.
            assert proofs == ["full-factory-denied"] and len(calls) == 1
            assert sender.lease is rpc.lease and rpc.lease.owner._lost


def test_response_metadata_only_private_pool_does_not_open_Stop_or_Remove():
    raw = wire(message("CreateContainerResponse")(container_id="a" * 64))
    assert create_response(raw) == "a" * 64
    for method in ("StopContainerRequest", "RemoveContainerRequest"):
        # The shared descriptor already supports existing Owned cleanup. Its
        # CID-only encoding even overlaps a response: bytes/types are metadata,
        # NOT an original owner/session or a current central cleanup grant.
        request = message(method)(container_id="a" * 64)
        assert wire(request) == raw and create_response(wire(request)) == "a" * 64
    assert not hasattr(module.OriginalGPUCreateRPC, "stop")
    assert not hasattr(module.OriginalGPUCreateRPC, "remove")
    assert not hasattr(module.OriginalGPUCreateRPC, "StopContainer")
    assert not hasattr(module.OriginalGPUCreateRPC, "RemoveContainer")
    with pytest.raises(ValueError):
        message("ExecSyncRequest")  # Shared parser is still closed, not whole CRI.


def test_running_lock_before_initial_checks_is_not_transport_ready_or_GPU_admission(
    planned, monkeypatch
):
    entered, leave, stop = threading.Event(), threading.Event(), threading.Event()
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, *_):
        owner.publish()
        original = owner._accept_current
        first = True

        def pending():
            nonlocal first
            if first:
                first = False
                entered.set()
                assert leave.wait(10)
            original()

        monkeypatch.setattr(owner, "_accept_current", pending)

        def handler(raw, _):
            effects.append(raw)
            return response(planned)

        with server(owner, planned, handler) as (values, _, _):
            rpc = module.OriginalGPUCreateRPC(**values)
            cid = planned[0][0].container_id
            raw = wire(message("StartContainerRequest")(container_id=cid))
            sender = OriginalGPUStartRPC(
                owner=owner,
                container_id=cid,
                request=raw,
                request_sha256=hashlib.sha256(raw).hexdigest(),
                path=values["path"],
                parent_pin=values["parent_pin"],
                socket_pin=values["socket_pin"],
                timeout=30,
            )
            with ThreadPoolExecutor(max_workers=1) as worker:
                task = worker.submit(owner.run, stop)
                try:
                    assert entered.wait(5) and owner.running.locked()
                    assert not owner.accept_ready.is_set()
                    with pytest.raises(module.GPUCreateRPCError):
                        rpc.run()
                    with pytest.raises(GPUStartRPCError):
                        sender.run()
                    assert not effects and not rpc.attempted and not sender.attempted
                    assert rpc.lease._create_rpc is rpc.lease._start_rpc is None
                    assert not rpc.lease.owner._lost
                    leave.set()
                    assert owner.accept_ready.wait(5)
                    assert rpc.run() == cid and effects == [values["request"]]
                    assert plan.member is None  # Metadata readiness never grants source/GPU.
                finally:
                    leave.set()
                    stop.set()
                    task.result(timeout=15)
            assert not owner.accept_ready.is_set() and not owner.running.locked()


def test_nonowner_run_rejection_does_not_clear_original_transport_ready(planned):
    from gpu_platform_agent.runtime_cri_owner import CRIOwnerError

    with enrollment.enrollment_setup(planned, coordinated=True) as (_, owner, *_):
        owner.publish()
        for _ in range(2):  # SAME owner/listener metadata restart.
            with enrollment.supply_f.serving(owner):
                assert owner.accept_ready.is_set()
                with pytest.raises(CRIOwnerError):
                    owner.run(threading.Event())
                assert owner.accept_ready.is_set() and owner.running.locked()
            assert not owner.accept_ready.is_set() and not owner.running.locked()
