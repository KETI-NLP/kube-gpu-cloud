"""Real original Go source/kernel IPC/records; central/Pod/TLS are fixtures.

Metadata routing is NOT CPU launch/factory, runc/GPU or settlement authority.
"""

import base64
import os
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import pytest
import test_runtime_cri as cri_f
import test_runtime_cri_control as c
import test_runtime_daemon_supply as supply_f
from gpu_platform_agent import runtime_daemon_enrollment as enrollment
from gpu_platform_agent import runtime_daemon_supply as supply
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.runtime_daemon_endpoint import OriginalDaemonEndpointReceipt
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
    SandboxPreparationError,
    SandboxSourceTarget,
)
from gpu_platform_agent.runtime_sandbox_source import (
    OriginalDaemonSandboxMember,
    OriginalSandboxSourcePlan,
)
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical
from runtime_member_fixture import member_fixture

target = cri_f.target
oracle = c.oracle
original_go_manager = c.original_go_manager


@pytest.fixture
def setup(target, tmp_path):
    app = cri_f.class_target(target)
    original = SandboxMemberTarget(
        app.binding,
        app.group_id,
        app.generation,
        app.rank,
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        app.pod_uid,
        app.start_before,
    )
    graph, receipt, objects, _ = member_fixture(original)
    remote = object.__new__(RuntimePermissionRemote)  # Explicit synthetic central policy.
    remote.prepare_member = lambda *_a, **_k: graph.prepared
    revoked = [False]
    mutex = threading.RLock()

    @contextmanager
    def lease(_):
        with mutex:
            yield

    def current():
        if revoked[0]:
            raise ValueError("fixture current revoked")

    preparation = OriginalSandboxMemberPreparation(
        original, remote, graph.upstream, creation_lease=lease, current=current
    )
    bundle = tmp_path / receipt["container_id"]
    bundle.mkdir(mode=0o700)
    with c.g.managed(tmp_path, container_id=receipt["container_id"], bundle=bundle) as (
        endpoint,
        process,
        _,
    ):
        with (
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as source_listener,
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as enroll_listener,
            KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator,
            KernelProcessHandle(ShimIdentity.inspect_kernel(process.pid)) as daemon,
        ):
            # Short names keep native Unix socket addresses bounded.
            import tempfile

            with tempfile.TemporaryDirectory(prefix="gp-cpusource-", dir="/tmp") as directory:
                directory = Path(directory)
                records = directory / "records"
                for path in [
                    records,
                    records / "k8s.io",
                    records / "enrollment",
                    records / "enrollment/k8s.io",
                ]:
                    path.mkdir(mode=0o700)
                for listener, name in [(source_listener, "source"), (enroll_listener, "enroll")]:
                    listener.bind(str(directory / name))
                    (directory / name).chmod(0o600)
                    listener.listen(8)
                    listener.setblocking(False)
                options = base64.b64decode(c.command(process, operation="approved")["options"])
                calls, hooks, built = [], [lambda *_: None], []

                def build(identity, original_preparation):
                    calls.append(identity)
                    hooks[0](identity, original_preparation)
                    port = OriginalDaemonEndpointReceipt(
                        "k8s.io",
                        identity,
                        str(bundle),
                        boot_id=endpoint.boot_id,
                        executable_sha256=endpoint.executable_sha256,
                        namespaces=endpoint.namespaces,
                    )
                    member = OriginalDaemonSandboxMember(
                        target=identity,
                        options=options,
                        endpoint_reader=port,
                        preparation=original_preparation,
                        creator=creator,
                    )
                    source = supply.OriginalDaemonOwner(
                        member,
                        source_listener,
                        str(directory / "source"),
                        DirectoryPin.capture(str(directory)),
                        SocketPin.capture(str(directory / "source")),
                        daemon_handle=daemon,
                    )
                    built.append(member)
                    return member, source

                plan = OriginalSandboxSourcePlan(
                    preparation,
                    build_member=build,
                    creator=creator,
                    daemon_handle=daemon,
                    source_root=str(records),
                )
                owner = enrollment.OriginalDaemonEnrollmentOwner(
                    plan,
                    enroll_listener,
                    str(directory / "enroll"),
                    DirectoryPin.capture(str(directory)),
                    SocketPin.capture(str(directory / "enroll")),
                )
                frame = dict(
                    namespace="k8s.io",
                    container_id=receipt["container_id"],
                    bundle=str(bundle),
                    address="unix://" + endpoint.socket_path,
                    version=3,
                )
                try:
                    yield dict(
                        plan=plan,
                        owner=owner,
                        receipt=receipt,
                        records=records,
                        calls=calls,
                        hooks=hooks,
                        process=process,
                        revoked=revoked,
                        objects=objects,
                        source_listener=source_listener,
                        frame=frame,
                        bundle=bundle,
                        built=built,
                    )
                finally:
                    c.command(process, operation="supply-finish")  # Fixture connection only.
                    owner.close()
                    plan.close()
                    for member in built:
                        member.close()


