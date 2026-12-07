"""Actual isolated product child -> first serve -> manager SCM_RIGHTS custody.

Native startup is intentionally denied by the real unprivileged envelope.
Bootstrap/native declarations are TEST, never actual allocation/fence authority.
"""

import fcntl
import json
import os
import signal
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

import pytest
import test_runtime_kubelet_whole_resources as fixtures
from gpu_platform_agent import authority_relay
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_kubelet_fd_custody as publication
from gpu_platform_agent import runtime_kubelet_manager as module
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionError,
    RuntimePermissionRemote,
)
from runtime_member_fixture import member_fixture
from test_runtime_kubelet_resources import custody
from test_runtime_member_resolution_startup import pending

target = fixtures.target
declaration = fixtures.declaration
coordinator = fixtures.coordinator
prepared = fixtures.prepared
bridge_binary = fixtures.bridge_binary
envelope = fixtures.envelope
bound = fixtures.bound
whole = fixtures.whole


def TEST_first_publication_child(monkeypatch):
    """Metadata-only child fixture; REAL writable-S1/native rejection remains."""
    original_import = "from gpu_platform_agent.runtime_kubelet_manager import serve_original_child"
    monkeypatch.setattr(
        module,
        "_BOOTSTRAP",
        module._BOOTSTRAP.replace(
            original_import,
            "from gpu_platform_agent import runtime_kubelet_command as TEST_first\n"
            "TEST_first._validate_launch_envelope=lambda _:None\n" + original_import,
        ),
    )


@pytest.fixture
def pending_parent(whole, prepared, tmp_path, monkeypatch):
    """Original kernel custody real; central/member/opaque/native positives TEST."""
    TEST_first_publication_child(monkeypatch)
    bound_value, write, primary, _ = whole
    value = deepcopy(bound_value)
    execution, member = pending(value["startup"]["execution"])
    token, kube_token, ca = [tmp_path / name for name in ("op.token", "kube.token", "ca.pem")]
    for path, raw in ((token, b"operator-TEST"), (kube_token, b"kube-TEST"), (ca, b"CA-TEST")):
        path.write_bytes(raw)
        path.chmod(0o600)
    execution["permission"].update(token_file=str(token), ca_file=str(ca))
    execution["kubernetes"].update(token_file=str(kube_token), ca_file=str(ca))
    execution["source"]["transport"]["ca_file"] = str(ca)
    value["startup"]["execution"] = execution
    graph, _, objects, _ = member_fixture(member)
    remote_calls = []
    original = authority_relay.AuthorityRemote
    monkeypatch.setattr(
        authority_relay,
        "AuthorityRemote",
        lambda *_a, **_kw: original("allocation", "http://127.0.0.1", "TEST"),
    )

    def resolved(_self, selector, *, current):
        current()
        remote_calls.append(("resolve", deepcopy(selector)))
        current()
        return member, graph.prepared

    def refreshed(_self, target, *, current):
        current()
        assert target == member
        remote_calls.append(("prepare", target.sha256))
        current()
        return graph.prepared

    monkeypatch.setattr(RuntimePermissionRemote, "resolve_member", resolved)
    monkeypatch.setattr(RuntimePermissionRemote, "prepare_member", refreshed)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: graph.upstream)
    os.chmod(primary[0].getpeername(), 0o600)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        managers = []

        def construct():
            manager = module.OriginalKubeletManager(
                value,
                guard,
                kubelet=prepared["values"]["kubelet"],
                primary=primary,
                publication_path=str(tmp_path / "pending.sock"),
                child_inputs_file=str(tmp_path / "pending-child.json"),
            )
            managers.append(manager)
            return manager

        yield dict(
            value=value,
            guard=guard,
            construct=construct,
            calls=remote_calls,
            token=token,
            kube_token=kube_token,
            ca=ca,
            graph=graph,
            objects=objects,
            paths=[tmp_path / name for name in ("pending.sock", "pending-child.json")],
        )
        for manager in managers:
            if manager.child is not None and not manager.closed and not manager.observe():
                signal.pidfd_send_signal(manager.raw_pidfd, signal.SIGTERM)
                manager.child.wait(10)
            manager.close()


