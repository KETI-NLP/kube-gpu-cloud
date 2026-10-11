"""Real original child/pidfd/FD retention; native lifecycle ports are TEST.

No pilot, native allocation, fence, GPU or settlement authority is exercised.
SIGKILL below is ONLY terminal cleanup of our known disposable local child.
"""

import json
import os
import select
import signal
import subprocess
import sys
import time
from contextlib import ExitStack

import pytest
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from test_runtime_kubelet_command import bridge_binary as bridge_binary
from test_runtime_kubelet_command import coordinator as coordinator
from test_runtime_kubelet_command import declaration as declaration
from test_runtime_kubelet_command import envelope as envelope
from test_runtime_kubelet_command import prepared as prepared
from test_runtime_kubelet_command import target as target

CHILD = r"""
import json,os,sys
from contextlib import ExitStack
from dataclasses import asdict
from types import SimpleNamespace
from gpu_platform_agent import runtime_kubelet_command as module
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
wire=json.loads(sys.stdin.readline());value=wire['value']
value['actor']=asdict(ShimIdentity.inspect_kernel(os.getpid()))
path=wire['path'];fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
os.write(fd,json.dumps(value).encode());os.close(fd)
module._validate_launch_envelope=lambda _:None  # TEST capability positive only.
original=module._retain_uncertain_originals
if wire['clear_list']:
 def TEST_clear_list(retained):
  module._uncertain_originals.clear()
  original(retained)
 module._retain_uncertain_originals=TEST_clear_list
def closeable(name):
 return SimpleNamespace(close=lambda:os.write(wire['marker_fd'],name.encode()))
module._configured=lambda *a,**k:(closeable('journal'),closeable('manager'),closeable('host'),{})
class Runtime:
 def __init__(self,*a,**k):
  self.execution=self.process=None
  self.owner=SimpleNamespace(creator=object())
 def start(self,**k):
  self.guard=k['self_custody'];self.process=SimpleNamespace(child=object())
 def stop(self):
  if wire['failure']=='runtime.stop':raise ValueError('TEST secret must never be printed')
 def close(self):
  if wire['failure']=='runtime.close':raise ValueError('TEST secret must never be printed')
class Execution:
 def __init__(self,r,*a,**k):self.runtime=r;r.execution=self
 def prepare(self):pass
 def close(self):
  if wire['failure']=='execution.close':raise ValueError('TEST secret must never be printed')
class Frontend:
 def __init__(self,e,**k):self.execution=e;self.child=object()
 def start(self):return SimpleNamespace(handle_once=self.TEST_stop)
 def TEST_stop(self):raise ValueError('TEST stop serving')
 def current(self):pass
 def stop(self):
  if wire['failure']=='frontend.interrupt':raise KeyboardInterrupt()
  if wire['failure']=='frontend.exit':raise SystemExit(1)
  if wire['failure']=='frontend.stop':raise ValueError('TEST secret must never be printed')
 def close(self):
  if wire['failure']=='frontend.close':raise ValueError('TEST secret must never be printed')
module.OriginalGPUHostRuntime=Runtime
module.OriginalGPUHostExecution=Execution
module.OriginalKubeletFrontend=Frontend
# Publish only original private input inode, never its body/credential or a
# positive admission/physical-return claim. Same original FD is checked later.
park=module._retain_uncertain_originals
def TEST_metadata(retained):
 guard=retained[3];fd=guard.files[0][1];i=os.fstat(fd)
 print(json.dumps(dict(fd=fd,device=i.st_dev,inode=i.st_ino)),file=sys.stderr,flush=True)
 if wire['diagnostic_closed']:os.close(2)
 park(retained)
module._retain_uncertain_originals=TEST_metadata
if wire['mode']=='owned':
 from gpu_platform_agent import runtime_host_owned_command as owned
 from gpu_platform_agent import runtime_kubelet_recovery as recovery
 class TEST_Port:
  def __init__(self,*a,**k):pass
  def close(self):os.write(wire['marker_fd'],b'port-close')
  def current(self):pass
 class TEST_Owner:
  def __init__(self,*a,**k):self.child=SimpleNamespace(poll=lambda:None);self.ingress=self
  def start(self):pass
  def current(self):pass
  def handle_whole_once(self):raise ValueError('TEST stop serving')
  def stop(self):
   if wire['failure']=='frontend.stop':raise ValueError('TEST secret must never be printed')
  def close(self):
   if wire['failure']=='frontend.close':raise ValueError('TEST secret must never be printed')
 recovery.inherited_values=lambda *a,**k:{}  # TEST native/recovery positives only.
 recovery.OriginalOwnedCRIPort=TEST_Port
 recovery.OriginalOwnedKubeletFrontend=TEST_Owner
 with ExitStack() as stack:
  stack.callback(lambda:os.write(wire['marker_fd'],b'original-stack-close'))
  guard=module._Custody(stack);guard.retain(path,2*1024**2);guard.approve(ShimIdentity.inspect_kernel(os.getpid()))
  owned._serve_owned_frontend(stack,guard,object(),object(),{},dict(owned_frontend={'rpc':{}},cri_execution_sha256='a'*64,expected_snapshot_sha256='b'*64),{})
 raise SystemExit('TEST owned uncertain drain must not return')
raise SystemExit(module.run('--serve-kubelet',path))
"""


