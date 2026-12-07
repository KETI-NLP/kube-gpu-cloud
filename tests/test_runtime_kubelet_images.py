"""Real OCI/full verification, original child/pidfd/SCM; GPU positives are absent.

The isolated manager metadata test retains the existing TEST first-envelope
seam. Writable native startup still rejects on this development host.
"""

import json
import os
import signal
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import copy
from dataclasses import asdict
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_kubelet_images as module
from gpu_platform_agent import runtime_kubelet_manager as manager_module
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
from gpu_platform_agent.runtime_kubelet_fd_custody import OriginalFrontendStartupRejected
from gpu_platform_agent.runtime_sandbox_image import SandboxImageError
from test_runtime_image import make_archive
from test_runtime_kubelet_manager import bound as bound
from test_runtime_kubelet_manager import bridge_binary as bridge_binary
from test_runtime_kubelet_manager import coordinator as coordinator
from test_runtime_kubelet_manager import declaration as declaration
from test_runtime_kubelet_manager import envelope as envelope
from test_runtime_kubelet_manager import managed as managed
from test_runtime_kubelet_manager import prepared as prepared
from test_runtime_kubelet_manager import target as target
from test_runtime_kubelet_manager import whole as whole


@pytest.fixture
def image_inputs(tmp_path):
    result = {}
    for role in ("sandbox", "application"):
        directory = tmp_path / role
        directory.mkdir(mode=0o700)
        archive, reference, *_ = make_archive(directory)
        result[role] = dict(archive=archive, reference=reference, architecture="amd64")
    return result


@pytest.fixture
def child(image_inputs):
    value = module.PreparedKubeletChild(image_inputs)
    try:
        value.prepare()
        yield value
    finally:
        if value.child is not None and value.run_attempted and value.child.poll() is None:
            signal.pidfd_send_signal(value.handle.fd, signal.SIGTERM)
            value.child.wait(10)
        value.close()


def test_one_full_verification_then_same_actual_object_selected_after_binding(
    image_inputs, monkeypatch
):
    original = module.SandboxImageApproval.from_archive
    calls = []

    def verify(**row):
        calls.append(row)
        return original(**row)

    monkeypatch.setattr(module.SandboxImageApproval, "from_archive", verify)
    prepared = module.PreparedExecutionImages(image_inputs)
    assert len(calls) == 2
    frame = object.__new__(OriginalGPUHostExecution)
    frame.resources, frame.resources_pin = {}, ()
    frame.prepared_images = prepared
    frame._retain("prepared_images", prepared)
    for _ in range(32):
        prepared.current()
        for role, row in image_inputs.items():
            assert frame._image(role, **row) is prepared.images[role]
    assert len(calls) == 2  # No post-reserve full archive scan.
    bad = image_inputs["application"] | {"reference": "foreign@sha256:" + "f" * 64}
    with pytest.raises(ValueError):
        frame._image("application", **bad)  # Actual central template must still match.
    assert len(calls) == 2


@pytest.mark.parametrize("role", ["sandbox", "application"])
@pytest.mark.parametrize(
    "fault", ["bytes", "inode", "mode", "object", "pid", "reference", "architecture"]
)
def test_original_objects_and_archive_incarnation_never_rebased(image_inputs, role, fault):
    prepared = module.PreparedExecutionImages(image_inputs)
    path = Path(image_inputs[role]["archive"])
    if fault == "bytes":
        with path.open("ab") as stream:
            stream.write(b"changed")
    elif fault == "inode":
        old = path.with_suffix(".original")
        path.rename(old)
        path.write_bytes(old.read_bytes())
    elif fault == "mode":
        path.chmod(0o644)
    elif fault == "object":
        prepared.images[role] = copy(prepared.images[role])
    elif fault == "pid":
        prepared.pid += 1
    else:
        object.__setattr__(prepared.images[role], fault, "foreign")
    with pytest.raises((ValueError, SandboxImageError)):
        prepared.current()


def test_fork_does_not_inherit_image_approval_or_parent_control(image_inputs, child):
    prepared = module.PreparedExecutionImages(image_inputs)
    pid = os.fork()
    if pid == 0:
        denied = 0
        for operation in (prepared.current, child.current, child.close):
            try:
                operation()
            except ValueError:
                denied += 1
        os._exit(0 if denied == 3 else 3)
    assert os.waitpid(pid, 0)[1] == 0
    prepared.current()
    child.check_images()


