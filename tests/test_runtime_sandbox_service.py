"""Actual original Go source/listeners/kernel/records, TEST Root/central/native.

No actual runc/pause/OS/GPU/pilot acceptance or sole-creator authority claim.
"""

import base64
import hashlib
import json
import os
import socket
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import pytest
import test_runtime_sandbox_installation as installation
from gpu_platform_agent import runtime_sandbox_service as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import client_from_receipt
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical

target = installation.target
elf = installation.elf
base = installation.base
setup = installation.setup
oracle = installation.oracle
original_go_manager = installation.original_go_manager
launch = installation.launch


@contextmanager
def bundle_parent(s, mode):
    parent = s["bundle"].parent
    before = parent.stat().st_mode & 0o777
    parent.chmod(mode)  # Own disposable TEST parent only, not node/containerd.
    try:
        yield parent
    finally:
        parent.chmod(before)


@contextmanager
def service(s, *, mutate=lambda _v: None, failed=lambda _v: None, parent_mode=0o700):
    old = s["original"]
    p = OriginalSandboxMemberPreparation(
        old.target,
        old.remote,
        old.graph.upstream,
        creation_lease=old.creation_lease,
        current=old.original_current,
    )
    assert not p.graph.attempted and p.graph.receipt is None
    with (
        bundle_parent(s, parent_mode) as parent,
        tempfile.TemporaryDirectory(prefix="gp-ss-", dir="/tmp") as name,
    ):
        root = Path(name)
        ports, records, launches = root / "ports", root / "records", root / "launches"
        for path in (
            ports,
            records,
            records / "k8s.io",
            records / "enrollment",
            records / "enrollment/k8s.io",
            launches,
            launches / "k8s.io",
        ):
            path.mkdir(mode=0o700)
        client = root / "client.json"
        values = {
            k: v
            for k, v in s["arguments"].items()
            if k not in {"bundle", "bundle_pin", "current_reader", "clock"}
        }
        values.update(
            caller_executable_sha256=hashlib.sha256(
                Path("/usr/bin/python3").read_bytes()
            ).hexdigest(),
            argv_prefix=("/usr/bin/python3", "-I", "-c", launch.CPU_CLIENT, str(client)),
        )
        layout = module.SandboxServiceLayout(
            str(ports),
            DirectoryPin.capture(str(ports)),
            str(records),
            DirectoryPin.capture(str(records)),
            str(launches),
            DirectoryPin.capture(str(launches)),
            str(parent),
            module.BundleParentPin.capture(str(parent)),
        )
        with (
            KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator,
            KernelProcessHandle(ShimIdentity.inspect_kernel(s["process"].pid)) as daemon,
        ):
            kwargs = dict(
                factory=s["factory"] | {"preparation": p},
                launch=values,
                layout=layout,
                creator=creator,
                daemon_handle=daemon,
                options=base64.b64decode(
                    launch.c.command(s["process"], operation="approved")["options"]
                ),
                shim_executable_sha256=s["endpoint"].executable_sha256,
                shim_namespaces=s["endpoint"].namespaces,
            )
            mutate(kwargs)
            try:
                obj = module.OriginalSandboxService(**kwargs)
            except BaseException:
                failed(kwargs)
                raise
            try:
                client.write_bytes(canonical(obj.client_record()))
                client.chmod(0o600)
                yield obj, root, p
            finally:
                # Original Go driver sends its metadata Finish; no native cancel.
                launch.c.command(s["process"], operation="finish")
                launch.c.command(s["process"], operation="supply-finish")
                obj.close()


def begin(s, obj):
    receipt = json.loads(s["original"].graph.receipt)
    return launch.c.command(
        s["process"],
        operation="supply-sandbox-begin",
        root=obj.layout.source_root,
        namespace="k8s.io",
        pod_uid=receipt["pod_uid"],
        pod_name=receipt["pod_name"],
        pod_namespace=receipt["pod_namespace"],
    )


def test_service_initial_validation_and_restart_keep_same_original_ports(setup, monkeypatch):
    with service(setup) as (obj, root, preparation):
        entered, continue_ = threading.Event(), threading.Event()
        accept = type(obj.owner)._accept_current

        def paused(self):
            if self is obj.owner and not entered.is_set():
                entered.set()
                assert continue_.wait(10)
            return accept(self)

        monkeypatch.setattr(type(obj.owner), "_accept_current", paused)
        with ThreadPoolExecutor(max_workers=1) as pool:
            startup = pool.submit(obj.start)
            try:
                assert entered.wait(5)
                assert obj.owner.running.locked() and not obj.owner.accept_ready.is_set()
                threading.Event().wait(0.5)
                assert not startup.done()
            finally:
                continue_.set()
                startup.result(timeout=15)
        record = root / "records/enrollment/k8s.io" / (obj.plan.pod_uid + ".json")
        original = record.read_bytes(), record.stat().st_ino
        resources = obj.owner, obj.plan, obj.assembly, dict(obj.ports)
        obj.stop_worker()
        assert not obj.owner.accept_ready.is_set()
        obj.start()
        assert obj.owner.accept_ready.is_set()
        assert (obj.owner, obj.plan, obj.assembly, obj.ports) == resources
        assert (record.read_bytes(), record.stat().st_ino) == original
        assert obj.plan.member is None and not preparation.graph.attempted
        launch.unclaimed(setup)


