"""Real local child/socket/pidfd; positive GPU/root/cgroup/boundary are TEST.

No actual BPF or GPU calls. Override only the CHILD's host/workload bindings,
not its current/release/exit protocol; parent code and process lifetime are real.
"""

import json
import os
import signal
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from gpu_platform_agent.journal import ProtocolError
from test_rm_task_page_origins import tracescope

from scripts import runtime_client_storage_window as m

GPU = "GPU-11111111-1111-4111-8111-111111111111"


def descriptors():
    return m._descriptors()


@pytest.fixture
def port(tmp_path, monkeypatch):
    scope = tracescope()
    events_file = tmp_path / "TEST-child-events.jsonl"
    sentinel = tmp_path / "TEST-private-parent-only"
    sentinel.write_bytes(b"TEST not a credential")
    fd = os.open(sentinel, os.O_RDONLY)
    os.set_inheritable(fd, True)  # Must still be excluded by close_fds.
    info = os.fstat(fd)
    state = SimpleNamespace(children=[], checks=0, boundary=0, fault=None, events_file=events_file)
    group = "/" + "/".join(["TEST-own-child"] * scope.level)
    setup = f"""
# TEST-only host and fixed GPU workload adapters. The production constant has
# no source/provider input and contains none of these substitutions.
from types import SimpleNamespace
TEST_EVENT={str(events_file)!r}
def TEST_record(stage):
 with open(TEST_EVENT,'a') as stream:
  stream.write(json.dumps({{'stage':stage,'pid':os.getpid()}})+chr(10));stream.flush()
class Path:
 def __init__(self,path):self.path=path
 def read_text(self):
  assert self.path=='/proc/self/cgroup'
  return {"0::" + group + chr(10)!r}
 def stat(self,**kw):
  assert self.path=={"/sys/fs/cgroup" + group!r}
  return SimpleNamespace(st_dev=7,st_ino={scope.group_id},st_uid=0,st_mode=0o40700)
def _context(boot,callback,**kw):
 assert boot=={scope.boot_id!r} and kw=={{'driver':True,'thread_bound':True}}
 callback();return callback,os.getpid(),threading.get_native_id()
def _compiled_profile(callback):callback()
def _loaded_profile(callback):callback()
def _fixed_workload(gpu,callback):
 assert gpu=={GPU!r}
 for leaf in os.listdir('/proc/self/fd'):
  try:info=os.fstat(int(leaf))
  except OSError:continue
  assert (info.st_dev,info.st_ino)!={(info.st_dev, info.st_ino)!r}
 TEST_record('workload-enter')
 try:
  callback();callback()
 finally:TEST_record('workload-cleanup')
"""
    assert m.CHILD.count("\ntry:\n v=read()") == 1
    safe = m.CHILD.replace("\ntry:\n v=read()", setup + "\ntry:\n v=read()", 1)
    popen = subprocess.Popen

    def spawn(argv, **kw):
        assert argv[:5] == [m.sys.executable, "-I", "-B", "-u", "-c"]
        assert argv[5] == m.CHILD
        assert kw["close_fds"] is True and len(kw["pass_fds"]) == 1
        assert all(kw[n] == subprocess.DEVNULL for n in ("stdin", "stdout", "stderr"))
        assert not {"LD_PRELOAD", "LD_AUDIT", "LD_LIBRARY_PATH", "PYTHONPATH", "PYTHONHOME"} & set(
            kw["env"]
        )
        selected = safe
        if state.fault == "child-failure":
            selected = selected.replace(
                "callback();callback()", "callback();raise OSError('TEST private child error')"
            )
        elif state.fault == "no-check":
            selected = selected.replace(
                "original,_,_=_context",
                "raise RuntimeError('TEST before check')\n original,_,_=_context",
            )
        elif state.fault == "complete-no-check":
            selected = selected.replace(
                "original,_,_=_context", "send({'complete':True})\n original,_,_=_context"
            )
        elif state.fault == "nonzero-exit":
            selected = selected.replace(
                "fresh();send({'exiting':True})", "fresh();send({'exiting':True});sys.exit(7)"
            )
        elif state.fault == "extra-tail":
            selected = selected.replace(
                "fresh();send({'exiting':True})",
                "fresh();send({'exiting':True});send({'extra':True})",
            )
        elif state.fault == "duplicate-complete":
            selected = selected.replace(
                "send({'complete':True})", "send({'complete':True});send({'complete':True})"
            )
        elif state.fault == "bool-sequence":
            selected = selected.replace("send({'current':sequence})", "send({'current':True})")
        elif state.fault == "integer-complete":
            selected = selected.replace("send({'complete':True})", "send({'complete':1})")
        elif state.fault == "late-current":
            selected = selected.replace(
                "callback();callback()", "callback();time.sleep(3);callback()"
            )
            selected = "import time\n" + selected
        elif state.fault == "sequence-limit":
            selected = selected.replace("callback();callback()", "[callback() for _ in range(600)]")
        elif state.fault == "noncanonical":
            selected = selected.replace("send({'current':sequence})", "s.send(b'{ \"current\":1}')")
        elif state.fault == "duplicate-key":
            selected = selected.replace(
                "send({'current':sequence})", 's.send(b\'{"current":1,"current":1}\')'
            )
        elif state.fault == "oversize":
            selected = selected.replace("send({'current':sequence})", "s.send(b'x'*4097)")
        elif state.fault == "extra-key":
            selected = selected.replace(
                "send({'current':sequence})", "send({'current':sequence,'extra':True})"
            )
        elif state.fault == "float-sequence":
            selected = selected.replace("send({'current':sequence})", "send({'current':1.0})")
        elif state.fault == "unexpected-rights":
            selected = "import array\n" + selected.replace(
                "send({'current':sequence})",
                "s.sendmsg([canonical({'current':sequence})],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[s.fileno()]))])",
            )
        argv = [*argv[:5], selected, argv[6]]
        child = popen(argv, **kw)
        state.children.append(child)
        return child

    monkeypatch.setattr(m.subprocess, "Popen", spawn)

    def fresh():
        state.checks += 1
        if state.fault == "revoke" and state.checks >= 9:
            raise PermissionError("TEST revoked")
        if state.fault == "revoke-during-workload" and events_file.exists():
            raise PermissionError("TEST revoked during workload")

    class Capture:
        def boundary(self, *, init_pid):
            state.boundary += 1
            (child,) = [child for child in state.children if child.pid == init_pid]
            assert child.pid == init_pid and child.poll() is None
            assert "workload-cleanup" in events_file.read_text()
            origin = dict(ordinal=1, worker=init_pid << 32 | init_pid, start_boottime_ns=23)
            value = dict(native_calls=12, task_count=1, origin_task=origin)
            if state.fault == "missing-birth":
                raise ValueError("TEST unknown original task")
            if state.fault == "zero-native":
                value["native_calls"] = 0
            if state.fault == "other-worker":
                origin["worker"] += 1
            if state.fault == "lost-boundary-current":
                state.fault = "revoke"
            return value

    state.scope, state.current, state.capture = scope, fresh, Capture()
    state.run = lambda: m._run_workload(scope, GPU, fresh, state.capture, time.monotonic() + 5)
    yield state
    os.close(fd)
    assert all(child.poll() is not None for child in state.children)


