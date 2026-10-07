"""Actual Go/kernel rendezvous; central/Pod/current/GPU and mount are fixtures."""

import base64
import os
import socket
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_cri_control as c
import test_runtime_cri_first_create as first_f
import test_runtime_cri_mount_inputs as mount_f
import test_runtime_daemon_supply as supply_f
from gpu_platform_agent import runtime_daemon_enrollment as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin, send
from gpu_platform_agent.runtime_daemon_supply import OriginalDaemonMember, OriginalDaemonOwner
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical, runtime_allocation
from runtime_member_fixture import member_fixture

elf = mount_f.elf
native_setup = mount_f.native_setup
native_os = mount_f.native_os
head = mount_f.head
handler_setup = mount_f.handler_setup
gpu_setup = mount_f.gpu_setup
image_native = mount_f.image_native
inputs = mount_f.inputs
incoming = mount_f.incoming
genesis = mount_f.genesis
planned = mount_f.planned
oracle = c.oracle
original_go_manager = c.original_go_manager


@pytest.fixture
def target(tmp_path):
    # This plan pins the actual transport daemon/node boot. Other native/central
    # policy remains explicitly fixture, NOT installed positive authority.
    return replace(
        mount_f.target.__wrapped__(tmp_path),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )


@contextmanager
def enrollment_setup(
    planned, *, self_peer=False, fresh_origin=False, coordinated=False, gpu_host=None
):
    genesis, _, _, _, _, _, args = planned
    with tempfile.TemporaryDirectory(prefix="gp-enroll-", dir="/tmp") as directory:
        with c.installed(genesis) as (unused, launch_listener, launch_path, receipt):
            launch_listener.setblocking(False)
            with (
                socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as source_listener,
                socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as enrollment_listener,
                KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator,
                KernelProcessHandle(
                    ShimIdentity.inspect_kernel(os.getpid() if self_peer else genesis[4].pid)
                ) as daemon,
            ):
                records = Path(directory) / "records"
                records.mkdir(mode=0o700)
                (records / "k8s.io").mkdir(mode=0o700)
                (records / "enrollment").mkdir(mode=0o700)
                (records / "enrollment/k8s.io").mkdir(mode=0o700)
                launch_records = Path(directory) / "launch-records"
                launch_records.mkdir(mode=0o700)
                (launch_records / "k8s.io").mkdir(mode=0o700)
                source_path, enrollment_path = directory + "/source", directory + "/enroll"
                for listener, path in (
                    (source_listener, source_path),
                    (enrollment_listener, enrollment_path),
                ):
                    listener.bind(path)
                    os.chmod(path, 0o600)
                    listener.listen(8)
                    listener.setblocking(False)
                original = c.command(genesis[4], operation="approved")
                calls, hooks, built = [], [lambda *_: None], []
                factory, handoff, coordinator = genesis[2], genesis[1], None

                template = {
                    k: v for k, v in genesis[1]["allocation"].items() if k != "container_id"
                }
                runtime = policy = service = None
                if coordinated or gpu_host is not None:
                    from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator

                    coordinator = OriginalDaemonCreator(creator, daemon, genesis[0].scope)
                    lease = coordinator.application_plan(
                        genesis[0].binding, template, genesis[0].start_before
                    )
                    factory = dict(factory, creation_lease=lease)
                    handoff = dict(handoff, creation_lease=lease)

                if gpu_host is not None:
                    from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
                    from gpu_platform_agent.runtime_gpu_host_admission import (
                        OriginalGPUHostAdmission,
                    )
                    from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller
                    from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

                    # TEST host/PID1/S1 projection only. Transport, original
                    # store receipt, creator/daemon handles and member are real.
                    host = object.__new__(OriginalGPUHostInstaller)
                    host.bootstrap = host.bootstrap_pin = None  # Explicit legacy TEST host.
                    host._current = lambda: None
                    host.plan = SimpleNamespace(scope=coordinator.scope, sha256="d" * 64)
                    host.journal = object()
                    host.groups = {
                        "parent": SimpleNamespace(inspect=lambda: SimpleNamespace(inode=777))
                    }
                    runtime = OriginalGPUHostRuntime(host)
                    runtime.owner = runtime.owner_pin = coordinator

                    def admission():
                        runtime._local()
                        assert gpu_host["live"]  # TEST host gate, NOT native current authority.

                    runtime._admission = admission
                    runtime.admission = OriginalGPUHostAdmission(runtime)
                    coordinator.bind_host_admission(runtime.admission)
                    policy = DeviceBoundaryPolicy((195,), 2, 777)
                    handoff = dict(handoff, gpu_managed=True)
                    from gpu_platform_agent.runtime_gpu_host_inputs import (
                        OriginalGPUHostNativeInputs,
                    )
                    from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy

                    # Declaration only: actual native materialization still
                    # requires independently installed UID0/controller/OS.
                    init = replace(
                        coordinator.creator_identity,
                        pid=1,
                        parent_pid=0,
                        uid=0,
                        gid=0,
                        executable_sha256="a" * 64,
                        cgroup="/init.scope",
                    )
                    manager = PrivateManagerPolicy(init, "a" * 64, "/TEST/libsystemd.so", "b" * 64)
                    host.manager = SimpleNamespace(policy=manager)
                    factory.pop("os_reader")
                    native_inputs = OriginalGPUHostNativeInputs(
                        runtime,
                        lease,
                        binary=factory["binary"],
                        binary_sha256=factory["binary_sha256"],
                        root=factory["runtime_root"],
                        root_pin=factory["root_pin"],
                        manager=manager,
                    )

                def build(target, allocation, **host_inputs):
                    calls.append((target, allocation))
                    hooks[0](target, allocation)
                    assert target == genesis[0] and allocation == genesis[1]["allocation"]
                    member_factory = factory
                    if gpu_host is not None:
                        assert host_inputs == dict(
                            creation_lease=lease,
                            gpu_host_runtime=runtime,
                            gpu_kernel_policy=policy,
                            gpu_native_inputs=native_inputs,
                        )
                        member_factory = dict(factory, **host_inputs)
                        if gpu_host.get("omit"):
                            member_factory.pop(gpu_host["omit"])
                        if gpu_host.get("clone_policy"):
                            member_factory["gpu_kernel_policy"] = replace(policy)
                    else:
                        assert not host_inputs
                    endpoint = genesis[3].endpoint
                    member = OriginalDaemonMember(
                        "k8s.io",
                        target=target,
                        options=base64.b64decode(original["options"]),
                        endpoint_reader=supply_f.module.OriginalDaemonEndpointReceipt(
                            "k8s.io",
                            target,
                            endpoint.bundle,
                            boot_id=endpoint.boot_id,
                            executable_sha256=endpoint.executable_sha256,
                            namespaces=endpoint.namespaces,
                        ),
                        membership=member_fixture(target)[0],
                        handoff=handoff,
                        factory=member_factory,
                        runtime_environment=args["runtime_environment"],
                        archive=args["archive"],
                        caller_executable_sha256=unused.caller_sha,
                        argv_prefix=unused.argv_prefix,
                        native_listener=unused.listener,
                        native_path=unused.path,
                        native_parent_pin=unused.parent_pin,
                        native_socket_pin=unused.socket_pin,
                        launch_listener=launch_listener,
                        launch_path=launch_path,
                        launch_parent_pin=DirectoryPin.capture(str(Path(launch_path).parent)),
                        launch_socket_pin=SocketPin.capture(launch_path),
                        launch_root=str(launch_records),
                        creator=creator,
                        group_origin=None if fresh_origin else genesis[3],
                    )
                    owner = OriginalDaemonOwner(
                        member,
                        source_listener,
                        source_path,
                        DirectoryPin.capture(directory),
                        SocketPin.capture(source_path),
                        daemon_handle=daemon,
                    )
                    built.append(member)
                    if gpu_host is not None and gpu_host.get("stop_after_build"):
                        gpu_host["live"] = False
                    return member, owner

                plan_inputs = dict(
                    build_member=build,
                    creation_lease=factory["creation_lease"],
                    source_root=str(records),
                )
                if runtime is None:
                    plan = module.OriginalDaemonMemberPlan(
                        genesis[0].binding,
                        template,
                        genesis[0].start_before,
                        creator=creator,
                        daemon_handle=daemon,
                        **plan_inputs,
                    )
                else:
                    plan_inputs["native_inputs"] = native_inputs
                    if gpu_host.get("assembly_inputs") is not None:
                        graph = member_fixture(genesis[0])[0]
                        member_inputs = dict(
                            factory=factory,
                            handoff={
                                k: v
                                for k, v in handoff.items()
                                if k not in {"directory", "directory_pin", "allocation"}
                            },
                            upstream=graph.upstream,
                            options=base64.b64decode(original["options"]),
                            runtime_environment=args["runtime_environment"],
                            archive=args["archive"],
                            bundle_root=str(Path(handoff["directory"]).parent),
                            bundle_root_pin=DirectoryPin.capture(
                                str(Path(handoff["directory"]).parent)
                            ),
                            shim_executable_sha256=genesis[3].endpoint.executable_sha256,
                            shim_namespaces=genesis[3].endpoint.namespaces,
                            caller_executable_sha256=unused.caller_sha,
                            argv_prefix=unused.argv_prefix,
                            native_port=(
                                unused.listener,
                                unused.path,
                                unused.parent_pin,
                                unused.socket_pin,
                            ),
                            launch_port=(
                                launch_listener,
                                launch_path,
                                DirectoryPin.capture(str(Path(launch_path).parent)),
                                SocketPin.capture(launch_path),
                            ),
                            source_port=(
                                source_listener,
                                source_path,
                                DirectoryPin.capture(directory),
                                SocketPin.capture(source_path),
                            ),
                            launch_root=str(launch_records),
                            launch_root_pin=DirectoryPin.capture(str(launch_records)),
                            group_origin=None if fresh_origin else genesis[3],
                        )
                        gpu_host["assembly_inputs"](member_inputs, graph.prepared.record())
                        del plan_inputs["build_member"]
                        plan_inputs["member_inputs"] = member_inputs
                    if gpu_host.get("member_service"):
                        from gpu_platform_agent.runtime_sandbox_service import SandboxServiceLayout

                        service_ports = Path(directory) / "service"
                        service_ports.mkdir(mode=0o700)
                        layout = SandboxServiceLayout(
                            str(service_ports),
                            DirectoryPin.capture(str(service_ports)),
                            str(records),
                            DirectoryPin.capture(str(records)),
                            str(launch_records),
                            DirectoryPin.capture(str(launch_records)),
                            member_inputs["bundle_root"],
                            member_inputs["bundle_root_pin"],
                        )
                        service_inputs = {
                            k: v
                            for k, v in member_inputs.items()
                            if k
                            not in {
                                "native_port",
                                "launch_port",
                                "source_port",
                                "launch_root",
                                "launch_root_pin",
                                "bundle_root",
                                "bundle_root_pin",
                            }
                        }
                        service = runtime.member_service(
                            genesis[0].binding,
                            template,
                            genesis[0].start_before,
                            creation_lease=lease,
                            policy=policy,
                            native_inputs=native_inputs,
                            member_inputs=service_inputs,
                            layout=layout,
                        )
                        gpu_host["original_service"] = service
                        if not gpu_host.get("service_defer"):
                            service.install()
                        plan = service.plan
                    else:
                        plan = runtime.member_plan(
                            genesis[0].binding,
                            template,
                            genesis[0].start_before,
                            policy=policy,
                            **plan_inputs,
                        )
                owner = (
                    service.owner
                    if service is not None
                    else module.OriginalDaemonEnrollmentOwner(
                        plan,
                        enrollment_listener,
                        enrollment_path,
                        DirectoryPin.capture(directory),
                        SocketPin.capture(enrollment_path),
                    )
                )
                try:
                    yield plan, owner, records, launch_records, calls, hooks, receipt
                finally:
                    # Always finish the exact TEST Task RPC before owner drain,
                    # including assertion failure. Never timeout/cancel effects.
                    supply_f.command(genesis, "finish")
                    supply_f.command(genesis, "supply-finish")  # original fixture connection only
                    if service is not None:
                        service.stop_worker()  # Drain even after a primary TEST assertion.
                    if owner is not None:
                        owner.close()
                    if plan is not None:
                        plan.close()
                    if service is not None:
                        service.close()
                    if gpu_host is not None and gpu_host.get("assembly_inputs") is not None:
                        assembly = service.assembly if service is not None else plan.builder.builder
                        if assembly is not None and assembly.member is not None:
                            assembly.member.close()  # Partial original metadata only, no native cancel.
                    if coordinator is not None:
                        coordinator.close()
                    for member in built:
                        if (
                            member.control is not None
                            and member.control.first is not None
                            and member.control.first.node is not None
                        ):
                            member.control.first.node.handler.authority.close()


