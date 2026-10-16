"""Trusted-operator self probe: original observer spans its original child exit.

Provider source bytes are trusted reviewed installation input, NOT tenant input,
an authenticated provider, or authority. No public API/CLI accepts this packet.
The child runs only the existing bounded self-sysmem experiment. The parent
never adopts another PID/map/session or turns exit/timeout into GPU return.
"""

import hashlib
import json
import os
import select
import stat
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID

from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile

PROVIDERS = tuple(
    "gpu_platform_agent." + n
    for n in (
        "runtime_rm_client_probe",
        "runtime_rm_cleanup_probe",
        "runtime_uvm_lifecycle_probe",
        "runtime_rm_root_lifecycle_probe",
        "runtime_target_driver_trace",
        "runtime_rm_os_block_trace",
        "runtime_rm_shared_probe",
    )
)
MAXIMUM = 128 * 1024
CHILD = r"""
import hashlib,importlib,json,os,signal,sys,threading,types
from pathlib import Path
v=json.loads(sys.stdin.buffer.readline(1024*1024))
assert hashlib.sha256(json.dumps(v['sources'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==v['sources_sha256']
for full in v['order']:
 package,name=full.split('.');parent=importlib.import_module(package);m=types.ModuleType(full)
 sys.modules[full]=m;setattr(parent,name,m)
 exec(compile(v['sources'][full],'<reviewed-self-shared-provider:'+full+'>','exec'),m.__dict__)
from gpu_platform_agent.runtime_rm_shared_probe import probe,RMSharedProbeIncomplete
pid,tid=os.getpid(),threading.get_native_id()
def current():
 assert (os.getpid(),threading.get_native_id())==(pid,tid)
 assert os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0
 assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==v['boot_id']
 assert Path('/proc/self/cgroup').read_text().splitlines()==['0::'+v['group']['path']]
 s=os.stat('/sys/fs/cgroup'+v['group']['path'],follow_symlinks=False)
 assert (s.st_dev,s.st_ino)==(v['group']['device'],v['group']['inode'])
def expired(signum,frame):raise TimeoutError('OwnSharedChildDeadline')
signal.signal(signal.SIGALRM,expired);signal.alarm(25)
try:
 current()
 try:report=probe(boot_id=v['boot_id'],gpu_uuid=v['gpu_uuid'],current=current)
 except RMSharedProbeIncomplete as error:report=error.report
 current();print(json.dumps(report),flush=True)
 assert sys.stdin.buffer.read(1)==b'X'
 current()
finally:signal.alarm(0)
"""


def _sources(value):
    check(type(value) is dict and set(value) == set(PROVIDERS))
    check(
        all(
            type(s) is str and 0 < len(s.encode()) <= MAXIMUM and "\0" not in s
            for s in value.values()
        )
    )
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    check(len(raw) < 512 * 1024)
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def _binding(boot_id, current):
    original, _, _ = _context(boot_id, current, driver=True)
    _compiled_profile(original)
    rows = Path("/proc/self/cgroup").read_text().splitlines()
    check(len(rows) == 1 and rows[0].startswith("0::/"))
    group = rows[0][3:]
    check(group != "/")  # Never select the whole host root as a self subtree.
    info = os.stat("/sys/fs/cgroup" + group, follow_symlinks=False)
    check(stat.S_ISDIR(info.st_mode) and info.st_uid == 0)
    value = dict(path=group, device=info.st_dev, inode=info.st_ino, level=len(group.split("/")) - 1)
    check(1 <= value["level"] <= 32)

    def fresh():
        original()
        _loaded_profile(original)
        check(Path("/proc/self/cgroup").read_text().splitlines() == rows)
        now = os.stat("/sys/fs/cgroup" + group, follow_symlinks=False)
        check((now.st_dev, now.st_ino) == (value["device"], value["inode"]))
        check(stat.S_ISDIR(now.st_mode) and now.st_uid == 0)

    fresh()
    return fresh, value


def _line(child, deadline, current):
    raw = b""
    while b"\n" not in raw:
        current()
        check(time.monotonic() < deadline)
        remaining = max(0, deadline - time.monotonic())
        ready, _, _ = select.select([child.stdout], [], [], min(0.05, remaining))
        if ready:
            part = os.read(child.stdout.fileno(), 8192)
            check(part and len(raw) + len(part) <= MAXIMUM)
            raw += part
    line, tail = raw.split(b"\n", 1)
    check(not tail)
    return json.loads(line)