def test_real_original_child_is_held_for_boundary_and_positively_reaped(port):
    before = descriptors()
    port.run()
    assert len(port.children) == port.boundary == 1
    assert port.children[0].returncode == 0
    assert port.checks > 10 and descriptors() == before
    rows = [json.loads(line) for line in port.events_file.read_text().splitlines()]
    assert [r["stage"] for r in rows] == ["workload-enter", "workload-cleanup"]
    assert {r["pid"] for r in rows} == {port.children[0].pid}
    assert os.getpid() != port.children[0].pid


@pytest.mark.parametrize(
    "fault",
    [
        "child-failure",
        "no-check",
        "complete-no-check",
        "nonzero-exit",
        "extra-tail",
        "duplicate-complete",
        "bool-sequence",
        "integer-complete",
        "revoke",
        "missing-birth",
        "zero-native",
        "other-worker",
        "lost-boundary-current",
        "revoke-during-workload",
        "sequence-limit",
        "noncanonical",
        "duplicate-key",
        "oversize",
        "extra-key",
        "float-sequence",
        "unexpected-rights",
    ],
)
def test_failure_reaps_original_child_without_relaunch_or_parent_FD_leak(port, fault):
    port.fault = fault
    before = descriptors()
    with pytest.raises((ValueError, PermissionError, ProtocolError)):
        port.run()
    assert len(port.children) == 1 and port.children[0].poll() is not None
    assert descriptors() == before
    if fault not in {
        "no-check",
        "complete-no-check",
        "bool-sequence",
        "revoke",
        "noncanonical",
        "duplicate-key",
        "oversize",
        "extra-key",
        "float-sequence",
        "unexpected-rights",
    }:
        rows = [json.loads(line) for line in port.events_file.read_text().splitlines()]
        assert [row["stage"] for row in rows] == ["workload-enter", "workload-cleanup"]
    if fault in {
        "missing-birth",
        "zero-native",
        "other-worker",
        "lost-boundary-current",
        "nonzero-exit",
        "extra-tail",
        "duplicate-complete",
    }:
        assert port.boundary == 1