def test_enrollment_reply_waits_for_original_source_initial_validation(planned, monkeypatch):
    with enrollment_setup(planned) as (plan, owner, records, _, calls, _, _):
        entered, continue_, premature = threading.Event(), threading.Event(), threading.Event()
        accept, install = OriginalDaemonOwner._accept_current, plan.install

        def paused(self):
            if self is plan.source and self.running.locked() and not entered.is_set():
                entered.set()
                assert continue_.wait(10)
            return accept(self)

        def observe(receipt):
            result = install(receipt)
            if not plan.source.accept_ready.is_set():
                premature.set()
            return result

        monkeypatch.setattr(OriginalDaemonOwner, "_accept_current", paused)
        monkeypatch.setattr(plan, "install", observe)
        owner.publish()
        with supply_f.serving(owner), ThreadPoolExecutor(max_workers=1) as pool:
            request = pool.submit(begin, planned, records)
            try:
                assert entered.wait(5)
                assert plan.source.running.locked() and not plan.source.accept_ready.is_set()
                assert not premature.wait(0.5) and not request.done()
            finally:
                continue_.set()
                assert request.result(timeout=15) == {"rejected": False}
                assert supply_f.command(planned[0], "supply-finish") == {"rejected": False}
            assert plan.source.accept_ready.is_set() and len(calls) == 1
            assert plan.member.control is None and not premature.is_set()


