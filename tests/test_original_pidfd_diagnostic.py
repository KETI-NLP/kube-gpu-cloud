"""Actual disposable CPU children; exit is NOT GPU release or native End."""

import os
import select
import subprocess
from dataclasses import replace

import pytest
from gpu_platform_agent import runtime_sandbox_process as p


def child():
    return subprocess.Popen(
        ["/usr/bin/sleep", "30"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def test_original_pidfd_positive_exit_before_and_after_reap_never_enables_live_inspect():
    with child() as process:
        with p._InitHandle(p.NativeProcessIdentity.inspect_kernel(process.pid)) as held:
            assert held.observe_state() == "Live"
            process.terminate()
            poll = select.poll()
            poll.register(held.fd, select.POLLIN)
            assert poll.poll(3000)
            assert held.observe_state() == "Exited"
            with pytest.raises(p.SandboxProcessError):
                held.inspect()
            assert process.wait(timeout=3) < 0 and held.observe_state() == "Exited"
            with pytest.raises(p.SandboxProcessError):
                held.inspect()
        with pytest.raises(p.SandboxProcessError):
            held.observe_state()


@pytest.mark.parametrize(
    "fault",
    [
        "identity",
        "owner",
        "permission",
        "bad_fdinfo",
        "duplicate_fdinfo",
        "error_event",
        "hup_only",
        "changed_poll",
    ],
)
def test_failure_or_replaced_handle_never_becomes_exited(monkeypatch, fault):
    with child() as process:
        try:
            with p._InitHandle(p.NativeProcessIdentity.inspect_kernel(process.pid)) as held:
                if fault == "identity":
                    held.original = replace(
                        held.original, start_ticks=held.original.start_ticks + 1
                    )
                elif fault == "owner":
                    held.owner_pid = -1
                elif fault in {"permission", "bad_fdinfo", "duplicate_fdinfo"}:
                    process.terminate()
                    process.wait(timeout=3)
                    original = p.bounded_read

                    def read(path):
                        if path == f"/proc/self/fdinfo/{held.fd}":
                            if fault == "permission":
                                raise PermissionError()
                            return (
                                b"Pid:\t-1\nPid:\t-1\n"
                                if fault == "duplicate_fdinfo"
                                else b"Pid:\t999999\n"
                            )
                        return original(path)

                    monkeypatch.setattr(p, "bounded_read", read)
                else:

                    class Poll:
                        calls = 0

                        def register(self, *args):
                            pass

                        def poll(self, *args):
                            self.calls += 1
                            flags = (
                                select.POLLERR
                                if fault == "error_event"
                                else select.POLLHUP
                                if fault == "hup_only"
                                else select.POLLIN
                            )
                            return (
                                []
                                if fault == "changed_poll" and self.calls > 1
                                else [(held.fd, flags)]
                            )

                    monkeypatch.setattr(p.select, "poll", Poll)
                with pytest.raises(p.SandboxProcessError):
                    held.observe_state()
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=3)


def test_fork_cannot_observe_original_parent_handle():
    with child() as process:
        try:
            with p._InitHandle(p.NativeProcessIdentity.inspect_kernel(process.pid)) as held:
                pid = os.fork()
                if pid == 0:
                    try:
                        held.observe_state()
                    except p.SandboxProcessError:
                        os._exit(0)
                    os._exit(1)
                assert os.waitpid(pid, 0) == (pid, 0)
                assert held.observe_state() == "Live"
        finally:
            process.terminate()
            process.wait(timeout=3)
