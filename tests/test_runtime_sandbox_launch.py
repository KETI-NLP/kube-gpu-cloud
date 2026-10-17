"""Real local original Go source/Connect/kernel/ELF/image/journal.

Stores/central/Pod/TLS/current/OS deadline are fixtures; tree rename is NOT mount.
No runc/pause/GPU/host/actual pilot or physical release/settlement authority.
"""

import base64
import hashlib
import json
import os
import select
import socket
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_cri as cri_f
import test_runtime_cri_control as c
import test_runtime_cri_peer as peer_f
import test_runtime_daemon_supply as supply_f
import test_runtime_sandbox_execution as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import runtime_daemon_supply as supply
from gpu_platform_agent import runtime_sandbox_inputs as inputs
from gpu_platform_agent.runtime_cri import CRIInvocation, CRINativeOptions
from gpu_platform_agent.runtime_cri_launch_owner import OriginalLaunchOwner
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.runtime_daemon_endpoint import OriginalDaemonEndpointReceipt
from gpu_platform_agent.runtime_daemon_supply import OriginalDaemonOwner
from gpu_platform_agent.runtime_sandbox_launch import OriginalSandboxLaunchInputs
from gpu_platform_agent.runtime_sandbox_member import SandboxSourceTarget
from gpu_platform_agent.runtime_sandbox_source import OriginalDaemonSandboxMember
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical, digest
from test_workload_compiler import NOW

target = f.target
elf = cri_f.cri_elf

oracle = c.oracle
original_go_manager = c.original_go_manager
calls = f.native_fixture.calls
SLEEP = "import time; time.sleep(300)"  # TEST peer lifetime only, no admission timeout change.
CPU_CLIENT = c.CLIENT.replace("settimeout(10)", "settimeout(60)")
HELD_CLIENT = CPU_CLIENT + "\nimport time;time.sleep(5)\n"


