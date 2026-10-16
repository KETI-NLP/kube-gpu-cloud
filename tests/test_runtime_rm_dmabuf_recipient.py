"""Closed TEST process/socket ports plus real CPU memfd child; NOT GPU proof."""

import json
import os
import select
import signal
import socket
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_dmabuf_recipient as m
from gpu_platform_agent import runtime_rm_dmabuf_references as refs
from gpu_platform_agent import runtime_rm_shared_probe as shared


@pytest.fixture
def recipient(monkeypatch):
    # Exact production reference type, TEST session/FD provenance. No native IO.
    reference = object.__new__(refs.OwnDMABufReferences)
    reference.owner = (os.getpid(), threading.get_native_id())
    reference.current = lambda: None
    reference.identity = (1, 2, 16384)
    reference.verified = True
    reference.closed = reference.cleanup_failed = False
    reference.original = 19
    monkeypatch.setattr(reference, "_bound", lambda: None)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    obj = m.OwnDMABufRecipient(reference, boot_id=boot)
    state = SimpleNamespace(
        messages=[],
        sends=[],
        closed=[],
        killed=0,
        terminated=0,
        terminal=None,
        fault=None,
        checks=0,
    )

    def current():
        state.checks += 1
        if state.fault == "current":
            raise PermissionError
        if state.fault == "binding-during-current":
            reference.identity = (1, 3, 16384)

    obj.current = reference.current = current

    class Sock:
        def fileno(self):
            return 30

        def send(self, value):
            state.sends.append(value)
            if value == b"X":
                state.terminal = 0
            return len(value)

        def sendmsg(self, value, anc):
            assert value == [b"F"]
            assert anc[0][:2] == (socket.SOL_SOCKET, socket.SCM_RIGHTS)
            assert list(anc[0][2]) == [19]
            state.sends.append(b"FD")
            if state.fault == "send-loss":
                raise OSError
            return 0 if state.fault == "short-send" else 1

        def recvmsg(self, size):
            phase = "ready" if not state.messages else "held"
            state.messages.append(phase)
            value = dict(phase=phase, pid=71)
            if phase == "held":
                value["identity"] = [1, 2, 16384]
            if state.fault == "wrong-pid":
                value["pid"] = 72
            if state.fault == "wrong-identity" and phase == "held":
                value["identity"][1] = 3
            return (
                b"invalid" if state.fault == "invalid-json" else json.dumps(value).encode(),
                [],
                socket.MSG_TRUNC if state.fault == "truncated" else 0,
                None,
            )

        def close(self):
            state.closed.append("socket")
            if state.fault == "close-socket":
                raise OSError

    class Child:
        pid = 71

        def poll(self):
            return state.terminal

        def wait(self, timeout):
            if state.fault == "wait-loss":
                raise m.subprocess.TimeoutExpired("TEST", timeout)
            return state.terminal

        def kill(self):
            state.killed += 1
            state.terminal = -signal.SIGKILL

        def terminate(self):
            state.terminated += 1
            state.terminal = -signal.SIGTERM

    def popen(argv, **kwargs):
        assert argv[1:5] == ["-I", "-B", "-u", "-c"] and argv[5] == m.CHILD
        assert kwargs["pass_fds"] == (30,) and kwargs["close_fds"] is True
        assert kwargs["stdin"] == kwargs["stdout"] == kwargs["stderr"] == m.subprocess.DEVNULL
        assert (
            not {"LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT", "PYTHONPATH", "PYTHONHOME"}
            & kwargs["env"].keys()
        )
        if state.fault == "spawn":
            raise OSError
        return Child()

    def close(fd):
        assert fd == 31
        state.closed.append("pidfd")
        if state.fault == "close-pidfd":
            raise OSError

    monkeypatch.setattr(m.socket, "socketpair", lambda *a: (Sock(), Sock()))
    monkeypatch.setattr(m.subprocess, "Popen", popen)
    monkeypatch.setattr(m.os, "pidfd_open", lambda pid, flags: 31)
    monkeypatch.setattr(m.os, "close", close)
    monkeypatch.setattr(m, "_identity", lambda fd: (1, 2, 16384))
    monkeypatch.setattr(m.select, "select", lambda *a: ([obj.sock], [], []))
    monkeypatch.setattr(
        obj, "_events", lambda: [] if state.terminal is None else [(31, select.POLLIN)]
    )
    return obj, reference, state


