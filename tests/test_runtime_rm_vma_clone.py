"""Real LOCAL pipes/fork/pidfd with a TEST mapping, never GPU/source authority."""

import os
import signal
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_vma_clone as m


def descriptors():
    rows = []
    for name in os.listdir("/proc/self/fd"):
        if name.isdigit():
            try:
                i = os.fstat(int(name))
            except OSError:
                continue
            rows.append((int(name), i.st_dev, i.st_ino, i.st_mode))
    return sorted(rows)


@pytest.fixture
def port(monkeypatch):
    state = SimpleNamespace(revoke=False, checks=0)

    class Mapping:
        def __init__(self):
            self.owner = os.getpid(), threading.get_native_id()
            self.current = self.fresh_permission
            self.mapped = self.context_verified = True
            self._mapping = object()
            self.closed = False
            self._clone_attempted = False

        def _owned(self):
            m.check(self.owner == (os.getpid(), threading.get_native_id()))

        def fresh_permission(self):
            state.checks += 1
            if state.revoke:
                raise PermissionError

        def _fresh(self):
            self._owned()
            m.check(not self.closed)
            self.current()

        def close(self):
            self._owned()
            self.closed = True
            self._mapping = None

        def report(self):
            self._owned()
            m.check(self.closed)
            return dict(whole_return_or_fence_or_accounting_authority=False)

    monkeypatch.setattr(m, "OwnRMUserMapping", Mapping)
    return Mapping(), state


def proxy(monkeypatch, **overrides):
    monkeypatch.setattr(
        m, "os", SimpleNamespace(**{n: getattr(os, n) for n in dir(os)} | overrides)
    )


def test_original_fork_is_alive_after_parent_cleanup_then_exact_exit_and_no_FD_leak(port):
    mapping, _ = port
    before = descriptors()
    alias = m.OwnedVMAClone(mapping)
    with alias:
        with pytest.raises(ValueError):
            alias.report()
        mapping.close()
        alias.parent_closed()
        with pytest.raises(ValueError):
            alias.parent_closed()
    assert alias.report() == dict(
        profile="own-CPU-VMA-fork-alias/v1",
        original_fork_child_alive_after_parent_closed=True,
        original_child_exit=86,
        child_explicit_GPU_ioctl_or_memory_access=False,
        kernel_VMA_callback_or_backing_identity_verified=False,
        original_source_S1_or_callback_observation=False,
        complete_FD_VMA_or_physical_or_accounting_authority=False,
    )
    assert descriptors() == before
    alias.close()
    assert descriptors() == before
    with pytest.raises(ValueError):
        alias.__enter__()
    with pytest.raises(ValueError):
        m.OwnedVMAClone(mapping)


def test_parent_must_really_close_before_alias_result_is_accepted(port):
    mapping, _ = port
    before = descriptors()
    with m.OwnedVMAClone(mapping) as alias:
        with pytest.raises(ValueError):
            alias.parent_closed()
    with pytest.raises(ValueError):
        alias.report()
    assert alias.reaped and not alias.cleanup_failed and descriptors() == before


@pytest.mark.parametrize("stage", ["before", "after-ready", "after-parent"])
def test_current_loss_cleans_original_child_but_cannot_publish_probe_success(port, stage):
    mapping, state = port
    alias = m.OwnedVMAClone(mapping)
    before = descriptors()
    if stage == "before":
        state.revoke = True
        with pytest.raises(PermissionError):
            alias.__enter__()
        assert not alias.started
    else:
        with pytest.raises(PermissionError):
            with alias:
                mapping.close()
                if stage == "after-parent":
                    alias.parent_closed()
                state.revoke = True
                alias._fresh()
        assert alias.reaped and not alias.cleanup_failed
    assert descriptors() == before


def test_original_mapping_consumes_attempt_before_ambiguous_fork_and_new_wrapper_cannot_retry(
    port, monkeypatch
):
    mapping, _ = port
    alias = m.OwnedVMAClone(mapping)
    before = descriptors()
    calls = []

    def failed():
        calls.append("fork")
        raise OSError("TEST unknown fork result")

    proxy(monkeypatch, fork=failed)
    with pytest.raises(OSError):
        alias.__enter__()
    alias.close()
    assert mapping._clone_attempted and calls == ["fork"] and descriptors() == before
    with pytest.raises(ValueError):
        m.OwnedVMAClone(mapping)


