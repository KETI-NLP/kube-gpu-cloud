"""Real original local child/ELF/pidfds/S1; PID1/root/placement TEST projections.

No actual host units, GPU/BPF/member/fence/physical return/settlement.
"""

import json
import os
import signal
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
from types import SimpleNamespace

import pytest
import test_runtime_daemon_process as daemon_fixture
from gpu_platform_agent import runtime_daemon_process as process_module
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import digest
from test_runtime_daemon_process import sha
from test_runtime_gpu_host_install import case as case
from test_runtime_gpu_host_install import codec as codec
from test_runtime_gpu_host_install import host as host
from test_runtime_gpu_host_install import installed as installed
from test_runtime_gpu_host_install import target as target

REAL_INSPECT = ShimIdentity.inspect_kernel
REAL_FSTAT = os.fstat
daemon_elf = daemon_fixture.elf


@pytest.mark.parametrize("failure", [None, "parent", "creator", "self-custody", "creator-handle"])
def test_original_SELF_custody_before_daemon_and_failed_placement_never_retries(
    startup, monkeypatch, failure
):
    """Real original pidfd/S1/child; systemd and cgroup movement remain TEST.

    An operator Pod's leaf device policy is not a GPU preflight grant. Retain
    the existing parent -> creator -> original SELF -> daemon order instead
    of opening GPU devices or modifying that Pod's device filters here.
    """
    from gpu_platform_agent.runtime_host_owned_command import _Custody

    s, events = startup, []
    original_install = s.host.owner.install
    original_place = _Custody.place_self
    original_handle = s.host.owner.creator_handle
    original_process = runtime.OriginalDaemonProcess

    def install(role):
        events.append(role)
        if failure == role:
            s.host.controls["loss"] = role
        return original_install(role)

    def place(custody, host):
        events.append("self-custody")
        assert events == ["parent", "creator", "self-custody"]
        if failure == "self-custody":
            raise OSError("TEST custody response unavailable")
        original_place(custody, host)
        assert custody.self_placement[1].inspect().cgroup == host.plan.group("creator")

    def handle(**kwargs):
        events.append("creator-handle")
        assert kwargs["kernel_handle"] is custody.self_placement[1]
        if failure == "creator-handle":
            raise OSError("TEST original handle unavailable")
        return original_handle(**kwargs)

    def process(**kwargs):
        events.append("daemon")
        assert events == ["parent", "creator", "self-custody", "creator-handle", "daemon"]
        return original_process(**kwargs)

    monkeypatch.setattr(s.host.owner, "install", install)
    monkeypatch.setattr(_Custody, "place_self", place)
    monkeypatch.setattr(s.host.owner, "creator_handle", handle)
    monkeypatch.setattr(runtime, "OriginalDaemonProcess", process)
    with ExitStack() as stack:
        custody = _Custody(stack)
        custody.approve(s.host.plan.controller)
        original_fd = custody.handle.fd
        if failure is None:
            owner = s.session.start(self_custody=custody, **s.inputs)
            assert owner is s.session.owner
            assert custody.handle.fd == original_fd
            assert custody.self_placement[1].original.pid == os.getpid()
            assert owner.gpu_claims == {} and owner.gpu_boundary_installer is None
            assert s.session.stop() == 0
        else:
            with pytest.raises((OSError, ValueError)):
                s.session.start(self_custody=custody, **s.inputs)
            assert s.session.startup_stage == failure
            assert s.session.process is s.session.owner is None
            assert "daemon" not in s.host.journal.host_read()["operations"]
        before, head = list(events), s.host.journal.host_status()["event_head"]
        with pytest.raises(ValueError):
            s.session.start(self_custody=custody, **s.inputs)
        assert events == before and s.host.journal.host_status()["event_head"] == head
        assert s.host.journal.durable_status()["host_installation_pending"]