def test_CPU_source_publication_failure_diagnostic_survives_same_metadata_restart(
    setup, monkeypatch
):
    from gpu_platform_agent.runtime_daemon_supply import DaemonSupplyError, SourceFailure

    secret = "TEST CPU private credential original request payload"
    with service(setup) as (obj, root, preparation):
        obj.start()
        assert begin(setup, obj) == {"rejected": False}
        source, member = obj.plan.source, obj.plan.member
        original_serve = obj.assembly.serve

        def rejected(self, value):
            assert self is obj.assembly
            original_serve(value)
            raise ValueError(secret)  # After original preparation, no first native call.

        with monkeypatch.context() as m:
            m.setattr(type(obj.assembly), "serve", rejected)
            assert launch.c.command(setup["process"], operation="supply-publish") == {
                "rejected": True
            }
        value, failure = source.diagnostic(), source.failure
        assert type(failure) is SourceFailure and failure.stage == "source-prepare"
        assert failure.operation == "publish" and not failure.finish_received
        assert secret not in json.dumps(value)
        assert member.attempted and preparation.graph.attempted and member.control.first is None
        record = root / "records/k8s.io" / (setup["source"].container_id + ".json")
        original = record.read_bytes(), record.stat().st_ino
        obj.stop_worker()
        obj.start()
        assert obj.plan.source is source and obj.plan.member is member
        assert source.failure is failure and source.diagnostic() == value
        assert (record.read_bytes(), record.stat().st_ino) == original
        with pytest.raises(DaemonSupplyError):
            source.handle(object())
        assert source.failure is failure and source.diagnostic() == value
        launch.unclaimed(setup)
    assert source.diagnostic() == value  # Owned close does not erase local history.


def test_pre_CID_service_builds_original_ports_and_natural_source_Publication(setup):
    s = setup
    before = len(os.listdir("/proc/self/fd"))
    with service(s) as (obj, root, preparation):
        assert obj.plan.target is obj.plan.receipt is obj.plan.member is None
        assert not preparation.graph.attempted
        assert set(obj.ports) == {"native", "launch", "source", "enroll"}
        for listener, path, _parent, pin in obj.ports.values():
            assert listener.family == socket.AF_UNIX and listener.type == socket.SOCK_SEQPACKET
            assert Path(path).stat().st_mode & 0o777 == 0o600
            assert pin.owner == os.getuid()
        assert client_from_receipt(str(root / "client.json")).path == obj.ports["native"][1]
        obj.start()
        assert begin(s, obj) == {"rejected": False}
        assert preparation.graph.attempted and obj.plan.member.begun
        assert obj.plan.member.launch_assembly is obj.assembly
        assert launch.c.command(s["process"], operation="supply-publish") == {"rejected": False}
        assert (
            obj.plan.member.plan.current_reader.original_shim == obj.plan.member.original.identity
        )
        assert obj.plan.member.control.first is None  # Publication isn't first/native genesis.
        assert launch.c.command(s["process"], operation="supply-finish") == {"rejected": False}
        source_record = root / "records/k8s.io" / (s["source"].container_id + ".json")
        raw, inode = source_record.read_bytes(), source_record.stat().st_ino
        obj.stop_worker()
        obj.start()
        assert (source_record.read_bytes(), source_record.stat().st_ino) == (raw, inode)
        assert begin(s, obj) == {"rejected": True}
        reader = obj.plan.member.plan.current_reader
        obj.close()
        assert reader.closed and source_record.read_bytes() == raw
        assert all(Path(port[1]).exists() for port in obj.ports.values())  # No unlink/rebind.
        launch.unclaimed(s)
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("bad", ["callback", "directory", "launch-root", "shim", "lease"])
def test_wrong_installer_or_layout_does_not_publish_or_grant(setup, bad):
    def mutate(value):
        if bad == "callback":
            value["factory"]["current_reader"] = lambda *_: True
        elif bad == "directory":
            Path(value["layout"].directory).chmod(0o755)
        elif bad == "launch-root":
            Path(value["layout"].launch_root).rename(value["layout"].launch_root + "-old")
            Path(value["layout"].launch_root).mkdir(mode=0o700)
        elif bad == "shim":
            value["shim_executable_sha256"] = "invalid"
        else:
            value["factory"]["creation_lease"] = object()

    with pytest.raises(module.SandboxServiceError), service(setup, mutate=mutate):
        pytest.fail("accepted wrong installation")
    launch.unclaimed(setup)