CASES = [
    (mode, failure, clear, False)
    for mode, failures in [
        (
            "first",
            [
                "frontend.stop",
                "frontend.close",
                "frontend.interrupt",
                "frontend.exit",
                "execution.close",
                "runtime.stop",
                "runtime.close",
            ],
        ),
        ("owned", ["frontend.stop", "frontend.close"]),
    ]
    for failure in failures
    for clear in [False, True]
] + [("first", "frontend.stop", True, True)]


@pytest.mark.parametrize("mode,failure,clear_list,diagnostic_closed", CASES)
def test_same_official_run_cannot_exit_or_close_originals_after_uncertain_drain(
    envelope, tmp_path, mode, failure, clear_list, diagnostic_closed
):
    value, _ = envelope
    borrowed = (value["kubelet"]["fd"], value["listener"]["fd"])
    r, w = os.pipe()
    with ExitStack() as stack:
        stack.callback(os.close, r)
        stack.callback(os.close, w)
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", CHILD],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            pass_fds=(*borrowed, w),
        )
        pidfd = os.pidfd_open(child.pid)
        stack.callback(os.close, pidfd)
        try:
            child.stdin.write(
                (
                    json.dumps(
                        dict(
                            value=value,
                            path=str(tmp_path / "child-input.json"),
                            marker_fd=w,
                            failure=failure,
                            mode=mode,
                            clear_list=clear_list,
                            diagnostic_closed=diagnostic_closed,
                        )
                    )
                    + "\n"
                ).encode()
            )
            child.stdin.close()
            poll = select.poll()
            poll.register(child.stderr.fileno(), select.POLLIN | select.POLLHUP)
            assert poll.poll(10000), "original child has not produced its bounded retention event"
            raw = child.stderr.readline()
            assert raw.startswith(b"{"), raw  # A pre-drain denial is not retention evidence.
            pin = json.loads(raw)
            if diagnostic_closed:
                assert child.stderr.readline() == b""
                expected = sum(1 << (sig - 1) for sig in (signal.SIGTERM, signal.SIGINT))
                until = time.monotonic() + 5
                while True:
                    with open(f"/proc/{child.pid}/status") as status:
                        mask = next(
                            int(row.split()[1], 16) for row in status if row.startswith("SigCgt:")
                        )
                    if mask & expected == expected:
                        break
                    assert child.poll() is None and time.monotonic() < until
                    time.sleep(0.01)  # Observe THIS original child only; no readiness assumption.
            else:
                assert child.stderr.readline() == b"RuntimeOriginalKubeletUncertainRetained\n"
            with KernelProcessHandle(
                ShimIdentity.inspect_kernel(child.pid), kernel_fd=pidfd
            ) as held:
                before = held.inspect()
                exit_poll = select.poll()
                exit_poll.register(pidfd, select.POLLIN)
                for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGTERM):
                    signal.pidfd_send_signal(pidfd, sig)
                    assert not exit_poll.poll(100)
                    assert held.inspect() == before and child.poll() is None
                    info = os.stat(f"/proc/{child.pid}/fd/{pin['fd']}")
                    assert (info.st_dev, info.st_ino) == (pin["device"], pin["inode"])
                    assert not select.select([r], [], [], 0)[0]  # No original stack close callback.
        finally:
            if child.poll() is None:
                signal.pidfd_send_signal(pidfd, signal.SIGKILL)  # Exact disposable TEST child only.
            child.wait(timeout=10)
            child.stderr.close()
        assert child.returncode == -signal.SIGKILL
        for fd in borrowed:
            os.fstat(fd)  # Parent originals were never closed by child cleanup.