def begin(planned, records):
    return supply_f.command(planned[0], "supply-begin", root=str(records), namespace="k8s.io")


@pytest.mark.parametrize("fresh_origin", [False, True])
def test_unknown_CID_rendezvous_builds_same_original_member_before_bundle_and_first_factory(
    planned,
    fresh_origin,
):
    genesis, _, root, *_ = planned
    with enrollment_setup(planned, fresh_origin=fresh_origin) as (
        plan,
        owner,
        records,
        launch_records,
        calls,
        _,
        receipt,
    ):
        declaration_sha = owner.publish()
        declaration = records / "enrollment/k8s.io" / (plan.pod_uid + ".json")
        raw, inode = declaration.read_bytes(), declaration.stat().st_ino
        assert b'"container_id"' not in raw and b'"bundle"' not in raw
        assert not calls and plan.member is plan.target is None and not root.exists()
        assert "container_id" not in module.decode_json(plan.allocation_json, "plan")
        with supply_f.serving(owner):
            assert begin(planned, records) == {"rejected": False}
        assert len(calls) == 1 and calls[0][0].container_id == genesis[0].container_id
        assert plan.member.begun and plan.member.membership.receipt == plan.receipt
        source_record = records / "k8s.io" / (genesis[0].container_id + ".json")
        assert source_record.exists() and not root.exists()
        assert supply_f.command(genesis, "supply-publish") == {"rejected": False}
        assert (plan.member.group_origin is None) is fresh_origin
        assert plan.member.original.identity == genesis[3].identity
        if fresh_origin:
            assert plan.member.original is not genesis[3]  # independently pinned fresh endpoint
        assert supply_f.command(genesis, "supply-finish") == {"rejected": False}
        assert not plan.member.owner.closed
        mount_f.mount(planned)  # TEST tree rename, never actual mount/GPU acceptance
        supply_f.command(genesis, "installed-control", root=str(launch_records), namespace="k8s.io")
        c.state(genesis[4], "prepared")
        c.dispatch(genesis, receipt)
        until = time.monotonic() + 60  # TEST observation only; never cancel native work.
        while plan.member.control.owner.completed < 1:
            assert time.monotonic() < until
            plan.stop.wait(0.005)
        assert plan.member.control.first.node is not None
        assert plan.member.control.first.node.handler.authority.journal.state()["sequence"] == 0
        supply_f.command(genesis, "finish")
        c.state(genesis[4], "finished-denied")
        assert owner.publish() == declaration_sha
        assert (declaration.read_bytes(), declaration.stat().st_ino) == (raw, inode)


