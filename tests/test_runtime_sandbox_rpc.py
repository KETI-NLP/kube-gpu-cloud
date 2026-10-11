"""Real Unix gRPC/kernel/Go Begin; TEST OCI/store/Root/central/native only.

The Python gRPC server is NOT the held Go daemon. Its response and socket pin
are never peer/native/Ready authority; the independent Go source is required.
No host/pilot changes or actual CPU/GPU execution.
"""

import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace

import grpc
import pytest
import test_runtime_sandbox_original_oci as oci_f
import test_runtime_sandbox_service as service_f
from gpu_platform_agent import runtime_sandbox_rpc as module
from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence.runtime_cri_wire import message

target = service_f.target
elf = service_f.elf
base = service_f.base
oracle = service_f.oracle
original_go_manager = service_f.original_go_manager
setup = service_f.setup


@contextmanager
def original(s):
    owners = []

    def install(value):
        old = value["factory"]["preparation"]
        owner = OriginalDaemonCreator(value["creator"], value["daemon_handle"], old.target.scope)
        owners.append(owner)
        lease = owner.member(old.target)
        value["factory"].update(
            preparation=OriginalSandboxMemberPreparation(
                old.target,
                old.remote,
                old.graph.upstream,
                creation_lease=lease,
                current=lease.current,
            ),
            creation_lease=lease,
        )
        value["launch"]["expected_spec_sha256"] = oci_f.policy(s)

    try:
        with service_f.service(s, mutate=install) as (obj, root, _old):
            obj.start()
            yield obj, root, owners[0]
    finally:
        for owner in owners:
            owner.close()


def source(s, obj):
    # Explicit TEST pre-store OCI; NOT the original daemon's OCI callback.
    obj.plan.original_oci(s["source"].container_id)
    reply = service_f.begin(s, obj)
    assert reply == {"rejected": False}, {
        "attempted": obj.plan.attempted,
        "target": obj.plan.target is not None,
        "member": obj.plan.member is not None,
        "source": obj.plan.source is not None,
        "lost": obj.factory["preparation"].lost,
        "lease_lost": obj.factory["creation_lease"]._lost,
        "receipt_equal": obj.plan.receipt == s["original"].graph.receipt,
    }
    assert obj.plan.member.begun and obj.plan.member.control is None
    return message("RunPodSandboxResponse")(
        pod_sandbox_id=s["source"].container_id
    ).SerializeToString(deterministic=True)


@contextmanager
def server(obj, root, handler, *, timeout=30, change=lambda _v: None):
    pool = ThreadPoolExecutor(max_workers=4)
    srv = grpc.server(pool)
    method = grpc.unary_unary_rpc_method_handler(handler)
    srv.add_generic_rpc_handlers(
        (
            grpc.method_handlers_generic_handler(
                "runtime.v1.RuntimeService", {"RunPodSandbox": method}
            ),
        )
    )
    path = root / "daemon.sock"
    assert srv.add_insecure_port("unix:" + str(path))
    srv.start()
    path.chmod(0o660)
    try:
        preparation = obj.factory["preparation"]
        metadata = message("RunPodSandboxRequest")()
        # Caller name is independently pinned by the upstream TEST Pod graph.
        metadata.config.metadata.name = "original-pod"
        metadata.config.metadata.uid = preparation.target.pod_uid
        metadata.config.metadata.namespace = preparation.target.binding.namespace.name
        metadata.runtime_handler = preparation.target.binding.runtime_class.handler
        raw = metadata.SerializeToString(deterministic=True)
        values = dict(
            service=obj,
            pod_name="original-pod",
            request=raw,
            request_sha256=hashlib.sha256(raw).hexdigest(),
            path=str(path),
            parent_pin=DirectoryPin.capture(str(root)),
            socket_pin=module.DaemonGRPCSocketPin.capture(
                str(path), DirectoryPin.capture(str(root))
            ),
            timeout=timeout,
        )
        change(values)
        yield values, path
    finally:
        srv.stop(0).wait(timeout=5)
        pool.shutdown()


def caller(values):
    return module.OriginalSandboxRPC(**values)