def test_closed_retained_inventory_denies_original_host_admission_without_GPU_effect(startup):
    from test_runtime_gpu_host_references import ref

    s = startup
    owner = s.session.start(**s.inputs)
    j, plan = s.host.journal, s.host.plan
    # TEST metadata reference only; this does not invent a signed GPU member.
    assert j.host_gpu_reference(plan.record(), ref((j, plan))) == "ReferenceDurable"
    state = j.host_read()["operations"]["gpu_references"]["response"]
    assert (
        j.host_gpu_reference(plan.record(), expected_inventory_sha256=digest(state))
        == "AdmissionClosed"
    )
    with pytest.raises(ValueError):
        s.session.current()
    assert not owner.gpu_claims and owner.gpu_boundary_installer is None
    assert s.session.stop() is not None  # Existing original metadata process only.


@pytest.fixture
def startup(host, daemon_elf, tmp_path, monkeypatch):
    h = host
    prefix = tmp_path / "original-daemon"
    prefix.mkdir(mode=0o700)
    for part in ("bin", "root", "state", "tmp"):
        (prefix / part).mkdir(mode=0o700)
    binary = prefix / "bin/containerd"
    binary.write_bytes(daemon_elf.read_bytes())
    binary.chmod(0o755)
    config = prefix / "runtime.toml"
    config.write_text(
        f'version=3\nroot="{prefix}/root"\nstate="{prefix}/state"\n[grpc]\naddress="{prefix}/state/containerd.sock"\n'
    )
    config.chmod(0o600)
    # Explicit TEST root filesystem projection; bytes/inodes/seals/real child
    # remain original. Product ownership checks are not relaxed for this host.
    original_fstat = os.fstat
    interpreter_path = os.readlink("/proc/self/exe")
    ancestors = {str(p) for p in prefix.parents if str(p).startswith("/tmp/")}

    def root_stat(fd):
        path = os.readlink(f"/proc/self/fd/{fd}")
        # The imported PID1 fixture's old directory FD number may be reused
        # by a real executable/pidfd. Only its STILL-matching path is projected.
        value = original_fstat(fd) if path == str(tmp_path) else REAL_FSTAT(fd)
        if (
            path in ancestors
            or path == str(prefix)
            or path.startswith(str(prefix) + "/")
            or path.startswith("/memfd:gpu-platform-")
            or path == interpreter_path
        ):
            fields = {name: getattr(value, name) for name in dir(value) if name.startswith("st_")}
            fields.update(st_uid=0, st_gid=0)
            return SimpleNamespace(**fields)
        return value

    monkeypatch.setattr(os, "fstat", root_stat)
    host_inspect = ShimIdentity.inspect_kernel
    interpreter_sha = REAL_INSPECT(os.getpid()).executable_sha256

    def projected(actual):
        # TEST Root placement ONLY. Original child PID/start/ELF/parent and pidfd are real.
        return replace(
            actual,
            boot_id=h.plan.scope.boot_id,
            uid=0,
            gid=0,
            cgroup=h.plan.group("creator"),
            namespaces=h.plan.controller.namespaces,
            executable_sha256=(
                h.plan.controller.executable_sha256
                if actual.executable_sha256 == interpreter_sha
                else actual.executable_sha256
            ),
        )

    def inspect(pid):
        if pid in {1, os.getpid()}:
            return host_inspect(pid)
        return projected(REAL_INSPECT(pid))

    kernel_read = KernelProcessHandle._read_identity

    def read_identity(handle):
        # The new sealed-ELF path still performs its real hash/seals/inode and
        # live pidfd checks. Project ONLY the same TEST root placement fields
        # as the legacy standalone inspector, after those checks have run.
        actual = kernel_read(handle)
        return actual if handle.original.pid in {1, os.getpid()} else projected(actual)

    read = process_module.bounded_read

    def cgroup(path):
        if path == "/proc/thread-self/cgroup":
            return b"0::" + h.controls["controller"].cgroup.encode() + b"\n"
        return read(path)

    monkeypatch.setattr(ShimIdentity, "inspect_kernel", inspect)
    monkeypatch.setattr(KernelProcessHandle, "_read_identity", read_identity)
    monkeypatch.setattr(process_module, "thread_namespaces", lambda: h.plan.controller.namespaces)
    monkeypatch.setattr(process_module, "bounded_read", cgroup)
    inputs = dict(
        binary=str(binary),
        binary_sha256=sha(binary),
        config=str(config),
        config_sha256=sha(config),
        prefix=str(prefix),
        prefix_pin=DirectoryPin.capture(str(prefix)),
        timeout=10,
    )
    session = runtime.OriginalGPUHostRuntime(h.owner)
    try:
        yield SimpleNamespace(host=h, session=session, inputs=inputs, prefix=prefix)
    finally:
        # Only the original TEST child; never another PID or an actual GPU cleanup proof.
        proc = session.process
        if proc is not None:
            if proc.child is not None and proc.child.poll() is None:
                signal.pidfd_send_signal(proc.raw_pidfd, signal.SIGKILL)
                proc.child.wait(timeout=10)
            proc.close()
        if session.owner is not None:
            session.owner.close()
        if session.creator is not None:
            session.creator.close()