@pytest.mark.parametrize("operation", ["enter", "parent", "close", "report"])
def test_foreign_thread_rejected_before_resources_or_inherited_lock(port, monkeypatch, operation):
    mapping, _ = port
    alias = m.OwnedVMAClone(mapping)
    monkeypatch.setattr(m, "threading", SimpleNamespace(get_native_id=lambda: mapping.owner[1] + 1))
    before = descriptors()
    with pytest.raises(ValueError):
        {
            "enter": alias.__enter__,
            "parent": alias.parent_closed,
            "close": alias.close,
            "report": alias.report,
        }[operation]()
    assert not alias.started and descriptors() == before


def test_multi_threaded_observer_is_never_forked(port, monkeypatch):
    mapping, _ = port
    alias = m.OwnedVMAClone(mapping)
    release = threading.Event()
    worker = threading.Thread(target=release.wait)
    worker.start()
    before = descriptors()
    try:
        proxy(monkeypatch, fork=lambda: pytest.fail("must not fork threaded observer"))
        with pytest.raises(ValueError):
            alias.__enter__()
        assert not alias.started and not mapping._clone_attempted and descriptors() == before
    finally:
        release.set()
        worker.join()


@pytest.mark.parametrize("missing", ["pidfd-open", "pidfd-signal"])
def test_lost_pidfd_support_after_admission_rejected_before_original_fork(
    port, monkeypatch, missing
):
    mapping, _ = port
    before = descriptors()
    holder = []
    original = mapping.current

    def current():
        original()
        if holder and holder[0].started:
            if missing == "pidfd-open":
                proxy(monkeypatch, pidfd_open=None, fork=lambda: pytest.fail("must not fork"))
            else:
                monkeypatch.setattr(
                    m,
                    "signal",
                    SimpleNamespace(
                        **{n: getattr(signal, n) for n in dir(signal)} | {"pidfd_send_signal": None}
                    ),
                )
                proxy(monkeypatch, fork=lambda: pytest.fail("must not fork"))

    mapping.current = current
    alias = m.OwnedVMAClone(mapping)
    holder.append(alias)
    with pytest.raises(ValueError):
        alias.__enter__()
    assert alias.closed and alias.pid is None and not alias.reaped and not alias.cleanup_failed
    assert mapping._clone_attempted and descriptors() == before
    with pytest.raises(ValueError):
        alias.report()
    with pytest.raises(ValueError):
        m.OwnedVMAClone(mapping)


def test_inherited_object_in_foreign_process_cannot_close_or_adopt_original_mapping(port):
    mapping, _ = port
    alias = m.OwnedVMAClone(mapping)
    before = descriptors()
    pid = os.fork()
    if pid == 0:
        try:
            alias.close()
        except ValueError:
            os._exit(0)
        os._exit(92)
    waited, status = os.waitpid(pid, 0)
    assert waited == pid and os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0
    assert not alias.started and not alias.closed and not mapping._clone_attempted
    assert descriptors() == before


def test_replaced_pipe_is_not_written_or_closed_and_original_child_failure_is_not_success(port):
    mapping, _ = port
    before = descriptors()
    alias = m.OwnedVMAClone(mapping).__enter__()
    fd = alias.fds["release_write"][0]
    os.close(fd)
    replacement = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
    if replacement != fd:
        os.dup2(replacement, fd, inheritable=False)
        os.close(replacement)
        replacement = fd
    try:
        with pytest.raises(RuntimeError):
            alias.close()
        os.fstat(replacement)
        alias.close()  # No repeated effects after failed cleanup.
        with pytest.raises(ValueError):
            alias.report()
        assert alias.cleanup_failed and alias.reaped
    finally:
        os.close(replacement)
    assert descriptors() == before


def test_changed_mapping_callback_cannot_prevent_original_IPC_cleanup_or_gain_report(port):
    mapping, _ = port
    before = descriptors()
    alias = m.OwnedVMAClone(mapping).__enter__()
    mapping.current = lambda: pytest.fail("cleanup must not ask for new admission")
    alias.close()
    assert alias.reaped and not alias.cleanup_failed and descriptors() == before
    with pytest.raises(ValueError):
        alias.report()


