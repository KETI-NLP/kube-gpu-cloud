"""Real Go/Python/pinned kernel IPC; original creator/current/mount/GPU fixtures."""

import base64
import json
import os
import socket
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import FrozenInstanceError, asdict, replace
from pathlib import Path

import pytest
import test_runtime_cri_control as c
import test_runtime_cri_first_create as first_f
import test_runtime_cri_launch_owner as owner_f
import test_runtime_cri_mount_inputs as mount_f
from gpu_platform_agent import runtime_daemon_supply as module
from gpu_platform_agent.runtime_cri_owner import CRIOwnerError
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin, send
from gpu_platform_agent.scoped_runc import DirectoryPin
from runtime_member_fixture import member_fixture

target = mount_f.target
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


@contextmanager
def supply_setup(planned, *, self_peer=False):
    genesis, _, _, _, _, _, args = planned
    with tempfile.TemporaryDirectory(prefix="gp-supply-", dir="/tmp") as directory:
        with c.installed(genesis) as (unused, launch_listener, launch_path, receipt):
            launch_listener.setblocking(False)
            with (
                socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener,
                KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator,
                KernelProcessHandle(
                    creator.inspect() if self_peer else ShimIdentity.inspect_kernel(genesis[4].pid)
                ) as daemon,
            ):
                path = directory + "/source"
                listener.bind(path)
                os.chmod(path, 0o600)
                listener.listen(8)
                listener.setblocking(False)
                source_root = Path(directory) / "source-records"
                source_root.mkdir(mode=0o700)
                launch_root = Path(directory) / "launch-records"
                launch_root.mkdir(mode=0o700)
                owner_f.namespace(source_root)
                owner_f.namespace(launch_root)
                original = c.command(genesis[4], operation="approved")
                endpoint = genesis[3].endpoint
                endpoint_reader = module.OriginalDaemonEndpointReceipt(
                    "k8s.io",
                    genesis[0],
                    endpoint.bundle,
                    boot_id=endpoint.boot_id,
                    executable_sha256=endpoint.executable_sha256,
                    namespaces=endpoint.namespaces,
                )
                member = module.OriginalDaemonMember(
                    "k8s.io",
                    target=genesis[0],
                    options=base64.b64decode(original["options"]),
                    endpoint_reader=endpoint_reader,
                    membership=member_fixture(genesis[0])[0],
                    handoff=genesis[1],
                    factory=genesis[2],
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
                    launch_root=str(launch_root),
                    creator=creator,
                    group_origin=genesis[3],
                )
                owner = module.OriginalDaemonOwner(
                    member,
                    listener,
                    path,
                    DirectoryPin.capture(directory),
                    SocketPin.capture(path),
                    daemon_handle=daemon,
                )
                try:
                    yield member, owner, listener, source_root, launch_root, receipt, original
                finally:
                    # Always end the original TEST driver's metadata lifetimes,
                    # even if an assertion precedes the normal Finish. Neither
                    # operation cancels native work or clears real reservations.
                    c.command(genesis[4], operation="finish")
                    c.command(genesis[4], operation="supply-finish")
                    owner.close()
                    member.close()
                    if (
                        member.control is not None
                        and member.control.first is not None
                        and member.control.first.node is not None
                    ):
                        member.control.first.node.handler.authority.close()


@contextmanager
def serving(owner, *, allow_rejection=False, finish=None):
    stop = threading.Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        task = pool.submit(owner.run, stop)
        try:
            until = time.monotonic() + 5
            while not owner.accept_ready.is_set():
                assert not task.done() and time.monotonic() < until
                stop.wait(0.001)
            yield task
        finally:
            if finish is not None:
                finish()  # Original test-driver deferred Finish, metadata ONLY.
            stop.set()
            try:
                task.result(timeout=15)
            except CRIOwnerError:
                assert allow_rejection


def command(genesis, operation, **kwargs):
    if operation == "supply-begin":
        _, receipt, _, _ = member_fixture(genesis[0])
        kwargs["pod_uid"] = receipt["pod_uid"]
        kwargs["pod_namespace"] = receipt["pod_namespace"]
        kwargs["pod_name"] = receipt["pod_name"]
    return c.command(genesis[4], operation=operation, **kwargs)