def test_actual_original_child_stays_alive_before_any_member_and_refreshes_32_times(child):
    first = child.child.pid, child.handle.fd, asdict(child.handle.inspect())
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(lambda _: child.check_images(), range(32))) == [None] * 32
    assert first == (child.child.pid, child.handle.fd, asdict(child.handle.inspect()))
    assert not child.run_attempted and child.state == "ready"
    with pytest.raises(ValueError):
        child.prepare()
    child.current()


@pytest.mark.parametrize("role", ["sandbox", "application"])
@pytest.mark.parametrize("fault", ["bytes", "inode", "mode"])
def test_changed_input_during_pre_reserve_wait_denies_in_same_child(
    child, image_inputs, role, fault
):
    path = Path(image_inputs[role]["archive"])
    if fault == "inode":
        old = path.with_suffix(".retained")
        path.rename(old)
        path.write_bytes(old.read_bytes())
    elif fault == "mode":
        path.chmod(0o644)
    else:
        with path.open("ab") as stream:
            stream.write(b"changed")
    with pytest.raises(ValueError):
        child.check_images()
    assert child.state == "checking" and not child.run_attempted
    with pytest.raises(ValueError):
        child.check_images()  # Lost/denied operation is not a new attempt.


def test_invalid_full_archive_denies_before_ready_and_no_restart(image_inputs):
    Path(image_inputs["application"]["archive"]).write_bytes(b"not OCI")
    child = module.PreparedKubeletChild(image_inputs)
    try:
        with pytest.raises(ValueError):
            child.prepare()
        original = child.child
        with pytest.raises(ValueError):
            child.prepare()
        assert child.child is original and child.state == "preparing" and not child.run_attempted
    finally:
        child.close()


def test_original_child_exit_cannot_be_adopted_as_ready_or_restarted(child):
    signal.pidfd_send_signal(child.handle.fd, signal.SIGTERM)
    child.child.wait(5)
    for operation in (child.current, child.prepare, child.check_images):
        with pytest.raises(ValueError):
            operation()
    assert not child.run_attempted


@pytest.mark.parametrize("field", ["handle", "child", "stop_requested", "raw"])
def test_held_child_handle_or_preparation_policy_cannot_be_rebased(child, field):
    original = getattr(child, field)
    replacements = dict(
        handle=child.parent, child=None, stop_requested=threading.Event(), raw=b"{}"
    )
    try:
        setattr(child, field, replacements[field])
        for operation in (child.current, child.duplicate_handle, child.close):
            with pytest.raises(ValueError):
                operation()
    finally:
        setattr(child, field, original)
    child.check_images()


def test_completed_preparation_ACK_loss_keeps_same_process_and_denies_replay(
    image_inputs, monkeypatch
):
    original_receive = module.receive
    child = module.PreparedKubeletChild(image_inputs)

    @contextmanager
    def lost(channel, limit):
        with original_receive(channel, limit) as reply:
            assert reply[0] == {"images_prepared": True, "authority": False}
            raise OSError("TEST completed reply lost")
            yield reply

    monkeypatch.setattr(module, "receive", lost)
    try:
        with pytest.raises(OSError):
            child.prepare()
        original = child.child
        assert original.poll() is None and child.state == "preparing"
        with pytest.raises(ValueError):
            child.prepare()
        assert child.child is original and not child.run_attempted
    finally:
        child.close()  # Only original image-only child, no native/start attempt.


def test_descriptor_ACK_loss_never_replays_or_releases_original_FDs(child, monkeypatch):
    original_receive = module.receive
    with socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)[0] as original:
        # Only disposable self metadata FDs, not a real kubelet/member claim.
        fds = dict.fromkeys(module.ROLES, original.fileno())

        @contextmanager
        def lost(channel, limit):
            with original_receive(channel, limit) as reply:
                assert set(reply[0]["descriptors"]) == set(module.ROLES)
                raise OSError("TEST descriptor ACK lost")
                yield reply

        monkeypatch.setattr(module, "receive", lost)
        with pytest.raises(OSError):
            child.stage(fds)
        assert child.state == "descriptors" and child.child.poll() is None
        with pytest.raises(ValueError):
            child.stage(fds)
        assert not child.run_attempted
        os.fstat(original.fileno())


