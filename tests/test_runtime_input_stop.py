"""Own CPU process/pipe/pidfd only; no Root/GPU/native/fence authority."""

import ast
import fcntl
import inspect
import json
import os
import select
import signal
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_kubelet_manager as module
from gpu_platform_agent.scoped_runc import file_identity


@pytest.fixture
def original():
    child = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            "-u",
            "-c",
            "import sys;print('CPU-ready',flush=True);sys.stdin.buffer.read()",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    fd = os.pidfd_open(child.pid)
    assert child.stdout.readline() == b"CPU-ready\n"
    manager = object.__new__(module.OriginalKubeletManager)
    manager.pid, manager.lock, manager.closed = os.getpid(), threading.RLock(), False
    manager.stop_lock, manager.stop_requested = threading.RLock(), threading.Event()
    manager.stop_policy = manager.pid, manager.stop_lock, manager.stop_requested
    manager.child = manager.spawned_child = child
    manager.raw_pidfd, manager.stop_attempted = fd, False
    manager.child_pin = child, fd, file_identity(os.fstat(fd))
    manager.native_receiver = manager.receiver = None
    manager.stack = ExitStack()
    manager.input_lifetime = None
    manager.image_child = None
    manager.attempted = False  # TEST manager fields only; CPU child is never a native grant.
    try:
        yield SimpleNamespace(manager=manager, child=child, fd=fd)
    finally:
        if child.poll() is None:
            signal.pidfd_send_signal(fd, signal.SIGKILL)  # Own disposable CPU child only.
        child.wait(timeout=5)
        child.stdin.close()
        child.stdout.close()
        if not manager.closed:
            os.close(fd)


def test_original_stop_does_not_wait_for_blocked_metadata_or_recovery_lock(original):
    c = original
    done, errors = threading.Event(), []

    def stop():
        try:
            c.manager.stop()
        except BaseException as error:
            errors.append(error)
        finally:
            done.set()

    worker = threading.Thread(target=stop)
    try:
        with c.manager.lock:  # Stand-in for an existing blocked original operation.
            worker.start()
            assert done.wait(1), "Original pidfd stop waited on blocked metadata/recovery"
        assert not errors and c.manager.observe(milliseconds=5000)
        assert c.manager.stop_attempted
    finally:
        worker.join(timeout=5)
        assert not worker.is_alive()


@pytest.fixture(params=["pipe", "socket"])
def control(request):
    with ExitStack() as stack:
        if request.param == "pipe":
            read, write = os.pipe()
            stack.callback(os.close, read)
            writer = os.fdopen(write, "wb", buffering=0)
        else:
            left, right = socket.socketpair()
            stack.enter_context(left)
            read = left.fileno()
            writer = right.makefile("wb", buffering=0)
            right.close()
        try:
            yield read, writer
        finally:
            writer.close()


def bound_watch(c, fd):
    watch = module.OriginalInstallerInputLifetime(fd)
    c.manager.input_lifetime = watch  # TEST stop-only manager, no Root/native admission.
    watch.bind(c.manager)
    return watch


def test_watch_never_reads_buffered_commands_changes_flags_or_stops_open_input(original, control):
    fd, writer = control
    flags = fcntl.fcntl(fd, fcntl.F_GETFL)
    before = len(os.listdir("/proc/self/fd"))
    with bound_watch(original, fd) as watch:
        writer.write(b'{"operation":"TEST-private-packet"}\n')
        assert not threading.Event().wait(0.15)
        watch.current()
        assert not watch.input_lost and not watch.failed
        assert original.child.poll() is None and not original.manager.stop_requested.is_set()
        assert os.read(fd, 4096) == b'{"operation":"TEST-private-packet"}\n'
        assert not os.get_inheritable(watch.fd)
    assert fcntl.fcntl(fd, fcntl.F_GETFL) == flags
    assert len(os.listdir("/proc/self/fd")) == before


def test_HUP_stops_same_original_even_with_unread_packets_and_blocked_operation(original, control):
    c = original
    fd, writer = control
    with bound_watch(c, fd) as watch:
        writer.write(b"TEST unread packet\n")
        with c.manager.lock:  # Frame/main control or existing raw RPC remains blocked.
            writer.close()
            assert c.manager.stop_requested.wait(3)
            assert c.manager.observe(milliseconds=5000)
        assert watch.input_lost and not watch.failed
        assert os.read(fd, 4096) == b"TEST unread packet\n"
        with pytest.raises(ValueError):
            watch.current()
        assert c.manager.stop_attempted