def begin(s):
    r = s["receipt"]
    return c.command(
        s["process"],
        operation="supply-sandbox-begin",
        root=str(s["records"]),
        namespace="k8s.io",
        pod_namespace=r["pod_namespace"],
        pod_name=r["pod_name"],
        pod_uid=r["pod_uid"],
    )


def test_original_Go_CPU_store_enrollment_Begin_and_failed_Finish_on_same_source(setup):
    s = setup
    plan = s["plan"]
    owner = s["owner"]
    declaration_sha = owner.publish()
    declaration = s["records"] / "enrollment/k8s.io" / (plan.pod_uid + ".json")
    raw, inode = declaration.read_bytes(), declaration.stat().st_ino
    assert b"container_id" not in raw and b"allocation" not in raw and not s["calls"]
    with supply_f.serving(owner):
        assert begin(s) == {"rejected": False}
    assert len(s["calls"]) == 1 and plan.member.begun
    assert type(plan.target) is SandboxSourceTarget and plan.member.source_role == "cpu-sandbox"
    assert not hasattr(plan.target, "allocation_id") and not hasattr(plan.target, "spec_sha256")
    # Real original Go stores produce the closed nine-field pause receipt.
    from gpu_platform_agent.strict_json import decode_json

    r = decode_json(plan.receipt, "fixture receipt")
    assert (
        len(r) == 9 and r["kind"] == "sandbox" and r["container_id"] == s["receipt"]["container_id"]
    )
    assert plan.member.membership.receipt == plan.receipt
    record = s["records"] / "k8s.io" / (plan.target.container_id + ".json")
    before = record.read_bytes(), record.stat().st_ino
    assert c.command(s["process"], operation="supply-finish") == {"rejected": False}
    assert plan.member.finished and plan.member.owner is plan.member.control is None
    assert owner.publish() == declaration_sha and (
        declaration.read_bytes(),
        declaration.stat().st_ino,
    ) == (raw, inode)
    assert (record.read_bytes(), record.stat().st_ino) == before


def test_original_CPU_publish_does_not_ACK_unassembled_first_factory(setup):
    s = setup
    s["owner"].publish()
    with supply_f.serving(s["owner"]):
        assert begin(s) == {"rejected": False}
    member = s["plan"].member
    assert c.command(s["process"], operation="supply-publish") == {"rejected": True}
    assert member.attempted and member.endpoint_reader.attempted
    assert member.approved is not None and member.owner is member.control is member.original is None
    assert c.command(s["process"], operation="supply-publish") == {"rejected": True}
    assert (
        not (s["bundle"] / "initial-custody.json").exists()
        and not (s["bundle"] / "init.pid").exists()
    )


@pytest.mark.parametrize(
    "field",
    [
        "kind",
        "runtime",
        "pod_uid",
        "pod_namespace",
        "container_id",
        "sandbox_id",
        "container_name",
        "extra",
    ],
)
def test_CPU_closed_receipt_cannot_adopt_GPU_or_alternate_store_identity(setup, field):
    s = setup
    r = dict(s["receipt"])
    r[field] = "container" if field == "kind" else "invalid"
    with pytest.raises(enrollment.EnrollmentError):
        s["plan"].install(r)
    assert not s["calls"] and not s["plan"].attempted


def test_CPU_32_enrollment_replays_keep_one_builder_record_and_original_inode(setup):
    s = setup
    plan = s["plan"]
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _: plan.install(dict(s["receipt"])), range(32)))
    assert len(s["calls"]) == 1 and all(result == results[0] for result in results)
    path = s["records"] / "k8s.io" / (plan.target.container_id + ".json")
    before = path.read_bytes(), path.stat().st_ino
    assert plan.install(dict(s["receipt"])) == results[0]
    assert (path.read_bytes(), path.stat().st_ino) == before
    r = dict(s["receipt"], container_id="f" * 64)
    with pytest.raises(enrollment.EnrollmentError):
        plan.install(r)
    assert len(s["calls"]) == 1 and (path.read_bytes(), path.stat().st_ino) == before