def test_native_receiver_pinned_before_metadata_ACK_and_kept_after_child_exit(managed, monkeypatch):
    from gpu_platform_agent.runtime_native_fd_keeper import OriginalNativeFDKeeper

    manager = managed["manager"]
    original = publication.OriginalFrontendCustodian.accept
    initialize_keeper = OriginalNativeFDKeeper.__init__
    calls = []

    def initialize(keeper, path):
        assert manager.child is None
        initialize_keeper(keeper, path)
        calls.append("keeper-ready")

    def accept(receiver, channel):
        assert manager.native_receiver is not None
        assert manager.native_receiver.thread.ident is None
        calls.append("before-ACK")
        return original(receiver, channel)

    monkeypatch.setattr(OriginalNativeFDKeeper, "__init__", initialize)
    monkeypatch.setattr(publication.OriginalFrontendCustodian, "accept", accept)
    manager.start()
    assert calls == ["keeper-ready", "before-ACK"]
    assert manager.native_receiver.thread.ident is not None
    assert manager.observe(milliseconds=5000)
    # Actual unprivileged child never reached native startup. TEST marker only
    # exercises the parent's refusal to discard hypothetical retained handles.
    manager.native_receiver.held = object()
    try:
        with pytest.raises(ValueError):
            manager.close()
        assert not manager.closed and not manager.resources.closed
    finally:
        manager.native_receiver.held = None
    manager.close()
    assert manager.closed and manager.native_receiver.closed


@pytest.mark.parametrize("operation", ["cleanup_original", "recover_original_raw"])
def test_missing_original_native_custody_after_actual_child_exit_never_opens_source_or_Owned(
    managed, monkeypatch, operation
):
    from gpu_platform_agent import runtime_host_owned_command as owned

    manager = managed["manager"]
    manager.start()
    assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
    monkeypatch.setattr(owned, "_configured", lambda *_a, **_k: pytest.fail("Owned/source IO"))
    with pytest.raises(ValueError):
        getattr(manager, operation)()
    assert manager.native_receiver.held is None


def test_original_Owned_declaration_is_derived_from_validated_startup_not_caller_paths(managed):
    import threading

    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    manager = managed["manager"]
    startup = command.inputs(manager.value)[1]
    parent = object.__new__(OriginalNativeCustodian)
    parent.pid, parent.lock = os.getpid(), threading.RLock()
    parent.startup, parent.custody = module.canonical(startup), managed["guard"]
    snapshot = {"TEST_original_S1_replay": True}
    parent.recovery_original = lambda: (
        {},
        {},
        snapshot,
    )  # Origin proof TEST, full wire decoder real.
    parent.seal_original_inventory = lambda: "TEST metadata cutoff port"
    parent.cleanup_snapshot = lambda: snapshot  # Same origin-proof TEST port as above.
    value = parent.owned_declaration()
    assert value["startup"] == startup and value["expected_snapshot_sha256"] == publication.digest(
        snapshot
    )
    policy = value["permissions"]
    assert policy["origin"] == startup["execution"]["permission"]["server"].rstrip("/")
    assert policy["token_file"] == startup["execution"]["permission"]["token_file"]
    assert policy["kind"] == "allocation"


@pytest.fixture
def pinned_manager(managed):
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs

    old = managed["manager"]
    args = _journal_inputs(command.inputs(old.value)[1])
    writer = S1InstallJournal(**args)  # Own fresh TEST S1, equivalent to prepared FIRST metadata.
    reader = S1InstallJournal(**args, read_only=True)
    manager = module.OriginalKubeletManager(
        old.value,
        managed["guard"],
        kubelet=managed["kubelet"],
        primary=managed["primary"],
        publication_path=old.publication_path,
        child_inputs_file=old.child_inputs_file,
        original_s1=reader,
    )
    try:
        yield manager, reader, writer
    finally:
        if manager.child is not None and not manager.closed and not manager.observe():
            signal.pidfd_send_signal(manager.raw_pidfd, signal.SIGTERM)  # Own disposable TEST only.
            manager.child.wait(10)
        manager.close()
        reader.close()
        writer.close()