def _child_report(value):
    check(type(value) is dict and value.get("profile") == "own-rm-shared-sysmem-lifecycle/v1")
    check(value.get("owned_trace_FDs_closed") is True)
    check(value.get("whole_physical_release_verified") is False)
    check(value.get("accounting_or_execution_authority") is False)
    check(value.get("GPU_compute") is False and value.get("GPU_VA_or_mmap") is False)
    check(type(value.get("component_balanced")) is bool)
    check(type(value.get("after_last_FD_close")) is dict)


def _coverage(trace):
    # Owned backend already verifies link/program identity and both missed counts.
    # Repeat the bounded no-miss assertion, without a newer installed S1 module.
    rows = trace.coverage()
    check(len(rows) == 4)
    check(all(r["kernel_probe_missed"] == r["BPF_recursion_missed"] == 0 for r in rows))
    return rows


def _cleanup(child):
    if child is None:
        return
    try:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)
    finally:
        errors = []
        for stream in (child.stdin, child.stdout, child.stderr):
            if stream is not None and not stream.closed:
                try:
                    stream.close()
                except BaseException as error:
                    errors.append(error)
        if errors:
            raise RuntimeError("OwnSharedChildStreamCleanupIncomplete") from errors[0]


def observe(*, boot_id, gpu_uuid, sources, current, timeout_seconds=20):
    check(type(timeout_seconds) in {int, float} and 0.05 <= timeout_seconds <= 30)
    check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
    check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
    sources, sources_sha256 = _sources(sources)
    fresh, group = _binding(boot_id, current)
    child = pidfd = None
    trace = RMOSBlockTrace(fresh, group["inode"], group["level"])
    try:
        with trace:
            fresh()
            child = subprocess.Popen(
                [sys.executable, "-I", "-B", "-u", "-c", CHILD],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                close_fds=True,
                env={
                    k: v
                    for k, v in os.environ.items()
                    if k
                    not in {"LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT", "PYTHONPATH", "PYTHONHOME"}
                },
            )
            pidfd = os.pidfd_open(child.pid, 0)  # SAME original, never incoming PID lookup.
            poller = select.poll()
            poller.register(pidfd, select.POLLIN)
            packet = dict(
                boot_id=boot_id,
                gpu_uuid=gpu_uuid,
                sources=sources,
                sources_sha256=sources_sha256,
                order=PROVIDERS,
                group=group,
            )
            child.stdin.write(json.dumps(packet, ensure_ascii=False).encode() + b"\n")
            child.stdin.flush()
            deadline = time.monotonic() + timeout_seconds
            report = _line(child, deadline, fresh)
            _child_report(report)
            fresh()
            check(child.poll() is None and not poller.poll(0))
            held = trace.sample()
            held_coverage = _coverage(trace)
            check(held["captured_blocks"] > 0 and held["errors"] == 0)
            child.stdin.write(b"X")
            child.stdin.flush()
            check(child.wait(timeout=max(0.01, deadline - time.monotonic())) == 0)
            fresh()
            events = poller.poll(0)
            # wait() reaps this same child: Linux may additionally report HUP.
            check(len(events) == 1 and events[0][0] == pidfd)
            check(
                events[0][1] & select.POLLIN
                and not events[0][1] & ~(select.POLLIN | select.POLLHUP)
            )
            after = trace.sample()
            coverage = _coverage(trace)
            check(child.stdout.read(MAXIMUM + 1) == b"")
            stderr = child.stderr.read(MAXIMUM + 1)
            check(len(stderr) <= MAXIMUM)
            check(after["errors"] == 0)
            for key in (
                "captured_blocks",
                "created_entries",
                "created_returns",
                "destroy_entries",
                "destroy_returns",
            ):
                check(after[key] >= held[key])
        fresh()
    finally:
        try:
            _cleanup(child)
        finally:
            if pidfd is not None:
                owned, pidfd = pidfd, None
                os.close(owned)
    complete = after["pending_blocks"] == 0 and (
        after["created_entries"]
        == after["created_returns"]
        == after["destroy_entries"]
        == after["destroy_returns"]
    )
    return dict(
        profile="own-rm-shared-owner-exit/v1",
        sources_sha256=sources_sha256,
        child_pid=child.pid,
        original_Popen_terminal=child.returncode,
        original_pidfd_exit_verified=True,
        child_report=report,
        while_child_retained=held,
        after_child_exit=after,
        additional_free_returns=after["destroy_returns"] - held["destroy_returns"],
        coverage_before_exit=held_coverage,
        coverage_after_exit=coverage,
        child_stderr_sha256=hashlib.sha256(stderr).hexdigest(),
        observer_FDs_closed=trace.closed,
        OS_block_component_balanced=complete,
        GPU_compute=False,
        physical_release_verified=False,
        accounting_or_execution_authority=False,
    )