@pytest.mark.parametrize("failed", ["builder", "graph", "current", "source-publish"])
def test_CPU_failed_enrollment_consumes_same_attempt_without_new_builder(
    setup, monkeypatch, failed
):
    s = setup
    plan = s["plan"]
    if failed == "builder":
        s["hooks"][0] = lambda *_: (_ for _ in ()).throw(ValueError("fixture"))
    elif failed == "graph":
        s["objects"]["/api/v1/namespaces/" + plan.binding.namespace.name + "/pods/original-pod"][
            "metadata"
        ]["uid"] = "99999999-9999-4999-8999-999999999999"
    elif failed == "current":
        s["hooks"][0] = lambda *_: s["revoked"].__setitem__(0, True)
    else:
        monkeypatch.setattr(
            supply.OriginalDaemonOwner,
            "publish",
            lambda *_a, **_k: (_ for _ in ()).throw(ValueError("fixture durable publication loss")),
        )
    with pytest.raises(enrollment.EnrollmentError):
        plan.install(s["receipt"])
    assert plan.attempted
    calls = len(s["calls"])
    with pytest.raises(enrollment.EnrollmentError):
        plan.install(s["receipt"])
    assert len(s["calls"]) == calls and plan.receipt == canonical(s["receipt"])


def test_CPU_new_plan_cannot_adopt_consumed_original_preparation(setup):
    s = setup
    plan = s["plan"]
    plan.install(s["receipt"])
    with pytest.raises(enrollment.EnrollmentError):
        OriginalSandboxSourcePlan(
            plan.preparation,
            build_member=plan.builder,
            creator=plan.creator,
            daemon_handle=plan.daemon_handle,
            source_root=plan.source_root,
        )


def test_CPU_member_revocation_denies_Begin_but_failed_Finish_drains_consumed_metadata(setup):
    s = setup
    plan = s["plan"]
    plan.install(s["receipt"])
    member = plan.member
    member.begin(s["receipt"])
    s["revoked"][0] = True
    with pytest.raises(SandboxPreparationError):
        member.current()
    member.finish(True)
    assert member.begun and member.finished and member.owner is None
    with pytest.raises(supply.DaemonSupplyError):
        member.finish(False)


@pytest.mark.parametrize("field", ["builder", "lease", "source-root", "creator", "role"])
def test_CPU_mutated_installer_ports_reject_before_metadata_or_native_effect(setup, field):
    s = setup
    plan = s["plan"]
    if field == "role":
        plan.install(s["receipt"])
        plan.member.source_role = "gpu-application"
        with pytest.raises(supply.DaemonSupplyError):
            plan.member.current()
    else:
        if field == "builder":
            plan.builder = lambda *_: None
        elif field == "lease":
            plan.creation_lease = lambda _: None
        elif field == "source-root":
            plan.source_root = "/tmp/alternate-original-source"
        else:
            plan.creator = plan.daemon_handle
        with pytest.raises(enrollment.EnrollmentError):
            plan.install(s["receipt"])
        assert not s["calls"] and not plan.attempted


@pytest.mark.parametrize("phase", ["enrollment", "begin"])
def test_CPU_original_ACK_loss_reuses_only_retained_member_and_record(setup, monkeypatch, phase):
    s = setup
    s["owner"].publish()
    module = enrollment if phase == "enrollment" else supply
    original_send = module.send

    def lost(*_args, **_kwargs):
        raise OSError("fixture ACK loss")

    monkeypatch.setattr(module, "send", lost)
    with supply_f.serving(s["owner"]):
        assert begin(s) == {"rejected": True}
    plan = s["plan"]
    assert plan.attempted and len(s["calls"]) == 1
    record = s["records"] / "k8s.io" / (plan.target.container_id + ".json")
    before = record.read_bytes(), record.stat().st_ino
    monkeypatch.setattr(module, "send", original_send)
    assert begin(s) == {"rejected": phase == "begin"}
    assert len(s["calls"]) == 1 and plan.member.begun
    assert (record.read_bytes(), record.stat().st_ino) == before
    assert plan.member.owner is plan.member.control is None


def test_CPU_same_listener_worker_restart_preserves_consumed_Begin_and_record(setup):
    s = setup
    s["owner"].publish()
    with supply_f.serving(s["owner"]):
        assert begin(s) == {"rejected": False}
    assert c.command(s["process"], operation="supply-finish") == {"rejected": False}
    plan = s["plan"]
    original = plan.source
    record = s["records"] / "k8s.io" / (plan.target.container_id + ".json")
    before = record.read_bytes(), record.stat().st_ino
    plan.stop.set()
    plan.thread.join(timeout=10)
    assert not plan.thread.is_alive()
    original.close()
    source = supply.OriginalDaemonOwner(
        plan.member,
        s["source_listener"],
        original.path,
        original.parent_pin,
        original.socket_pin,
        daemon_handle=plan.daemon_handle,
    )
    try:
        source.publish(root=str(s["records"]))
        with supply_f.serving(source):
            assert begin(s) == {"rejected": True}
        assert len(s["calls"]) == 1 and plan.member.begun and plan.member.finished
        assert (record.read_bytes(), record.stat().st_ino) == before
    finally:
        source.close()  # Duplicate only; original listener and raw remain.
    assert s["source_listener"].fileno() >= 0