@pytest.mark.parametrize("delay", [0, 5.2])
def test_actual_local_source_publishes_same_owner_and_post_mount_first_factory(planned, delay):
    genesis, _, root, _, source, _, _ = planned
    with supply_setup(planned) as (member, owner, _, records, launch_records, receipt, original):
        owner.publish(root=str(records))
        record = records / "k8s.io" / (genesis[0].container_id + ".json")
        before = record.read_bytes(), record.stat().st_ino
        with serving(owner, finish=lambda: command(genesis, "supply-finish")):
            assert command(genesis, "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": False
            }
            assert member.begun and member.owner is None and not root.exists()
            assert command(genesis, "supply-publish") == {"rejected": False}
            assert member.owner.launch.approved == base64.b64decode(original["approved_create"])
            assert member.control.input_plan is member.plan and not root.exists()
            assert member.plan.membership is member.membership
            assert member.factory["creation_lease"] is genesis[2]["creation_lease"]
            assert command(genesis, "supply-publish") == {"rejected": True}
            if delay:
                # Metadata silence > initial handshake bound is NOT peer death.
                threading.Event().wait(delay)
            assert command(genesis, "supply-finish") == {"rejected": False}
            assert member.finished and not member.owner.closed
            assert command(genesis, "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": True
            }
            assert (record.read_bytes(), record.stat().st_ino) == before
        mount_f.mount(planned)  # TEST-owned rename, NOT actual mount/GPU evidence.
        command(genesis, "installed-control", root=str(launch_records), namespace="k8s.io")
        c.state(genesis[4], "prepared")
        c.dispatch(genesis, receipt)
        # Match the original TEST client's 60-second response observation cap.
        # Full kernel/current/factory checks can exceed ten seconds under load;
        # this does not extend native/control deadlines or cancel/replay work.
        until = time.monotonic() + 60
        while member.control.owner.completed < 1:
            assert time.monotonic() < until, {
                "active": member.control.owner.active,
                "rejected": member.control.owner.rejected,
                "completed": member.control.owner.completed,
                "first_started": member.control.first.started,
                "first_node": member.control.first.node is not None,
            }
            threading.Event().wait(0.005)
        assert member.control.first.node is not None and member.control.owner.rejected == 1
        assert member.control.first.node.handler.native.gpu_spec.program == member.plan.program
        assert member.control.first.node.handler.authority.journal.state()["sequence"] == 0
        command(genesis, "finish")
        c.state(genesis[4], "finished-denied")
        assert member.owner.launch.control is member.control
        assert (
            len(source.calls) == 4
        )  # fixture initial capture + actual member + materialization x2


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("stage", "TEST credential payload"),
        ("stage", True),
        ("operation", "TEST private request"),
        ("operation", False),
        ("sequence", -1),
        ("sequence", 2**63),
        ("sequence", True),
        ("sequence", 1.0),
        ("finish_received", 1),
        ("finish_received", True),
        ("elapsed_seconds", None),
        ("elapsed_seconds", True),
        ("elapsed_seconds", float("nan")),
        ("elapsed_seconds", float("inf")),
        ("stage_elapsed_seconds", -1.0),
        ("stage_elapsed_seconds", True),
        ("stage_elapsed_seconds", float("nan")),
        ("stage_elapsed_seconds", float("inf")),
        ("stage_elapsed_seconds", 2.0),
    ],
)
def test_source_failure_has_closed_bounded_diagnostic_fields(field, value):
    valid = module.SourceFailure("source-prepare", "publish", 1, False, 1.0, 0.5)
    with pytest.raises(module.DaemonSupplyError):
        module.SourceFailure(**(asdict(valid) | {field: value}))