def test_existing_or_partial_socket_is_never_unlinked_or_rebound(setup):
    before = len(os.listdir("/proc/self/fd"))

    def mutate(value):
        path = Path(value["layout"].directory, "source")
        path.write_bytes(b"original TEST collision; never owned by service")
        value["collision"] = path  # Remove kwargs-only diagnostic before constructor.
        collisions.append((path.read_bytes(), path.stat().st_ino))
        value.pop("collision")

    collisions = []

    def preserved(value):
        root = Path(value["layout"].directory)
        collision = root / "source"
        assert (collision.read_bytes(), collision.stat().st_ino) == collisions[0]
        assert (root / "native").is_socket() and (root / "launch").is_socket()
        assert not (root / "enroll").exists()
        # Only the two installation-borrowed creator/daemon pidfds are live.
        assert len(os.listdir("/proc/self/fd")) == before + 2

    with pytest.raises(module.SandboxServiceError), service(setup, mutate=mutate, failed=preserved):
        pytest.fail("rebound original entry")
    assert collisions[0][0].startswith(b"original TEST collision")
    assert len(os.listdir("/proc/self/fd")) == before
    launch.unclaimed(setup)


def test_listener_table_and_composition_substitution_denied(setup):
    with service(setup) as (obj, _root, _p):
        original = obj.ports["native"]
        obj.ports["native"] = obj.ports["source"]
        with pytest.raises(module.SandboxServiceError):
            obj.current()
        obj.ports["native"] = original
        obj.current()


def test_foreign_PID_rejects_before_service_mutex_or_closing_parent_FDs(setup, monkeypatch):
    with service(setup) as (obj, _root, _p):
        with monkeypatch.context() as child:
            child.setattr(module.os, "getpid", lambda: 1)
            for action in (obj.start, obj.stop_worker, obj.close, obj.current):
                with pytest.raises(module.SandboxServiceError):
                    action()
        obj.current()


def test_32_start_contenders_publish_one_original_enrollment(setup):
    with service(setup) as (obj, _root, _p):

        def start(_):
            try:
                obj.start()
                return True
            except module.SandboxServiceError:
                return False

        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(start, range(32)))
        assert sum(results) == 1 and obj.thread.is_alive()
        path = Path(obj.layout.source_root, "enrollment/k8s.io", obj.plan.pod_uid + ".json")
        raw, inode = path.read_bytes(), path.stat().st_ino
        obj.stop_worker()
        obj.start()
        assert (path.read_bytes(), path.stat().st_ino) == (raw, inode)
        assert obj.plan.member is None  # No incoming CID or native claim.


def test_enrollment_ACK_loss_retains_same_member_record_and_no_second_build(setup, monkeypatch):
    from gpu_platform_agent import runtime_daemon_enrollment as enrollment

    with service(setup) as (obj, _root, _p):

        def lost(channel, value, limit):
            raise ValueError("TEST lost original enrollment ACK")

        monkeypatch.setattr(enrollment, "send", lost)
        obj.start()
        assert begin(setup, obj) == {"rejected": True}
        assert obj.plan.attempted and obj.plan.member is not None
        member = obj.plan.member
        path = Path(obj.layout.source_root, "k8s.io", setup["source"].container_id + ".json")
        raw, inode = path.read_bytes(), path.stat().st_ino
        receipt = json.loads(setup["original"].graph.receipt)
        replay = obj.plan.install(receipt)  # Same trusted original receipt, metadata only.
        assert replay["state"] == "enrolled" and obj.plan.member is member
        assert (path.read_bytes(), path.stat().st_ino) == (raw, inode)
        assert member.control is member.plan is member.original is None
        launch.unclaimed(setup)


def test_socket_replacement_rejected_before_enrollment_publication(setup):
    with service(setup) as (obj, _root, _p):
        path = Path(obj.ports["native"][1])
        path.rename(str(path) + "-original")  # Only disposable TEST-owned entries.
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as replacement:
            replacement.bind(str(path))
            path.chmod(0o600)
            replacement.listen(8)
            replacement.setblocking(False)
            inode = path.stat().st_ino
            with pytest.raises(ValueError):
                obj.start()
            assert path.stat().st_ino == inode
            assert obj.owner.published is None and obj.plan.member is None
            obj.close()
            assert path.stat().st_ino == inode