@pytest.mark.parametrize("mode", ["normal", "kill"])
def test_original_child_one_transfer_then_pidfd_barrier_not_return(recipient, mode):
    obj, reference, state = recipient
    with obj:
        assert obj.held and state.messages == ["ready", "held"]
        reference.closed = True
        reference.original = None
        with pytest.raises(ValueError):
            obj.report()
        obj.finish(mode)
        with pytest.raises(ValueError):
            obj.finish(mode)
    report = obj.report()
    assert report["original_pidfd_exit_verified"] and report["exit_mode"] == mode
    assert not report["physical_release_or_accounting_or_execution_authority"]
    assert state.sends.count(b"FD") == 1 and state.closed == ["socket", "socket", "pidfd"]
    obj.close()
    with pytest.raises(ValueError):
        obj.__enter__()


@pytest.mark.parametrize(
    "fault",
    [
        "current",
        "binding-during-current",
        "spawn",
        "send-loss",
        "short-send",
        "wrong-pid",
        "wrong-identity",
        "invalid-json",
        "truncated",
    ],
)
def test_failed_or_ambiguous_transfer_never_relaunches_or_adopts(recipient, fault):
    obj, reference, state = recipient
    state.fault = fault
    with pytest.raises((ValueError, OSError)):
        obj.__enter__()
    with pytest.raises((ValueError, OSError)):
        obj.__enter__()
    assert state.sends.count(b"FD") <= 1 and not obj.held
    assert state.terminated <= 1


@pytest.mark.parametrize(
    "fault", ["current", "binding-during-current", "wait-loss", "close-socket", "close-pidfd"]
)
def test_exit_or_cleanup_failure_never_clean_report(recipient, fault):
    obj, reference, state = recipient
    obj.__enter__()
    state.fault = fault
    if fault.startswith("close"):
        obj.finish("normal")
        with pytest.raises(RuntimeError):
            obj.close()
        obj.close()
    else:
        with pytest.raises((ValueError, OSError, m.subprocess.TimeoutExpired)):
            obj.finish("normal")
        state.fault = None
        obj.close()
    with pytest.raises((ValueError, OSError)):
        obj.report()


@pytest.mark.parametrize("field", ["owner", "current", "identity", "verified", "cleanup_failed"])
def test_live_reference_binding_drift_blocks_transfer(recipient, field):
    obj, reference, state = recipient
    setattr(
        reference,
        field,
        {
            "owner": (0, 0),
            "current": lambda: None,
            "identity": (9, 9, 16384),
            "verified": False,
            "cleanup_failed": True,
        }[field],
    )
    with pytest.raises(ValueError):
        obj.__enter__()
    assert state.sends == []


@pytest.mark.parametrize("thread", [False, True])
def test_no_fork_or_thread_adoption_or_cleanup(recipient, thread):
    obj, reference, state = recipient
    p, t = obj.owner
    obj.owner = (p, t + 1) if thread else (p + 1, t)
    for action in (obj.__enter__, obj.close, obj.report):
        with pytest.raises(ValueError):
            action()
    assert not state.closed and not state.sends


@pytest.mark.parametrize("mode", [None, False, 0, "exit", {}, []])
def test_finish_mode_is_closed_before_any_effect(recipient, mode):
    obj, reference, state = recipient
    with pytest.raises(ValueError):
        obj.finish(mode)
    assert state.sends == []


@pytest.mark.parametrize(
    "events",
    [
        [],
        [(99, select.POLLIN)],
        [(31, select.POLLHUP)],
        [(31, select.POLLERR)],
        [(31, select.POLLIN | select.POLLERR)],
        [(31, select.POLLIN), (31, select.POLLIN)],
    ],
)
def test_exit_requires_same_original_pidfd_positive_barrier(recipient, monkeypatch, events):
    obj, reference, state = recipient
    obj.__enter__()
    # The initial live check is empty; only the post-wait barrier is altered.
    monkeypatch.setattr(obj, "_events", lambda: [] if state.terminal is None else events)
    with pytest.raises(ValueError):
        obj.finish("normal")
    obj.close()
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("phase", ["ready", "held"])
def test_observation_deadline_is_not_exit_or_return_and_no_retransfer(
    recipient, monkeypatch, phase
):
    obj, reference, state = recipient
    obj.__enter__()
    before = list(state.sends)
    with pytest.raises(ValueError):
        obj._receive(phase, m.time.monotonic() - 1)
    # Caller must fail/clean up; neither a timeout nor cleanup proves finish.
    obj.close()
    assert state.sends == before
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("fault", ["closed", "missing-FD", "identity"])
def test_original_export_fd_is_checked_before_child_creation(recipient, monkeypatch, fault):
    obj, reference, state = recipient
    if fault == "closed":
        reference.closed = True
    elif fault == "missing-FD":
        reference.original = None
    else:
        monkeypatch.setattr(m, "_identity", lambda fd: (1, 9, 16384))
    with pytest.raises(ValueError):
        obj.__enter__()
    assert obj.child is None and state.sends == []


