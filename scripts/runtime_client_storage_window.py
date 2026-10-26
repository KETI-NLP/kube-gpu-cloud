"""Fixed own 16KiB shared-allocation window over the SAME diagnostic41 capture.

Trusted operator only, not an installer/worker/source or physical-release port.
Unlike the separately approved inactive qualifier this arms 64 links and issues
own metadata/allocation/duplicate/free ioctls. Actual execution needs that scope.
No extra observer, arbitrary workload, mmap, GPU VA/channel, reset or accounting.
"""

import os
import select
import signal
import socket
import stat
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

from gpu_platform_agent import rm_client_storage_decode as decoder
from gpu_platform_agent import runtime_rm_shared_probe as shared
from gpu_platform_agent.rm_client_storage_capture import _ClientStorageCapture
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical

from scripts.runtime_client_storage_qualification import _coverage, _descriptors

PROFILE = "own-client-storage-shared-window/v1"
DEADLINE_SECONDS = 45  # Admission deadline; cannot interrupt a stuck kernel ioctl.
MAX_MESSAGE = 4096
MAX_CHECKS = 512

# Fixed installed code, not a caller-selected source/command/provider. The new
# exec occurs AFTER arm, so the existing initial-wake observer owns its birth.
# close_fds/pass_fds excludes all observer BPF/GPU/credential descriptors.
CHILD = r"""
import json,os,socket,sys,threading
s=socket.socket(fileno=int(sys.argv[1]));s.settimeout(45)
from gpu_platform_evidence import canonical
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.runtime_rm_cleanup_probe import _context,check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile,_loaded_profile
from gpu_platform_agent.runtime_rm_shared_probe import _fixed_workload
from pathlib import Path
def send(value):
 raw=canonical(value);check(len(raw)<=4096 and s.send(raw)==len(raw))
def read():
 raw,ancillary,flags,_=s.recvmsg(4096)
 check(raw and not ancillary and not flags&(socket.MSG_TRUNC|socket.MSG_CTRUNC))
 value=decode_json(raw,'own workload child');check(canonical(value)==raw)
 return value
try:
 v=read();check(type(v) is dict and set(v)=={'boot_id','gpu_uuid','group_id','level'})
 check(type(v['group_id']) is int and v['group_id']>0 and type(v['level']) is int and 0<v['level']<=32)
 owner=os.getpid(),threading.get_native_id();parent=os.getppid();sequence=0
 groups=Path('/proc/self/cgroup').read_text().splitlines()
 check(len(groups)==1 and groups[0].startswith('0::/') and groups[0]!='0::/')
 group=Path('/sys/fs/cgroup'+groups[0][3:]);info=group.stat(follow_symlinks=False)
 check(info.st_uid==0 and info.st_ino==v['group_id'])
 check(len(groups[0][3:].split('/'))-1==v['level'])
 pin=info.st_dev,info.st_ino,info.st_uid,info.st_mode
 def current():
  global sequence
  check(owner==(os.getpid(),threading.get_native_id()) and os.getppid()==parent)
  check(Path('/proc/self/cgroup').read_text().splitlines()==groups)
  now=group.stat(follow_symlinks=False)
  check((now.st_dev,now.st_ino,now.st_uid,now.st_mode)==pin)
  sequence+=1;check(sequence<=512)
  send({'current':sequence});ack=read()
  check(type(ack) is dict and set(ack)=={'ack'} and type(ack['ack']) is int and ack['ack']==sequence)
 original,_,_=_context(v['boot_id'],current,driver=True,thread_bound=True)
 _compiled_profile(original)
 def fresh():
  original();_loaded_profile(original)
 fresh();_fixed_workload(v['gpu_uuid'],fresh);fresh()
 send({'complete':True})
 release=read();check(type(release) is dict and set(release)=={'release'} and release['release'] is True)
 fresh();send({'exiting':True})
except BaseException:
 try:send({'failed':True})
 except BaseException:pass
 sys.exit(1)
finally:s.close()
"""


@dataclass(frozen=True)
class Window:
    report: dict
    projection: dict | None = field(default=None, repr=False)


def _guard(scope, current):
    original, _, _ = _context(scope.boot_id, current, driver=True, thread_bound=True)
    _compiled_profile(original)
    groups = Path("/proc/self/cgroup").read_text().splitlines()
    check(len(groups) == 1 and groups[0].startswith("0::/"))
    group = groups[0][3:]
    path = "/sys/fs/cgroup" + group
    info = os.stat(path, follow_symlinks=False)
    check(stat.S_ISDIR(info.st_mode) and info.st_uid == 0)
    check(scope.group_id == info.st_ino and scope.level == len(group.split("/")) - 1 > 0)
    pin = info.st_dev, info.st_ino

    def fresh():
        original()
        _loaded_profile(original)
        check(Path("/proc/self/cgroup").read_text().splitlines() == groups)
        now = os.stat(path, follow_symlinks=False)
        check(stat.S_ISDIR(now.st_mode) and (now.st_dev, now.st_ino) == pin)

    fresh()
    return fresh


