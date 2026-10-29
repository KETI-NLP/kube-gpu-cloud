"""Real CPU pidfd/cgroup2/SCM and signed SQLite; GPU/PID1 positives are TEST.

No native GPU operation, physical return, source or central settlement evidence.
"""

import fcntl
import os
import signal
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_native_fd_custody as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import receive, send
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
from test_runtime_cgroup_fd_custody import descriptors


@pytest.fixture
def original():
    with ExitStack() as stack:
        process = stack.enter_context(KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())))
        fd = os.open(
            "/sys/fs/cgroup" + process.original.cgroup, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
        )
        stack.callback(os.close, fd)
        # Actual original process cgroup, not the root or a TEST path projection.
        yield process, fd, CgroupIdentity.read(fd)


def test_real_received_original_kernel_copies_preserve_borrowed_flags(original):
    process, group, identity = original
    before = descriptors()
    flags = [fcntl.fcntl(fd, fcntl.F_GETFL) for fd in (process.fd, group)]
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right:
        send(left, {"original": True}, module.LIMIT, (process.fd, group))
        with receive(right, module.LIMIT) as (_, fds):
            held = module.RetainedNativeHandles(process.original, identity, fds)
        held.live()
        assert all(not os.get_inheritable(fd) for fd, _ in held.fd_pins)
        held.close()
        held.close()
    assert flags == [fcntl.fcntl(fd, fcntl.F_GETFL) for fd in (process.fd, group)]
    assert len(descriptors()) == len(before)


@pytest.mark.parametrize("fault", ["count", "reverse", "anchor", "group", "closed"])
def test_bad_original_handles_rejected_without_copy_leak(original, fault):
    process, group, identity = original
    fds = (process.fd, group)
    anchor = process.original
    if fault == "count":
        fds = (process.fd,)
    elif fault == "reverse":
        fds = tuple(reversed(fds))
    elif fault == "anchor":
        anchor = replace(anchor, start_ticks=anchor.start_ticks + 1)
    elif fault == "group":
        identity = replace(identity, inode=identity.inode + 1)
    else:
        closed = os.dup(group)
        os.close(closed)
        fds = process.fd, closed
    before = descriptors()
    with pytest.raises((ValueError, OSError)):
        module.RetainedNativeHandles(anchor, identity, fds)
    assert descriptors() == before


def test_retained_CPU_pidfd_survives_original_sender_SIGKILL(original):
    _, group, identity = original
    before = descriptors()
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    pid = os.fork()
    if pid == 0:
        try:
            left.close()
            anchor = ShimIdentity.inspect_kernel(os.getpid())
            with KernelProcessHandle(anchor) as process:
                from dataclasses import asdict

                send(right, asdict(anchor), module.LIMIT, (process.fd, group))
                right.recv(1)
            os._exit(0)
        except BaseException:
            os._exit(1)
    right.close()
    held = None
    try:
        with receive(left, module.LIMIT) as (record, fds):
            anchor = module.identity(record)
            held = module.RetainedNativeHandles(anchor, identity, fds)
        signal.pidfd_send_signal(held.anchor.fd, signal.SIGKILL)
        assert os.waitpid(pid, 0)[1] == signal.SIGKILL
        held.pins()  # No live process or fresh path required after original loss.
        assert os.readlink(f"/proc/self/fd/{held.anchor.fd}") == "anon_inode:[pidfd]"
    finally:
        if held is not None:
            held.close()
        left.close()
        try:
            os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            pass
    assert descriptors() == before


@pytest.fixture
def publisher(original, monkeypatch):
    process, _, _ = original
    with ExitStack() as stack:
        guard = _Custody(stack)
        guard.approve(process.original)
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        stack.enter_context(left)
        stack.enter_context(right)
        publisher = module.OriginalNativePublisher(guard, left, process)
        node, runtime = (
            SimpleNamespace(handler=SimpleNamespace(native=SimpleNamespace(target=object()))),
            object(),
        )
        record = dict(reference={"TEST": True}, kernel={"TEST": True})
        state = dict(head="a" * 64, operations={}, gpu_allocation_attempt=None)
        calls = []
        held = type(
            "TESTKernel", (), dict(anchor=process, group=process, inspect=lambda *_: None)
        )()
        # Typed native/root/S1 validation is covered separately; no actual GPU.
        monkeypatch.setattr(
            publisher, "_record", lambda *_: (deepcopy(record), deepcopy(state), held)
        )
        yield publisher, node, runtime, right, record, state, calls