def test_service_close_never_closes_bound_manager_custody(setup):
    with service(setup) as (obj, _root, _p):
        obj.start()
        assert begin(setup, obj) == {"rejected": False}
        assert launch.c.command(setup["process"], operation="supply-publish") == {"rejected": False}
        assert launch.c.command(setup["process"], operation="supply-finish") == {"rejected": False}
        reader = obj.plan.member.plan.current_reader
        reader.authority = object()  # TEST ownership only, no native/OS/tenant authority.
        obj.close()
        assert not reader.closed and reader.controller is not None
        assert obj.creator.inspect().pid == os.getpid()  # Borrowed, never closed by service.
        assert obj.daemon_handle.inspect().pid == setup["process"].pid
        reader.close()  # TEST manager explicitly ends its own projection.
        launch.unclaimed(setup)


@pytest.mark.parametrize("mode", [0o711, 0o755])
def test_actual_containerd_readonly_parent_keeps_CID_and_listeners_private(setup, mode):
    with service(setup, parent_mode=mode) as (obj, _root, preparation):
        parent = Path(obj.layout.bundle_root)
        assert parent.stat().st_mode & 0o777 == mode
        with pytest.raises(ValueError):
            DirectoryPin.capture(str(parent))  # Existing private contract unchanged.
        assert setup["bundle"].stat().st_mode & 0o777 == 0o700
        obj.start()
        assert begin(setup, obj) == {"rejected": False}
        assert launch.c.command(setup["process"], operation="supply-publish") == {"rejected": False}
        assert preparation.graph.attempted and obj.plan.member.control.first is None
        assert parent.stat().st_mode & 0o777 == mode  # No installation chmod.
        assert all(
            Path(p).stat().st_mode & 0o777 == 0o700
            for p, pin in obj.directories
            if type(pin) is DirectoryPin
        )
        launch.unclaimed(setup)


def test_missing_native_access_rejects_before_any_service_listener_or_record(setup, monkeypatch):
    monkeypatch.setattr(installation.current, "capabilities", lambda: (0,) * 3)

    def unchanged(value):
        for name in ("directory", "source_root", "launch_root"):
            path = Path(getattr(value["layout"], name))
            assert not list(path.rglob("*.json"))
        assert not list(Path(value["layout"].directory).iterdir())
        assert not value["factory"]["preparation"].graph.attempted

    with pytest.raises(module.SandboxServiceError), service(setup, failed=unchanged):
        pytest.fail("published source with missing installed native access")
    launch.unclaimed(setup)


def test_metadata_worker_restart_and_close_do_not_require_fresh_native_access(setup, monkeypatch):
    with service(setup) as (obj, _root, _preparation):
        obj.start()
        path = Path(obj.layout.source_root, "enrollment/k8s.io", obj.plan.pod_uid + ".json")
        raw, inode = path.read_bytes(), path.stat().st_ino
        obj.stop_worker()
        monkeypatch.setattr(installation.current, "capabilities", lambda: (0,) * 3)
        obj.start()
        obj.stop_worker()
        obj.close()
        assert (path.read_bytes(), path.stat().st_ino) == (raw, inode)
        assert obj.plan.member is None and obj.closed


@pytest.mark.parametrize("mode", [0o770, 0o777, 0o771, 0o775])
def test_writable_bundle_parent_rejected_without_lease_or_publication(setup, mode):
    with pytest.raises(ValueError), service(setup, parent_mode=mode):
        pytest.fail("accepted writable TEST parent")
    launch.unclaimed(setup)


@pytest.mark.parametrize("change", ["mode", "inode", "owner"])
def test_readonly_parent_pin_replacement_cannot_rebase(setup, change):
    from dataclasses import replace

    with service(setup, parent_mode=0o711) as (obj, _root, _p):
        path, pin = obj.layout.bundle_root, obj.layout.bundle_root_pin
        if change == "mode":
            Path(path).chmod(0o755)
            with pytest.raises(ValueError):
                obj.start()
            Path(path).chmod(0o711)
        elif change == "inode":
            with tempfile.TemporaryDirectory(prefix="gp-parent-", dir="/tmp") as other:
                Path(other).chmod(0o711)
                with module.opened(other, directory=True) as fd, pytest.raises(ValueError):
                    pin.matches(fd)
        else:
            with module.opened(path, directory=True) as fd, pytest.raises(ValueError):
                replace(pin, owner=pin.owner + 1).matches(fd)
        assert obj.owner.published is None and obj.plan.member is None
        obj.current()


@pytest.mark.parametrize("role", ["directory", "source_root", "launch_root"])
def test_readonly_parent_pin_never_substitutes_private_role(setup, role):
    from dataclasses import replace

    def mutate(value):
        layout = value["layout"]
        value["layout"] = replace(layout, **{role + "_pin": layout.bundle_root_pin})

    with pytest.raises(ValueError), service(setup, mutate=mutate):
        pytest.fail("accepted broad parent pin for private role")
    launch.unclaimed(setup)
