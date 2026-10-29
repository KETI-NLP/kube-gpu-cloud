"""Actual S1 replay, kernel peer pidfd and SCM. Root/SELF/GPU metadata is TEST.

Native snapshot/head and privileged held handles are explicit TEST projections;
real original FD duplication and signed prefix are tested in companion files.
"""

import os
import socket
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_native_fd_custody as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import receive
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from runtime_gpu_reference_fixture import retained
from test_runtime_gpu_host_references import ref


@pytest.fixture
def receiver(tmp_path, monkeypatch):
    class TESTIndependentKeeper:
        """Explicit GPU projection only; real keeper/SCM tested separately."""

        def __init__(self, path):
            self.record = None
            self.retired = self.closed = False
            self.calls = []

        def retain(self, record, fds):
            assert self.record is None and len(fds) == 2
            self.record = module.canonical(record)
            self.calls.append("retain")

        def check_current(self, record):
            assert self.record == module.canonical(record) and not self.retired
            self.calls.append("check")

        def retire(self, record):
            assert self.record == module.canonical(record)
            if not self.retired:
                self.calls.append("retire")
                self.retired = True

        def close(self):
            assert self.record is None or self.retired
            self.closed = True

    monkeypatch.setattr(module, "OriginalNativeFDKeeper", TESTIndependentKeeper)
    before = ShimIdentity.inspect_kernel(os.getpid())
    with ExitStack() as stack:
        custody = _Custody(stack)
        custody.approve(before)
        journal, plan = retained(
            tmp_path, NodeScope(str(uuid4()), str(uuid4()), before.boot_id), before
        )
        stack.callback(journal.close)
        reference = ref((journal, plan))
        journal.host_gpu_reference(plan.record(), reference)
        # Privileged host/SELF identity is TEST. Actual pidfd incarnation and
        # peer PID checks remain; this never claims an actual UID0 installation.
        monkeypatch.setattr(KernelProcessHandle, "_read_identity", lambda self: self.original)
        publisher = stack.enter_context(
            KernelProcessHandle(plan.controller, kernel_fd=custody.handle.fd)
        )
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        stack.enter_context(left)
        stack.enter_context(right)
        startup = dict(journal=journal.read_view_args, execution={"TEST": True})
        receiver = module.OriginalNativeCustodian(
            custody, publisher, startup, left, keeper_path=str(tmp_path / "TEST-keeper.sock")
        )
        stack.callback(receiver.channel.close)
        kernel = module.GPUKernelSnapshot(
            reference["plan_sha256"],
            reference["binding"]["target_sha256"],
            "1" * 32,
            "2" * 32,
            replace(
                plan.controller,
                pid=100,
                parent_pid=1,
                cgroup="/system.slice/system-gpugpu" + "b" * 64 + ".slice/TEST.service",
            ),
            CgroupIdentity(17, 19, 0, 0, 0o40755),
        ).record()
        state = dict(
            head="a" * 64,
            deadline_kernel=kernel,
            operations={f"deadline-{r}": dict(exit_code=0) for r in ("anchor", "timer")},
        )
        reads, held = [], []

        def prefix(given, execution):
            assert given == reference and execution == startup["execution"]
            reads.append(given)
            return deepcopy(state)

        class TESTPrivilegedHandles:
            def __init__(self, anchor, group, fds):
                assert asdict(anchor) == module.identity(kernel["anchor"]).__dict__
                assert asdict(group) == kernel["cgroup"] and len(fds) == 2
                self.closed = False
                self.copies = tuple(os.dup(fd) for fd in fds)
                held.append(self)

            def live(self):
                self.pins()

            def pins(self):
                assert not self.closed
                for fd in self.copies:
                    os.fstat(fd)

            def close(self):
                self.pins()
                for fd in self.copies:
                    os.close(fd)
                self.closed = True

        monkeypatch.setattr(module, "read_prefix", prefix)
        monkeypatch.setattr(module, "RetainedNativeHandles", TESTPrivilegedHandles)
        query = dict(
            profile=module.PROFILE,
            nonce=str(uuid4()),
            action="retain",
            reference=deepcopy(reference),
            kernel=deepcopy(kernel),
            head=state["head"],
        )
        try:
            yield receiver, right, query, state, journal, reads, held, publisher
        finally:
            receiver.finished.set()
            if receiver.thread.ident is not None:
                receiver.thread.join(timeout=2)
                assert not receiver.thread.is_alive()
            for item in held:
                if not item.closed:
                    item.close()  # Own TEST descriptors only, never product retirement.


