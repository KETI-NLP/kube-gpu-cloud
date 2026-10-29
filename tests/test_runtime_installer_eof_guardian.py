"""Owned CPU frontend/pidfd only; no native/GPU or physical-return authority."""

import ast
import inspect
import json
import os
import select
import signal
import subprocess
import sys
from contextlib import ExitStack
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_kubelet_command as command

from scripts import runtime_original_native_frame as frame


class Retained(BaseException):
    pass


@pytest.mark.parametrize("operation", ["cleanup-original", "recover-raw"])
def test_actual_frame_recovery_branch_delegates_to_original_driver_only(operation):
    tree = ast.parse(inspect.getsource(frame._main))
    nodes = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.If) and ast.unparse(n.test) == f"op == '{operation}'"
    ]
    assert len(nodes) == 1
    calls = []
    driver = SimpleNamespace(
        cleanup_original=lambda: calls.append("Owned") or {"physical_release_verified": False},
        recover_original_raw=lambda **kw: calls.append(kw) or {"physical_release_verified": False},
    )
    namespace = dict(
        driver=driver,
        op=operation,
        command=dict(capability="allocation", flush=False),
        answer=lambda op, **result: calls.append((op, result)),
    )
    exec(
        compile(
            ast.Module(body=nodes[0].body, type_ignores=[]),
            "<actual-original-recovery-branch>",
            "exec",
        ),
        namespace,
    )
    assert calls[0] == (
        "Owned" if operation == "cleanup-original" else dict(capability="allocation", flush=False)
    )
    assert calls[1][0] == operation


def eof_branch():
    tree = ast.parse(inspect.getsource(frame._main))
    nodes = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.If)
        and ast.unparse(node.test)
        == "not closed and driver is not None and driver.activation_attempted"
    ]
    assert len(nodes) == 1
    return ast.Module(body=nodes, type_ignores=[])


@pytest.mark.parametrize(
    "outcome", [True, False, OSError, ValueError, KeyboardInterrupt, SystemExit]
)
def test_EOF_requests_owned_stop_once_but_always_retains_same_originals(
    monkeypatch, capsys, outcome
):
    events = []
    retained = tuple(object() for _ in range(5))

    def stop():
        events.append("stop-original")
        if isinstance(outcome, type):
            raise outcome("TEST private error must not be printed")
        return outcome

    def park(value):
        assert value == retained and all(a is b for a, b in zip(value, retained, strict=True))
        events.append("retain-originals")
        raise Retained

    driver = SimpleNamespace(activation_attempted=True, manager=object(), stop_frontend=stop)
    retained = (driver, *retained[1:])
    monkeypatch.setattr(command, "_retain_uncertain_originals", park)
    namespace = vars(frame) | dict(
        driver=driver,
        closed=False,
        manager_port=retained[1],
        view=retained[2],
        custody=retained[3],
        stack=retained[4],
        _retain_uncertain_originals=park,
    )
    with pytest.raises(Retained):
        exec(compile(eof_branch(), "<production-EOF-retention>", "exec"), namespace)
    assert events == ["stop-original", "retain-originals"]
    assert capsys.readouterr() == ("", "")


def test_activation_without_a_manager_only_retains_originals(monkeypatch):
    driver = SimpleNamespace(activation_attempted=True, manager=None)
    retained = (driver, object(), object(), object(), object())

    def park(value):
        assert value == retained
        raise Retained

    monkeypatch.setattr(command, "_retain_uncertain_originals", park)
    namespace = vars(frame) | dict(
        driver=driver,
        closed=False,
        manager_port=retained[1],
        view=retained[2],
        custody=retained[3],
        stack=retained[4],
        _retain_uncertain_originals=park,
    )
    with pytest.raises(Retained):
        exec(compile(eof_branch(), "<production-EOF-retention>", "exec"), namespace)