_workload = shared._fixed_workload  # One implementation; low-level TEST/child port only.


def _cleanup_child(child, original_pid, pidfd, held):
    """Only original Popen; EOF first permits normal finally cleanup.

    No current/deadline gate for owned cleanup, PID lookup/adoption or restart.
    Unreaped/stuck cleanup raises; timeout is not termination/physical return.
    """
    if child is None:
        return
    check(child.pid == original_pid)

    def stop(sig):
        try:
            if pidfd is not None:
                check(held() is None)  # identity only, never reauthorization
                signal.pidfd_send_signal(pidfd, sig)
            else:
                # Only the original unreaped Popen when pidfd_open itself
                # failed BEFORE the private start packet was sent.
                child.send_signal(sig)
        except ProcessLookupError:
            pass  # Still require original wait/reap below, not absence truth.

    try:
        child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        stop(signal.SIGTERM)
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            stop(signal.SIGKILL)
            child.wait(timeout=3)


def _run_workload(scope, gpu_uuid, fresh, capture, deadline):
    """Original observed child, current RPC and held boundary before exit.

    Parent remains sole capture owner. There is no tenant-selected child/code,
    inherited observer FD, new sensor or task-row insertion. The original
    pidfd/Popen are held from spawn through positive exit/reap, never restored
    from a PID or receipt after restart. No duplicate attempt on any failure.
    """
    owner = os.getpid(), threading.get_native_id()
    child = pidfd = original_pid = pidfd_pin = None
    pidfd_bound = False
    parent, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    errors = []

    def pidfd_current():
        check(pidfd is not None and pidfd_pin is not None)
        assert pidfd is not None
        info = os.fstat(pidfd)
        check((info.st_dev, info.st_ino, info.st_mode) == pidfd_pin)
        check(os.readlink(f"/proc/self/fd/{pidfd}") == "anon_inode:[pidfd]")

    try:
        check(fresh() is None)
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", CHILD, str(peer.fileno())],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            pass_fds=(peer.fileno(),),
            env={
                k: v
                for k, v in os.environ.items()
                if k in {"PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ"}
            },
        )
        original_pid = child.pid
        pidfd = os.pidfd_open(original_pid, 0)
        info = os.fstat(pidfd)
        pidfd_pin = info.st_dev, info.st_ino, info.st_mode

        pidfd_current()
        check(
            f"Pid:\t{original_pid}" in Path(f"/proc/self/fdinfo/{pidfd}").read_text().splitlines()
        )
        pidfd_bound = True
        peer.close()
        poll = select.poll()
        poll.register(pidfd, select.POLLIN)

        def current():
            check(owner == (os.getpid(), threading.get_native_id()))
            check(child.pid == original_pid)
            check(pidfd_bound)
            pidfd_current()
            check(fresh() is None and time.monotonic() < deadline)
            check(owner == (os.getpid(), threading.get_native_id()) and child.pid == original_pid)
            pidfd_current()

        def live():
            check(not poll.poll(0) and child.poll() is None)

        def send(value):
            current()
            live()
            raw = canonical(value)
            parent.settimeout(max(0.001, deadline - time.monotonic()))
            check(len(raw) <= MAX_MESSAGE and parent.send(raw) == len(raw))

        def receive():
            while True:
                current()
                ready, _, _ = select.select(
                    [parent], [], [], min(0.05, max(0, deadline - time.monotonic()))
                )
                if ready:
                    raw, ancillary, flags, _ = parent.recvmsg(MAX_MESSAGE)
                    check(not ancillary and not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC))
                    return raw

        send(
            dict(
                boot_id=scope.boot_id, gpu_uuid=gpu_uuid, group_id=scope.group_id, level=scope.level
            )
        )
        sequence = 0
        released = False
        while True:
            raw = receive()
            value = decode_json(raw, "own workload parent")
            check(type(value) is dict and canonical(value) == raw)
            if set(value) == {"current"}:
                sequence += 1
                check(type(value["current"]) is int and value["current"] == sequence <= MAX_CHECKS)
                send(dict(ack=sequence))
            elif set(value) == {"complete"} and value["complete"] is True:
                check(not released and sequence > 0)
                current()
                live()
                boundary = capture.boundary(init_pid=original_pid)
                check(
                    type(boundary) is dict
                    and type(boundary["native_calls"]) is int
                    and boundary["native_calls"] > 0
                )
                origin = boundary["origin_task"]
                check(
                    type(origin) is dict and origin["worker"] == original_pid << 32 | original_pid
                )
                check(
                    type(origin["ordinal"]) is int
                    and 0 < origin["ordinal"] <= boundary["task_count"]
                )
                check(type(origin["start_boottime_ns"]) is int and origin["start_boottime_ns"] > 0)
                send(dict(release=True))
                released = True
            elif set(value) == {"exiting"} and value["exiting"] is True:
                check(released and sequence > 0)
                check(receive() == b"")
                check(child.wait(timeout=max(0.001, deadline - time.monotonic())) == 0)
                rows = poll.poll(0)
                check(len(rows) == 1 and rows[0][0] == pidfd)
                check(
                    rows[0][1] & select.POLLIN
                    and not rows[0][1] & ~(select.POLLIN | select.POLLHUP)
                )
                current()
                return
            else:
                raise ValueError("OwnAllocationChildRejected")
    finally:
        # Closing the private channel first wakes the original child into its
        # own finally, which does not depend on another current ACK.
        for channel in (parent, peer):
            try:
                channel.close()
            except BaseException as error:
                errors.append(error)
        trusted_pidfd = None
        if pidfd is not None:
            try:
                pidfd_current()
                check(pidfd_bound)
                trusted_pidfd = pidfd
            except BaseException as error:
                errors.append(error)
        try:
            # On FD identity loss retain the failure and use only the original
            # unreaped Popen. Never signal or close a substituted descriptor.
            _cleanup_child(child, original_pid, trusted_pidfd, pidfd_current)
        except BaseException as error:
            errors.append(error)
        if pidfd is not None:
            try:
                pidfd_current()
                owned, pidfd = pidfd, None
                os.close(owned)
            except BaseException as error:
                errors.append(error)
        if errors:
            raise ValueError("OwnAllocationChildCleanupFailed") from None