def test_sync_current_observes_HUP_before_thread_poll_without_reading_input(control, monkeypatch):
    fd, writer = control
    entered, resume = threading.Event(), threading.Event()
    poll = module.OriginalInstallerInputLifetime._poll

    def blocked(self, milliseconds):
        if milliseconds:
            entered.set()
            assert resume.wait(5)
        return poll(self, milliseconds)

    monkeypatch.setattr(module.OriginalInstallerInputLifetime, "_poll", blocked)
    watch = None
    try:
        watch = module.OriginalInstallerInputLifetime(fd)
        assert entered.wait(3)
        writer.close()
        with pytest.raises(ValueError):
            watch.current()
        assert watch.input_lost and not watch.failed
    finally:
        resume.set()
        if watch is not None:
            watch.close()


def test_closed_borrowed_input_requests_stop_but_close_only_owns_its_duplicate(original):
    read, write = os.pipe()
    watch = bound_watch(original, read)
    duplicate = watch.fd
    os.close(read)
    try:
        assert original.manager.stop_requested.wait(3)
        assert original.manager.observe(milliseconds=5000)
        assert watch.failed and not watch.input_lost
        watch.close()
        with pytest.raises(OSError):
            os.fstat(duplicate)
    finally:
        os.close(write)
        watch.close()


def test_stop_32_competitors_and_input_loss_send_only_one_original_TERM(
    original, control, monkeypatch
):
    c = original
    fd, writer = control
    signal_once = module.signal.pidfd_send_signal
    calls = []

    def send(pidfd, sig):
        calls.append((pidfd, sig))
        return signal_once(pidfd, sig)

    monkeypatch.setattr(module.signal, "pidfd_send_signal", send)
    with bound_watch(c, fd):
        with ThreadPoolExecutor(max_workers=8) as pool:
            writer.close()
            list(pool.map(lambda _: c.manager.stop(), range(32)))
        assert c.manager.observe(milliseconds=5000)
        assert calls == [(c.fd, signal.SIGTERM)]


def test_unknown_TERM_not_retried_by_watcher_or_explicit_stop(original, control, monkeypatch):
    c = original
    fd, writer = control
    calls = []
    attempted = threading.Event()

    def unknown(pidfd, sig):
        calls.append((pidfd, sig))
        attempted.set()
        raise OSError("TEST secret must not be printed")

    with bound_watch(c, fd) as watch:
        with monkeypatch.context() as patch:
            patch.setattr(module.signal, "pidfd_send_signal", unknown)
            writer.close()
            assert c.manager.stop_requested.wait(3)
            assert attempted.wait(3)
            # Wait on a fresh explicit call serialized behind the SAME stop lock.
            assert c.manager.stop() is False
            assert c.manager.stop() is False
            assert calls == [(c.fd, signal.SIGTERM)]
            assert c.child.poll() is None
        with pytest.raises(ValueError):
            watch.current()


def test_input_monitor_is_armed_in_actual_frame_before_control_loop_and_forwarded():
    from scripts import runtime_first_kubelet as first
    from scripts import runtime_original_native_frame as frame

    tree = ast.parse(inspect.getsource(frame._main))
    assignments = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "input_lifetime" for t in n.targets)
    ]
    assert len(assignments) == 1
    assert "OriginalInstallerInputLifetime(sys.stdin.buffer.fileno())" in ast.unparse(
        assignments[0]
    )
    loops = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.While) and "read_packet(sys.stdin.buffer, 32768)" in ast.unparse(n)
    ]
    assert len(loops) == 1 and assignments[0].lineno < loops[0].lineno
    calls = [
        n for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == "Driver"
    ]
    assert len(calls) == 1
    assert any(
        k.arg == "input_lifetime" and ast.unparse(k.value) == "input_lifetime"
        for k in calls[0].keywords
    )
    assert "input_lifetime" in inspect.signature(first.OriginalFirstKubelet).parameters