@pytest.mark.parametrize("closed,activated", [(True, True), (True, False), (False, False)])
def test_closed_or_unactivated_frame_does_not_enter_EOF_guardian(monkeypatch, closed, activated):
    def denied(*args):
        pytest.fail("No guardian/stop/retention is authorized by this branch")

    monkeypatch.setattr(command, "_retain_uncertain_originals", denied)
    driver = SimpleNamespace(activation_attempted=activated, manager=object(), stop_frontend=denied)
    namespace = vars(frame) | dict(driver=driver, closed=closed, _retain_uncertain_originals=denied)
    exec(compile(eof_branch(), "<production-EOF-retention>", "exec"), namespace)


CHILD = r"""
import ast,inspect,json,os,signal,subprocess,sys,threading
from contextlib import ExitStack
from types import SimpleNamespace
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent.runtime_kubelet_manager import OriginalKubeletManager
from gpu_platform_agent.scoped_runc import file_identity
from scripts import runtime_original_native_frame as frame
v=json.loads(sys.stdin.buffer.readline())
frontend=subprocess.Popen([sys.executable,'-I','-B','-u','-c',
 "import sys,time;print('CPUFrontendReady',flush=True);time.sleep(60)"],
 stdin=subprocess.PIPE,stdout=subprocess.PIPE)
assert frontend.stdout.readline()==b'CPUFrontendReady\n'
manager=object.__new__(OriginalKubeletManager)
manager.pid=os.getpid();manager.lock=threading.RLock();manager.closed=False
manager.stop_lock=threading.RLock();manager.stop_requested=threading.Event()
manager.stop_policy=(manager.pid,manager.stop_lock,manager.stop_requested)
manager.child=manager.spawned_child=frontend;manager.stop_attempted=False
manager.raw_pidfd=os.pidfd_open(frontend.pid)
manager.child_pin=(frontend,manager.raw_pidfd,file_identity(os.fstat(manager.raw_pidfd)))
stack=ExitStack();fd=os.open(v['marker'],os.O_RDONLY)
stack.callback(os.write,v['close_marker'],b'STACK-CLOSED')
stack.callback(os.close,fd)
stop_count=0
def stop():
 global stop_count
 stop_count+=1;os.write(v['signal_marker'],b'STOP')
 if v['failure']=='before':raise OSError('TEST private failure')
 result=manager.stop()
 if v['failure']=='after':raise KeyboardInterrupt('TEST private failure')
 return result
driver=SimpleNamespace(activation_attempted=True,manager=manager,stop_frontend=stop)
retained=(driver,object(),object(),object(),stack)
tree=ast.parse(inspect.getsource(frame._main))
nodes=[n for n in ast.walk(tree) if isinstance(n,ast.If) and ast.unparse(n.test)==
 'not closed and driver is not None and driver.activation_attempted']
assert len(nodes)==1
print(json.dumps(dict(controller=os.getpid(),frontend=frontend.pid,fd=fd,
 inode=os.fstat(fd).st_ino)),flush=True)
# A still-open pipe/observation delay is NOT EOF and cannot request a stop.
assert frame.read_packet(sys.stdin.buffer,32768) is None
env=vars(frame)|dict(driver=driver,closed=False,manager_port=retained[1],view=retained[2],
 custody=retained[3],stack=stack,_retain_uncertain_originals=command._retain_uncertain_originals)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<production-original-EOF>','exec'),env)
raise AssertionError('Uncertain custody returned')
"""