def test_changed_child_PID_never_reaps_a_different_original_child(port):
    mapping, _ = port
    before = descriptors()
    alias = m.OwnedVMAClone(mapping).__enter__()
    other = os.fork()
    if other == 0:
        os._exit(77)
    alias.pid = other
    try:
        with pytest.raises(RuntimeError):
            alias.close()
        assert alias.reaped and alias.cleanup_failed
        waited, status = os.waitpid(other, 0)
        assert waited == other and os.WIFEXITED(status) and os.WEXITSTATUS(status) == 77
        other = None
    finally:
        if other is not None:
            os.waitpid(other, 0)
    assert descriptors() == before


@pytest.mark.parametrize("value", [-1, -100, True, None, "123"])
def test_invalid_fork_result_never_waits_for_any_or_foreign_child(port, monkeypatch, value):
    mapping, _ = port
    before = descriptors()
    proxy(monkeypatch, fork=lambda: value, waitpid=lambda *a: pytest.fail("foreign wait"))
    alias = m.OwnedVMAClone(mapping)
    with pytest.raises(ValueError):
        alias.__enter__()
    assert alias.pid is None and descriptors() == before
    assert mapping._clone_attempted


def test_changed_original_mapping_rejected_before_fork_but_attempt_cannot_be_reconstructed(
    port, monkeypatch
):
    mapping, _ = port
    alias = m.OwnedVMAClone(mapping)
    mapping._mapping = object()
    proxy(monkeypatch, fork=lambda: pytest.fail("replacement mapping must not fork"))
    before = descriptors()
    with pytest.raises(ValueError):
        alias.__enter__()
    assert alias.closed and mapping._clone_attempted and descriptors() == before
    with pytest.raises(ValueError):
        m.OwnedVMAClone(mapping)


@pytest.mark.parametrize("call", [1, 4])
def test_parent_close_in_pre_fork_current_callback_never_creates_or_reports_an_alias(
    port, monkeypatch, call
):
    mapping, _ = port
    holder = []
    calls = []
    original = mapping.current

    def current():
        original()
        if holder and holder[0].started:
            calls.append("current")
            if len(calls) == call:
                mapping.close()

    mapping.current = current
    alias = m.OwnedVMAClone(mapping)
    holder.append(alias)
    proxy(monkeypatch, fork=lambda: pytest.fail("closed parent must not fork"))
    before = descriptors()
    with pytest.raises(ValueError):
        alias.__enter__()
    assert alias.closed and not alias.ready and alias.pid is None
    assert mapping._clone_attempted and descriptors() == before
    with pytest.raises(ValueError):
        alias.report()


def test_ambiguous_protocol_close_does_not_retry_and_other_original_cleanup_continues(
    port, monkeypatch
):
    mapping, _ = port
    before = descriptors()
    alias = m.OwnedVMAClone(mapping).__enter__()
    target = alias.fds["release_write"][0]
    calls = []

    def close(fd):
        calls.append(fd)
        os.close(fd)
        if fd == target:
            raise OSError("TEST response lost")

    proxy(monkeypatch, close=close)
    with pytest.raises(RuntimeError):
        alias.close()
    alias.close()
    assert calls.count(target) == 1 and alias.reaped and alias.cleanup_failed
    assert descriptors() == before


@pytest.mark.parametrize("index", [0, 1])
def test_partial_pipe_creation_failure_consumes_attempt_and_closes_all_known_pipes(
    port, monkeypatch, index
):
    mapping, _ = port
    before = descriptors()
    calls = []

    def pipe(flags):
        calls.append(flags)
        if len(calls) == index + 1:
            raise OSError("TEST pipe failure")
        return os.pipe2(flags)

    proxy(monkeypatch, pipe2=pipe)
    alias = m.OwnedVMAClone(mapping)
    with pytest.raises(OSError):
        alias.__enter__()
    assert alias.closed and not alias.cleanup_failed and alias.pid is None
    assert descriptors() == before and mapping._clone_attempted
    with pytest.raises(ValueError):
        m.OwnedVMAClone(mapping)