@pytest.mark.parametrize(
    "bad",
    [
        "missing-declaration",
        "stale-CID-record",
        "central-revoked",
        "builder-failed",
        "source-record-ACK",
        "ACK-loss",
    ],
)
def test_rendezvous_failure_never_fresh_builds_or_infers_native_effect(planned, bad, monkeypatch):
    genesis = planned[0]
    with enrollment_setup(planned) as (plan, owner, records, _, calls, hooks, _):
        if bad != "missing-declaration":
            owner.publish()
        if bad == "stale-CID-record":
            (records / "k8s.io" / (genesis[0].container_id + ".json")).write_bytes(
                b"retained-invalid-record"
            )
        elif bad == "central-revoked":
            planned[5][0] = replace(planned[5][0], permission_current=False)
        elif bad == "builder-failed":
            hooks[0] = lambda *_: (_ for _ in ()).throw(ValueError("private builder credential"))
        elif bad in {"source-record-ACK", "ACK-loss"}:
            original = module.send

            def fail(channel, reply, limit):
                if bad == "ACK-loss":
                    raise OSError("private reply lost")
                original(channel, reply | {"source_record_sha256": "0" * 64}, limit)

            monkeypatch.setattr(module, "send", fail)
        with supply_f.serving(owner):
            assert begin(planned, records) == {"rejected": True}
        first_f.unclaimed(genesis)
        assert not planned[2].exists()
        if bad in {"missing-declaration", "stale-CID-record"}:
            assert not calls and not plan.attempted
        else:
            assert len(calls) == 1 and plan.attempted
            if bad in {"source-record-ACK", "ACK-loss"}:
                assert plan.member is not None and not plan.member.begun
                saved = (records / "k8s.io" / (genesis[0].container_id + ".json")).read_bytes()
                # Complete metadata was published: normal Begin uses that SAME
                # member, not a new builder or fallback after a stale record.
                assert begin(planned, records) == {"rejected": False}
                assert len(calls) == 1 and plan.member.begun
                assert (
                    records / "k8s.io" / (genesis[0].container_id + ".json")
                ).read_bytes() == saved
            else:
                receipt = member_fixture(genesis[0])[1]
                with pytest.raises(module.EnrollmentError):
                    plan.install(receipt)
                assert len(calls) == 1