@pytest.mark.parametrize("kind", ["file", "writer", "closed"])
def test_non_readable_control_rejected_without_FD_leak(tmp_path, kind):
    with ExitStack() as stack:
        if kind == "file":
            stream = stack.enter_context((tmp_path / "not-control").open("w+b"))
            fd = stream.fileno()
        else:
            read, write = os.pipe()
            stack.callback(os.close, write)
            if kind == "closed":
                os.close(read)
                fd = read
            else:
                stack.callback(os.close, read)
                fd = write
        before = set(os.listdir("/proc/self/fd"))
        with pytest.raises((OSError, ValueError)):
            module.OriginalInstallerInputLifetime(fd)
        assert set(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("error_type", [RuntimeError, KeyboardInterrupt, SystemExit])
def test_input_thread_start_failure_closes_only_own_duplicate(control, monkeypatch, error_type):
    fd, writer = control
    before = set(os.listdir("/proc/self/fd"))
    error = error_type("TEST private diagnostic")

    def fail(_):
        raise error

    monkeypatch.setattr(module.threading.Thread, "start", fail)
    with pytest.raises(error_type) as caught:
        module.OriginalInstallerInputLifetime(fd)
    assert caught.value is error
    assert set(os.listdir("/proc/self/fd")) == before
    writer.write(b"original")
    assert os.read(fd, 64) == b"original"


def test_unbound_input_loss_is_not_permission_to_bind_or_stop_another_manager(original, control):
    fd, writer = control
    with module.OriginalInstallerInputLifetime(fd) as watch:
        writer.close()
        with pytest.raises(ValueError):
            watch.current()
        original.manager.input_lifetime = watch
        with pytest.raises(ValueError):
            watch.bind(original.manager)
        assert watch.manager is None
        assert original.child.poll() is None and not original.manager.stop_requested.is_set()


def test_input_monitor_cannot_rebind_or_substitute_the_original_manager(original, control):
    fd, _ = control
    with bound_watch(original, fd) as watch:
        with pytest.raises(ValueError):
            watch.bind(original.manager)
        watch.manager = object()
        try:
            with pytest.raises(ValueError):
                watch.current()
        finally:
            watch.manager = watch.original_manager
        assert watch.original_manager is original.manager


def test_input_close_32_competitors_never_stops_live_child_or_closes_borrowed_input(
    original, control
):
    fd, writer = control
    before = set(os.listdir("/proc/self/fd"))
    watch = bound_watch(original, fd)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: watch.close(), range(32)))
    assert set(os.listdir("/proc/self/fd")) == before
    writer.write(b"still-open")
    assert os.read(fd, 64) == b"still-open"
    assert original.child.poll() is None and not original.manager.stop_requested.is_set()


def test_monitor_poll_error_denies_and_stops_without_inventing_EOF(
    original, control, monkeypatch, capsys
):
    fd, _ = control
    native = module.select.poll
    injected = threading.Event()

    class TESTPollFailure:
        def register(self, *args):
            pass

        def poll(self, *args):
            raise OSError("TEST private credential must not be printed")

    with bound_watch(original, fd) as watch:
        with monkeypatch.context() as patch:

            def selected():
                if (
                    threading.current_thread().name == "original-installer-input"
                    and not injected.is_set()
                ):
                    injected.set()
                    return TESTPollFailure()
                return native()

            patch.setattr(
                module.select,
                "poll",
                selected,
            )
            assert original.manager.stop_requested.wait(3)
            assert original.manager.observe(milliseconds=5000)
            assert watch.failed and not watch.input_lost
        assert capsys.readouterr() == ("", "")


def test_closed_manager_input_loss_cannot_signal_a_reused_or_foreign_FD(
    original, control, monkeypatch
):
    c = original
    fd, writer = control
    with bound_watch(c, fd) as watch:
        c.child.stdin.close()
        c.child.wait(timeout=5)
        c.manager.close()
        monkeypatch.setattr(
            module.signal,
            "pidfd_send_signal",
            lambda *_: pytest.fail("closed original cannot signal"),
        )
        writer.close()
        with pytest.raises(ValueError):
            watch.current()
        assert watch.input_lost and not watch.failed


def test_fork_rejects_before_input_or_stop_mutex_and_never_signals(original, control):
    fd, _ = control
    with bound_watch(original, fd) as watch:
        read, write = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(read)
            try:
                for call in (
                    watch.current,
                    watch.close,
                    original.manager.stop,
                    original.manager.request_stop,
                ):
                    try:
                        call()
                    except ValueError:
                        continue
                    os._exit(2)
                os.write(write, b"denied-four")
                os._exit(0)
            except BaseException:
                os._exit(3)
        os.close(write)
        try:
            assert select.select([read], [], [], 5)[0]
            assert os.read(read, 64) == b"denied-four"
            assert os.waitpid(pid, 0)[1] == 0
        finally:
            os.close(read)
        watch.current()
        assert original.child.poll() is None and not original.manager.stop_requested.is_set()