def test_official_host_creator_daemon_same_S1_and_owned_stop_not_GPU_release(startup):
    s = startup
    owner = s.session.start(**s.inputs)
    assert owner is s.session.owner and owner.creator is s.session.creator
    assert owner.daemon_handle is s.session.process.daemon_handle
    assert owner.daemon_handle.inspect().parent_pid == os.getpid()
    for _ in range(3):
        s.session.current()  # Metadata workers use SAME original session/creator.
    assert [r[0] for r in s.host.controls["starts"]] == ["parent", "creator"]
    before = s.host.journal.host_status()["event_head"]
    with pytest.raises(ValueError):
        s.session.start(**s.inputs)
    with pytest.raises(ValueError):
        runtime.OriginalGPUHostRuntime(s.host.owner).start(**s.inputs)
    assert s.host.journal.host_status()["event_head"] == before
    assert s.session.stop() == 0 and s.session.stop() == 0
    state = s.host.journal.host_status()["operations"]["daemon"]
    assert state["exited"] and not s.session.status()["unknown_request_outcome"]
    assert all(
        s.session.status()[k] is False
        for k in (
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert s.host.journal.durable_status()["host_installation_pending"]
    s.session.close()


def test_original_daemon_diagnostics_derive_from_existing_S1_creator_without_new_request(startup):
    s = startup
    legacy = s.prefix / "original-daemon.private.log"
    legacy.write_bytes(b"TEST immutable previous lifecycle diagnostics")
    s.session.start(**s.inputs)
    state = s.host.journal.host_status()
    creator = identity(state["operations"]["creator"]["response"]["controller"])
    process = s.session.process
    assert creator == process.original
    assert process.log_leaf == process_module.diagnostic_leaf(creator)
    assert (s.prefix / process.log_leaf).is_file()
    assert set(state["operations"]["daemon"]["request"]) == {
        "binary",
        "binary_sha256",
        "config",
        "config_sha256",
        "prefix",
        "prefix_pin",
        "timeout",
        "execution_profile",
    }
    assert set(state["operations"]) == {"parent", "creator", "daemon"}
    s.session.current()
    assert s.session.stop() == 0
    assert legacy.read_bytes() == b"TEST immutable previous lifecycle diagnostics"
    assert not any(
        s.session.status()[key]
        for key in [
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        ]
    )


@pytest.mark.parametrize("phase", ["HostDaemonIntent", "HostDaemonKnown"])
@pytest.mark.parametrize("durable", [False, True])
def test_original_spawn_intent_response_loss_never_new_child_or_matching_adoption(
    startup, monkeypatch, phase, durable
):
    s = startup
    record = s.host.journal.host_daemon_event

    def loss(plan, request, step, value=None):
        if step == phase:
            if durable:
                record(plan, request, step, value)
            raise OSError("TEST daemon record reply lost")
        return record(plan, request, step, value)

    with monkeypatch.context() as patch:
        patch.setattr(s.host.journal, "host_daemon_event", loss)
        with pytest.raises(OSError):
            s.session.start(**s.inputs)
    child = s.session.process.child
    assert (child is None) == (phase == "HostDaemonIntent")
    with pytest.raises(ValueError):
        s.session.start(**s.inputs)
    if phase == "HostDaemonKnown":
        # Explicit original-child-only abort remains possible, without resolving spawn Unknown.
        assert s.session.stop() == 0
        assert s.host.journal.host_status()["unknown_request_outcome"] is (not durable)
    elif durable:
        with pytest.raises(ValueError):
            runtime.OriginalGPUHostRuntime(s.host.owner).start(**s.inputs)


@pytest.mark.parametrize("durable", [False, True])
def test_exit_record_loss_observes_only_original_Popen_no_second_signal(
    startup, monkeypatch, durable
):
    s = startup
    s.session.start(**s.inputs)
    record = s.host.journal.host_daemon_event

    def loss(plan, request, phase, value=None):
        if phase == "HostDaemonExited":
            if durable:
                record(plan, request, phase, value)
            raise OSError("TEST exit record reply lost")
        return record(plan, request, phase, value)

    with monkeypatch.context() as patch:
        patch.setattr(s.host.journal, "host_daemon_event", loss)
        with pytest.raises(OSError):
            s.session.stop()
    monkeypatch.setattr(s.session.process, "stop", lambda **_: pytest.fail("second termination"))
    assert s.session.stop() == 0
    assert not s.host.journal.host_status()["unknown_request_outcome"]


def test_stop_timeout_unknown_retains_original_live_child_no_resignal_or_release(
    startup, monkeypatch
):
    s = startup
    s.session.start(**s.inputs)
    monkeypatch.setattr(
        s.session.process, "stop", lambda **_: (_ for _ in ()).throw(TimeoutError("TEST"))
    )
    with pytest.raises(TimeoutError):
        s.session.stop()
    assert s.host.journal.durable_status()["unknown_request_outcome"]
    with pytest.raises(ValueError):
        s.session.stop()
    with pytest.raises(ValueError):
        s.session.close()
    assert s.session.process.child.poll() is None


@pytest.mark.parametrize("kind", ["claim", "boundary"])
def test_GPU_claim_or_root_installer_blocks_metadata_only_daemon_stop(startup, kind):
    s = startup
    owner = s.session.start(**s.inputs)
    if kind == "claim":
        owner.gpu_claims["TEST-existing-Unknown-device"] = ("TEST retained",)
    else:
        owner.gpu_boundary_installer = object()  # TEST retained failed installer slot.
    before = s.host.journal.host_status()
    with pytest.raises(ValueError):
        s.session.stop()
    assert s.host.journal.host_status() == before and s.session.process.child.poll() is None


def test_owned_stop_after_PID1_current_revocation_does_not_require_new_admission(startup):
    s = startup
    s.session.start(**s.inputs)
    s.host.controls["controller"] = replace(s.host.plan.controller, start_ticks=999)
    with pytest.raises(ValueError):
        s.session.current()
    assert s.session.stop() == 0
    assert s.session.status()["physical_release_verified"] is False


def test_session_owner_replacement_cannot_empty_original_GPU_claim_index(startup):
    s = startup
    original = s.session.start(**s.inputs)
    s.session.owner = runtime.OriginalDaemonCreator(
        s.session.creator, s.session.process.daemon_handle, s.host.plan.scope
    )
    try:
        with pytest.raises(ValueError):
            s.session.current()
        with pytest.raises(ValueError):
            s.session.stop()
    finally:
        s.session.owner.close()
        s.session.owner = original


def test_same_S1_daemon_INTENT_32_writers_single_winner(startup):
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_gpu_host_daemon import recorded

    s = startup
    s.host.owner.install("parent")
    s.host.owner.install("creator")
    creator = s.host.owner.creator_handle()
    process = process_module.OriginalDaemonProcess(creator=creator, **s.inputs)
    req = recorded(process)
    h = s.host

    def begin(_):
        journal = S1InstallJournal(h.directory, h.registered, h.items, h.attempt)
        try:
            return journal.host_daemon_event(h.plan.record(), req, "HostDaemonIntent")
        finally:
            journal.close()

    try:
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(begin, range(32)))
        assert results.count("IntentDurable") == 1 and results.count("UnknownRequestOutcome") == 31
        assert process.child is None and h.journal.durable_status()["unknown_request_outcome"]
    finally:
        process.close()
        creator.close()


def test_daemon_phase_replay_request_conflict_and_snapshot_detach(startup):
    s = startup
    s.session.start(**s.inputs)
    state = s.host.journal.host_status()["operations"]["daemon"]
    assert (
        s.host.journal.host_daemon_event(
            s.host.plan.record(), state["request"], "HostDaemonKnown", state["response"]
        )
        == "AlreadyRecorded"
    )
    state["request"]["binary_sha256"] = "f" * 64
    with pytest.raises(ValueError, match="S1HostDaemonChanged"):
        s.host.journal.host_daemon_event(s.host.plan.record(), state["request"], "HostDaemonIntent")
    assert s.session.process.child.poll() is None


def test_official_module_help_and_invalid_args_no_private_inputs_or_effects(monkeypatch, capsys):
    from gpu_platform_agent import nri_s1_pilot_admission

    monkeypatch.setattr(
        nri_s1_pilot_admission, "_private_json", lambda *_: pytest.fail("private input")
    )
    assert runtime.main(["--help"]) == 0
    assert "metadata supervision is not GPU authority" in capsys.readouterr().out
    assert runtime.main(["--import", "TEST"]) == 1


def test_private_module_readonly_inspection_same_S1_no_PID1_or_unit_effect(
    startup, monkeypatch, capsys
):
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_gpu_host_daemon import recorded

    s = startup
    s.session.start(**s.inputs)
    h = s.host
    value = {
        "journal": dict(
            directory=str(h.directory),
            registered=h.registered,
            items=h.items,
            attempt_id=h.attempt,
            pilot_target=None,
            admission_receipt_sha256=None,
            admission_expected_subject=None,
        ),
        "manager": dict(
            manager_sha256="a" * 64, library="/TEST/libsystemd.so", library_sha256="b" * 64
        ),
        "daemon": recorded(s.session.process),
    }
    path = s.prefix / "host.private.json"
    path.write_text(json.dumps(value))
    path.chmod(0o600)
    before = h.journal.host_status()
    with monkeypatch.context() as patch:
        patch.setattr(os, "fstat", REAL_FSTAT)  # Read-only CLI uses actual file owner.
        patch.setattr(ShimIdentity, "inspect_kernel", lambda *_: pytest.fail("PID1/process lookup"))
        assert runtime.main(["--inspect", str(path)]) == 0
    assert json.loads(capsys.readouterr().out) == before
    journal = S1InstallJournal(h.directory, h.registered, h.items, h.attempt, read_only=True)
    try:
        assert journal.host_status() == before
        with pytest.raises(ValueError, match="ReadOnly"):
            journal.host_daemon_event(h.plan.record(), s.session.request, "HostDaemonIntent")
    finally:
        journal.close()
    assert h.journal.host_status() == before
    s.session.stop()


@pytest.mark.parametrize("durable", [False, True])
def test_stop_intent_reply_loss_never_auto_resignal_or_clear(startup, monkeypatch, durable):
    s = startup
    s.session.start(**s.inputs)
    record = s.host.journal.host_daemon_event

    def loss(plan, request, phase, value=None):
        if phase == "HostDaemonStopIntent":
            if durable:
                record(plan, request, phase, value)
            raise OSError("TEST stop intent reply lost")
        return record(plan, request, phase, value)

    with monkeypatch.context() as patch:
        patch.setattr(s.host.journal, "host_daemon_event", loss)
        with pytest.raises(OSError):
            s.session.stop()
    assert s.session.process.child.poll() is None
    if durable:
        monkeypatch.setattr(s.session.process, "stop", lambda **_: pytest.fail("repeat signal"))
        with pytest.raises(ValueError):
            s.session.stop()
        assert s.session.status()["unknown_request_outcome"]
    else:
        assert s.session.stop() == 0  # Intent had no durable effect or signal.


def test_mutable_request_cannot_rebase_original_process_pin(startup):
    s = startup
    s.session.start(**s.inputs)
    timeout = s.session.request["timeout"]
    s.session.request["timeout"] = 9
    with pytest.raises(ValueError):
        s.session.current()
    with pytest.raises(ValueError):
        s.session.stop()
    s.session.request["timeout"] = timeout
    assert s.session.stop() == 0


@pytest.mark.parametrize("loss", [False, True, "preflight"])
def test_existing_GPU_installer_issuer_composition_same_original_handles_TEST_ports(
    startup, monkeypatch, loss
):
    # Wiring-only TEST ports; existing kernel/issuer suites test their real contracts.
    s = startup
    owner = s.session.start(**s.inputs)
    lease = SimpleNamespace(owner=owner)
    target = SimpleNamespace(scope=s.host.plan.scope, sha256="TEST-target")
    authority = SimpleNamespace(gpu_allocation_issuer=None)
    node = SimpleNamespace(
        handler=SimpleNamespace(native=SimpleNamespace(target=target), authority=authority)
    )
    calls = []
    policy = object()

    def preflight(supplied_lease, init, root, parent, rule):
        assert (supplied_lease, init, root, parent, rule) == (
            lease,
            s.host.manager.peer,
            s.host.owner.root,
            s.host.owner.groups["parent"],
            policy,
        )
        assert s.session.boundary is owner.gpu_boundary_installer is None
        calls.append("preflight")
        if loss == "preflight":
            raise ValueError("TEST original host FD/VMA census incomplete")

    class Boundary:
        def __init__(
            self,
            n,
            supplied_lease,
            init,
            root,
            parent,
            rule,
            *,
            kernel,
            link_kernel=None,
            link_pin_port=None,
        ):
            assert (n, supplied_lease, init, root, parent, rule) == (
                node,
                lease,
                s.host.manager.peer,
                s.host.owner.root,
                s.host.owner.groups["parent"],
                policy,
            )
            assert kernel == "TEST-kernel"
            assert link_kernel is link_pin_port is None  # Existing default is still legacy.
            self.policy, self.target, self.node, self.kernel = rule, target, n, kernel
            owner.gpu_boundary_installer = self
            calls.append("construct")

        def install(self):
            calls.append("install")
            if loss:
                raise OSError("TEST boundary retained failure")

        def rebind(self, n):
            assert n is node

        def custody_for(self, supplied_lease):
            assert supplied_lease is lease
            return SimpleNamespace(host_init=s.host.manager.peer, lease=supplied_lease)

    class Issuer:
        def __init__(self, n, custody):
            self.creation_lease, self.custody = custody.lease, custody
            n.handler.authority.gpu_allocation_issuer = self
            calls.append("issuer")

    monkeypatch.setattr(runtime, "OriginalGPUKernelInstaller", Boundary)
    monkeypatch.setattr(runtime, "preflight_host_fds", preflight)
    monkeypatch.setattr(runtime, "OriginalGPUAllocationIssuer", Issuer)
    # This test's node/kernel/issuer are TEST ports. Real retained member
    # bootstrap + S1 prereffect references are exercised by prepare_native.
    monkeypatch.setattr(s.session, "_retain_reference", lambda *_: None)
    if loss == "preflight":
        with pytest.raises(ValueError):
            s.session.configure_gpu(node, lease, policy, kernel="TEST-kernel")
        assert calls == ["preflight"]
        assert s.session.boundary is owner.gpu_boundary_installer is None
        assert authority.gpu_allocation_issuer is None and not owner.gpu_claims
        assert s.session.stop() == 0  # Original metadata-only cleanup still works.
        return
    if loss:
        with pytest.raises(OSError):
            s.session.configure_gpu(node, lease, policy, kernel="TEST-kernel")
        assert s.session.boundary is owner.gpu_boundary_installer
    else:
        issuer = s.session.configure_gpu(node, lease, policy, kernel="TEST-kernel")
        assert s.session.configure_gpu(node, lease, policy, kernel="TEST-kernel") is issuer
        assert calls == ["preflight", "construct", "install", "issuer", "install"]
    assert calls.count("construct") == 1
    with pytest.raises(ValueError):
        s.session.configure_gpu(node, SimpleNamespace(owner=object()), policy)
    with pytest.raises(ValueError):
        s.session.stop()  # Installer slot remains even with no claim.