@pytest.mark.parametrize(
    "stage", ["source-current", "source-prepare", "post-current", "source-ack", "source-finish"]
)
def test_source_diagnostic_retains_first_phase_without_private_exception_or_replay(
    planned, monkeypatch, stage
):
    secret = "TEST private credential request payload /secret-path"
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        requests = []
        original_receive = module.receive

        @contextmanager
        def receive(channel, limit):
            with original_receive(channel, limit) as packet:
                query, _fds = packet
                requests.append((query["operation"], query["sequence"]))
                yield packet  # Same original fields/FD scope, observation only.

        monkeypatch.setattr(module, "receive", receive)  # BEFORE the original accept/receive.
        with serving(owner, finish=lambda: command(planned[0], "supply-finish")):
            assert command(planned[0], "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": False
            }
            prepared = threading.Event()
            original_current, original_prepare = owner._current, member.prepare
            original_send, original_finish = module.send, member.finish

            def current():
                result = original_current()
                if stage == "source-current" or stage == "post-current" and prepared.is_set():
                    raise ValueError(secret)
                return result

            def prepare(*args):
                result = original_prepare(*args)
                prepared.set()
                if stage == "source-prepare":
                    raise OSError(secret)
                return result

            def reply(channel, value, limit):
                if stage == "source-ack" and value["state"] == "publish":
                    raise BrokenPipeError(secret)
                return original_send(channel, value, limit)

            def finish(failed):
                result = original_finish(failed)
                if stage == "source-finish":
                    raise ValueError(secret)
                return result

            monkeypatch.setattr(owner, "_current", current)
            monkeypatch.setattr(member, "prepare", prepare)
            monkeypatch.setattr(module, "send", reply)
            monkeypatch.setattr(member, "finish", finish)
            if stage == "source-finish":
                assert command(planned[0], "supply-publish") == {"rejected": False}
                assert command(planned[0], "supply-finish") == {"rejected": True}
            else:
                assert command(planned[0], "supply-publish") == {"rejected": True}
            value = owner.diagnostic()
            failure = owner.failure
            assert type(failure) is module.SourceFailure and failure.stage == stage
            expected = (
                "current"
                if stage == "source-current"
                else "finish"
                if stage == "source-finish"
                else "publish"
            )
            assert failure.operation == expected
            assert (failure.operation, failure.sequence) == requests[-1]
            assert failure.sequence > 0  # Actual Go Current exchanges advance the same cursor.
            assert failure.finish_received is (stage == "source-finish")
            assert 0 <= failure.stage_elapsed_seconds <= failure.elapsed_seconds
            assert secret not in json.dumps(value)
            assert not any(
                value[name]
                for name in (
                    "native_execution_granted",
                    "physical_release_verified",
                    "settlement_authorized",
                )
            )
            with pytest.raises(FrozenInstanceError):
                failure.stage = "changed"
            with pytest.raises(module.DaemonSupplyError):
                owner.handle(object())
            assert owner.failure is failure and owner.diagnostic() == value
            assert member.control is None or member.control.first is None
            first_f.unclaimed(planned[0])
        assert owner.diagnostic() == value  # Original worker drained, history is local only.


@pytest.mark.parametrize("prior_rejection", [False, True])
def test_original_source_success_diagnostic_is_not_native_permission(planned, prior_rejection):
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        if prior_rejection:
            with pytest.raises(module.DaemonSupplyError):
                owner.handle(object())
        value = owner.diagnostic()
        assert (value["failure"] is None) is not prior_rejection
        with serving(owner):
            assert command(planned[0], "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": False
            }
            assert command(planned[0], "supply-publish") == {"rejected": False}
            assert command(planned[0], "supply-finish") == {"rejected": False}
        assert owner.diagnostic() == value and member.control.first is None
        assert member.begun and member.attempted and member.finished
        first_f.unclaimed(planned[0])


def test_original_source_first_failure_snapshot_is_atomic_under_competing_metadata(planned):
    with supply_setup(planned) as (_, owner, _, _, _, _, _):

        def rejected(_):
            with pytest.raises(module.DaemonSupplyError):
                owner.handle(object())
            return owner.failure

        with ThreadPoolExecutor(8) as pool:
            failures = list(pool.map(rejected, range(32)))
        assert all(value is owner.failure for value in failures)
        assert owner.failure.stage == "source-binding" and owner.failure.operation == "pending"
        assert owner.failure.sequence == 0 and not owner.failure.finish_received
        first_f.unclaimed(planned[0])


@pytest.mark.parametrize("operation", ["handle", "diagnostic"])
def test_source_foreign_process_rejects_before_inherited_diagnostic_lock(
    planned, monkeypatch, operation
):
    with supply_setup(planned) as (_, owner, _, _, _, _, _):
        pid = owner.owner_pid

        class Inherited:
            def __enter__(self):
                pytest.fail("foreign TEST process entered original diagnostic lock")

        with monkeypatch.context() as m:
            m.setattr(owner, "mutex", Inherited())
            m.setattr(module.os, "getpid", lambda: pid + 1)
            with pytest.raises(module.DaemonSupplyError):
                if operation == "handle":
                    owner.handle(object())
                else:
                    owner.diagnostic()
        assert owner.failure is None
        first_f.unclaimed(planned[0])