def test_deadline_is_not_an_exit_proof_and_does_not_restart(port):
    port.fault = "late-current"
    before = descriptors()
    with pytest.raises(ValueError):
        m._run_workload(port.scope, GPU, port.current, port.capture, time.monotonic() + 1.5)
    assert len(port.children) == 1 and port.boundary == 0
    assert descriptors() == before


def test_denied_before_spawn_creates_no_child(port):
    def denied():
        raise PermissionError("TEST denied")

    before = descriptors()
    with pytest.raises(PermissionError):
        m._run_workload(port.scope, GPU, denied, port.capture, time.monotonic() + 5)
    assert not port.children and descriptors() == before


def test_pidfd_open_failure_never_sends_start_or_adopts_another_process(port, monkeypatch):
    def denied(*args):
        raise OSError("TEST pidfd unavailable")

    monkeypatch.setattr(m.os, "pidfd_open", denied)
    before = descriptors()
    with pytest.raises(OSError):
        port.run()
    assert len(port.children) == 1 and not port.events_file.exists()
    assert descriptors() == before


def test_independent_parallel_children_do_not_share_pidfd_or_reconstruct_custody(port):
    before = descriptors()
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda _: port.run(), range(8)))
    assert len(port.children) == port.boundary == 8
    assert len({child.pid for child in port.children}) == 8
    assert all(child.returncode == 0 for child in port.children)
    assert descriptors() == before


@pytest.mark.parametrize("restart", [1, 2])
def test_cold_controller_never_adopts_previous_process_or_receipt(tmp_path, restart):
    directory = tmp_path / str(restart)
    directory.mkdir(mode=0o700)
    code = f"""
from pathlib import Path
import pytest
from test_runtime_client_storage_child import port,descriptors
patch=pytest.MonkeyPatch()
fixture=port.__wrapped__(Path({str(directory)!r}),patch)
try:
 state=next(fixture)
 before=descriptors();state.run()
 assert len(state.children)==1 and state.children[0].returncode==0
 assert descriptors()==before
 try:next(fixture)
 except StopIteration:pass
finally:patch.undo()
print('CPU child reaped; no adoption')
"""
    result = subprocess.run([m.sys.executable, "-B", "-c", code], capture_output=True, timeout=30)
    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout == b"CPU child reaped; no adoption\n"


@pytest.mark.parametrize("fault", [None, "missing-birth"])
def test_collect_uses_observed_child_before_seal_and_never_early_decodes(port, monkeypatch, fault):
    from test_runtime_client_storage_window import backend

    run = m._run_workload
    scope, events, _ = backend(monkeypatch)
    monkeypatch.setattr(m, "_run_workload", run)
    port.fault = fault

    def boundary(self, *, init_pid):
        events.append("child-boundary")
        return port.capture.boundary(init_pid=init_pid)

    def forbidden(*args, **kw):
        pytest.fail("decode before durable raw retention")

    monkeypatch.setattr(m._ClientStorageCapture, "boundary", boundary, raising=False)
    monkeypatch.setattr(m.decoder, "decode", forbidden)
    before = descriptors()
    result = m.collect(scope, gpu_uuid=GPU, current=lambda: None)
    assert len(port.children) == port.boundary == 1
    assert events.index("arm") < events.index("child-boundary") < events.index("close")
    if fault is None:
        assert events.index("child-boundary") < events.index("seal") < events.index("sample")
        assert port.children[0].returncode == 0
        assert result.report["raw_window_collected"] and len(result.projection["frames"]) == 41
    else:
        assert "seal" not in events and "sample" not in events
        assert not result.report["raw_window_collected"] and result.projection is None
    assert (
        result.report["capture_close_success"] and result.report["original_descriptor_set_restored"]
    )
    assert not result.report["decoded"] and not result.report["durably_retained"]
    assert (
        not result.report["physical_authority"]
        and not result.report["source_S1_or_accounting_authority"]
    )
    assert descriptors() == before