CONTROLLER = r"""
import json,os,signal,subprocess,sys,threading
from contextlib import ExitStack
from gpu_platform_agent import runtime_kubelet_manager as module
from gpu_platform_agent.scoped_runc import file_identity
value=json.loads(sys.stdin.buffer.readline())
frontend=subprocess.Popen([sys.executable,'-I','-B','-u','-c',
 'import sys;print("CPU-ready",flush=True);sys.stdin.buffer.read()'],
 stdin=subprocess.PIPE,stdout=subprocess.PIPE)
assert frontend.stdout.readline()==b'CPU-ready\n'
pidfd=os.pidfd_open(frontend.pid)
manager=object.__new__(module.OriginalKubeletManager)
manager.pid=os.getpid();manager.lock=threading.RLock();manager.closed=False
manager.stop_lock=threading.RLock();manager.stop_requested=threading.Event()
manager.stop_policy=(manager.pid,manager.stop_lock,manager.stop_requested)
manager.child=manager.spawned_child=frontend;manager.raw_pidfd=pidfd
manager.child_pin=(frontend,pidfd,file_identity(os.fstat(pidfd)))
manager.stop_attempted=False;manager.attempted=False
stack=ExitStack();marker=stack.enter_context(open(value['marker'],'rb'))
watch=module.OriginalInstallerInputLifetime(sys.stdin.buffer.fileno())
manager.input_lifetime=watch;watch.bind(manager)
signal_once=module.signal.pidfd_send_signal
def stop(fd,sig):
 result=signal_once(fd,sig)
 os.write(value['stopped'],b'TERM')
 return result
module.signal.pidfd_send_signal=stop
with manager.lock:
 print(json.dumps(dict(frontend=frontend.pid,marker=marker.fileno())),flush=True)
 assert os.read(value['blocked'],1)==b'R'  # Real CPU IO stand-in, not a native GPU call.
assert manager.observe(milliseconds=5000)
assert watch.input_lost and not watch.failed and manager.stop_attempted
assert marker.read()==b'TEST retained original marker'
watch.close();os.close(pidfd);frontend.stdin.close();frontend.stdout.close();stack.close()
print('same-custody-retained',flush=True)
"""


@pytest.mark.parametrize("disconnect", ["close", "writer-exit"])
def test_real_controller_blocked_IO_input_loss_stops_frontend_but_retains_original_frame(
    tmp_path, disconnect
):
    marker = tmp_path / "original.marker"
    marker.write_bytes(b"TEST retained original marker")
    with ExitStack() as stack:
        block_read, block_write = os.pipe()
        stopped_read, stopped_write = os.pipe()
        for fd in (block_read, block_write, stopped_read, stopped_write):
            stack.callback(os.close, fd)
        feeder = feeder_fd = None
        if disconnect == "writer-exit":
            input_read, input_write = os.pipe()
            feeder = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-u",
                    "-c",
                    'import os,signal,sys;os.write(int(sys.argv[1]),sys.stdin.buffer.readline());print("holding",flush=True);signal.pause()',
                    str(input_write),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                pass_fds=(input_write,),
            )
            os.close(input_write)
            feeder_fd = os.pidfd_open(feeder.pid)
            stack.callback(os.close, feeder_fd)
        controller = subprocess.Popen(
            [sys.executable, "-B", "-u", "-c", CONTROLLER],
            stdin=subprocess.PIPE if feeder is None else input_read,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            pass_fds=(block_read, stopped_write),
        )
        if feeder is not None:
            os.close(input_read)
        controller_fd = os.pidfd_open(controller.pid)
        stack.callback(os.close, controller_fd)
        frontend_fd = None
        try:
            stream = controller.stdin if feeder is None else feeder.stdin
            stream.write(
                json.dumps(
                    dict(marker=str(marker), blocked=block_read, stopped=stopped_write)
                ).encode()
                + b"\n"
            )
            stream.flush()
            if feeder is not None:
                assert feeder.stdout.readline() == b"holding\n"
            assert select.select([controller.stdout], [], [], 10)[0]
            value = json.loads(controller.stdout.readline())
            frontend_fd = os.pidfd_open(value["frontend"])
            stack.callback(os.close, frontend_fd)
            if feeder is None:
                controller.stdin.close()
            else:
                signal.pidfd_send_signal(feeder_fd, signal.SIGKILL)
                feeder.wait(timeout=5)
            assert select.select([stopped_read], [], [], 5)[0]
            assert os.read(stopped_read, 64) == b"TERM"
            assert select.select([frontend_fd], [], [], 5)[0]
            assert controller.poll() is None  # Blocked frame/retained FD did not unwind.
            assert (
                os.stat(f"/proc/{controller.pid}/fd/{value['marker']}").st_ino
                == marker.stat().st_ino
            )
            os.write(block_write, b"R")
            assert controller.wait(timeout=5) == 0
            assert controller.stdout.readline() == b"same-custody-retained\n"
        finally:
            if controller.poll() is None:
                signal.pidfd_send_signal(controller_fd, signal.SIGKILL)
                controller.wait(timeout=5)
            for process in (controller, feeder):
                if process is not None:
                    for stream in (process.stdin, process.stdout, process.stderr):
                        if stream is not None:
                            stream.close()
            if feeder is not None and feeder.poll() is None:
                signal.pidfd_send_signal(feeder_fd, signal.SIGKILL)
                feeder.wait(timeout=5)