@pytest.mark.parametrize(
    "fault", ["reference", "scope", "head", "kernel", "plan", "rights", "grant", "timer"]
)
def test_parent_rejects_non_original_S1_prefix_or_unready_kernel(receiver, fault):
    parent, peer, query, state, _, reads, held, publisher = receiver
    fds = (publisher.fd, publisher.fd)
    if fault == "reference":
        query["reference"]["directory"] += "-FOREIGN"
    elif fault == "scope":
        query["reference"]["binding"]["node_uid"] = str(uuid4())
    elif fault == "head":
        query["head"] = "f" * 64
    elif fault == "kernel":
        query["kernel"]["target_sha256"] = "e" * 64
    elif fault == "plan":
        query["kernel"]["plan_sha256"] = "e" * 64
        state["deadline_kernel"] = deepcopy(query["kernel"])
    elif fault == "rights":
        fds = (publisher.fd,)
    elif fault == "grant":
        state["gpu_allocation_attempt"] = {"TEST": True}
    else:
        state["operations"]["deadline-timer"]["exit_code"] = None
    with pytest.raises((ValueError, KeyError)):
        parent._accept(query, fds)
    assert parent.held is None and not held
    if fault in ("reference", "scope"):
        assert not reads  # No sender-selected path opened before S1 membership.
    parent.close()
    assert parent.closed


def test_parent_holds_before_ACK_loss_and_refuses_cleanup_after_original_loss(receiver):
    parent, peer, query, _, _, _, held, publisher = receiver
    peer.shutdown(socket.SHUT_RDWR)
    with pytest.raises(OSError):
        parent._accept(query, (publisher.fd, publisher.fd))
    assert parent.held is held[0] and not held[0].closed
    parent.held.pins()
    with pytest.raises(ValueError):
        parent.close()  # No normal claim result; cannot discard uncertain originals.


def test_normal_retirement_requires_same_original_and_committed_claim_result(receiver):
    parent, peer, query, state, _, _, held, publisher = receiver
    parent._accept(query, (publisher.fd, publisher.fd))
    with receive(peer, module.LIMIT) as (ack, fds):
        assert not fds and ack == module._ack(query)
    retire = query | dict(action="retire", nonce=str(uuid4()))
    with pytest.raises(ValueError):
        parent._accept(retire, ())
    assert not held[0].closed
    state["gpu_claim_release_result"] = {"TEST": True}
    parent._accept(retire, ())
    with receive(peer, module.LIMIT) as (ack, fds):
        assert not fds and ack == module._ack(retire)
    assert held[0].closed and parent.retired
    parent.close()


def test_same_bytes_S1_replacement_rejected_without_discarding_originals(receiver):
    parent, peer, query, state, journal, _, held, publisher = receiver
    parent._accept(query, (publisher.fd, publisher.fd))
    with receive(peer, module.LIMIT):
        pass
    state["gpu_claim_release_result"] = {"TEST": True}
    path = Path(journal.directory) / "s1-install.sqlite"
    replacement = path.with_suffix(".TEST-copy")
    replacement.write_bytes(path.read_bytes())
    replacement.chmod(0o600)
    os.replace(replacement, path)  # Own local TEST S1 only, original connection retained.
    with pytest.raises(ValueError):
        parent._accept(query | dict(action="retire", nonce=str(uuid4())), ())
    assert not parent.retired and not held[0].closed


def test_transport_EOF_retains_received_originals_and_no_reconnect(receiver):
    parent, peer, query, _, _, _, held, publisher = receiver
    parent._accept(query, (publisher.fd, publisher.fd))
    with receive(peer, module.LIMIT):
        pass
    peer.shutdown(socket.SHUT_RDWR)
    parent.start()
    parent.thread.join(timeout=2)
    assert not parent.thread.is_alive() and parent.failed
    assert not held[0].closed and parent.held is held[0]
    with pytest.raises(ValueError):
        parent.close()


def test_validation_timeout_after_received_packet_is_failure_not_wait(receiver, monkeypatch):
    from gpu_platform_agent.runtime_cri_transport import send

    parent, peer, query, _, _, _, held, publisher = receiver

    def unavailable(*_):
        raise TimeoutError("TEST original prefix validation unavailable")

    monkeypatch.setattr(module, "read_prefix", unavailable)
    parent.start()
    send(peer, query, module.LIMIT, (publisher.fd, publisher.fd))
    parent.thread.join(timeout=2)
    assert not parent.thread.is_alive() and parent.failed and not held
    parent.close()