def test_unknown_successful_fork_response_never_discovers_child_or_retries(port, monkeypatch):
    mapping, _ = port
    before = descriptors()
    original = []

    def fork():
        pid = os.fork()
        if pid:
            original.append(pid)  # TEST port's original receipt, NOT production recovery.
            raise OSError("TEST lost fork response")
        return pid

    proxy(monkeypatch, fork=fork)
    alias = m.OwnedVMAClone(mapping)
    try:
        with pytest.raises(OSError):
            alias.__enter__()
        assert alias.pid is None and not alias.reaped and mapping._clone_attempted
        with pytest.raises(ValueError):
            m.OwnedVMAClone(mapping)
    finally:
        # Test-only cleanup of the fork port receipt; product never discovers it.
        for pid in original:
            os.waitpid(pid, 0)
    assert descriptors() == before


def test_pidfd_open_failure_never_signals_discovered_PID_or_reports_complete_cleanup(
    port, monkeypatch
):
    mapping, _ = port
    before = descriptors()
    original = []

    def fork():
        pid = os.fork()
        if pid:
            original.append(pid)
        return pid

    def no_pidfd(*args):
        raise OSError("TEST pidfd unavailable")

    proxy(monkeypatch, fork=fork, pidfd_open=no_pidfd)
    alias = m.OwnedVMAClone(mapping)
    try:
        with pytest.raises(RuntimeError):
            alias.__enter__()
        assert alias.cleanup_failed and not alias.forced
        with pytest.raises(ValueError):
            alias.report()
    finally:
        for pid in original:
            try:
                os.waitpid(pid, 0)
            except ChildProcessError:
                pass
    assert descriptors() == before


def test_wait_response_loss_never_reaps_twice_or_publishes_success(port, monkeypatch):
    mapping, _ = port
    before = descriptors()
    calls = []
    alias = m.OwnedVMAClone(mapping).__enter__()
    mapping.close()
    alias.parent_closed()

    def wait(pid, flags):
        calls.append(pid)
        os.waitpid(pid, flags)
        raise OSError("TEST wait response lost")

    proxy(monkeypatch, waitpid=wait)
    with pytest.raises(RuntimeError):
        alias.close()
    alias.close()
    assert len(calls) == 1 and alias.cleanup_failed and not alias.reaped
    with pytest.raises(ValueError):
        alias.report()
    assert descriptors() == before


def test_release_write_response_loss_never_sends_another_release(port, monkeypatch):
    mapping, _ = port
    before = descriptors()
    calls = []
    alias = m.OwnedVMAClone(mapping).__enter__()
    fd = alias.fds["release_write"][0]

    def write(target, value):
        calls.append(target)
        os.write(target, value)
        raise OSError("TEST release response lost")

    proxy(monkeypatch, write=write)
    with pytest.raises(RuntimeError):
        alias.close()
    alias.close()
    assert calls == [fd] and alias.reaped and alias.cleanup_failed
    assert descriptors() == before


def test_late_thread_is_rechecked_immediately_before_original_fork(port, monkeypatch):
    mapping, _ = port
    before = descriptors()
    release = threading.Event()
    workers = []
    holder = []
    original = mapping.current

    def current():
        original()
        if holder and holder[0].started and not workers:
            worker = threading.Thread(target=release.wait)
            workers.append(worker)
            worker.start()

    mapping.current = current
    alias = m.OwnedVMAClone(mapping)
    holder.append(alias)  # Only a post-admission callback creates the thread.
    proxy(monkeypatch, fork=lambda: pytest.fail("late thread must not be forked"))
    try:
        with pytest.raises(ValueError):
            alias.__enter__()
        assert alias.closed and mapping._clone_attempted
    finally:
        release.set()
        for worker in workers:
            worker.join()
    assert descriptors() == before


def test_forced_original_pidfd_cleanup_is_not_success_or_physical_return(port, monkeypatch):
    mapping, _ = port
    before = descriptors()

    def stuck(ready_read, ready_write, release_read, release_write):
        os.close(ready_read)
        os.close(release_write)
        os.write(ready_write, b"R")
        os.close(ready_write)
        signal.pause()

    monkeypatch.setattr(m.OwnedVMAClone, "_child", staticmethod(stuck))
    monkeypatch.setattr(m, "TIMEOUT_MS", 200)
    alias = m.OwnedVMAClone(mapping).__enter__()
    mapping.close()
    alias.parent_closed()
    with pytest.raises(RuntimeError):
        alias.close()
    assert alias.forced and alias.reaped and alias.cleanup_failed
    with pytest.raises(ValueError):
        alias.report()
    assert descriptors() == before