@pytest.mark.parametrize(
    "bad",
    ["begin-reply", "publish-reply", "central-revoked", "endpoint", "factory", "program", "record"],
)
def test_source_loss_preserves_original_attempt_and_no_automatic_reenrollment(
    planned, monkeypatch, bad
):
    genesis = planned[0]
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        send_original = module.send

        def lost(channel, reply, limit):
            if reply["state"] == ("begin" if bad == "begin-reply" else "publish"):
                raise OSError("private response loss")
            return send_original(channel, reply, limit)

        if bad in {"begin-reply", "publish-reply"}:
            monkeypatch.setattr(module, "send", lost)
        with serving(
            owner,
            allow_rejection=bad in {"central-revoked", "endpoint", "factory", "program", "record"},
        ):
            result = command(genesis, "supply-begin", root=str(records), namespace="k8s.io")
            if bad == "begin-reply":
                assert result == {"rejected": True} and member.begun
            else:
                assert result == {"rejected": False}
                if bad == "central-revoked":
                    planned[5][0] = replace(planned[5][0], permission_current=False)
                elif bad == "endpoint":
                    member.endpoint_reader = lambda: None
                elif bad == "factory":
                    member.factory["clock"] = lambda: None
                elif bad == "program":
                    member.runtime_environment = {"untrusted": "changed"}
                elif bad == "record":
                    path = records / "k8s.io" / (genesis[0].container_id + ".json")
                    path.chmod(0o644)
                assert command(genesis, "supply-publish") == {"rejected": True}
                assert command(genesis, "supply-publish") == {"rejected": True}
                # Match the original TaskManager's deferred Finish on every
                # failed Prepare. It closes ONLY the owned source connection;
                # a lost ACK does not make the already consumed attempt reusable.
                command(genesis, "supply-finish")
            if bad in {"begin-reply", "publish-reply"}:
                assert command(genesis, "supply-begin", root=str(records), namespace="k8s.io") == {
                    "rejected": True
                }
            assert member.control is None or (
                not member.control.used and member.control.first is None
            )
            first_f.unclaimed(genesis)
        if bad == "publish-reply":
            assert member.owner is not None and member.attempted


