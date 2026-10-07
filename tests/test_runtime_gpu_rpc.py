"""Local Unix gRPC + real original Go source; NOT installed daemon/GPU proof.

The Python gRPC server is deliberately not the held Go daemon. Socket/response
metadata cannot attest its peer or grant allocation/native/Ready authority.
"""

import hashlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import grpc
import pytest
import test_runtime_daemon_enrollment as enrollment
import test_runtime_gpu_plan_creator as gpu
from gpu_platform_agent import runtime_gpu_rpc as module
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence.runtime_cri_wire import message

target = gpu.target
elf = gpu.elf
native_setup = gpu.native_setup
native_os = gpu.native_os
head = gpu.head
handler_setup = gpu.handler_setup
gpu_setup = gpu.gpu_setup
image_native = gpu.image_native
inputs = gpu.inputs
incoming = gpu.incoming
genesis = gpu.genesis
planned = gpu.planned
oracle = gpu.oracle
original_go_manager = gpu.original_go_manager


@contextmanager
def server(owner, planned, handler, *, timeout=30):
    pool = ThreadPoolExecutor(max_workers=4)
    srv = grpc.server(pool)
    srv.add_generic_rpc_handlers(
        (
            grpc.method_handlers_generic_handler(
                "runtime.v1.RuntimeService",
                {"StartContainer": grpc.unary_unary_rpc_method_handler(handler)},
            ),
        )
    )
    path = Path(owner.path).parent / "grpc.sock"
    assert srv.add_insecure_port("unix:" + str(path))
    srv.start()
    path.chmod(0o600)
    try:
        cid = planned[0][0].container_id
        raw = message("StartContainerRequest")(container_id=cid).SerializeToString(
            deterministic=True
        )
        pin = DirectoryPin.capture(str(path.parent))
        values = dict(
            owner=owner,
            container_id=cid,
            request=raw,
            request_sha256=hashlib.sha256(raw).hexdigest(),
            path=str(path),
            parent_pin=pin,
            socket_pin=module.DaemonGRPCSocketPin.capture(str(path), pin),
            timeout=timeout,
        )
        yield values, path
    finally:
        srv.stop(0).wait(timeout=5)
        pool.shutdown()


def source(planned, records):
    assert enrollment.begin(planned, records) == {"rejected": False}
    return b""  # TEST response only; never an actual native Start success proof.


def test_same_original_GPU_RPC_and_metadata_worker_restart_retains_consumed_attempt(planned):
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        owner.publish()
        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, lambda *_: source(planned, records)) as (values, _),
        ):
            rpc = module.OriginalGPUStartRPC(**values)
            result = rpc.run()
            assert result is plan.target and result.container_id == values["container_id"]
            assert plan.member.begun and not plan.member.attempted
            assert plan.member.control is None and len(calls) == 1
            assert plan.creation_lease._start_rpc is rpc and not rpc.lease.owner._lost
            with pytest.raises(module.GPUStartRPCError):
                rpc.run()
        # Stop/restart the SAME metadata owner/listener, never rebind a socket.
        with enrollment.supply_f.serving(owner):
            with pytest.raises(module.GPUStartRPCError):
                module.OriginalGPUStartRPC(**values)
            assert len(calls) == 1
            plan.creation_lease.current()
        rpc.close()


@pytest.mark.parametrize("bad", ["response-only", "foreign-CID", "unknown-wire", "lost-response"])
def test_response_or_loss_never_grants_or_replays_original_GPU_Start(planned, bad):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        _,
        _,
        _,
    ):
        owner.publish()

        def handler(_raw, ctx):
            effects.append("original")
            raw = b"" if bad == "response-only" else source(planned, records)
            if bad == "unknown-wire":
                return b"\x08\x01"
            if bad == "lost-response":
                ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST private response")
            return raw

        with enrollment.supply_f.serving(owner), server(owner, planned, handler) as (values, _):
            if bad == "foreign-CID":
                values["container_id"] = "f" * 64
                values["request"] = message("StartContainerRequest")(
                    container_id=values["container_id"]
                ).SerializeToString(deterministic=True)
                values["request_sha256"] = hashlib.sha256(values["request"]).hexdigest()
            rpc = module.OriginalGPUStartRPC(**values)
            with pytest.raises(
                module.GPUStartRPCError, match="^RuntimeOriginalGPUStartRPCRejected$"
            ):
                rpc.run()
            assert effects == ["original"] and rpc.attempted and rpc.lease.owner._lost
            with pytest.raises(module.GPUStartRPCError):
                rpc.run()
            assert plan.member is None or plan.member.control is None


def test_32_callers_on_two_clients_share_one_original_GPU_plan_admission(planned):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        owner.publish()

        def handler(*_):
            effects.append("original")
            return source(planned, records)

        with enrollment.supply_f.serving(owner), server(owner, planned, handler) as (values, _):
            clients = [module.OriginalGPUStartRPC(**values) for _ in range(2)]

            def run(index):
                try:
                    return clients[index % 2].run()
                except module.GPUStartRPCError:
                    return None

            with ThreadPoolExecutor(max_workers=32) as workers:
                results = list(workers.map(run, range(32)))
            assert sum(value is plan.target for value in results) == 1
            assert effects == ["original"] and len(calls) == 1
            assert plan.creation_lease._start_rpc in clients and not plan.creation_lease.owner._lost
            plan.creation_lease.current()