@pytest.mark.parametrize(
    "kw",
    [
        dict(recipient_exit="normal"),
        dict(
            recipient_exit="kill",
            dmabuf_references=True,
            observe_dma=True,
            observe_system_pages=True,
            import_dmabuf=True,
        ),
    ],
)
def test_recipient_needs_exporter_and_does_not_broaden_importer_scope(monkeypatch, kw):
    monkeypatch.setattr(shared, "_context", lambda *a, **k: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None, **kw)


@pytest.mark.parametrize("value", [False, 0, 1, "exit", {}, []])
def test_probe_mode_is_closed_before_native_context(monkeypatch, value):
    monkeypatch.setattr(shared, "_context", lambda *a, **k: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None, recipient_exit=value)


@pytest.mark.parametrize("mode", ["normal", "kill"])
@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "pending",
        "current",
        "source-create",
        "source-free",
        "last-free",
        "register",
        "allocate",
        "duplicate",
        "close-gpu",
        "close-control",
        "trace-enter1",
        "trace-enter2",
        "trace-enter3",
        "trace-enter4",
        "reference-enter",
        "reference-original",
        "reference-duplicate",
        "recipient-enter",
        "recipient-finish",
        "recipient-close",
        "recipient-report",
        "sample7",
        "errors7",
        "coverage",
    ],
)
def test_full_probe_reference_holder_and_failure_cleanup(monkeypatch, mode, fault):
    from test_runtime_rm_shared_probe import (
        test_whole_own_probe_partial_failure_closes_each_root_and_fd_once as run,
    )

    run(monkeypatch, fault, True, dma=True, dmabuf=True, recipient_exit=mode)


@pytest.mark.parametrize("mode", ["normal", "kill"])
def test_real_CPU_memfd_socketpair_child_pidfd_not_native_DMA_BUF(monkeypatch, mode):
    # Explicit TEST receiver substitutions: CPU memfd has no nv_dmabuf metadata,
    # and runs as the test user. Production code retains both checks unchanged.
    code = m.CHILD.replace(
        "assert os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0",
        "assert os.geteuid()==" + str(os.geteuid()),
    )
    code = code.replace("data.get('exp_name')=='nv_dmabuf'", "True")
    code = code.replace("data.get('size')=='16384'", "True").replace(
        "data.get('ino')==str(st.st_ino)", "True"
    )
    monkeypatch.setattr(m, "CHILD", code)
    fd = os.memfd_create("TEST-only-recipient", os.MFD_CLOEXEC)
    os.ftruncate(fd, 16384)
    st = os.fstat(fd)
    identity = st.st_dev, st.st_ino, st.st_size
    reference = object.__new__(refs.OwnDMABufReferences)
    reference.owner = os.getpid(), threading.get_native_id()
    reference.identity, reference.current = identity, lambda: None
    reference.verified = True
    reference.closed = reference.cleanup_failed = False
    reference.original = fd
    monkeypatch.setattr(reference, "_bound", lambda: None)
    monkeypatch.setattr(m, "_identity", lambda value: identity)
    obj = m.OwnDMABufRecipient(
        reference, boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    )
    try:
        with obj:
            assert obj.held
            reference.original = None
            os.close(fd)
            fd = None
            reference.closed = True
            obj.finish(mode)
        assert obj.report()["owned_recipient_resources_closed"]
        assert not obj.report()["physical_release_or_accounting_or_execution_authority"]
    finally:
        obj.close()
        if fd is not None:
            os.close(fd)