def test_original_S1_is_borrowed_before_ACK_and_survives_child_exit(pinned_manager, monkeypatch):
    manager, reader, _ = pinned_manager
    pin, before = reader.read_view_pin, reader.host_read()
    accept = publication.OriginalFrontendCustodian.accept

    def checked(receiver, channel):
        assert manager.native_receiver.original_s1 is reader
        assert manager.native_receiver.initial_s1_pin == manager.native_receiver.s1_pin == pin
        assert reader.host_read() == before
        return accept(receiver, channel)

    monkeypatch.setattr(publication.OriginalFrontendCustodian, "accept", checked)
    manager.start()
    assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
    # Actual unprivileged producer never created native units or a member.
    assert reader.host_read() == before
    with pytest.raises(KeyError):
        manager.native_receiver.cleanup_snapshot()  # Missing Known creator is not fabricated.
    manager.close()
    assert reader.host_read() == before  # Borrowed S1 remains alive in the original frame.


@pytest.mark.parametrize("fault", ["same-bytes-replacement", "closed", "history-before-start"])
def test_prepared_original_S1_drift_denies_before_child_spawn(pinned_manager, monkeypatch, fault):
    manager, reader, writer = pinned_manager
    if fault == "same-bytes-replacement":
        path = reader.directory / "s1-install.sqlite"
        copy = path.with_suffix(".TEST-copy")
        copy.write_bytes(path.read_bytes())
        copy.chmod(0o600)
        os.replace(copy, path)  # Only disposable fixture bytes; never production DB.
    elif fault == "closed":
        reader.close()
    else:
        from test_nri_s1_install_journal import response
        from test_runtime_gpu_host_bootstrap import plan

        # This fixture is legacy observer-backed S1, unlike the production
        # node bootstrap. Its existing K8s metadata prerequisites remain strict.
        for row in writer.items:
            writer.begin_create(row)
            writer.record_response(row, response(row))
        writer.begin_host_install(plan(writer).record(), "parent")  # TEST metadata only.
    monkeypatch.setattr(module.subprocess, "Popen", lambda *_a, **_k: pytest.fail("new child"))
    import sqlite3

    with pytest.raises((ValueError, sqlite3.ProgrammingError)):
        manager.start()
    assert manager.child is None and not manager.attempted
    assert not Path(manager.publication_path).exists()


def test_pending_member_resolves_once_then_32_starts_use_same_original_child(pending_parent):
    s = pending_parent
    before = module.canonical(s["value"])
    manager = s["construct"]()
    assert [c[0] for c in s["calls"]] == ["resolve", "prepare"]
    assert module.canonical(s["value"]) == before
    execution = manager.value["startup"]["execution"]
    assert execution["profile"] == s["value"]["startup"]["execution"]["bound_profile"]
    assert "member_selector" not in execution and "binding" in execution
    for key in (
        "source",
        "permission",
        "kubernetes",
        "native",
        "sandbox",
        "gpu",
        "network",
        "caller",
        "rpc",
    ):
        assert module.canonical(execution[key]) == module.canonical(
            s["value"]["startup"]["execution"][key]
        )
    assert all(not p.exists() for p in s["paths"])

    def start(_):
        try:
            return manager.start()
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(start, range(32)))
    assert sum(r is not None for r in results) == 1
    assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
    assert [c[0] for c in s["calls"]] == ["resolve", "prepare"]
    assert (
        json.loads(Path(manager.child_inputs_file).read_bytes())["startup"]
        == manager.value["startup"]
    )
    assert not list(Path(manager.value["startup"]["journal"]["directory"]).glob("*.sqlite"))
    manager.resources.current()  # Original copies survive the denied producer's exit.