@pytest.mark.parametrize("timeouts", [0, 1, 2, 3])
def test_owned_cleanup_signals_only_original_pidfd_once_and_never_calls_current(
    monkeypatch, timeouts
):
    events = []

    class Child:
        pid = 17

        def wait(self, *, timeout):
            events.append("wait")
            if events.count("wait") <= timeouts:
                raise subprocess.TimeoutExpired("TEST original child", timeout)
            return -9 if timeouts else 0

        def send_signal(self, sig):
            pytest.fail("must use original pidfd when held")

    monkeypatch.setattr(m.signal, "pidfd_send_signal", lambda fd, sig: events.append((fd, sig)))

    def held():
        events.append("identity")

    if timeouts == 3:
        with pytest.raises(subprocess.TimeoutExpired):
            m._cleanup_child(Child(), 17, 91, held)
    else:
        m._cleanup_child(Child(), 17, 91, held)
    assert events.count((91, signal.SIGTERM)) == int(timeouts > 0)
    assert events.count((91, signal.SIGKILL)) == int(timeouts > 1)
    assert events.count("identity") == min(timeouts, 2)


def test_foreign_pidfd_is_not_authority_to_signal_another_process(port, monkeypatch):
    original = m.os.pidfd_open
    signals = []
    monkeypatch.setattr(m.os, "pidfd_open", lambda pid, flags: original(os.getpid(), flags))
    monkeypatch.setattr(m.signal, "pidfd_send_signal", lambda *a: signals.append(a))
    before = descriptors()
    with pytest.raises(ValueError):
        port.run()
    assert len(port.children) == 1 and port.children[0].poll() is not None
    assert not signals and not port.events_file.exists()
    assert descriptors() == before


def test_no_non_none_permission_result_can_spawn_a_child(port):
    before = descriptors()
    with pytest.raises(ValueError):
        m._run_workload(port.scope, GPU, lambda: True, port.capture, time.monotonic() + 5)
    assert not port.children and descriptors() == before


@pytest.mark.parametrize("field", ["ack", "release"])
def test_child_does_not_accept_boolean_ack_or_integer_release(port, monkeypatch, field):
    original = m.canonical

    def malformed(value):
        if set(value) == {field}:
            value = {field: True if field == "ack" else 1}
        return original(value)

    monkeypatch.setattr(m, "canonical", malformed)
    before = descriptors()
    with pytest.raises(ValueError):
        port.run()
    assert len(port.children) == 1 and port.children[0].poll() is not None
    assert port.boundary == int(field == "release")
    assert descriptors() == before


def test_replaced_pidfd_is_neither_signalled_nor_closed_as_original(port, monkeypatch):
    original_open = m.os.pidfd_open
    held = []

    def opened(pid, flags):
        fd = original_open(pid, flags)
        held.append(fd)
        return fd

    monkeypatch.setattr(m.os, "pidfd_open", opened)
    original_boundary = port.capture.boundary

    def boundary(*, init_pid):
        result = original_boundary(init_pid=init_pid)
        fd = held[-1]
        os.close(fd)
        replacement = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        if replacement != fd:
            os.dup2(replacement, fd)
            os.close(replacement)
        return result

    monkeypatch.setattr(port.capture, "boundary", boundary)
    before = descriptors()
    try:
        with pytest.raises(ValueError):
            port.run()
        assert len(port.children) == 1 and port.children[0].poll() is not None
        assert os.readlink(f"/proc/self/fd/{held[0]}") == "/dev/null"
    finally:
        if held:
            os.close(held[0])
    assert descriptors() == before


def test_cleanup_identity_loss_at_signal_time_is_not_authorization_to_use_replaced_FD(monkeypatch):
    signals = []

    class Child:
        pid = 17

        def wait(self, *, timeout):
            raise subprocess.TimeoutExpired("TEST original", timeout)

    def lost():
        raise ValueError("TEST original FD replaced while waiting")

    monkeypatch.setattr(m.signal, "pidfd_send_signal", lambda *args: signals.append(args))
    with pytest.raises(ValueError):
        m._cleanup_child(Child(), 17, 91, lost)
    assert not signals