def test_run_send_uncertainty_refuses_discard_and_retry(child, monkeypatch):
    with socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)[0] as original:
        child.stage(dict.fromkeys(module.ROLES, original.fileno()))
        monkeypatch.setattr(
            module, "send", lambda *_a, **_k: (_ for _ in ()).throw(OSError("TEST send unknown"))
        )
        with pytest.raises(OSError):
            child.run("/TEST/no-input", "/TEST/no-control", "{}", None)
        assert child.run_attempted and child.state == "running" and child.child.poll() is None
        for operation in (
            child.close,
            lambda: child.run("/TEST/no-input", "/TEST/no-control", "{}", None),
        ):
            with pytest.raises(ValueError):
                operation()
        # Fixture teardown uses original pidfd; product did not auto-retry,
        # signal or infer death/physical release from the missing send result.


def test_close_owns_only_its_duplicates_and_is_idempotent(image_inputs):
    before = len(os.listdir("/proc/self/fd"))
    for _ in range(4):
        child = module.PreparedKubeletChild(image_inputs)
        child.prepare()
        child.close()
        child.close()
        assert child.child.poll() is not None
    assert len(os.listdir("/proc/self/fd")) == before


def test_input_loss_during_pre_reserve_image_IO_stops_only_same_unbound_child(
    image_inputs, monkeypatch
):
    read_fd, write_fd = os.pipe()
    gate, release = threading.Event(), threading.Event()
    value = module.PreparedKubeletChild(image_inputs)
    lifetime = manager_module.OriginalInstallerInputLifetime(read_fd)
    lifetime.bind_preparation(value)
    original_send = module.send
    errors = []

    def pending(channel, request, *args):
        if "images" in request:
            gate.set()
            assert release.wait(5)
        return original_send(channel, request, *args)

    monkeypatch.setattr(module, "send", pending)

    def prepare():
        try:
            value.prepare()
        except Exception as error:
            errors.append(type(error))

    thread = threading.Thread(target=prepare)
    try:
        thread.start()
        assert gate.wait(5) and value.handle is not None and value.child.poll() is None
        os.close(write_fd)
        write_fd = None
        value.child.wait(5)  # Authoritative waitpid, not HUP-as-process/GPU-exit.
        assert lifetime.input_lost and value.stop_requested.is_set() and value.stop_attempted
        assert not value.run_attempted
        release.set()
        thread.join(5)
        assert not thread.is_alive() and errors
        with pytest.raises(ValueError):
            value.prepare()
    finally:
        release.set()
        thread.join(5)
        value.close()
        lifetime.close()
        if write_fd is not None:
            os.close(write_fd)
        os.close(read_fd)


def test_failed_initial_child_pidfd_closes_private_gate_without_numeric_signal(
    image_inputs, monkeypatch
):
    value = module.PreparedKubeletChild(image_inputs)
    original_handle = module.KernelProcessHandle

    def denied(identity, **kwargs):
        assert identity.pid != os.getpid()
        raise ValueError("TEST original child pidfd unavailable")

    monkeypatch.setattr(module, "KernelProcessHandle", denied)
    try:
        with pytest.raises(ValueError):
            value.prepare()
        assert value.child is not None and value.handle is None and not value.run_attempted
        monkeypatch.setattr(
            module.signal, "pidfd_send_signal", lambda *_: pytest.fail("unheld PID signal")
        )
        value.close()
        assert value.child.poll() is not None and value.closed
    finally:
        monkeypatch.setattr(module, "KernelProcessHandle", original_handle)
        value.close()


def test_unknown_image_only_TERM_is_not_retried_or_interpreted_as_exit(child, monkeypatch):
    original = module.signal.pidfd_send_signal
    calls = []

    def unknown(fd, sig):
        calls.append((fd, sig))
        raise OSError("TEST TERM outcome unknown")

    monkeypatch.setattr(module.signal, "pidfd_send_signal", unknown)
    try:
        with pytest.raises(OSError):
            child.request_stop()
        assert child.child.poll() is None and not child.request_stop()
        assert len(calls) == 1 and child.stop_attempted and not child.run_attempted
        assert not child.closed
    finally:
        original(child.handle.fd, signal.SIGTERM)  # Own disposable fixture only.
        child.child.wait(5)