@pytest.fixture
def setup(target, tmp_path, elf, monkeypatch):
    fixture_member = f.member_fixture

    def original_store_fixture(member):
        graph, receipt, objects, requests = fixture_member(member)
        # Exact TEST store bytes in original Go controlfixture, not production
        # receipt synthesis. Go independently rereads/hashes its own stores.
        raw = canonical(
            {
                "Version": "v1",
                "Metadata": {
                    "ID": receipt["container_id"],
                    "Config": {
                        "metadata": {
                            "name": receipt["pod_name"],
                            "namespace": receipt["pod_namespace"],
                            "uid": receipt["pod_uid"],
                        }
                    },
                },
            }
        )
        extensions = {
            "io.cri-containerd.sandbox.metadata": {
                "type": "github.com/containerd/cri/pkg/store/sandbox/Metadata",
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        }
        common = dict(
            id=receipt["container_id"],
            runtime_options=None,
            spec=None,
            created_at="0001-01-01T00:00:00Z",
            updated_at="0001-01-01T00:00:00Z",
            extensions=extensions,
        )
        receipt["container_record_sha256"] = digest(
            common
            | dict(
                sandbox_id="",
                runtime=receipt["runtime"],
                labels={"io.cri-containerd.kind": "sandbox"},
                image="",
                snapshot_key="",
                snapshotter="",
            )
        )
        receipt["sandbox_record_sha256"] = digest(
            common | dict(runtime="", labels=None, sandboxer="")
        )
        return graph, receipt, objects, requests

    monkeypatch.setattr(f, "member_fixture", original_store_fixture)
    target = replace(target, boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip())
    fixture = f.setup.__wrapped__(
        target,
        tmp_path,
        elf,
        cri_options=CRINativeOptions("/run/containerd/runc/k8s.io"),
        create_dispatch=False,
    )
    s = next(fixture)
    old = s["bundle"]
    bundle = old.with_name(s["target"].container_id)
    old.rename(bundle)  # Only disposable TEST-owned files.
    s["bundle"] = bundle
    root, pending = bundle / "rootfs", bundle.with_name("pending-image")
    root.rename(pending)  # Explicit pre-mount fixture, no actual mount.
    (bundle / "config.json").chmod(0o644)
    source = SandboxSourceTarget(
        s["original"].target, s["target"].container_id, s["target"].receipt_sha256
    )
    key = tmp_path / "existing-installer-key"
    key.write_bytes(bytes.fromhex(s["key"]))
    key.chmod(0o600)
    factory = dict(
        preparation=s["original"],
        creation_lease=s["original"].creation_lease,
        cri=s["options"]["cri"],
        binary=s["options"]["binary"],
        binary_sha256=s["options"]["binary_sha256"],
        runtime_root=str(s["root"]),
        root_pin=s["options"]["root_pin"],
        journal_directory=tmp_path / "original-journal",
        key_file=str(key),
        current_reader=lambda t, _op: replace(s["state"][0], target_sha256=t.sha256),
        clock=lambda: NOW,
    )
    arguments = dict(
        archive=str(tmp_path / "image.tar"),
        reference=s["inputs"]["image"].reference,
        image_config=s["inputs"]["image_config"],
        expected_spec_sha256=s["target"].spec_sha256,
        network_namespace=s["inputs"]["network_namespace"],
        cpu_milli=100,
        memory_bytes=32 * 1024**2,
        bundle=str(bundle),
        bundle_pin=DirectoryPin.capture(str(bundle)),
        current_reader=factory["current_reader"],
        clock=factory["clock"],
    )
    with c.g.managed(tmp_path, container_id=source.container_id, bundle=bundle) as (
        endpoint,
        process,
        _,
    ):
        plan = inputs.capture(source, s["original"], **arguments)
        s.update(
            source=source,
            factory=factory,
            arguments=arguments,
            endpoint=endpoint,
            process=process,
            plan=plan,
            pending=pending,
            rootfs=root,
            handoff=dict(
                directory=str(bundle),
                directory_pin=arguments["bundle_pin"],
                creation_lease=s["original"].creation_lease,
            ),
        )
        try:
            yield s
        finally:
            for first in s.get("firsts", []):
                first.close()
                if first.node is not None:
                    first.node.close()
    fixture.close()


def mount(s):
    s["pending"].rename(s["rootfs"])


def argv(s, operation="create"):
    args = ["--root", s["factory"]["cri"].shim_root, operation]
    if operation == "create":
        args += ["--bundle", str(s["bundle"]), "--pid-file", str(s["bundle"] / "init.pid")]
    elif operation == "delete":
        args += ["--force"]
    elif operation == "kill":
        args += ["--all"]
    args += [s["source"].container_id]
    if operation == "kill":
        args += ["9"]
    return args


@contextmanager
def origin_scope(s):
    # Product boundary redacts exceptions. Preserve test assertion diagnostics
    # without weakening its final current check or editing production errors.
    failure = None
    with s["endpoint"].scope() as origin:
        try:
            yield origin
        except BaseException as exc:
            failure = exc
    if failure is not None:
        raise failure


@contextmanager
def child(s, args=None):
    args = argv(s) if args is None else args
    pid = c.command(s["process"], operation="spawn", code=SLEEP, args=args)["child"]
    prefix = (peer_f.PYTHON, "-I", "-c", SLEEP)
    expected = b"\0".join(v.encode() for v in (*prefix, *args)) + b"\0"
    for _ in range(200):
        if peer.bounded_read(f"/proc/{pid}/cmdline") == expected:
            break
        select.select([], [], [], 0.005)
    else:
        pytest.fail("original TEST child did not exec")
    try:
        yield pid, prefix
    finally:
        try:
            os.kill(pid, 9)  # Exact fixture child, never runtime/Unknown cleanup.
        except ProcessLookupError:
            pass


def first(s, origin, prefix, **changes):
    result = peer.CRIFirstCreateAuthorizer(
        origin,
        hashlib.sha256(Path(peer_f.PYTHON).read_bytes()).hexdigest(),
        prefix,
        **(
            dict(
                target=s["source"], handoff=s["handoff"], factory=s["factory"], input_plan=s["plan"]
            )
            | changes
        ),
    )
    s.setdefault("firsts", []).append(result)
    return result


@contextmanager
def scope(a, pid, args, **changes):
    with peer.ProcessHandle(peer.ShimIdentity.inspect(pid)) as held:
        with a.resolve_scope(
            changes.get("identity", (pid, os.getuid(), os.getgid())),
            CRIInvocation.parse(args),
            changes.get("resolve", a.resolve_handler),
            peer_fd=held.fd,
        ) as resolved:
            yield resolved


def unclaimed(s):
    assert not (s["bundle"] / "initial-custody.json").exists()
    assert not s["factory"]["journal_directory"].exists()
    assert calls(s["root"]) == []


def test_CPU_first_captures_no_rootfs_then_same_factory_and_retained_bound_handle(setup):
    s = setup
    assert not s["rootfs"].exists()
    assert (s["bundle"] / "config.json").stat().st_mode & 0o777 == 0o644
    unclaimed(s)
    mount(s)
    before = len(os.listdir("/proc/self/fd"))
    with origin_scope(s) as origin:
        with child(s) as (pid, prefix):
            a = first(s, origin, prefix)
            external = []
            with scope(a, pid, argv(s), resolve=external.append) as (h, current):
                assert external == [] and h is a.node.handler
                assert type(a.bound) is peer.SandboxCRIShimAuthorizer
                assert a.bound.original_handle is a.original_handle
                assert a.original_handle.fd != origin.original_handle.fd
                assert h.authority.journal.state()["sequence"] == 0
                assert h.invoke("create")["native_invoked"]
                current()
            assert (s["bundle"] / "config.json").stat().st_mode & 0o777 == 0o600
            assert (
                bootstrap.load(str(s["factory"]["journal_directory"]), a.receipt)[2].target
                == h.native.target
            )
        assert c.command(s["process"], operation="status")["calls"] == 1
    assert origin.closed and origin.original_handle.fd is None
    # Known requires native rights, not vanished NewAdmission inputs.
    s["original"].lost = True
    s["rootfs"].rename(s["pending"])
    with child(s) as (pid, _):
        with scope(a, pid, argv(s)) as (same, current):
            assert same is h and not same.invoke("create")["native_invoked"]
            current()
    assert calls(s["root"]) == ["create"]
    a.close()
    a.node.close()
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize(
    "bad", ["image", "archive", "config", "spec", "rights", "graph", "namespace"]
)
def test_CPU_materialization_or_rights_loss_consumes_first_no_claim_or_rebase(
    setup, bad, monkeypatch
):
    s = setup
    mount(s)
    with origin_scope(s) as origin, child(s) as (pid, prefix):
        a = first(s, origin, prefix)
        if bad == "image":
            (s["rootfs"] / "bin/program").write_bytes(b"changed")
        elif bad == "archive":
            Path(s["arguments"]["archive"]).touch()
        elif bad == "config":
            object.__setattr__(s["plan"], "image_config", b"{}")
        elif bad == "spec":
            (s["bundle"] / "config.json").write_bytes(b"{}")
        elif bad == "rights":
            s["state"][0] = replace(s["state"][0], independent_deadline_current=False)
        elif bad == "graph":
            s["original"].lost = True
        else:
            original_stat = os.stat

            def different(path, *args, **kwargs):
                v = original_stat(path, *args, **kwargs)
                return (
                    SimpleNamespace(st_dev=v.st_dev, st_ino=v.st_ino + 1)
                    if path == "/proc/thread-self/ns/mnt"
                    else v
                )

            monkeypatch.setattr(os, "stat", different)
        with pytest.raises(peer.CRIPeerError), scope(a, pid, argv(s)):
            pytest.fail("uncertain CPU first admitted")
        assert a.started and a.node is None
        with pytest.raises(peer.CRIPeerError), scope(a, pid, argv(s)):
            pytest.fail("new genesis after consumed first")
        unclaimed(s)


@pytest.mark.parametrize(
    "bad",
    [
        "parent",
        "uid",
        "CID",
        "argv",
        "callback-plan",
        "GPU-factory",
        "missing-handle",
        "closed-handle",
    ],
)
def test_CPU_closed_inputs_and_original_caller_reject_before_image_IO(setup, bad, monkeypatch):
    s = setup
    mount(s)
    with origin_scope(s) as origin, child(s) as (pid, prefix):
        if bad in {"callback-plan", "GPU-factory", "missing-handle", "closed-handle"}:
            changes = {}
            if bad == "callback-plan":
                changes["input_plan"] = lambda: True
            elif bad == "GPU-factory":
                changes["factory"] = s["factory"] | {"head_reader": object()}
            elif bad == "missing-handle":
                monkeypatch.setattr(origin, "original_handle", None)
            else:
                closed = peer.ProcessHandle(origin.identity, kernel_fd=origin.original_handle.fd)
                closed.close()
                monkeypatch.setattr(origin, "original_handle", closed)
            with pytest.raises(peer.CRIPeerError):
                first(s, origin, prefix, **changes)
            if bad in {"missing-handle", "closed-handle"}:
                monkeypatch.undo()
        else:
            a = first(s, origin, prefix)
            identity = (pid, os.getuid(), os.getgid())
            args = argv(s)
            if bad == "parent":
                identity = (os.getpid(), os.getuid(), os.getgid())
            elif bad == "uid":
                identity = (pid, os.getuid() + 1, os.getgid())
            elif bad == "CID":
                args[-1] = "f" * 64
            else:
                args[4] = str(s["bundle"].with_name("wrong-bundle"))
            with pytest.raises(peer.CRIPeerError), scope(a, identity[0], args, identity=identity):
                pytest.fail("untrusted first admitted")
            assert not a.started
        unclaimed(s)


def test_CPU_32_first_requests_one_materialization_claim_and_same_node(setup):
    s = setup
    mount(s)
    with origin_scope(s) as origin, child(s) as (pid, prefix):
        a = first(s, origin, prefix)

        def request(_):
            with scope(a, pid, argv(s)) as (h, current):
                current()
                return h

        with ThreadPoolExecutor(max_workers=32) as pool:
            results = list(pool.map(request, range(32)))
        assert all(h is a.node.handler for h in results)
        assert a.node.handler.authority.journal.state()["sequence"] == 0
        assert c.command(s["process"], operation="status")["calls"] == 1
    assert calls(s["root"]) == []


@contextmanager
def source(s, *, client=HELD_CLIENT):
    with nullcontext(SimpleNamespace(endpoint=s["endpoint"])) as unused_origin:
        genesis = (s["source"], s["handoff"], s["factory"], unused_origin, s["process"])
        with c.installed(genesis) as (unused, launch_listener, launch_path, client_record):
            launch_listener.setblocking(False)
            with tempfile.TemporaryDirectory(prefix="gp-cpulaunch-", dir="/tmp") as directory:
                directory = Path(directory)
                records, launches = directory / "source-records", directory / "launch-records"
                for path in [records, records / "k8s.io", launches, launches / "k8s.io"]:
                    path.mkdir(mode=0o700)
                with (
                    socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener,
                    peer.KernelProcessHandle(
                        peer.ShimIdentity.inspect_kernel(os.getpid())
                    ) as creator,
                    peer.KernelProcessHandle(
                        peer.ShimIdentity.inspect_kernel(s["process"].pid)
                    ) as daemon,
                ):
                    address = str(directory / "source")
                    listener.bind(address)
                    os.chmod(address, 0o600)
                    listener.listen(8)
                    listener.setblocking(False)
                    values = {
                        k: v
                        for k, v in s["arguments"].items()
                        if k not in {"bundle", "bundle_pin", "current_reader", "clock"}
                    }
                    assembly = OriginalSandboxLaunchInputs(
                        factory=s["factory"],
                        **values,
                        caller_executable_sha256=unused.caller_sha,
                        argv_prefix=tuple(
                            client if value == c.CLIENT else value for value in unused.argv_prefix
                        ),
                        native_inputs=(
                            unused.listener,
                            unused.path,
                            unused.parent_pin,
                            unused.socket_pin,
                        ),
                        launch_inputs=(
                            launch_listener,
                            launch_path,
                            DirectoryPin.capture(str(Path(launch_path).parent)),
                            SocketPin.capture(launch_path),
                        ),
                        launch_root=str(launches),
                    )
                    data = c.command(s["process"], operation="approved")
                    port = OriginalDaemonEndpointReceipt(
                        "k8s.io",
                        s["source"],
                        str(s["bundle"]),
                        boot_id=s["endpoint"].boot_id,
                        executable_sha256=s["endpoint"].executable_sha256,
                        namespaces=s["endpoint"].namespaces,
                    )
                    member = OriginalDaemonSandboxMember(
                        target=s["source"],
                        options=base64.b64decode(data["options"]),
                        endpoint_reader=port,
                        preparation=s["original"],
                        creator=creator,
                        launch_inputs=assembly,
                    )
                    owner = OriginalDaemonOwner(
                        member,
                        listener,
                        address,
                        DirectoryPin.capture(str(directory)),
                        SocketPin.capture(address),
                        daemon_handle=daemon,
                    )
                    try:
                        owner.publish(root=str(records))
                        yield member, owner, records, launches, client_record, genesis
                    finally:
                        # Finish the TEST Task RPC on assertion failure too;
                        # product drains in-flight native work without timeout.
                        c.command(s["process"], operation="finish")
                        c.command(s["process"], operation="supply-finish")
                        owner.close()
                        member.close()
                        if (
                            member.control is not None
                            and member.control.first is not None
                            and member.control.first.node is not None
                        ):
                            member.control.first.node.close()


def test_CPU_source_publication_waits_for_original_initial_accept_validation(setup, monkeypatch):
    s = setup
    with source(s) as (member, owner, records, _, _, _):
        entered, continue_, premature = threading.Event(), threading.Event(), threading.Event()
        accept, current = OriginalLaunchOwner._accept_current, member.current

        def paused(self):
            if self is member.owner and not entered.is_set():
                entered.set()
                assert continue_.wait(10)
            return accept(self)

        def observe():
            if (
                entered.is_set()
                and member.thread is not None
                and not member.owner.accept_ready.is_set()
            ):
                premature.set()
            return current()

        monkeypatch.setattr(OriginalLaunchOwner, "_accept_current", paused)
        monkeypatch.setattr(member, "current", observe)
        with supply_f.serving(owner), ThreadPoolExecutor(max_workers=1) as pool:
            assert begin(s, records) == {"rejected": False}
            publication = pool.submit(c.command, s["process"], operation="supply-publish")
            try:
                assert entered.wait(5)
                assert member.owner.running.locked() and not member.owner.accept_ready.is_set()
                assert not premature.wait(0.5) and not publication.done()
            finally:
                continue_.set()
                assert publication.result(timeout=15) == {"rejected": False}
                assert c.command(s["process"], operation="supply-finish") == {"rejected": False}
            assert member.owner.accept_ready.is_set() and not premature.is_set()
            assert member.control.first is None
            unclaimed(s)


def begin(s, records):
    receipt = json.loads(s["original"].graph.receipt)
    return c.command(
        s["process"],
        operation="supply-sandbox-begin",
        root=str(records),
        namespace="k8s.io",
        pod_uid=receipt["pod_uid"],
        pod_name=receipt["pod_name"],
        pod_namespace=receipt["pod_namespace"],
    )


@pytest.mark.parametrize("early_exit", [False, True])
def test_original_Go_CPU_source_Publish_same_launch_owner_and_post_mount_first_dispatch(
    setup, early_exit, monkeypatch
):
    s = setup
    client = CPU_CLIENT if early_exit else HELD_CLIENT
    if early_exit:
        from gpu_platform_agent import runtime_cri_transport as ipc

        original_send = ipc.send

        def exit_after_reply(channel, value, limit):
            with peer.socket_peer_handle(channel) as fd:
                original_send(channel, value, limit)
                poll = select.poll()
                poll.register(fd, select.POLLIN)
                assert poll.poll(5000)  # TEST caller exits after its actual reply.

        monkeypatch.setattr(ipc, "send", exit_after_reply)
    with source(s, client=client) as (member, owner, records, launches, client_record, genesis):
        with supply_f.serving(
            owner, finish=lambda: c.command(s["process"], operation="supply-finish")
        ):
            assert begin(s, records) == {"rejected": False}
            assert c.command(s["process"], operation="supply-publish") == {"rejected": False}
            assert type(member.owner) is OriginalLaunchOwner
            assert member.control.target is s["source"] and member.plan.preparation is s["original"]
            assert not s["rootfs"].exists()
            unclaimed(s)
            assert c.command(s["process"], operation="supply-finish") == {"rejected": False}
        mount(s)
        c.command(
            s["process"], operation="installed-control", root=str(launches), namespace="k8s.io"
        )
        c.state(s["process"], "prepared")
        assert (
            c.command(
                s["process"],
                operation="spawn",
                code=client,
                args=[str(client_record), *argv(s)],
            )["child"]
            > 0
        )
        until = time.monotonic() + 60
        while member.control.owner.completed < 1:
            assert time.monotonic() < until
            threading.Event().wait(0.005)
        assert member.control.owner.rejected == int(early_exit)
        assert (
            member.control.first.node.handler.authority.journal.state()["operations"]["create"][
                "exit_code"
            ]
            == 0
        )
        c.command(s["process"], operation="finish")
        # Original Go fixture deliberately denies Task RPC even when its
        # existing native control dispatch completed. Not a real pause grant.
        c.state(s["process"], "finished-denied")
        assert calls(s["root"]) == ["create"]
        assert member.control.first.origin.closed
        # A native CALLER's exit is not the original shim's exit. Keep its
        # original held handle and Known journal; do not adopt/rebase either.
        assert member.control.first.original_handle.fd is not None
        assert s["factory"]["preparation"] is member.preparation
        assert c.command(s["process"], operation="status")["calls"] == 1


@pytest.mark.parametrize("failure", ["ACK", "record", "archive", "policy"])
def test_CPU_source_uncertain_Publish_retains_attempt_and_metadata_without_native_claim(
    setup, failure, monkeypatch
):
    s = setup
    with source(s) as (member, owner, records, launches, _client_record, _genesis):
        with supply_f.serving(
            owner,
            allow_rejection=True,
            finish=lambda: c.command(s["process"], operation="supply-finish"),
        ):
            assert begin(s, records) == {"rejected": False}
            if failure == "ACK":
                original_send = supply.send

                def lost(channel, value, limit):
                    if value.get("state") == "publish":
                        raise ValueError("TEST lost metadata ACK")
                    return original_send(channel, value, limit)

                monkeypatch.setattr(supply, "send", lost)
            elif failure == "record":
                original_publish = OriginalLaunchOwner.publish

                def lost_after(owner, *args, **kwargs):
                    original_publish(owner, *args, **kwargs)
                    raise ValueError("TEST lost after immutable launch publication")

                monkeypatch.setattr(OriginalLaunchOwner, "publish", lost_after)
            elif failure == "archive":
                Path(s["arguments"]["archive"]).write_bytes(b"invalid TEST archive")
            else:
                member.launch_assembly.factory["clock"] = lambda: NOW
            assert c.command(s["process"], operation="supply-publish") == {"rejected": True}
        assert member.begun
        if failure != "policy":
            assert member.attempted and member.endpoint_reader.attempted
        else:
            assert not member.attempted and not member.endpoint_reader.attempted
        assert not s["rootfs"].exists()
        unclaimed(s)
        source_record = records / "k8s.io" / (s["source"].container_id + ".json")
        retained = source_record.read_bytes(), source_record.stat().st_ino
        if failure in {"ACK", "record"}:
            launch_record = launches / "k8s.io" / (s["source"].container_id + ".json")
            assert launch_record.exists() and member.owner is not None
        with pytest.raises(supply.DaemonSupplyError):
            member.prepare(member.approved or b"untrusted", {})
        assert (source_record.read_bytes(), source_record.stat().st_ino) == retained


def test_CPU_first_post_bootstrap_loss_preserves_claim_journal_and_consumed_first(
    setup, monkeypatch
):
    s = setup
    mount(s)
    original_retain = bootstrap.retain

    def lost(*args, **kwargs):
        original_retain(*args, **kwargs)
        raise ValueError("TEST response lost after original signed bootstrap")

    monkeypatch.setattr(bootstrap, "retain", lost)
    with origin_scope(s) as origin, child(s) as (pid, prefix):
        a = first(s, origin, prefix)
        with pytest.raises(peer.CRIPeerError), scope(a, pid, argv(s)):
            pytest.fail("uncertain bootstrap admitted")
        claim = s["bundle"] / "initial-custody.json"
        raw, inode = claim.read_bytes(), claim.stat().st_ino
        assert a.started and a.node is None
        assert (s["factory"]["journal_directory"] / "runtime-bootstrap.json").exists()
        with pytest.raises(peer.CRIPeerError), scope(a, pid, argv(s)):
            pytest.fail("new first after retained claim")
        assert (claim.read_bytes(), claim.stat().st_ino) == (raw, inode)
        assert calls(s["root"]) == []


@pytest.mark.parametrize("stage", ["begin", "publish"])
def test_CPU_source_assertion_unwind_finishes_metadata_before_original_owner_drain(setup, stage):
    s = setup
    with source(s) as (member, owner, records, _launches, _record, _genesis):
        path = records / "k8s.io" / (s["source"].container_id + ".json")
        before = path.read_bytes(), path.stat().st_ino
        with pytest.raises(AssertionError, match="TEST body failed"):
            with supply_f.serving(
                owner, finish=lambda: c.command(s["process"], operation="supply-finish")
            ):
                assert begin(s, records) == {"rejected": False}, owner.diagnostic()
                if stage == "publish":
                    assert c.command(s["process"], operation="supply-publish") == {
                        "rejected": False
                    }, owner.diagnostic()
                raise AssertionError("TEST body failed")
        assert member.begun and member.finished
        assert not owner.running.locked() and owner.active == 0
        assert (path.read_bytes(), path.stat().st_ino) == before
        assert not s["rootfs"].exists()
        unclaimed(s)


def test_CPU_published_source_worker_restart_preserves_consumed_Begin_and_launch_records(setup):
    s = setup
    with source(s) as (member, owner, records, launches, _record, _genesis):
        with supply_f.serving(
            owner, finish=lambda: c.command(s["process"], operation="supply-finish")
        ):
            assert begin(s, records) == {"rejected": False}
            assert c.command(s["process"], operation="supply-publish") == {"rejected": False}
            assert c.command(s["process"], operation="supply-finish") == {"rejected": False}
        paths = [
            root / "k8s.io" / (s["source"].container_id + ".json") for root in (records, launches)
        ]
        before = [(path.read_bytes(), path.stat().st_ino) for path in paths]
        thread = member.thread
        with supply_f.serving(
            owner,
            allow_rejection=True,
            finish=lambda: c.command(s["process"], operation="supply-finish"),
        ):
            assert begin(s, records) == {"rejected": True}
        assert member.begun and member.attempted and member.finished
        assert member.thread is thread and thread.is_alive()
        assert [(path.read_bytes(), path.stat().st_ino) for path in paths] == before
        assert c.command(s["process"], operation="status")["calls"] == 1
        unclaimed(s)


@pytest.mark.parametrize("operation", ["current", "accept"])
def test_CPU_metadata_waits_original_lease_without_holding_preparation_mutex(setup, operation):
    p = setup["original"]
    mutex, waiting = threading.RLock(), threading.Event()
    owner_thread = threading.get_ident()

    @contextmanager
    def lease(_):
        if threading.get_ident() != owner_thread:
            waiting.set()
        with mutex:
            yield

    probe = type(p)(
        p.target, p.remote, p.graph.upstream, creation_lease=lease, current=p.original_current
    )
    receipt = json.loads(p.graph.receipt)
    probe.accept(receipt)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with lease(probe.target):
            task = pool.submit(
                probe.current if operation == "current" else probe.accept,
                *([] if operation == "current" else [receipt]),
            )
            assert waiting.wait(5)
            available = probe.mutex.acquire(blocking=False)
            if available:
                probe.mutex.release()
                probe.current()  # Actual first worker reentry under SAME lease.
        task.result(timeout=10)
    assert available and not probe.lost