@pytest.mark.parametrize(
    "approval",
    [
        None,
        {},
        {"profile": "foreign"},
        {"profile": "gpu-platform-kubelet-api-local-annotations/v1"},
    ],
)
def test_annotation_opt_in_never_upgrades_original_CPU_legacy_without_custody(setup, approval):
    with (
        original(setup) as (obj, root, _owner),
        server(obj, root, lambda *_args: pytest.fail("unexpected RPC")) as (values, _path),
    ):
        if approval is None:
            # Original default remains exact; caller-owned policy isn't mutated.
            rpc = caller(values)
            assert rpc.kubelet_annotations is None
            rpc.close()
        else:
            values["kubelet_annotations"] = approval
            with pytest.raises(module.SandboxRPCError):
                caller(values)
        assert not obj.plan.attempted


def test_original_response_requires_independent_source_and_worker_restart_keeps_attempt(setup):
    s = setup
    with (
        original(s) as (obj, root, owner),
        server(obj, root, lambda _raw, _ctx: source(s, obj)) as (values, _),
    ):
        rpc = caller(values)
        result = rpc.run()
        assert result is obj.plan.target and result.container_id == s["source"].container_id
        assert obj.plan.member.control is None and rpc.attempted and not owner._lost
        obj.stop_worker()
        obj.start()
        with pytest.raises(module.SandboxRPCError):
            caller(values)
        with pytest.raises(module.SandboxRPCError):
            rpc.run()
        assert not owner._lost
        rpc.close()
        service_f.launch.unclaimed(s)


@pytest.mark.parametrize("bad", ["response-only", "foreign-ID", "unknown-wire", "lost-response"])
def test_response_does_not_grant_or_replay_after_uncertainty(setup, bad):
    s, effects = setup, []
    with original(s) as (obj, root, owner):

        def handler(_raw, ctx):
            effects.append("original")
            if bad == "response-only":
                return message("RunPodSandboxResponse")(
                    pod_sandbox_id=s["source"].container_id
                ).SerializeToString()
            raw = source(s, obj)
            if bad == "foreign-ID":
                return message("RunPodSandboxResponse")(pod_sandbox_id="f" * 64).SerializeToString()
            if bad == "unknown-wire":
                return raw + b"\x98\x06\x01"
            ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST private response loss")

        with server(obj, root, handler) as (values, _):
            rpc = caller(values)
            for _ in range(2):
                with pytest.raises(
                    module.SandboxRPCError, match="^RuntimeOriginalSandboxRPCRejected$"
                ):
                    rpc.run()
            assert effects == ["original"] and rpc.attempted and owner._lost
            service_f.launch.unclaimed(s)


def test_32_queued_callers_have_one_effect_without_poisoning_success(setup):
    s, effects = setup, []
    with original(s) as (obj, root, owner):

        def handler(_raw, _ctx):
            effects.append("original")
            return source(s, obj)

        with server(obj, root, handler) as (values, _):
            rpc = caller(values)

            def run(_):
                try:
                    return rpc.run()
                except module.SandboxRPCError:
                    return None

            with ThreadPoolExecutor(max_workers=32) as workers:
                results = list(workers.map(run, range(32)))
            assert sum(r is obj.plan.target for r in results) == 1
            assert effects == ["original"] and not owner._lost
            service_f.launch.unclaimed(s)


@pytest.mark.parametrize("action", ["close", "timeout"])
def test_inflight_close_or_timeout_retains_uncertainty_no_native_cancel(setup, action):
    s, entered, release, effects = setup, threading.Event(), threading.Event(), []
    with original(s) as (obj, root, owner):

        def handler(_raw, _ctx):
            effects.append("original")
            raw = (
                source(s, obj)
                if action == "close"
                else message("RunPodSandboxResponse")(
                    pod_sandbox_id=s["source"].container_id
                ).SerializeToString()
            )
            entered.set()
            assert release.wait(10)  # TEST orchestration, not release/cleanup deadline.
            return raw

        with server(obj, root, handler, timeout=0.25 if action == "timeout" else 30) as (values, _):
            rpc = caller(values)
            with ThreadPoolExecutor(max_workers=1) as workers:
                future = workers.submit(rpc.run)
                try:
                    assert entered.wait(15)
                    if action == "close":
                        rpc.close()
                        release.set()
                    with pytest.raises(module.SandboxRPCError):
                        future.result(timeout=5)
                finally:
                    release.set()
            assert owner._lost and effects == ["original"]
            with pytest.raises(module.SandboxRPCError):
                rpc.run()
            service_f.launch.unclaimed(s)