@pytest.mark.parametrize("reject_before_publication", [False, True])
def test_same_prepared_child_is_used_by_original_manager_and_real_SCM(
    managed, child, monkeypatch, tmp_path, reject_before_publication
):
    # Same explicit TEST first-envelope seam as the existing metadata suite;
    # native writes/GPU/central authority are not supplied by this fixture.
    old = managed["manager"]
    os.chmod(os.path.dirname(managed["primary"][0].getpeername()), 0o711)
    assert manager_module._BOOTSTRAP != module._BOOTSTRAP
    # The child above has already imported the fixed product. Install the TEST
    # seam in its original bootstrap instead, before preparing a NEW fixture.
    child.close()
    test_envelope = (
        "def fail(_): raise ValueError('TEST private rejection detail')\n"
        "TEST_first._validate_launch_envelope=fail\n"
        if reject_before_publication
        else "TEST_first._validate_launch_envelope=lambda _:None\n"
    )
    bootstrap = module._BOOTSTRAP.replace(
        "from gpu_platform_agent.runtime_kubelet_images import serve_child",
        "from gpu_platform_agent import runtime_kubelet_command as TEST_first\n"
        + test_envelope
        + "from gpu_platform_agent.runtime_kubelet_images import serve_child",
    )
    monkeypatch.setattr(module, "_BOOTSTRAP", bootstrap)
    value = module.PreparedKubeletChild(json.loads(child.raw))
    manager = None
    try:
        value.prepare()
        original = value.child
        manager = manager_module.OriginalKubeletManager(
            old.value,
            managed["guard"],
            kubelet=managed["kubelet"],
            primary=managed["primary"],
            publication_path=str(tmp_path / "prepared.sock"),
            child_inputs_file=str(tmp_path / "prepared.json"),
            image_child=value,
        )
        popen = module.subprocess.Popen
        spawned = []

        def no_second_frontend(argv, *args, **kwargs):
            assert manager_module._BOOTSTRAP not in argv
            spawned.append(argv)  # The existing native FD keeper remains allowed.
            return popen(argv, *args, **kwargs)

        monkeypatch.setattr(module.subprocess, "Popen", no_second_frontend)
        original_pidfd_open = manager_module.os.pidfd_open

        def no_reopen(pid, flags=0):
            assert pid != original.pid
            return original_pidfd_open(pid, flags)

        monkeypatch.setattr(manager_module.os, "pidfd_open", no_reopen)
        if reject_before_publication:
            with pytest.raises(OriginalFrontendStartupRejected) as caught:
                manager.start()
            diagnostic = caught.value.diagnostic
            assert diagnostic["error_type"] == "ValueError"
            assert diagnostic["authority"] is False
            assert any(loc["component"] == "kubelet-command" for loc in diagnostic["locations"])
            assert "private rejection detail" not in json.dumps(diagnostic)
            assert manager.resources is None and manager.native_receiver.held is None
            assert manager.child is original and manager.observe(milliseconds=5000)
            assert not Path(old.value["listener"]["path"]).exists()
            with pytest.raises(ValueError):
                manager.start()
            return
        held = manager.start()
        assert manager.child is original and value.run_attempted and held is manager.resources
        assert module.file_identity(os.fstat(manager.raw_pidfd)) == module.file_identity(
            os.fstat(value.handle.fd)
        )
        assert manager.observe(milliseconds=5000) and manager.child.returncode == 1
        assert manager.native_receiver is not None and manager.native_receiver.held is None
        with pytest.raises(ValueError):
            manager.start()
        with ThreadPoolExecutor(max_workers=8) as pool:

            def rejected(_):
                with pytest.raises(ValueError):
                    manager.start()

            list(pool.map(rejected, range(32)))
        assert original is manager.child
        assert len(spawned) == 1  # Existing metadata keeper, not another frontend.
    finally:
        if manager is not None and manager.child is not None and not manager.observe():
            signal.pidfd_send_signal(manager.raw_pidfd, signal.SIGTERM)
            manager.child.wait(10)
        if manager is not None:
            manager.close()
        value.close()