def collect(scope, *, gpu_uuid, current):
    """One original capture, one workload, one sealed read; never retry/fallback.

    Private raw bytes stay off the printable report. The caller must durably
    retain the complete projection BEFORE using the existing pure decoder. We
    do not parse it here or invent another host journal/source. Raw collection
    is not firmware success, allocation completeness, S1 or release authority.
    """
    check(type(scope) is Scope and callable(current))
    check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
    check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
    owner = os.getpid(), threading.get_native_id()
    start = time.monotonic()
    base = _guard(scope, current)

    def fresh():
        check(owner == (os.getpid(), threading.get_native_id()))
        check(time.monotonic() - start < DEADLINE_SECONDS)
        check(base() is None)

    fresh()
    before = _descriptors()
    capture = None
    projection = None
    rows = []
    failures = []
    armed = sampled = False
    stage = "constructor"
    try:
        capture = _ClientStorageCapture(fresh, scope)
        stage = "entry"
        capture.__enter__()
        stage = "coverage-before"
        rows = capture.final_links()
        _coverage(rows)
        fresh()
        stage = "arm"
        armed = True  # attempt, including ambiguous failure
        capture.arm()
        stage = "workload"
        _run_workload(scope, gpu_uuid, fresh, capture, start + DEADLINE_SECONDS)
        fresh()
        stage = "seal"
        capture.seal()
        stage = "sample"
        sampled = True
        projection, final = capture.sample()
        _coverage(final)
        check(final == rows)
        stage = "projection"
        check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
        check(projection["mode"] == decoder.MODE)
        frames = projection["frames"]
        check(type(frames) is tuple and all(type(frame) is bytes for frame in frames))
        check(tuple(map(len, frames)) == decoder.FRAME_SIZES)
        check(type(projection["status"]) is dict)
        fresh()
    except Exception as error:
        failures.append(dict(stage=stage, type=type(error).__name__))
    finally:
        if capture is not None and not capture.closed:
            try:
                capture.close()
            except Exception as error:
                failures.append(dict(stage="close", type=type(error).__name__))
    restored = _descriptors() == before
    try:
        fresh()
    except Exception as error:
        failures.append(dict(stage="post-current", type=type(error).__name__))
    clean = capture is not None and capture.closed and capture.close_result is True
    success = not failures and clean and restored and projection is not None
    return Window(
        dict(
            profile=PROFILE,
            raw_window_collected=success,
            decoded=False,
            durably_retained=False,
            synthetic_unqualified_scope=True,
            arm_attempted=armed,
            sample_attempted=sampled,
            links_verified=rows,
            failures=failures,
            capture_close_success=clean,
            original_descriptor_set_restored=restored,
            physical_authority=False,
            source_S1_or_accounting_authority=False,
        ),
        projection if success else None,
    )