@pytest.mark.parametrize(
    "bad",
    [
        "peer",
        "namespace",
        "cid",
        "profile",
        "operation",
        "sequence",
        "extra",
        "rights",
        "begin-again",
        "finish-type",
        "original-pod",
        "original-role",
        "original-missing",
    ],
)
def test_source_foreign_or_malformed_control_never_enrolls_native_authority(planned, bad):
    with supply_setup(planned, self_peer=bad != "peer") as (member, owner, listener, _, _, _, _):
        query = {
            "profile": module.PROFILE,
            "sequence": 0,
            "operation": "begin",
            "namespace": "k8s.io",
            "container_id": member.target.container_id,
            "original_container": member_fixture(member.target)[1],
        }
        if bad == "namespace":
            query["namespace"] = "foreign"
        if bad == "cid":
            query["container_id"] = "b" * 64
        if bad == "profile":
            query["profile"] = "foreign"
        if bad == "operation":
            query["operation"] = "TEST private credential request operation"
        if bad == "sequence":
            query["sequence"] = False
        if bad == "extra":
            query["allocation_current"] = True
        if bad == "original-pod":
            query["original_container"]["pod_uid"] = "22222222-2222-4222-8222-222222222222"
        if bad == "original-role":
            query["original_container"]["kind"] = "sandbox"
        if bad == "original-missing":
            query.pop("original_container")
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.settimeout(10)
            client.connect(owner.path)
            channel, _ = listener.accept()
            with (
                channel,
                ThreadPoolExecutor(max_workers=1) as pool,
                open("/dev/null", "rb") as null,
            ):
                work = pool.submit(owner.handle, channel)
                send(client, query, module.LIMIT, fds=(null.fileno(),) if bad == "rights" else ())
                if bad in {"begin-again", "finish-type"}:
                    assert client.recv(module.LIMIT)
                    query["sequence"] = 1
                    if bad == "finish-type":
                        query.pop("original_container")
                        query["operation"], query["failed"] = "finish", 0
                    send(client, query, module.LIMIT)
                with pytest.raises(module.DaemonSupplyError):
                    work.result(timeout=10)
        assert member.owner is None and member.control is None
        value = owner.diagnostic()
        assert type(owner.failure) is module.SourceFailure
        assert value["failure"]["stage"] in module.FAILURE_STAGES
        assert "TEST private credential" not in json.dumps(value)
        assert set(value) == {
            "profile",
            "failure",
            "native_execution_granted",
            "physical_release_verified",
            "settlement_authorized",
        }
        assert not any(
            value[name]
            for name in (
                "native_execution_granted",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
        if bad == "operation":
            assert owner.failure.operation == "pending"
        first_f.unclaimed(planned[0])


def test_finish_after_revocation_drains_metadata_not_launch_owner_or_credit(planned):
    with supply_setup(planned, self_peer=True) as (member, owner, listener, _, _, _, _):
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.settimeout(10)
            client.connect(owner.path)
            channel, _ = listener.accept()
            with channel, ThreadPoolExecutor(max_workers=1) as pool:
                work = pool.submit(owner.handle, channel)
                query = {
                    "profile": module.PROFILE,
                    "sequence": 0,
                    "operation": "begin",
                    "namespace": "k8s.io",
                    "container_id": member.target.container_id,
                    "original_container": member_fixture(member.target)[1],
                }
                send(client, query, module.LIMIT)
                assert client.recv(module.LIMIT)
                planned[5][0] = replace(planned[5][0], permission_current=False)
                query |= {"sequence": 1, "operation": "finish", "failed": True}
                query.pop("original_container")
                send(client, query, module.LIMIT)
                assert client.recv(module.LIMIT)
                work.result(timeout=10)
        assert member.finished and member.begun and member.owner is None
        first_f.unclaimed(planned[0])


def test_source_record_32_cas_and_same_retained_member_after_owner_restart(planned):
    with supply_setup(planned) as (member, owner, listener, records, _, _, _):
        with ThreadPoolExecutor(max_workers=8) as pool:
            hashes = list(pool.map(lambda _: owner.publish(root=str(records)), range(32)))
        path = records / "k8s.io" / (member.target.container_id + ".json")
        before = path.read_bytes(), path.stat().st_ino
        assert len(set(hashes)) == 1
        member.begin(member_fixture(member.target)[1])
        owner.close()  # SAME original member/held source identity, not full daemon crash.
        restored = module.OriginalDaemonOwner(
            member,
            listener,
            owner.path,
            owner.parent_pin,
            owner.socket_pin,
            daemon_handle=owner.daemon_handle,
        )
        try:
            assert restored.publish(root=str(records)) == hashes[0]
            assert (path.read_bytes(), path.stat().st_ino) == before
            with pytest.raises(module.DaemonSupplyError):
                member.begin(member_fixture(member.target)[1])
            assert member.begun and not member.attempted and member.owner is None
            first_f.unclaimed(planned[0])
        finally:
            restored.close()


def test_source_member_32_competing_begins_never_reenroll(planned):
    with supply_setup(planned) as (member, _, _, _, _, _, _):

        def begin(_):
            try:
                member.begin(member_fixture(member.target)[1])
                return True
            except module.DaemonSupplyError:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            assert sum(pool.map(begin, range(32))) == 1
        assert member.begun and not member.attempted and member.owner is None
        first_f.unclaimed(planned[0])


def test_finish_ack_loss_retains_same_published_owner_and_original_history(planned, monkeypatch):
    genesis = planned[0]
    with supply_setup(planned) as (member, owner, _, records, launch_records, _, _):
        owner.publish(root=str(records))
        with serving(owner):
            assert command(genesis, "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": False
            }
            assert command(genesis, "supply-publish") == {"rejected": False}
            path = launch_records / "k8s.io" / (member.target.container_id + ".json")
            before = path.read_bytes(), path.stat().st_ino
            send_original = module.send

            def lost(channel, value, limit):
                if value["state"] == "finish":
                    raise OSError("private ACK loss")
                return send_original(channel, value, limit)

            monkeypatch.setattr(module, "send", lost)
            assert command(genesis, "supply-finish") == {"rejected": True}
            assert command(genesis, "supply-finish") == {"rejected": True}
            assert member.finished and not member.owner.closed and not member.control.used
            assert (path.read_bytes(), path.stat().st_ino) == before
            first_f.unclaimed(genesis)


def test_current_cannot_observe_half_prepared_owner_before_service_activation(planned, monkeypatch):
    genesis = planned[0]
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        published, continue_, checking = threading.Event(), threading.Event(), threading.Event()
        publish = module.OriginalLaunchOwner.publish

        def paused(self, *args, **kwargs):
            value = publish(self, *args, **kwargs)
            published.set()
            assert continue_.wait(10)  # TEST pause inside original metadata publication.
            return value

        monkeypatch.setattr(module.OriginalLaunchOwner, "publish", paused)
        with serving(owner), ThreadPoolExecutor(max_workers=2) as pool:
            assert command(genesis, "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": False
            }
            preparation = pool.submit(command, genesis, "supply-publish")
            try:
                assert published.wait(10) and member.owner is not None and member.thread is None

                def current():
                    checking.set()
                    member.current()

                check_ = pool.submit(current)
                assert checking.wait(5)
                threading.Event().wait(0.2)
                assert not check_.done()
            finally:
                continue_.set()
            assert preparation.result(timeout=15) == {"rejected": False}
            check_.result(timeout=15)
            assert member.thread.is_alive() and not member.errors
            assert command(genesis, "supply-finish") == {"rejected": False}
            first_f.unclaimed(genesis)


def test_source_publication_waits_for_original_initial_accept_validation(planned, monkeypatch):
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        entered, continue_, premature = threading.Event(), threading.Event(), threading.Event()
        accept, current = module.OriginalLaunchOwner._accept_current, member.current

        def paused(self):
            if self is member.owner and not entered.is_set():
                entered.set()
                assert continue_.wait(10)  # TEST pause, not native permission or timeout.
            return accept(self)

        def observe():
            if (
                entered.is_set()
                and member.thread is not None
                and not member.owner.accept_ready.is_set()
            ):
                premature.set()
            return current()

        monkeypatch.setattr(module.OriginalLaunchOwner, "_accept_current", paused)
        monkeypatch.setattr(member, "current", observe)
        with serving(owner), ThreadPoolExecutor(max_workers=1) as pool:
            assert command(planned[0], "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": False
            }
            publication = pool.submit(command, planned[0], "supply-publish")
            try:
                assert entered.wait(5)
                assert member.owner.running.locked() and not member.owner.accept_ready.is_set()
                assert not premature.wait(0.5) and not publication.done()
            finally:
                continue_.set()
                # Drain the SAME original metadata even after a TEST assertion.
                assert publication.result(timeout=15) == {"rejected": False}
                assert command(planned[0], "supply-finish") == {"rejected": False}
            assert member.owner.accept_ready.is_set() and not premature.is_set()
            assert not member.control.used and member.control.first is None
            first_f.unclaimed(planned[0])


@pytest.mark.parametrize("failure", ["validation", "worker-return"])
def test_source_initial_worker_failure_consumes_attempt_and_retains_originals(
    planned, monkeypatch, failure
):
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        if failure == "validation":
            accept = module.OriginalLaunchOwner._accept_current

            def rejected(self):
                if self is member.owner:
                    raise ValueError("TEST original initial validation failed")
                return accept(self)

            monkeypatch.setattr(module.OriginalLaunchOwner, "_accept_current", rejected)
        else:
            monkeypatch.setattr(member, "_serve", lambda: None)
        with serving(owner, finish=lambda: command(planned[0], "supply-finish")):
            assert command(planned[0], "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": False
            }
            assert command(planned[0], "supply-publish") == {"rejected": True}
            retained = member.owner, member.control, member.original
            assert member.attempted and not member.owner.accept_ready.is_set()
            assert command(planned[0], "supply-publish") == {"rejected": True}
            assert (member.owner, member.control, member.original) == retained
            assert not member.control.used and member.control.first is None
            first_f.unclaimed(planned[0])


def test_source_publication_takes_metadata_before_original_creator_lease(planned, monkeypatch):
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        started, entered = threading.Event(), threading.Event()
        publish_record = module.publish_record

        def traced(*args, **kwargs):
            entered.set()
            return publish_record(*args, **kwargs)

        monkeypatch.setattr(module, "publish_record", traced)

        def publish():
            started.set()
            return owner.publish(root=str(records))

        with ThreadPoolExecutor(max_workers=1) as pool:
            with member.mutex:
                work = pool.submit(publish)
                assert started.wait(5)
                # Global publication acquires the original creator lease. It
                # MUST NOT run until this metadata lock can be acquired first.
                assert not entered.wait(0.2)
            assert work.result(timeout=15)
        assert entered.is_set() and not member.begun
        first_f.unclaimed(planned[0])


def test_failed_test_driver_finishes_only_original_metadata_before_owner_drain(planned):
    genesis = planned[0]
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        with pytest.raises(RuntimeError, match="test-driver-only"):
            with serving(owner, finish=lambda: command(genesis, "supply-finish")):
                assert command(genesis, "supply-begin", root=str(records), namespace="k8s.io") == {
                    "rejected": False
                }
                raise RuntimeError("test-driver-only")
        assert member.finished and member.owner is None and owner.active == 0
        assert owner.completed == 1 and member.begun
        first_f.unclaimed(genesis)


def test_idle_source_stop_never_waits_for_member_metadata_or_admission_lease(planned):
    with supply_setup(planned) as (member, owner, _, _, _, _, _):
        stop = threading.Event()
        with ThreadPoolExecutor(max_workers=1) as pool:
            with member.mutex:  # A preparing original member owns this lock.
                task = pool.submit(owner.run, stop)
                try:
                    until = time.monotonic() + 5
                    while not owner.running.locked():
                        assert not task.done() and time.monotonic() < until
                        stop.wait(0.001)
                    stop.set()
                    task.result(timeout=5)  # MUST complete BEFORE releasing member mutex.
                finally:
                    stop.set()
        assert owner.completed == owner.active == 0 and not member.begun
        first_f.unclaimed(planned[0])


def test_idle_transport_does_not_poll_policy_but_revoked_begin_and_publication_reject(
    planned, monkeypatch
):
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        record = records / "k8s.io" / (member.target.container_id + ".json")
        before = record.read_bytes(), record.stat().st_ino
        checked = threading.Event()
        # Select the actual loop check on both baseline and corrected owners,
        # so the negative baseline proves policy polling, not missing-method ABI.
        poll_name = "_accept_current" if hasattr(owner, "_accept_current") else "_current"
        original_transport, original_current = getattr(owner, poll_name), member.current
        calls = []

        def transport():
            original_transport()
            checked.set()

        def admission():
            calls.append(True)
            return original_current()

        monkeypatch.setattr(owner, poll_name, transport)
        monkeypatch.setattr(member, "current", admission)
        with serving(owner):
            assert checked.wait(5) and not calls
            planned[5][0] = replace(planned[5][0], permission_current=False)
            assert command(planned[0], "supply-begin", root=str(records), namespace="k8s.io") == {
                "rejected": True
            }
            assert calls and not member.begun and not member.attempted
            with pytest.raises(ValueError):
                owner.publish(root=str(records))
            assert (record.read_bytes(), record.stat().st_ino) == before
        assert owner.rejected == 1
        first_f.unclaimed(planned[0])


def test_stop_and_revocation_drain_accepted_finish_without_taking_idle_member_lock(
    planned, monkeypatch
):
    genesis = planned[0]
    with supply_setup(planned) as (member, owner, _, records, _, _, _):
        owner.publish(root=str(records))
        stop, entered = threading.Event(), threading.Event()
        original = member.finish

        def finishing(failed):
            entered.set()
            return original(failed)

        monkeypatch.setattr(member, "finish", finishing)
        with ThreadPoolExecutor(max_workers=2) as pool:
            task = pool.submit(owner.run, stop)
            finish = None
            try:
                assert command(genesis, "supply-begin", root=str(records), namespace="k8s.io") == {
                    "rejected": False
                }
                with member.mutex:
                    planned[5][0] = replace(planned[5][0], permission_current=False)
                    finish = pool.submit(command, genesis, "supply-finish")
                    assert entered.wait(5)
                    stop.set()
                    assert not task.done() and owner.active == 1 and not member.finished
                assert finish.result(timeout=10) == {"rejected": False}
                task.result(timeout=10)
            finally:
                stop.set()
                if finish is None and member.begun:
                    command(genesis, "supply-finish")
        assert member.finished and member.owner is None and owner.completed == 1
        assert owner.active == 0 and not owner.rejected
        first_f.unclaimed(genesis)