def test_one_publication_32_competitors_no_retry_and_exact_ACK(publisher):
    p, node, runtime, server, record, _, calls = publisher

    def serve():
        with receive(server, module.LIMIT) as (query, fds):
            assert len(fds) == 2 and query["action"] == "retain"
            calls.append(query)
            send(server, module._ack(query), module.LIMIT)
        with receive(server, module.LIMIT) as (query, fds):
            assert not fds and query["action"] == "check"
            send(server, module._ack(query), module.LIMIT)

    thread = threading.Thread(target=serve)
    thread.start()

    def attempt(_):
        try:
            p.retain(runtime, node)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(32)))
    assert sum(results) == len(calls) == 1
    assert p.record == module.canonical(record) and p.node is node
    p.before_effect(runtime, node)
    thread.join(timeout=5)
    assert not thread.is_alive()


@pytest.mark.parametrize("fault", ["lost", "foreign", "extra_right"])
def test_unconfirmed_ACK_denies_effect_and_republication(publisher, fault):
    p, node, runtime, server, *_ = publisher
    received = []

    def serve():
        with receive(server, module.LIMIT) as (query, fds):
            received.extend(os.dup(fd) for fd in fds)  # TEST independent parent copies.
            if fault == "lost":
                server.shutdown(socket.SHUT_RDWR)
            else:
                answer = module._ack(query)
                if fault == "foreign":
                    answer["query_sha256"] = "0" * 64
                send(server, answer, module.LIMIT, received[:1] if fault == "extra_right" else ())

    before = descriptors()
    thread = threading.Thread(target=serve)
    thread.start()
    try:
        with pytest.raises((ValueError, OSError)):
            p.retain(runtime, node)
        thread.join(timeout=5)
        assert not thread.is_alive() and len(received) == 2
        assert p.record is p.node is None and p.attempted
        for action in (lambda: p.before_effect(runtime, node), lambda: p.retain(runtime, node)):
            with pytest.raises(ValueError):
                action()
        for fd in received:
            os.fstat(fd)  # Receiver originals survive lost ACK, never auto-discard.
    finally:
        for fd in received:
            os.close(fd)
    assert descriptors() == before


def test_completed_retirement_is_metadata_idempotent_not_second_RPC(publisher):
    p, node, runtime, server, _, state, calls = publisher
    p.node, p.record = node, module.canonical(p._record(runtime, node)[0])
    state["gpu_claim_release_result"] = {"TEST": True}

    def serve():
        with receive(server, module.LIMIT) as (query, fds):
            assert not fds and query["action"] == "retire"
            calls.append(query)
            send(server, module._ack(query), module.LIMIT)

    thread = threading.Thread(target=serve)
    thread.start()
    p.retire(runtime, node)
    thread.join(timeout=5)
    p.retire(runtime, node)
    assert p.retirement_acknowledged and len(calls) == 1
    with pytest.raises(ValueError):
        p.before_effect(runtime, node)


@pytest.mark.parametrize("fault", ["state-drift", "record-drift", "legacy-ACK", "keeper-false"])
def test_effect_rechecks_state_after_independent_check_and_rejects_legacy_ACK(publisher, fault):
    p, node, runtime, server, record, state, _ = publisher
    p.node, p.record = node, module.canonical(record)

    def serve():
        with receive(server, module.LIMIT) as (query, fds):
            assert not fds and query["action"] == "check"
            answer = module._ack(query)
            if fault == "state-drift":
                state["head"] = "b" * 64
            elif fault == "record-drift":
                record["kernel"]["TEST_changed"] = True
            elif fault == "legacy-ACK":
                answer["profile"] = "gpu-platform-original-native-kernel-custody/v1"
            else:
                answer["independent_keeper_retained"] = False
            send(server, answer, module.LIMIT)

    thread = threading.Thread(target=serve)
    thread.start()
    with pytest.raises(ValueError):
        p.before_effect(runtime, node)
    thread.join(timeout=5)
    assert not thread.is_alive()


@pytest.mark.parametrize("error_type", [KeyboardInterrupt, SystemExit])
def test_original_pidfd_constructor_interruption_closes_only_own_copy(
    original, monkeypatch, error_type
):
    process, _, _ = original
    before = descriptors()
    leaked = []

    def interrupted(self):
        leaked.append(self.fd)
        raise error_type("TEST original receive interrupted")

    monkeypatch.setattr(KernelProcessHandle, "_read_identity", interrupted)
    try:
        with pytest.raises(error_type):
            KernelProcessHandle(process.original, kernel_fd=process.fd)
        assert descriptors() == before
    finally:
        for fd in leaked:
            if fd in descriptors() and fd not in before:
                os.close(fd)  # Own TEST duplicate from deliberately interrupted constructor.
    os.fstat(process.fd)