def test_same_plan_32_metadata_replays_one_builder_CAS_and_cannot_replace_CID_or_store(planned):
    with enrollment_setup(planned) as (plan, _, records, _, calls, _, _):
        receipt = member_fixture(planned[0][0])[1]
        with ThreadPoolExecutor(max_workers=8) as pool:
            replies = list(pool.map(lambda _: plan.install(receipt), range(32)))
        assert len(calls) == 1 and all(reply == replies[0] for reply in replies)
        path = records / "k8s.io" / (receipt["container_id"] + ".json")
        before = path.read_bytes(), path.stat().st_ino
        for key, value in ("container_id", "f" * 64), ("container_record_sha256", "e" * 64):
            with pytest.raises(module.EnrollmentError):
                plan.install(receipt | {key: value})
        assert (path.read_bytes(), path.stat().st_ino) == before and len(calls) == 1
        first_f.unclaimed(planned[0])


@pytest.mark.parametrize(
    "bad",
    [
        "profile",
        "namespace",
        "operation",
        "CID",
        "pod",
        "kind",
        "extra",
        "missing",
        "rights",
        "builder-policy",
    ],
)
def test_closed_authenticated_enrollment_does_not_accept_client_selected_policy(planned, bad):
    with enrollment_setup(planned, self_peer=True) as (plan, owner, records, _, calls, _, _):
        owner.publish()
        receipt = member_fixture(planned[0][0])[1]
        query = {
            "profile": module.PROFILE,
            "operation": "enroll",
            "namespace": "k8s.io",
            "container_id": receipt["container_id"],
            "original_container": receipt,
        }
        if bad == "profile":
            query["profile"] = "unknown"
        elif bad == "namespace":
            query["namespace"] = "foreign"
        elif bad == "operation":
            query["operation"] = "create"
        elif bad == "CID":
            query["container_id"] = "f" * 64
        elif bad == "pod":
            receipt["pod_uid"] = "22222222-2222-4222-8222-222222222222"
        elif bad == "kind":
            receipt["kind"] = "sandbox"
        elif bad == "extra":
            query["allocation_verified"] = True
        elif bad == "missing":
            receipt.pop("sandbox_record_sha256")
        elif bad == "builder-policy":
            plan.builder = lambda *_: True
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.connect(owner.path)
            accepted, _ = owner.channel.accept()
            with accepted:
                if bad == "rights":
                    with open("/dev/null", "rb") as fp:
                        socket.send_fds(client, [canonical(query)], [fp.fileno()])
                else:
                    send(client, query, module.LIMIT)
                with pytest.raises(module.EnrollmentError):
                    owner.handle(accepted)
        assert not calls and not plan.attempted
        assert not list((records / "k8s.io").iterdir())
        first_f.unclaimed(planned[0])