@pytest.mark.parametrize("bad", ["profile", "extra", "actor", "kubelet", "primary"])
def test_pending_original_mismatch_rejects_before_credentials_or_remote(pending_parent, bad):
    s = pending_parent
    value = s["value"]
    if bad == "profile":
        value["profile"] = command.WHOLE_PROFILE
    elif bad == "extra":
        value["resource_publication"] = {}
    else:
        actor = value["actor"] if bad == "actor" else value[bad]["identity"]
        actor["start_ticks"] += 1
    with pytest.raises(ValueError):
        s["construct"]()
    assert not s["calls"] and all(not p.exists() for p in s["paths"])
    assert len(s["guard"].files) == 1


@pytest.mark.parametrize("bad", ["Pod", "404", "revoked", "lost", "token-change", "input-change"])
def test_pending_failure_never_spawns_binds_or_opens_S1(pending_parent, monkeypatch, bad):
    s = pending_parent
    if bad == "Pod":
        next(v for v in s["objects"].values() if v["kind"] == "Pod")["metadata"]["uid"] = (
            "22222222-2222-4222-8222-222222222222"
        )
    elif bad == "404":
        monkeypatch.setattr(
            s["graph"].upstream, "request", lambda *a: (_ for _ in ()).throw(OSError("TEST absent"))
        )
    elif bad == "revoked":
        monkeypatch.setattr(
            RuntimePermissionRemote,
            "prepare_member",
            lambda *a, **k: (_ for _ in ()).throw(RuntimePermissionError()),
        )
    else:
        original = RuntimePermissionRemote.resolve_member

        def fail(self, selector, *, current):
            result = original(self, selector, current=current)
            if bad == "lost":
                raise RuntimePermissionError()
            path = s["token"] if bad == "token-change" else Path(s["guard"].files[0][0])
            path.write_bytes(b"TEST changed original")
            current()
            return result

        monkeypatch.setattr(RuntimePermissionRemote, "resolve_member", fail)
    monkeypatch.setattr(module.subprocess, "Popen", lambda *a, **k: pytest.fail("spawn"))
    with pytest.raises((ValueError, OSError)):
        s["construct"]()
    assert all(not p.exists() for p in s["paths"])
    assert not list(Path(s["value"]["startup"]["journal"]["directory"]).glob("*.sqlite"))


@pytest.mark.parametrize("key", ["token", "kube_token", "ca"])
def test_pending_retained_credentials_replaced_after_resolution_deny_before_bind(
    pending_parent, monkeypatch, key
):
    s = pending_parent
    manager = s["construct"]()
    s[key].write_bytes(b"TEST no cached permission")
    monkeypatch.setattr(module.subprocess, "Popen", lambda *a, **k: pytest.fail("spawn"))
    with pytest.raises(ValueError):
        manager.start()
    assert not manager.attempted and all(not p.exists() for p in s["paths"])


def test_new_readonly_manager_resolution_rechecks_central_after_original_is_closed(
    pending_parent, monkeypatch
):
    s = pending_parent
    first = s["construct"]()
    first.close()
    monkeypatch.setattr(
        RuntimePermissionRemote,
        "resolve_member",
        lambda *a, **k: (_ for _ in ()).throw(RuntimePermissionError()),
    )
    with pytest.raises(RuntimePermissionError):
        s["construct"]()
    assert all(not p.exists() for p in s["paths"])


