"""Real CPU ELF/memfd/pidfd. No host role, root/GPU or physical authority."""

import fcntl
import hashlib
import os
import select
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent.scoped_runc import sealed_binary


@pytest.fixture
def binary(monkeypatch):
    raw = b"\x7fELF" + b"TEST immutable CPU bytes" * 32
    fd = os.memfd_create("TEST-sealed-executable", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    os.write(fd, raw)
    os.fchmod(fd, 0o500)
    identity = replace(
        peer.ShimIdentity.inspect_kernel(os.getpid()),
        executable_sha256=hashlib.sha256(raw).hexdigest(),
    )
    original_open = os.open

    def opened(path, flags, *args, **kwargs):
        if path == f"/proc/{identity.pid}/exe":
            return original_open(f"/proc/self/fd/{fd}", flags)
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(peer.os, "open", opened)
    try:
        yield fd, raw, identity
    finally:
        os.close(fd)


@pytest.mark.parametrize("seals", [0, 1, 2, 4, 8, 7, 11, 13, 14, 23])
def test_missing_full_write_grow_shrink_and_seal_never_becomes_a_pin(binary, seals):
    fd, _, identity = binary
    fcntl.fcntl(fd, 1033, seals)
    before = set(os.listdir("/proc/self/fd"))
    with pytest.raises(ValueError):
        peer._SealedKernelExecutable.capture(identity)
    assert set(os.listdir("/proc/self/fd")) == before


def test_real_seals_forbid_content_size_and_future_seal_changes_and_pin_hash_once(
    binary, monkeypatch
):
    fd, _, identity = binary
    fcntl.fcntl(fd, 1033, 15)
    before = set(os.listdir("/proc/self/fd"))
    calls, original = [], peer.executable_sha256

    def hashed(*args):
        calls.append(1)
        return original(*args)

    monkeypatch.setattr(peer, "executable_sha256", hashed)
    pin = peer._SealedKernelExecutable.capture(identity)
    try:
        assert pin is not None and len(calls) == 1
        with peer.os.fdopen(
            os.open(f"/proc/self/fd/{fd}", os.O_RDONLY | os.O_CLOEXEC), "rb"
        ) as current:
            for _ in range(5):
                assert (
                    pin.current(current.fileno(), identity.pid, 128 * 1024**2)
                    == identity.executable_sha256
                )
        assert len(calls) == 1 and not os.get_inheritable(pin.fd)
        for effect in [
            lambda: os.write(fd, b"x"),
            lambda: os.ftruncate(fd, 1),
            lambda: os.ftruncate(fd, 9999),
            lambda: fcntl.fcntl(fd, 1033, 16),
        ]:
            with pytest.raises(OSError):
                effect()
    finally:
        pin.close()
    pin.close()
    with pytest.raises(ValueError):
        pin.current(fd, identity.pid, 128 * 1024**2)
    assert set(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize(
    "fault",
    [
        "hash",
        "read",
        "foreign-PID",
        "fork",
        "field",
        "metadata",
        "inheritable",
        "readwrite",
        "bound",
        "same-bytes-new-inode",
    ],
)
def test_pin_drift_or_partial_failure_is_not_rebound_or_an_immutable_positive(
    binary, monkeypatch, fault
):
    fd, raw, identity = binary
    fcntl.fcntl(fd, 1033, 15)
    before = set(os.listdir("/proc/self/fd"))
    if fault in {"hash", "read"}:
        if fault == "hash":
            identity = replace(identity, executable_sha256="0" * 64)
        else:

            def denied(*_):
                raise OSError("TEST private value")

            monkeypatch.setattr(peer, "executable_sha256", denied)
        with pytest.raises((ValueError, OSError)):
            peer._SealedKernelExecutable.capture(identity)
        assert set(os.listdir("/proc/self/fd")) == before
        return
    pin = peer._SealedKernelExecutable.capture(identity)
    current = os.open(f"/proc/self/fd/{fd}", os.O_RDONLY | os.O_CLOEXEC)
    other = None
    try:
        pid, maximum = identity.pid, 128 * 1024**2
        if fault == "foreign-PID":
            pid += 1
        elif fault == "fork":
            monkeypatch.setattr(peer.os, "getpid", lambda: pin.owner_pid + 1)
        elif fault == "field":
            pin.sha256 = "0" * 64
        elif fault == "metadata":
            os.fchmod(fd, 0o400)
        elif fault == "inheritable":
            os.set_inheritable(pin.fd, True)
        elif fault == "readwrite":
            os.close(current)
            current = os.dup(fd)  # Original creator FD is O_RDWR despite sealed contents.
        elif fault == "bound":
            maximum = 64
        else:
            other = os.memfd_create(
                "TEST-same-bytes-new-inode", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING
            )
            os.write(other, raw)
            os.fchmod(other, 0o500)
            fcntl.fcntl(other, 1033, 15)
            os.close(current)
            current = os.open(f"/proc/self/fd/{other}", os.O_RDONLY | os.O_CLOEXEC)
        with pytest.raises(ValueError):
            pin.current(current, pid, maximum)
    finally:
        os.close(current)
        if other is not None:
            os.close(other)
        pin.close()
    assert set(os.listdir("/proc/self/fd")) == before


@pytest.fixture
def cpu_child():
    executable = Path("/usr/bin/python3").resolve()
    original = hashlib.sha256(executable.read_bytes()).hexdigest()
    before = set(os.listdir("/proc/self/fd"))
    with sealed_binary(str(executable), original) as sealed:
        child = subprocess.Popen(
            [
                f"/proc/self/fd/{sealed}",
                "-I",
                "-B",
                "-u",
                "-c",
                "import os,sys;print('ready',flush=True);command=sys.stdin.readline();\n"
                "if command == 'exec\\n':\n"
                " os.execv('/usr/bin/python3', ['/usr/bin/python3','-I','-B','-u','-c',"
                "\"import sys;print('exec-ready',flush=True);sys.stdin.readline()\"])\n",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            pass_fds=(sealed,),
        )
        try:
            assert (
                select.select([child.stdout], [], [], 10)[0]
                and child.stdout.readline() == b"ready\n"
            )
            yield child
        finally:
            if child.poll() is None:
                child.stdin.write(b"close\n")
                child.stdin.flush()
            assert child.wait(timeout=10) == 0
            for pipe in (child.stdin, child.stdout, child.stderr):
                pipe.close()
    assert set(os.listdir("/proc/self/fd")) == before


def test_actual_original_CPU_process_reuses_only_sealed_bytes_and_closes_both_FDs(
    cpu_child, monkeypatch
):
    original = peer.ShimIdentity.inspect_kernel(cpu_child.pid)
    before = set(os.listdir("/proc/self/fd"))
    calls, hashed = [], peer.executable_sha256

    def digest(*args):
        calls.append(1)
        return hashed(*args)

    monkeypatch.setattr(peer, "executable_sha256", digest)
    held = peer.KernelProcessHandle(original)
    try:
        assert len(calls) == 1 and held._sealed_executable is not None
        for _ in range(5):
            assert held.inspect() == original
        assert len(calls) == 1
        assert peer.ShimIdentity.inspect_kernel(cpu_child.pid) == original
        assert len(calls) == 2  # The standalone inspector still performs a fresh hash.
        assert cpu_child.poll() is None
    finally:
        held.close()
    held.close()
    with pytest.raises(peer.CRIPeerError):
        held.inspect()
    assert set(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize(
    "fault", ["birth", "parent", "state", "UID", "GID", "cgroup", "namespace", "boot"]
)
def test_sealed_bytes_do_not_cache_any_current_process_identity(cpu_child, monkeypatch, fault):
    original = peer.ShimIdentity.inspect_kernel(cpu_child.pid)
    with peer.KernelProcessHandle(original) as held:
        read, info = peer.bounded_read, peer.os.stat

        def changed(path):
            raw = read(path)
            if path == f"/proc/{cpu_child.pid}/stat" and fault in {"birth", "parent", "state"}:
                head, sep, tail = raw.rpartition(b") ")
                fields = tail.split()
                index = {"state": 0, "parent": 1, "birth": 19}[fault]
                fields[index] = b"Z" if fault == "state" else str(int(fields[index]) + 1).encode()
                return head + sep + b" ".join(fields)
            if path == f"/proc/{cpu_child.pid}/status" and fault in {"UID", "GID"}:
                name = b"Uid:" if fault == "UID" else b"Gid:"
                raw = (
                    b"\n".join(
                        name + b"\t1 1 1 1" if line.startswith(name) else line
                        for line in raw.splitlines()
                    )
                    + b"\n"
                )
            if path == f"/proc/{cpu_child.pid}/cgroup" and fault == "cgroup":
                return b"0::/TEST-foreign\n"
            if path == "/proc/sys/kernel/random/boot_id" and fault == "boot":
                return str(uuid4()).encode() + b"\n"
            return raw

        def namespace(path, *args, **kwargs):
            value = info(path, *args, **kwargs)
            if str(path).startswith(f"/proc/{cpu_child.pid}/ns/"):
                return SimpleNamespace(st_dev=value.st_dev + 1, st_ino=value.st_ino)
            return value

        monkeypatch.setattr(peer, "bounded_read", changed)
        if fault == "namespace":
            monkeypatch.setattr(peer.os, "stat", namespace)
        with pytest.raises(peer.CRIPeerError):
            held.inspect()
        assert cpu_child.poll() is None


def test_linked_mutable_executable_retains_fresh_hash_on_every_kernel_read(monkeypatch):
    original = peer.ShimIdentity.inspect_kernel(os.getpid())
    calls, hashed = [], peer.executable_sha256

    def digest(*args):
        calls.append(1)
        return hashed(*args)

    monkeypatch.setattr(peer, "executable_sha256", digest)
    with peer.KernelProcessHandle(original) as held:
        assert held._sealed_executable is None
        assert held.inspect() == held.inspect() == original
        assert len(calls) == 3


def test_process_exit_is_rejected_even_when_sealed_bytes_remain_held(cpu_child):
    with peer.KernelProcessHandle(peer.ShimIdentity.inspect_kernel(cpu_child.pid)) as held:
        cpu_child.stdin.write(b"close\n")
        cpu_child.stdin.flush()
        assert cpu_child.wait(timeout=10) == 0
        with pytest.raises(peer.CRIPeerError):
            held.inspect()


def test_sealed_close_failure_still_closes_original_pidfd(cpu_child, monkeypatch):
    held = peer.KernelProcessHandle(peer.ShimIdentity.inspect_kernel(cpu_child.pid))
    pinfd, pidfd = held._sealed_executable.fd, held.fd
    closed, original = [], peer.os.close

    def close(fd):
        original(fd)
        closed.append(fd)
        if fd == pinfd:
            raise OSError("TEST close failure")

    with monkeypatch.context() as patch:
        patch.setattr(peer.os, "close", close)
        with pytest.raises(OSError):
            held.close()
    assert closed == [pinfd, pidfd] and held.fd is None and held._sealed_executable.fd is None
    held.close()


def test_same_PID_birth_and_ELF_bytes_after_real_exec_do_not_rebind_original_pin(cpu_child):
    original = peer.ShimIdentity.inspect_kernel(cpu_child.pid)
    with peer.KernelProcessHandle(original) as held:
        cpu_child.stdin.write(b"exec\n")
        cpu_child.stdin.flush()
        assert select.select([cpu_child.stdout], [], [], 10)[0]
        assert cpu_child.stdout.readline() == b"exec-ready\n"
        # Same Python bytes and all externally recorded process fields. The
        # original sealed inode has nevertheless been replaced by a linked ELF.
        assert peer.ShimIdentity.inspect_kernel(cpu_child.pid) == original
        with pytest.raises(peer.CRIPeerError):
            held.inspect()
        assert cpu_child.poll() is None


def test_real_fork_child_cannot_use_inherited_pin_and_parent_remains_current(cpu_child):
    with peer.KernelProcessHandle(peer.ShimIdentity.inspect_kernel(cpu_child.pid)) as held:
        read, write = os.pipe2(os.O_CLOEXEC)
        forked = os.fork()
        if forked == 0:
            try:
                os.close(read)
                try:
                    held.inspect()
                except peer.CRIPeerError:
                    os.write(write, b"denied")
                held.close()  # Own inherited copies only, never parent copies.
                os._exit(0)
            except BaseException:
                os._exit(1)
        os.close(write)
        try:
            assert select.select([read], [], [], 10)[0]
            assert os.read(read, 32) == b"denied"
            assert os.waitpid(forked, 0)[1] == 0
            assert held.inspect() == held.original and cpu_child.poll() is None
        finally:
            os.close(read)


def test_competing_current_reads_reuse_one_original_hash_without_skipping_identity(
    cpu_child, monkeypatch
):
    original = peer.ShimIdentity.inspect_kernel(cpu_child.pid)
    calls, hashed = [], peer.executable_sha256

    def digest(*args):
        calls.append(1)
        return hashed(*args)

    monkeypatch.setattr(peer, "executable_sha256", digest)
    with peer.KernelProcessHandle(original) as held:
        with ThreadPoolExecutor(max_workers=8) as workers:
            assert list(workers.map(lambda _: held.inspect(), range(32))) == [original] * 32
        assert len(calls) == 1
