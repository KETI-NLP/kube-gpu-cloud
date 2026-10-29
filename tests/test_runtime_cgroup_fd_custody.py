"""Real cgroup2 FD retention/SCM_RIGHTS/own CPU child death; no native GPU authority."""

import fcntl
import os
import signal
import socket
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from gpu_platform_agent.runtime_cri_transport import receive, send
from gpu_platform_agent.runtime_kernel_end import cgroup_end
from gpu_platform_agent.runtime_sandbox_kernel import (
    CgroupHandle,
    CgroupIdentity,
    SandboxKernelError,
)


@pytest.fixture
def original():
    descriptor = os.open("/sys/fs/cgroup", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        yield descriptor, CgroupIdentity.read(descriptor)
    finally:
        os.close(descriptor)


def descriptors():
    result = {}
    for name in os.listdir("/proc/self/fd"):
        try:
            info = os.fstat(int(name))
        except OSError:
            continue  # The listdir's own already-closed directory FD.
        result[int(name)] = info.st_dev, info.st_ino, info.st_mode
    return result


@pytest.mark.parametrize("inheritable", [False, True])
def test_borrow_original_cgroup_FD_own_duplicate_preserve_borrowed_flags(original, inheritable):
    descriptor, identity = original
    os.set_inheritable(descriptor, inheritable)
    flags = fcntl.fcntl(descriptor, fcntl.F_GETFL)
    before = descriptors()
    held = CgroupHandle("/", identity, kernel_fd=descriptor)
    try:
        assert held.fd != descriptor and not os.get_inheritable(held.fd)
        assert held.inspect() == identity
        assert fcntl.fcntl(descriptor, fcntl.F_GETFL) == flags
        assert os.get_inheritable(descriptor) is inheritable
    finally:
        held.close()
        held.close()
    assert descriptors() == before and CgroupIdentity.read(descriptor) == identity


@pytest.mark.parametrize(
    "fault", ["bool", "negative", "stdio", "closed", "regular", "directory", "identity", "path"]
)
def test_received_descriptor_never_replaced_by_fresh_path_or_non_cgroup(original, tmp_path, fault):
    descriptor, identity = original
    invalid = {"bool": True, "negative": -1, "stdio": 0}.get(fault, descriptor)
    extra = None
    group = "/"
    if fault == "closed":
        invalid = os.dup(descriptor)
        os.close(invalid)
    elif fault in {"regular", "directory"}:
        if fault == "regular":
            path = tmp_path / "TEST-not-a-cgroup"
            path.write_bytes(b"TEST")
            extra = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
        else:
            extra = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        invalid = extra
    elif fault == "identity":
        identity = replace(identity, inode=identity.inode + 1)
    elif fault == "path":
        group = "/TEST-no-such-original-group"
    before = descriptors()
    try:
        with pytest.raises(SandboxKernelError, match="^RuntimeSandboxKernelRejected$"):
            CgroupHandle(group, identity, kernel_fd=invalid)
        assert descriptors() == before
        assert CgroupIdentity.read(descriptor) == original[1]
    finally:
        if extra is not None:
            os.close(extra)


@pytest.mark.parametrize("error_type", [OSError, KeyboardInterrupt, SystemExit])
def test_post_duplicate_failure_closes_own_copy_preserves_borrower_and_interruption(
    original, monkeypatch, error_type
):
    descriptor, identity = original
    before = descriptors()

    def interrupted(_self):
        raise error_type("TEST original capture interrupted")

    monkeypatch.setattr(CgroupHandle, "inspect", interrupted)
    with pytest.raises(SandboxKernelError if error_type is OSError else error_type):
        CgroupHandle("/", identity, kernel_fd=descriptor)
    assert descriptors() == before and CgroupIdentity.read(descriptor) == identity


def test_32_independent_receivers_keep_original_kernel_inode_without_shared_flag_changes(original):
    descriptor, identity = original
    before = descriptors()

    def retain(_):
        with CgroupHandle("/", identity, kernel_fd=descriptor) as held:
            return held.inspect(), os.get_inheritable(held.fd)

    with ThreadPoolExecutor(max_workers=16) as executor:
        assert list(executor.map(retain, range(32))) == [(identity, False)] * 32
    assert descriptors() == before and CgroupIdentity.read(descriptor) == identity


def test_actual_SCM_RIGHTS_copy_survives_own_CPU_sender_SIGKILL_without_return_authority(original):
    descriptor, identity = original
    before = descriptors()
    parent, child = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    pid = os.fork()
    if pid == 0:
        parent.close()
        try:
            send(child, {"TEST": "original-cgroup-copy-not-authority"}, 4096, (descriptor,))
            child.recv(1)  # CPU wait only; no native call, GPU, cgroup or service changes.
            os._exit(94)
        except BaseException:
            os._exit(95)
    child.close()
    pidfd = os.pidfd_open(pid)
    waited, held = False, None
    try:
        with receive(parent, 4096) as (record, fds):
            assert record == {"TEST": "original-cgroup-copy-not-authority"} and len(fds) == 1
            held = CgroupHandle("/", identity, kernel_fd=fds[0])
        signal.pidfd_send_signal(pidfd, signal.SIGKILL)  # Exact own TEST sender only.
        assert os.waitpid(pid, 0)[1] == signal.SIGKILL
        waited = True
        assert held.inspect() == identity and held.fd != descriptor
        with pytest.raises((ValueError, OSError)):
            cgroup_end(held)  # Root is not an ended member; absent events are not an end proof.
        held.close()
        held = None
        assert CgroupIdentity.read(descriptor) == identity
    finally:
        if held is not None:
            held.close()
        if not waited:
            try:
                signal.pidfd_send_signal(pidfd, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)
        parent.close()
        os.close(pidfd)
    assert descriptors() == before