@pytest.fixture
def managed(whole, prepared, tmp_path, monkeypatch):
    value, write, primary, _ = whole
    os.chmod(primary[0].getpeername(), 0o600)
    # Actual development-host credentials lack rootful SYS_ADMIN. This suite
    # covers the metadata publication/FD lifetime only. Explicit TEST first
    # envelope seam in the isolated child preserves the REAL writable-S1/native
    # preflight below; it still denies before any native effect or journal.
    assert not module.envelope(os.getpid())[b"CapEff"] & (1 << 21)
    TEST_first_publication_child(monkeypatch)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        kubelet = prepared["values"]["kubelet"]
        manager = module.OriginalKubeletManager(
            value,
            guard,
            kubelet=kubelet,
            primary=primary,
            publication_path=str(tmp_path / "publish.sock"),
            child_inputs_file=str(tmp_path / "child.json"),
        )
        yield dict(manager=manager, guard=guard, value=value, primary=primary, kubelet=kubelet)
        # Only own disposable TEST process; never a node/daemon/GPU signal.
        if manager.child is not None and not manager.closed and not manager.observe():
            if manager.raw_pidfd is not None:
                signal.pidfd_send_signal(manager.raw_pidfd, signal.SIGTERM)
            else:
                manager.child.stdin.close()  # Denied pre-entry gate, no PID signal fallback.
            manager.child.wait(10)
        manager.close()


def test_actual_unprivileged_parent_denies_before_child_or_publication(managed, monkeypatch):
    from gpu_platform_agent import runtime_gpu_host_runtime

    s = managed
    manager = s["manager"]
    monkeypatch.setattr(
        command, "_validate_launch_envelope", runtime_gpu_host_runtime._validate_launch_envelope
    )
    monkeypatch.setattr(module.subprocess, "Popen", lambda *_a, **_k: pytest.fail("spawn"))
    with pytest.raises(ValueError):
        module.OriginalKubeletManager(
            s["value"],
            s["guard"],
            kubelet=s["kubelet"],
            primary=s["primary"],
            publication_path=manager.publication_path,
            child_inputs_file=manager.child_inputs_file,
        )
    assert manager.child is None and manager.resources is None
    assert not Path(manager.publication_path).exists()
    assert not Path(manager.child_inputs_file).exists()
    assert not Path(s["value"]["listener"]["path"]).exists()
    assert not list(Path(s["value"]["startup"]["journal"]["directory"]).glob("*.sqlite"))
    s["kubelet"].inspect()
    s["primary"][1].inspect()


def test_actual_product_child_first_serve_publishes_originals_before_native_denial(managed):
    s = managed
    manager = s["manager"]
    flags = fcntl.fcntl(s["primary"][0].fileno(), fcntl.F_GETFL)
    original_parent = module.canonical(s["value"])
    held = manager.start()
    assert held is manager.resources
    assert manager.observe(milliseconds=5000)
    assert manager.child.returncode == 1  # Real rootful preflight denies, not a readiness success.
    failure = json.loads(Path(manager.child_inputs_file + ".startup-failure.json").read_bytes())
    assert failure["stage"] == "configure-native-host"
    assert failure["authority"] is failure["diagnostic"]["authority"] is False
    held.current()
    inherited = held.inherited()
    assert module.identity(inherited["kubelet"]["identity"]) == s["kubelet"].inspect()
    assert module.identity(inherited["primary_origin"]["identity"]) == s["primary"][1].inspect()
    assert manager.record == original_parent and module.canonical(s["value"]) == original_parent
    first = json.loads(Path(manager.child_inputs_file).read_bytes())
    assert first["actor"]["pid"] == manager.child.pid
    assert first["resource_publication"]["manager_identity"] == json.loads(
        module.canonical(asdict(s["guard"].actor))
    )
    assert first["startup"] == json.loads(original_parent)["startup"]
    assert not list(Path(s["value"]["startup"]["journal"]["directory"]).glob("*.sqlite"))
    assert fcntl.fcntl(s["primary"][0].fileno(), fcntl.F_GETFL) == flags
    with pytest.raises(ValueError):
        manager.start()
    manager.close()
    assert Path(manager.publication_path).is_socket()
    assert Path(manager.child_inputs_file).is_file()
    assert Path(s["value"]["listener"]["path"]).is_socket()
    s["kubelet"].inspect()
    s["primary"][1].inspect()