@pytest.mark.parametrize("failure", ["none", "before", "after"])
@pytest.mark.parametrize("disconnect", ["close", "parent-exit"])
def test_real_pipe_EOF_stops_only_original_CPU_frontend_and_preserves_retained_FDs(
    tmp_path, failure, disconnect
):
    marker = tmp_path / "original-marker"
    marker.write_bytes(b"TEST no credentials or original source")
    with ExitStack() as owned:
        close_r, close_w = os.pipe()
        signal_r, signal_w = os.pipe()
        for descriptor in (close_r, close_w, signal_r, signal_w):
            owned.callback(os.close, descriptor)
        feeder = feeder_fd = None
        if disconnect == "parent-exit":
            input_r, input_w = os.pipe()
            feeder = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-u",
                    "-c",
                    "import os,signal,sys;fd=int(sys.argv[1]);"
                    "data=sys.stdin.buffer.readline();os.write(fd,data);"
                    "print('OwnerHolding',flush=True);signal.pause()",
                    str(input_w),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                pass_fds=(input_w,),
            )
            os.close(input_w)
            feeder_fd = os.pidfd_open(feeder.pid)
            owned.callback(os.close, feeder_fd)
        controller = subprocess.Popen(
            [sys.executable, "-B", "-u", "-c", CHILD],
            stdin=subprocess.PIPE if feeder is None else input_r,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            pass_fds=(close_w, signal_w),
        )
        if feeder is not None:
            os.close(input_r)
        writer = controller.stdin if feeder is None else feeder.stdin
        assert writer is not None and controller.stdout is not None
        assert controller.stderr is not None
        controller_fd = os.pidfd_open(controller.pid)
        owned.callback(os.close, controller_fd)
        frontend_fd = None
        try:
            writer.write(
                (
                    json.dumps(
                        dict(
                            marker=str(marker),
                            close_marker=close_w,
                            signal_marker=signal_w,
                            failure=failure,
                        )
                    )
                    + "\n"
                ).encode()
            )
            writer.flush()
            if feeder is not None:
                assert feeder.stdout is not None
                ready, _, _ = select.select([feeder.stdout], [], [], 10)
                assert ready and feeder.stdout.readline() == b"OwnerHolding\n"
            ready, _, _ = select.select([controller.stdout], [], [], 10)
            assert ready, "known TEST controller did not initialize"
            raw = controller.stdout.readline()
            assert raw, "TEST controller exited before readiness"
            record = json.loads(raw)
            frontend_fd = os.pidfd_open(record["frontend"])
            assert not select.select([signal_r, close_r], [], [], 0.1)[0]
            if feeder is None:
                writer.close()  # Authoritative EOF, not a poll timeout.
            else:
                # The sole pipe writer really dies. The same controller/frame survives.
                signal.pidfd_send_signal(feeder_fd, signal.SIGKILL)
                assert feeder.wait(timeout=10) == -signal.SIGKILL
            ready, _, _ = select.select([controller.stderr], [], [], 10)
            assert ready
            assert controller.stderr.readline() == b"RuntimeOriginalKubeletUncertainRetained\n"
            ready, _, _ = select.select([signal_r], [], [], 1)
            assert ready, "EOF retained the frame but never requested its original frontend stop"
            assert os.read(signal_r, 16) == b"STOP"
            stopped = select.poll()
            stopped.register(frontend_fd, select.POLLIN)
            assert bool(stopped.poll(2000)) is (failure != "before")
            alive = select.poll()
            alive.register(controller_fd, select.POLLIN)
            for sig in (signal.SIGTERM, signal.SIGINT):
                signal.pidfd_send_signal(controller_fd, sig)
                assert not alive.poll(100) and controller.poll() is None
                assert (
                    os.stat(f"/proc/{controller.pid}/fd/{record['fd']}").st_ino == record["inode"]
                )
                assert not select.select([signal_r, close_r], [], [], 0)[0]
        finally:
            # Cleanup ONLY our known disposable CPU/controller pidfds. Never pilot/GPU.
            if frontend_fd is not None:
                try:
                    signal.pidfd_send_signal(frontend_fd, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                os.close(frontend_fd)
            if controller.poll() is None:
                signal.pidfd_send_signal(controller_fd, signal.SIGKILL)
            controller.wait(timeout=10)
            controller.stdout.close()
            controller.stderr.close()
            if not writer.closed:
                writer.close()
            if feeder is not None:
                if feeder.poll() is None:
                    signal.pidfd_send_signal(feeder_fd, signal.SIGKILL)
                feeder.wait(timeout=10)
                feeder.stdout.close()