@pytest.mark.parametrize(
    "bad", ["extra", "CID", "rank-bool", "gpu-bool", "devices", "generation", "UUID"]
)
def test_preCID_plan_is_closed_and_not_a_signed_allocation_or_fake_CID(planned, bad):
    value = {k: v for k, v in planned[0][1]["allocation"].items() if k != "container_id"}
    if bad == "extra":
        value["allocation_verified"] = True
    elif bad == "CID":
        value["container_id"] = "a" * 64
    elif bad == "rank-bool":
        value["rank"] = False
    elif bad == "gpu-bool":
        value["gpu"] = True
    elif bad == "devices":
        value["device_uuids"] = []
    elif bad == "generation":
        value["generation"] = 0
    else:
        value["boot_id"] = "not-a-uuid"
    with pytest.raises(ValueError):
        runtime_allocation.intent_plan(value)


def test_pre_enrollment_receipt_cannot_be_changed_at_normal_Begin(planned):
    with enrollment_setup(planned) as (plan, _, _, _, _, _, _):
        receipt = member_fixture(planned[0][0])[1]
        plan.install(receipt)
        original = plan.member.membership.receipt
        with pytest.raises(supply_f.module.DaemonSupplyError):
            plan.member.begin(receipt | {"sandbox_record_sha256": "f" * 64})
        assert not plan.member.begun and plan.member.membership.receipt == original
        plan.member.begin(receipt)
        plan.member.finish(True)  # metadata only; no launch was prepared
        first_f.unclaimed(planned[0])


def test_builder_cannot_replace_strict_allocation_with_bool_equal_integer(planned):
    with enrollment_setup(planned) as (plan, _, records, _, calls, _, _):
        original = plan.builder

        def malformed(target, intent):
            member, source = original(target, intent)
            member.handoff = member.handoff | {
                "allocation": member.handoff["allocation"] | {"rank": False}
            }
            return member, source

        plan.builder = malformed
        plan.policy = plan._policy()  # independent installer policy, NOT an RPC mutation
        receipt = member_fixture(planned[0][0])[1]
        with pytest.raises(module.EnrollmentError):
            plan.install(receipt)
        assert plan.attempted and len(calls) == 1
        assert not list((records / "k8s.io").iterdir())
        first_f.unclaimed(planned[0])


def test_enrollment_owner_restart_retains_same_plan_record_and_single_builder(planned):
    with enrollment_setup(planned) as (plan, owner, records, _, calls, _, _):
        owner.publish()
        receipt = member_fixture(planned[0][0])[1]
        reply = plan.install(receipt)
        declaration = records / "enrollment/k8s.io" / (plan.pod_uid + ".json")
        original = declaration.read_bytes(), declaration.stat().st_ino
        listener = owner.channel.dup()  # same installation-held listener, never rebind
        owner.close()
        with listener:
            restarted = module.OriginalDaemonEnrollmentOwner(
                plan, listener, owner.path, owner.parent_pin, owner.socket_pin
            )
            try:
                restarted.publish()
                assert plan.install(receipt) == reply and len(calls) == 1
                assert (declaration.read_bytes(), declaration.stat().st_ino) == original
                assert not planned[2].exists()
                first_f.unclaimed(planned[0])
            finally:
                restarted.close()