def test_original_manager_watch_starts_after_single_threaded_host_install(managed, monkeypatch):
    manager = managed["manager"]
    original_import = "from gpu_platform_agent.runtime_kubelet_manager import serve_original_child"
    test_startup = """
from types import SimpleNamespace
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller
import threading

class TESTResource:
    def close(self):
        pass

class TESTRuntime:
    process = execution = None
    def __init__(self, host, *, native_publisher, **options):
        self.publisher = native_publisher
    def start(self, **options):
        self.publisher.manager_current()
        OriginalGPUHostInstaller._single_new_installer(SimpleNamespace(pid=os.getpid()))

class TESTExecution(TESTResource):
    def __init__(self, runtime, value):
        runtime.execution = self
    def prepare(self):
        if not any(t.name == 'original-manager-lifetime' for t in threading.enumerate()):
            raise TypeError('TEST watch did not start after native host install')
        raise RuntimeError('TEST expected stop before any real native launch')

command._configured = lambda *a, **k: (TESTResource(), TESTResource(), TESTResource(), {})
command.OriginalGPUHostRuntime = TESTRuntime
command.OriginalGPUHostExecution = TESTExecution
"""
    monkeypatch.setattr(
        module,
        "_BOOTSTRAP",
        module._BOOTSTRAP.replace(original_import, test_startup + original_import),
    )

    assert manager.start() is manager.resources
    assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
    failure = json.loads(Path(manager.child_inputs_file + ".startup-failure.json").read_bytes())
    assert failure["stage"] == "prepare-native-execution"
    assert failure["diagnostic"]["error_type"] == "RuntimeError"


def test_32_competing_manager_starts_launch_one_actual_child(managed):
    manager = managed["manager"]

    def attempt():
        try:
            return manager.start()
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _: attempt(), range(32)))
    assert sum(r is not None for r in results) == 1
    assert manager.resources is next(r for r in results if r is not None)
    assert manager.observe(milliseconds=5000)
    manager.current()


@pytest.mark.parametrize("leaf", ["publication", "inputs"])
def test_original_metadata_leaf_is_preserved_no_retry_or_adoption(managed, leaf):
    manager = managed["manager"]
    path = Path(manager.publication_path if leaf == "publication" else manager.child_inputs_file)
    path.write_bytes(b"TEST original unknown bytes")
    path.chmod(0o600)
    before = path.lstat()
    with pytest.raises(OSError):
        manager.start()
    assert path.lstat() == before and path.read_bytes() == b"TEST original unknown bytes"
    assert manager.resources is None and manager.attempted
    if manager.child is not None:
        assert manager.child.stdin.closed
        manager.child.wait(10)  # Bootstrap EOF before connect/first serve.
        assert manager.observe()
    with pytest.raises(ValueError):
        manager.start()


def test_pidfd_capture_failure_closes_gate_without_numeric_PID_signal(managed, monkeypatch):
    manager = managed["manager"]
    pidfd_open = module.os.pidfd_open

    def fail_frontend(pid, flags=0):
        if manager.child is not None and pid == manager.child.pid:
            raise OSError("TEST frontend pidfd unavailable")
        return pidfd_open(pid, flags)

    monkeypatch.setattr(module.os, "pidfd_open", fail_frontend)
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("no pidfd"))
    with pytest.raises(OSError):
        manager.start()
    assert manager.raw_pidfd is None and manager.child.stdin.closed
    manager.child.wait(10)
    assert manager.observe() and manager.resources is None
    manager.close()


def test_lost_publication_ACK_retains_copies_and_prevents_first_native_start(managed, monkeypatch):
    manager = managed["manager"]
    original = publication.send

    def lost(channel, value, limit, fds=()):
        if "metadata_only" in value:
            raise OSError("TEST lost publication ACK")
        return original(channel, value, limit, fds)

    monkeypatch.setattr(publication, "send", lost)
    with pytest.raises(OSError):
        manager.start()
    assert manager.resources is not None
    manager.child.wait(timeout=publication.STARTUP_WIRE_TIMEOUT + 5)
    assert manager.observe()
    manager.resources.current()
    assert manager.child.returncode == 1
    assert not list(Path(managed["value"]["startup"]["journal"]["directory"]).glob("*.sqlite"))


