"""Original process pidfd/Event supervision; CPU only, never GPU/fence authority."""

import errno
import os
import signal
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from unittest.mock import patch

import pytest
from gpu_platform_agent import runtime_kubelet_manager as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity


@pytest.fixture
def original():
    with ExitStack() as owned:
        child = subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                "-u",
                "-c",
                "import sys;print('ready',flush=True);sys.stdin.read()",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        pidfd = os.pidfd_open(child.pid)
        owned.callback(os.close, pidfd)
        assert child.stdout.readline() == b"ready\n"
        held = owned.enter_context(
            KernelProcessHandle(ShimIdentity.inspect_kernel(child.pid), kernel_fd=pidfd)
        )
        try:
            yield child, pidfd, held
        finally:
            if child.poll() is None:
                signal.pidfd_send_signal(pidfd, signal.SIGKILL)  # Known disposable CPU child only.
            child.wait(timeout=10)
            child.stdin.close()
            child.stdout.close()


def test_empty_polls_are_not_death_and_close_only_owns_one_duplicate(original):
    child, _, held = original
    before = set(os.listdir("/proc/self/fd"))
    stop = threading.Event()
    watch = module.OriginalManagerLifetime(held, stop)
    duplicate = watch.fd
    assert not os.get_inheritable(duplicate)
    assert not stop.wait(0.25)
    watch.current()
    assert not watch.owner_exited and not watch.failed and child.poll() is None
    watch.close()
    watch.close()
    with pytest.raises(OSError) as caught:
        os.fstat(duplicate)
    assert caught.value.errno == errno.EBADF
    held.inspect()
    assert not stop.is_set() and set(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("reap", [False, True])
def test_actual_original_manager_exit_sets_existing_stop_event_even_while_caller_blocks(
    original, reap
):
    child, pidfd, held = original
    stop = threading.Event()
    watch = module.OriginalManagerLifetime(held, stop)
    try:
        signal.pidfd_send_signal(pidfd, signal.SIGKILL)
        if reap:
            child.wait(timeout=10)
        assert stop.wait(3)
        assert watch.owner_exited and not watch.failed
        with pytest.raises(ValueError):
            watch.current()
        # Observation retains the same kernel FD, not a PID lookup/adoption.
        os.fstat(watch.fd)
    finally:
        watch.close()  # Cleanup does not require the dead manager to become current.


def test_concurrent_close_closes_duplicate_once_and_does_not_stop_live_owner(original):
    _, _, held = original
    stop = threading.Event()
    watch = module.OriginalManagerLifetime(held, stop)
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(lambda _: watch.close(), range(32)))
    assert watch.closed and not watch.thread.is_alive() and not stop.is_set()
    held.inspect()


