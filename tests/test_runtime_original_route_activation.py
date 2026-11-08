"""Real local inode/pipe tests; node signal, GPU and authority are TEST only."""

import ast
import inspect
import json
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_original_installer_port as ports
from gpu_platform_agent import runtime_kubelet_route as route

from scripts import runtime_original_native_frame as frame
from scripts.runtime_original_installer_port import OriginalInstallerOperationRejected

factory = ports.factory


@pytest.mark.parametrize("rc", [1, 2, 255, -1, None, True, False, 0.0])
def test_nonzero_or_invalid_exit_never_becomes_a_success_reply(rc, capsys):
    calls = []

    def activate():
        calls.append(rc)
        print("TEST-private-output-must-not-escape")
        return rc

    with pytest.raises(ValueError):
        frame.activate_original(SimpleNamespace(activate=activate))
    assert calls == [rc] and capsys.readouterr().out == ""


@pytest.mark.parametrize("stdout", ["", "bad JSON", "[]", "null", "true", "1", '"text"'])
def test_zero_exit_requires_one_transition_object(stdout, capsys):
    def activate():
        print(stdout)
        return 0

    with pytest.raises(ValueError):
        frame.activate_original(SimpleNamespace(activate=activate))
    assert capsys.readouterr().out == ""


def test_exact_success_retains_original_transition_without_authority_inference(capsys):
    value = dict(runtime_or_GPU_or_accounting_authority=False, original_process_exited=True)

    def activate():
        print(json.dumps(value))
        return 0

    assert frame.activate_original(SimpleNamespace(activate=activate)) == dict(
        exit_code=0, transition=value
    )
    assert capsys.readouterr().out == ""


def test_raised_failure_keeps_original_exception_without_output_or_retry(capsys):
    error = OSError("TEST-private-error")
    calls = []

    def activate():
        calls.append(1)
        print("TEST-private-output")
        raise error

    with pytest.raises(OSError) as caught:
        frame.activate_original(SimpleNamespace(activate=activate))
    assert caught.value is error and calls == [1] and capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "attempt", [None, True, 12, "", "../escape", "a/b", "AABBCCDD-1234-1234-1234-123456789ABC"]
)
def test_route_path_requires_canonical_attempt_before_io(tmp_path, attempt, monkeypatch):
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    with pytest.raises((ValueError, TypeError)):
        frame.original_route_directory(tmp_path, attempt)


def test_private_history_inside_exact_approved_host_mount_preserves_original_inode(tmp_path):
    host = tmp_path / "kubelet.conf.d"
    host.mkdir(mode=0o700)
    defaults = host / route.DEFAULT
    defaults.write_bytes(b"TEST baseline\n")
    defaults.chmod(0o600)
    expected = route.snapshot(host)
    attempt = str(uuid4())
    directory = frame.original_route_directory(host, attempt)
    assert directory.parent == host and directory.name == ".gpu-platform-route-" + attempt
    route.prepare(
        directory,
        host,
        expected,
        "unix:///var/lib/gpu-platform/TEST/kubelet.sock",
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )
    assert not any(p.suffix == ".conf" for p in directory.iterdir())
    inode = (directory / "body").stat().st_ino
    assert route.publish(directory)["published_original_inode"]
    assert (host / route.LEAF).stat().st_ino == inode
    assert route.snapshot(host) == expected
    assert route.retire(directory)["original_bytes_retained"]
    assert (directory / "retained").stat().st_ino == inode
    assert not (host / route.LEAF).exists() and route.snapshot(host) == expected


def test_frame_uses_same_mount_path_and_failed_reply_helper_before_native_start():
    source = inspect.getsource(frame._main)
    tree = ast.parse(source)
    calls = {
        n.func.id
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    }
    assert {"original_route_directory", "activate_original"} <= calls
    assert 'original_route_directory(HOST, v["attempt_id"])' in source
    assert 'prefix / "state/journal" / ("route-"' not in source
    assert "exit_code=rc" not in source


@pytest.mark.parametrize("mode", ["nonzero", "boolean", "float", "invalid-json", "raises"])
def test_real_pipe_declared_failure_keeps_same_owner_for_checked_cleanup(
    factory, monkeypatch, mode
):
    repo = Path(__file__).resolve().parents[1]
    paths = [str(repo), *map(str, (repo / "packages").glob("*/src"))]
    peer = """
import json,sys
from types import SimpleNamespace
sys.path[:0]=PATHS
from scripts import runtime_original_native_frame as frame
mode=sys.argv[1]
sys.stdout.buffer.write(b'TEST-PipeReady\\n');sys.stdout.buffer.flush()
for line in sys.stdin:
 op=json.loads(line)['operation']
 answer=dict(event='OriginalFirstInstaller',operation=op,authority=False)
 if op=='activate':
  def activate():
   print('bad JSON' if mode=='invalid-json' else '{}')
   if mode=='raises':raise OSError('TEST-private-error')
   return {'nonzero':1,'boolean':True,'float':0.0}.get(mode,0)
  try:answer.update(frame.activate_original(SimpleNamespace(activate=activate)))
  except Exception:answer.update(failed=True,same_originals_retained=True)
 elif op in {'restore','restore-ready'}:answer['transition']={}
 elif op=='close':answer.update(original_frame_closed=True,no_runtime_attempt=True,restored_ready_checked=False)
 else:raise AssertionError('TEST unexpected request')
 print(json.dumps(answer),flush=True)
 if op=='close':
  print(json.dumps(dict(event='NativeExecutionCredentialsClosed',original_FDs_closed=True,
   original_namespace_restored=True,private_credentials_removed=True,authority=False)),flush=True)
  break
""".replace("PATHS", repr(paths))
    monkeypatch.setattr(ports, "PEER", peer)
    port, child = factory(mode)
    with pytest.raises(OriginalInstallerOperationRejected):
        port.activate()
    assert port.pending is None and not port.transport_rejected and child.poll() is None
    with pytest.raises(ValueError):
        port.activate()  # NEVER redispatch the failed native activation.
    assert port.restore()["transition"] == {}
    assert port.restored_ready()["transition"] == {}
    port.close()
    assert child.wait(timeout=5) == 0
    assert port.observe_closed()["GPU_return_or_settlement"] is False