@pytest.mark.parametrize("bad", ["record", "path", "parent", "closed-kubelet"])
def test_manager_current_mutation_rejects_before_spawn(managed, monkeypatch, bad):
    manager = managed["manager"]
    monkeypatch.setattr(module.subprocess, "Popen", lambda *a, **k: pytest.fail("spawn"))
    if bad == "record":
        manager.value["frontend"]["timeout"] += 1
    elif bad == "path":
        manager.publication_path += "-foreign"
    elif bad == "parent":
        manager.parent = module.DirectoryPin(
            manager.parent.device,
            manager.parent.inode + 1,
            manager.parent.owner,
            manager.parent.mode,
        )
    else:
        # Own copied handle only; preserve the independently supplied fixture's original.
        with KernelProcessHandle(manager.kubelet.inspect(), kernel_fd=manager.kubelet.fd) as copy:
            manager.kubelet = copy
        with pytest.raises((ValueError, OSError)):
            manager.start()
        return
    with pytest.raises(ValueError):
        manager.start()
    assert manager.child is None and not manager.attempted


def test_unknown_stop_is_not_retried_and_live_close_cannot_discard_custody(managed, monkeypatch):
    manager = managed["manager"]
    monkeypatch.setattr(
        module,
        "_BOOTSTRAP",
        "import os,time\nif os.read(0,1)!=b'1':raise SystemExit(1)\ntime.sleep(30)\n",
    )
    with pytest.raises(TimeoutError):
        manager.start()  # TEST gate opens but producer never connects/starts native.
    assert not manager.observe() and manager.resources is None
    original_signal = signal.pidfd_send_signal
    calls = []

    def unknown(fd, sig):
        calls.append((fd, sig))
        raise OSError("TEST unknown signal")

    with monkeypatch.context() as changed:
        changed.setattr(module.signal, "pidfd_send_signal", unknown)
        with pytest.raises(OSError):
            manager.stop()
        assert manager.stop() is False
        with pytest.raises(ValueError):
            manager.close()
    assert calls == [(manager.raw_pidfd, signal.SIGTERM)] and not manager.closed
    original_signal(manager.raw_pidfd, signal.SIGTERM)  # Only explicitly disposable TEST child.
    assert manager.observe(milliseconds=5000)


def test_substituted_pidfd_rejects_before_signal_and_does_not_close_foreign_FD(managed, tmp_path):
    manager = managed["manager"]
    manager.start()
    assert manager.observe(milliseconds=5000)
    with (tmp_path / "foreign").open("w+b") as file:
        original = os.fstat(file.fileno())
        os.dup2(file.fileno(), manager.raw_pidfd)
        try:
            with pytest.raises(ValueError):
                manager.observe()
            with pytest.raises(ValueError):
                manager.stop()
            with pytest.raises(ValueError):
                manager.close()
            assert os.fstat(manager.raw_pidfd) == original
            assert os.fstat(file.fileno()) == original
        finally:
            os.dup2(manager.publisher.fd, manager.raw_pidfd)  # Same still-held own PID object only.
    assert manager.observe()


@pytest.mark.parametrize("bad", ["type", "mixed", "profile"])
def test_official_original_kubelet_parameter_rejects_mixed_modes_before_S1(
    whole, prepared, monkeypatch, capfd, bad
):
    value, write, _, _ = whole
    kwargs = dict(original_kubelet=prepared["values"]["kubelet"])
    if bad == "type":
        kwargs["original_kubelet"] = object()
    elif bad == "mixed":
        kwargs.update(
            route_directory="/tmp/TEST",
            kubelet_fd=prepared["values"]["kubelet"].fd,
            kubelet_identity=value["kubelet"]["identity"],
        )
    else:
        value["profile"] = command.WHOLE_PROFILE
    monkeypatch.setattr(command, "_configured", lambda *a, **k: pytest.fail("S1"))
    assert command.run("--serve-kubelet", write(value), **kwargs) == 1
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    prepared["values"]["kubelet"].inspect()