def test_worker_creator_thread_exit_does_not_mean_process_death():
    # A process pidfd is deliberate: PR_SET_PDEATHSIG would instead track the creating thread.
    with ThreadPoolExecutor(max_workers=1) as creator:
        child = creator.submit(
            subprocess.Popen,
            [
                sys.executable,
                "-I",
                "-B",
                "-u",
                "-c",
                "import sys;print('ready',flush=True);sys.stdin.read()",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        ).result()
    assert child.stdout.readline() == b"ready\n"
    fd = os.pidfd_open(child.pid)
    try:
        with KernelProcessHandle(ShimIdentity.inspect_kernel(child.pid), kernel_fd=fd) as held:
            stop = threading.Event()
            with module.OriginalManagerLifetime(held, stop) as watch:
                assert not stop.wait(0.25)
                watch.current()
                assert child.poll() is None
    finally:
        if child.poll() is None:
            signal.pidfd_send_signal(fd, signal.SIGKILL)
        child.wait(timeout=10)
        os.close(fd)
        child.stdin.close()
        child.stdout.close()


@pytest.mark.parametrize("failure", [RuntimeError, KeyboardInterrupt, SystemExit])
def test_thread_start_failure_preserves_exception_and_closes_owned_fd(original, failure):
    _, _, held = original
    before = set(os.listdir("/proc/self/fd"))
    error = failure("TEST no credentials")
    with patch.object(module.threading.Thread, "start", side_effect=error):
        with pytest.raises(failure) as caught:
            module.OriginalManagerLifetime(held, threading.Event())
    assert caught.value is error and set(os.listdir("/proc/self/fd")) == before
    held.inspect()


def test_poll_failure_denies_service_but_does_not_invent_owner_exit(original):
    _, _, held = original
    stop = threading.Event()

    class TESTPoll:
        def register(self, *args):
            pass

        def poll(self, *args):
            raise OSError("TEST private diagnostic")

    original_poll = module.select.poll

    def selected_poll():
        return (
            TESTPoll()
            if threading.current_thread().name == "original-manager-lifetime"
            else original_poll()
        )

    watch = None
    try:
        with patch.object(module.select, "poll", selected_poll):
            try:
                watch = module.OriginalManagerLifetime(held, stop)
            except ValueError:
                pass  # Either constructor denial or subsequent asynchronous failure is valid.
            assert stop.wait(3)
            if watch is not None:
                assert watch.failed and not watch.owner_exited
                with pytest.raises(ValueError):
                    watch.current()
    finally:
        if watch is not None:
            watch.close()
    held.inspect()


def test_watched_process_worker_thread_exit_is_not_whole_manager_loss():
    code = (
        "import sys,threading;gate=threading.Event();"
        "worker=threading.Thread(target=gate.wait);worker.start();"
        "print('ready',flush=True);sys.stdin.readline();gate.set();worker.join();"
        "print('thread-exited',flush=True);sys.stdin.read()"
    )
    child = subprocess.Popen(
        [sys.executable, "-I", "-B", "-u", "-c", code],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    fd = os.pidfd_open(child.pid)
    try:
        assert child.stdout.readline() == b"ready\n"
        with KernelProcessHandle(ShimIdentity.inspect_kernel(child.pid), kernel_fd=fd) as held:
            stop = threading.Event()
            with module.OriginalManagerLifetime(held, stop) as watch:
                child.stdin.write(b"exit-worker\n")
                child.stdin.flush()
                assert child.stdout.readline() == b"thread-exited\n"
                assert not stop.wait(0.25)
                watch.current()
    finally:
        if child.poll() is None:
            signal.pidfd_send_signal(fd, signal.SIGKILL)
        child.wait(timeout=10)
        os.close(fd)
        child.stdin.close()
        child.stdout.close()


def test_dead_original_cannot_be_rearmed_from_a_new_watcher(original):
    child, fd, held = original
    stop = threading.Event()
    with module.OriginalManagerLifetime(held, stop):
        signal.pidfd_send_signal(fd, signal.SIGKILL)
        child.wait(timeout=10)
        assert stop.wait(3)
    with pytest.raises(ValueError):
        module.OriginalManagerLifetime(held, threading.Event())
    assert stop.is_set()


def test_self_pidfd_is_not_an_original_external_manager():
    with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as held:
        with pytest.raises(ValueError):
            module.OriginalManagerLifetime(held, threading.Event())


def test_no_PID_reopen_or_external_signal_during_lifetime(original, monkeypatch):
    _, _, held = original

    def denied(*args):
        pytest.fail("No discovery or signals are part of this watcher")

    monkeypatch.setattr(os, "pidfd_open", denied)
    monkeypatch.setattr(signal, "pidfd_send_signal", denied)
    monkeypatch.setattr(os, "kill", denied)
    watch = module.OriginalManagerLifetime(held, threading.Event())
    watch.current()
    watch.close()
    monkeypatch.undo()  # Fixture may signal its known disposable child during teardown.


def test_replaced_polled_descriptor_is_not_closed_as_if_it_were_owned(original, tmp_path):
    _, _, held = original
    watch = module.OriginalManagerLifetime(held, threading.Event())
    saved = os.dup(watch.fd)
    try:
        with (tmp_path / "foreign").open("w+b") as foreign:
            os.dup2(foreign.fileno(), watch.fd)
            assert watch.stop.wait(3)
            assert watch.failed and not watch.owner_exited
            with pytest.raises(ValueError):
                watch.close()
            os.fstat(watch.fd)
            os.fstat(foreign.fileno())
            os.dup2(saved, watch.fd)  # Restore only our still-held original TEST pidfd.
        watch.close()
    finally:
        os.close(saved)
        if not watch.closed:
            watch.close()


@pytest.mark.parametrize(
    "bad_manager,bad_stop",
    [(object(), threading.Event()), (None, threading.Event()), (object(), None)],
)
def test_no_metadata_or_callback_can_be_used_as_a_kernel_manager(bad_manager, bad_stop):
    with pytest.raises(ValueError):
        module.OriginalManagerLifetime(bad_manager, bad_stop)