def test_missing_metadata_worker_is_no_IO_and_same_original_client_can_start_later(planned):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        calls,
        _,
        _,
    ):
        owner.publish()

        def handler(*_):
            effects.append("original")
            return source(planned, records)

        with server(owner, planned, handler) as (values, _):
            rpc = module.OriginalGPUStartRPC(**values)
            with pytest.raises(module.GPUStartRPCError):
                rpc.run()
            assert not effects and not calls and not rpc.attempted
            assert rpc.lease._start_rpc is None and not rpc.lease.owner._lost
            with enrollment.supply_f.serving(owner):
                assert rpc.run() is plan.target
                assert effects == ["original"] and len(calls) == 1


def test_original_GPU_Start_RPC_reaches_full_factory_before_TEST_native_denial(planned):
    proofs = []
    genesis = planned[0]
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
            source(planned, records)
            assert enrollment.supply_f.command(genesis, "supply-publish") == {"rejected": False}
            assert enrollment.supply_f.command(genesis, "supply-finish") == {"rejected": False}
            enrollment.mount_f.mount(planned)  # TEST tree rename, not actual GPU/mount acceptance.
            enrollment.supply_f.command(
                genesis, "installed-control", root=str(launch_records), namespace="k8s.io"
            )
            enrollment.c.state(genesis[4], "prepared")
            enrollment.c.dispatch(genesis, receipt)
            until = time.monotonic() + 60
            while plan.member.control.owner.completed < 1:
                assert time.monotonic() < until
                plan.stop.wait(0.005)
            assert plan.member.control.first.node is not None
            assert plan.member.control.owner.rejected == 1
            assert plan.member.control.first.node.handler.authority.journal.state()["sequence"] == 0
            enrollment.supply_f.command(genesis, "finish")
            enrollment.c.state(genesis[4], "error")
            proofs.append("full-factory-denied")
            ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST native denial; no real GPU authority")

        # Full TEST factory traversal includes multiple 5-second exchanges.
        # Use an already permitted client budget, not a native permission waiver.
        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, handler, timeout=60) as (values, _),
        ):
            rpc = module.OriginalGPUStartRPC(**values)
            with pytest.raises(module.GPUStartRPCError):
                rpc.run()
            # RPC exception sanitization must not mask an earlier TEST assertion.
            assert proofs == ["full-factory-denied"] and len(calls) == 1
            assert plan.member.control.first.node is not None
            assert plan.member.control.first.node.handler.authority.journal.state()["sequence"] == 0
            assert rpc.lease.owner._lost and rpc.lease._start_rpc is rpc


@pytest.mark.parametrize("action", ["close", "timeout"])
def test_inflight_close_or_timeout_retains_original_GPU_uncertainty_without_cleanup(
    planned, action
):
    entered, release, effects = threading.Event(), threading.Event(), []
    with enrollment.enrollment_setup(planned, coordinated=True) as (
        plan,
        owner,
        records,
        _,
        _,
        _,
        _,
    ):
        owner.publish()

        def handler(*_):
            effects.append("original")
            raw = source(planned, records) if action == "close" else b""
            entered.set()
            assert release.wait(15)  # TEST orchestration, not native cancellation.
            return raw

        with (
            enrollment.supply_f.serving(owner),
            server(owner, planned, handler, timeout=0.25 if action == "timeout" else 30) as (
                values,
                _,
            ),
        ):
            rpc = module.OriginalGPUStartRPC(**values)
            with ThreadPoolExecutor(max_workers=1) as workers:
                future = workers.submit(rpc.run)
                try:
                    assert entered.wait(15)
                    if action == "close":
                        rpc.close()
                        release.set()
                    with pytest.raises(module.GPUStartRPCError):
                        future.result(timeout=5)
                finally:
                    release.set()
            assert rpc.lease.owner._lost and effects == ["original"]
            assert plan.member is None or plan.member.control is None


@pytest.mark.parametrize(
    "bad", ["hash", "request-CID", "timeout", "nan", "socket", "mode", "declaration"]
)
def test_changed_original_GPU_RPC_installation_rejected_before_IO(planned, bad):
    effects = []
    with enrollment.enrollment_setup(planned, coordinated=True) as (plan, owner, _, _, calls, _, _):
        owner.publish()
        with server(owner, planned, lambda *_: effects.append("bad")) as (values, path):
            if bad == "hash":
                values["request_sha256"] = "f" * 64
            elif bad == "request-CID":
                values["container_id"] = "f" * 64
            elif bad in {"timeout", "nan"}:
                values["timeout"] = 0 if bad == "timeout" else float("nan")
            elif bad == "socket":
                values["socket_pin"] = DirectoryPin.capture(str(path.parent))
            elif bad == "mode":
                path.chmod(0o666)
            else:
                owner.published = None
            with pytest.raises(module.GPUStartRPCError):
                module.OriginalGPUStartRPC(**values)
            assert not effects and not calls and not plan.attempted
            plan.creation_lease.current()


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\x0a",
        b"\x08\x01",
        pytest.param(b"x" * (module.MAX_WIRE + 1), id="oversize"),
        "text",
        None,
    ],
)
def test_GPU_Start_request_wire_is_strict(raw):
    with pytest.raises(ValueError):
        module.start_request(raw, container_id="a" * 64)


def test_GPU_Start_response_empty_is_metadata_only_and_unknown_or_duplicate_wire_rejected():
    assert module.start_response(b"") is None
    for raw in (b"\x08\x01", "text", None):
        with pytest.raises(ValueError):
            module.start_response(raw)
    raw = message("StartContainerRequest")(container_id="a" * 64).SerializeToString(
        deterministic=True
    )
    with pytest.raises(ValueError):
        module.start_request(raw + raw, container_id="a" * 64)