@pytest.mark.parametrize(
    "bad", ["hash", "timeout", "nan", "handler", "parent", "socket", "mode", "symlink", "lease"]
)
def test_invalid_installer_input_rejected_before_RPC(setup, bad):
    effects = []
    with (
        original(setup) as (obj, root, _owner),
        server(obj, root, lambda *_: effects.append("bad")) as (values, path),
    ):
        if bad == "hash":
            values["request_sha256"] = "f" * 64
        elif bad in {"timeout", "nan"}:
            values["timeout"] = 0 if bad == "timeout" else float("nan")
        elif bad == "handler":
            request = message("RunPodSandboxRequest").FromString(values["request"])
            request.runtime_handler = "other"
            values["request"] = request.SerializeToString(deterministic=True)
            values["request_sha256"] = hashlib.sha256(values["request"]).hexdigest()
        elif bad == "parent":
            values["parent_pin"] = replace(
                values["parent_pin"], inode=values["parent_pin"].inode + 1
            )
        elif bad == "socket":
            values["socket_pin"] = replace(
                values["socket_pin"], inode=values["socket_pin"].inode + 1
            )
        elif bad == "mode":
            path.chmod(0o666)
        elif bad == "symlink":
            link = root / "link.sock"
            link.symlink_to(path)
            values["path"] = str(link)
        else:
            obj.factory["creation_lease"] = lambda *_: True
        with pytest.raises(module.SandboxRPCError):
            caller(values)
        assert effects == [] and obj.plan.target is None


@pytest.mark.parametrize("bad", ["closed", "policy", "socket-mode", "PID", "worker"])
def test_drift_after_construction_rejected_before_IO(setup, bad):
    effects = []
    with (
        original(setup) as (obj, root, _owner),
        server(obj, root, lambda *_: effects.append("bad")) as (values, path),
    ):
        rpc = caller(values)
        if bad == "closed":
            rpc.close()
        elif bad == "policy":
            rpc.timeout = 1
        elif bad == "socket-mode":
            path.chmod(0o666)
        elif bad == "PID":
            rpc.pid += 1
        else:
            obj.stop_worker()
        with pytest.raises(module.SandboxRPCError):
            rpc.run()
        assert effects == []


def revoke(*_args, **_kwargs):
    raise ValueError("TEST current central permission withdrawn")


@pytest.mark.parametrize("bad", ["central", "Pod"])
def test_existing_current_gates_reject_before_RPC_without_new_receipt(setup, bad):
    effects = []
    with (
        original(setup) as (obj, root, owner),
        server(obj, root, lambda *_: effects.append("bad")) as (values, _),
    ):
        rpc = caller(values)
        if bad == "central":
            obj.factory["preparation"].remote.prepare_member = revoke
        else:
            pod = next(v for v in setup["objects"].values() if v["kind"] == "Pod")
            pod["spec"]["runtimeClassName"] = "other"
        with pytest.raises(module.SandboxRPCError):
            rpc.run()
        assert effects == [] and not rpc.attempted and owner._lost
        assert obj.plan.receipt is obj.plan.target is None
        service_f.launch.unclaimed(setup)


def test_central_withdrawal_after_source_before_reply_never_becomes_ready(setup):
    s, effects = setup, []
    with original(s) as (obj, root, owner):

        def handler(_raw, _ctx):
            effects.append("original")
            raw = source(s, obj)
            obj.factory["preparation"].remote.prepare_member = revoke
            return raw

        with server(obj, root, handler) as (values, _):
            rpc = caller(values)
            with pytest.raises(module.SandboxRPCError):
                rpc.run()
            assert effects == ["original"] and owner._lost
            assert obj.plan.member.control is None
            with pytest.raises(module.SandboxRPCError):
                rpc.run()
            service_f.launch.unclaimed(s)


def test_interruption_consumes_original_RPC_and_propagates_without_replay(setup, monkeypatch):
    effects = []
    with (
        original(setup) as (obj, root, owner),
        server(obj, root, lambda *_: effects.append("bad")) as (values, _),
    ):
        rpc = caller(values)

        def interrupt(*_args, **_kwargs):
            raise KeyboardInterrupt()

        monkeypatch.setattr(module.grpc, "insecure_channel", interrupt)
        with pytest.raises(KeyboardInterrupt):
            rpc.run()
        assert rpc.attempted and owner._lost and effects == []
        with pytest.raises(module.SandboxRPCError):
            rpc.run()
