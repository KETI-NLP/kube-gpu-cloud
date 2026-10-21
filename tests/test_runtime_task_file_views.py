"""Current metadata races + actual LOCAL fd lifetimes, never GPU authority."""

import json
import os
import shutil
import stat
import subprocess
import sys
from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_allocation_end as end
from gpu_platform_agent import runtime_gpu_kernel_custody as custody
from gpu_platform_agent import runtime_gpu_mappings as m
from test_runtime_gpu_allocation_end import proc as proc  # noqa: F401
from test_runtime_gpu_kernel_custody import census as census  # noqa: F401


@pytest.fixture
def view(monkeypatch):
    state = dict(names=["4"], reads=0, change=None, error=None)

    @contextmanager
    def scan(_path):
        yield iter(SimpleNamespace(name=n) for n in state["names"])

    def info(_path):
        state["reads"] += 1
        if state["error"]:
            raise state["error"]
        raw = dict(st_dev=1, st_ino=2, st_mode=stat.S_IFREG, st_rdev=0)
        if state["reads"] > 1 and state["change"]:
            raw.update(state["change"])
        return SimpleNamespace(**raw)

    monkeypatch.setattr(m, "_descriptor_entries", scan)
    monkeypatch.setattr(m.os, "listdir", lambda _: state["names"][:])
    monkeypatch.setattr(m.os, "stat", info)
    return state


@pytest.mark.parametrize("kind", ["fd", "VMA"])
@pytest.mark.parametrize(
    "change",
    [dict(st_dev=3), dict(st_ino=3), dict(st_mode=stat.S_IFCHR), dict(st_rdev=os.makedev(195, 0))],
)
def test_same_slot_or_address_set_cannot_hide_changed_backing_metadata(view, kind, change):
    view["change"] = change
    if kind == "VMA":
        view["names"] = ["1000-2000"]
    with pytest.raises(m.GPUDeviceMappingsError):
        (m.device_mappings if kind == "VMA" else m.device_descriptors)(100, 101, {195}, remaining=2)
    assert view["reads"] == 2


@pytest.mark.parametrize("kind", ["fd", "VMA"])
@pytest.mark.parametrize(
    "error", [FileNotFoundError(), PermissionError(), OSError("TEST private data")]
)
def test_incomplete_metadata_is_not_empty_or_foreign_task_exit(view, kind, error):
    view["error"] = error
    if kind == "VMA":
        view["names"] = ["1000-2000"]
    with pytest.raises(m.GPUDeviceMappingsError, match="^RuntimeGPUDeviceMappingsRejected$"):
        (m.device_mappings if kind == "VMA" else m.device_descriptors)(100, 101, {195}, remaining=2)


@pytest.mark.parametrize("name", ["../4", "4/5", "-1", "00", "04", str(2**31), "9" * 12, 4])
def test_FD_kernel_entry_closed_shape_no_path_or_integer_alias(view, name):
    view["names"] = [name]
    with pytest.raises(m.GPUDeviceMappingsError):
        m.device_descriptors(100, 101, {195}, remaining=2)
    assert view["reads"] == 0


@pytest.mark.parametrize("remaining", [True, -1, 1048577, None, "1", 0])
def test_FD_budget_invalid_or_exhausted_no_truncation(view, remaining):
    with pytest.raises(m.GPUDeviceMappingsError):
        m.device_descriptors(100, 101, {195}, remaining=remaining)


def test_duplicate_FD_entries_and_set_change_are_not_stable_view(view, monkeypatch):
    view["names"] = ["4", "4"]
    with pytest.raises(m.GPUDeviceMappingsError):
        m.device_descriptors(100, 101, {195}, remaining=2)
    view["names"] = ["4"]
    scans = []

    @contextmanager
    def change(_):
        scans.append(True)
        yield iter(SimpleNamespace(name=n) for n in (["4"] if len(scans) == 1 else ["4", "5"]))

    monkeypatch.setattr(m, "_descriptor_entries", change)
    with pytest.raises(m.GPUDeviceMappingsError):
        m.device_descriptors(100, 101, {195}, remaining=2)


def test_current_FD_budget_accumulates_in_existing_End(proc, monkeypatch):
    calls = []

    def read(_pid, _tid, _protected, *, remaining):
        calls.append(remaining)
        if len(calls) == 1:
            return [], 1048576
        raise m.GPUDeviceMappingsError()

    monkeypatch.setattr(end, "device_descriptors", read)
    with pytest.raises(m.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)
    assert calls == [1048576, 0]


def test_listed_FD_loss_cannot_bypass_original_End_task_branch(proc):
    tasks, _ = proc
    tasks[(200, 200)]["fds"]["4"] = "closed"
    with pytest.raises(m.GPUDeviceMappingsError):
        end.census({195}, "/managed/member", 100)


def test_listed_FD_loss_cannot_bypass_original_admission_task_branch(census, monkeypatch):
    held, state = census
    original = custody.os.stat

    def gone(path, *args, **kwargs):
        if str(path).endswith("/fd/4"):
            raise FileNotFoundError("TEST disappeared after listing")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(custody.os, "stat", gone)
    with pytest.raises(m.GPUDeviceMappingsError):
        held._foreign_fds({195}, None)


WORKER = r"""
import array,json,os,socket,sys
fd=os.open('/dev/null',os.O_RDONLY); aliases={fd}; left,right=socket.socketpair()
child=None; control=None
def emit(value): print(json.dumps(value),flush=True)
emit(dict(pid=os.getpid(),fd=fd))
try:
 for line in sys.stdin:
  command=json.loads(line); op=command['op']
  if op=='dup':
   new=os.dup(next(iter(aliases)));aliases.add(new);emit(dict(fd=new))
  elif op=='close':
   os.close(command['fd']);aliases.remove(command['fd']);emit(dict(ok=True))
  elif op=='replace':
   old=next(iter(aliases));os.close(old);aliases.remove(old)
   new=os.open('/dev/zero',os.O_RDONLY);aliases.add(new);emit(dict(old=old,fd=new))
  elif op=='fork':
   reader,writer=os.pipe(); child=os.fork()
   if child==0:
    # Keep the inherited table stable after the parent publishes this PID.
    # The parent sends an explicit byte, not EOF; exit closes both pipe ends.
    os.read(reader,1);os._exit(0)
   os.close(reader);control=writer;emit(dict(pid=child))
  elif op=='queue':
   left.sendmsg([b'x'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[next(iter(aliases))]))])
   for old in aliases:os.close(old)
   aliases.clear();emit(dict(queued=True))
  elif op=='receive':
   _,ancillary,_,_=right.recvmsg(1,socket.CMSG_SPACE(array.array('i').itemsize))
   a=array.array('i');a.frombytes(ancillary[0][2]);aliases.update(a);emit(dict(fd=a[0]))
  elif op=='end-child':
   os.write(control,b'x');os.close(control);os.waitpid(child,0);child=None;control=None;emit(dict(ok=True))
  elif op=='end':break
finally:
 if child is not None:
  os.write(control,b'x');os.close(control);os.waitpid(child,0)
 for old in aliases:os.close(old)
 left.close();right.close()
"""


@pytest.fixture
def worker():
    p = subprocess.Popen(
        [sys.executable, "-u", "-c", WORKER],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    first = json.loads(p.stdout.readline())

    def command(op, **values):
        p.stdin.write(json.dumps(dict(op=op, **values)) + "\n")
        p.stdin.flush()
        return json.loads(p.stdout.readline())

    try:
        yield first, command
    finally:
        p.stdin.write('{"op":"end"}\n')
        p.stdin.flush()
        _, error = p.communicate(timeout=10)
        assert p.returncode == 0 and not error


def null_rows(pid):
    rows, _ = m.device_descriptors(pid, pid, {1}, remaining=1048576)
    return {int(r[0]): r for r in rows if r[3:] == (1, 3)}


def test_real_local_dup_and_fork_reference_survives_parent_FD_close(worker):
    first, command = worker
    pid, fd = first["pid"], first["fd"]
    copied = command("dup")["fd"]
    before = null_rows(pid)
    assert set(before) == {fd, copied} and before[fd][1:] == before[copied][1:]
    child = command("fork")["pid"]
    assert set(null_rows(child)) == {fd, copied}
    command("close", fd=fd)
    assert set(null_rows(pid)) == {copied} and set(null_rows(child)) == {fd, copied}
    command("close", fd=copied)
    assert not null_rows(pid) and set(null_rows(child)) == {fd, copied}
    command("end-child")
    with pytest.raises(m.GPUDeviceMappingsError):
        null_rows(child)  # Exited task is rejected, not a complete empty view.


def test_real_local_queued_SCM_RIGHTS_is_not_in_FD_census_or_proof_of_return(worker):
    first, command = worker
    pid = first["pid"]
    original = null_rows(pid)[first["fd"]]
    assert command("queue")["queued"] and not null_rows(pid)
    # Actual kernel socket queue retains the reference without a task FD.
    # Neither the empty view nor a closed sender is full FD/VMA history.
    received = command("receive")["fd"]
    assert null_rows(pid)[received][1:] == original[1:]


@pytest.mark.parametrize("fault", ["reuse", "close"])
def test_real_local_same_FD_slot_change_during_census_is_rejected(worker, monkeypatch, fault):
    first, command = worker
    original = m._descriptor_entries
    calls = []

    @contextmanager
    def interleave(path):
        calls.append(True)
        if len(calls) == 2:
            if fault == "reuse":
                changed = command("replace")
                assert changed["old"] == changed["fd"] == first["fd"]
            else:
                command("close", fd=first["fd"])
        with original(path) as entries:
            yield entries

    monkeypatch.setattr(m, "_descriptor_entries", interleave)
    with pytest.raises(m.GPUDeviceMappingsError):
        m.device_descriptors(first["pid"], first["pid"], {1}, remaining=1048576)
    assert len(calls) == 2
    assert not null_rows(first["pid"])


CLONE = r"""
#define _GNU_SOURCE
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <fcntl.h>
static _Atomic int ready=0, done=0;
static int original, childfd, childtid;
static int child(void *ignored) {
  childtid=syscall(SYS_gettid);
  syscall(SYS_close,original);
  childfd=syscall(SYS_openat,AT_FDCWD,"/dev/zero",O_RDONLY,0);
  atomic_store(&ready,1);
  while(!atomic_load(&done)) syscall(SYS_sched_yield);
  syscall(SYS_close,childfd);
  return 0;
}
int main(int argc,char **argv) {
  original=open("/dev/null",O_RDONLY);
  void *stack=mmap(NULL,1048576,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(original<0 || stack==MAP_FAILED) return 11;
  int flags=CLONE_VM|CLONE_SIGHAND|CLONE_THREAD;
  if(argc>1 && argv[1][0]=='1') flags|=CLONE_FILES;
  if(clone(child,(char*)stack+1048576,flags,NULL)<0) return 12;
  while(!atomic_load(&ready)) sched_yield();
  if(childfd<0) return 13;
  printf("%d %d %d %d\n",getpid(),childtid,original,childfd);fflush(stdout);
  getchar();atomic_store(&done,1);
  return 0;
}
"""


@pytest.fixture(scope="session")
def clone_program(tmp_path_factory):
    root = tmp_path_factory.mktemp("file-table-clone")
    source, binary = root / "clone.c", root / "clone"
    source.write_text(CLONE)
    compiler = shutil.which("cc")
    assert compiler is not None
    subprocess.run(
        [compiler, "-std=c11", "-O2", "-Wall", str(source), "-o", str(binary)],
        check=True,
        capture_output=True,
    )
    return binary


@pytest.mark.parametrize("shared", [False, True])
def test_real_local_thread_private_and_shared_file_tables(clone_program, shared):
    p = subprocess.Popen(
        [str(clone_program), str(int(shared))],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        pid, tid, parentfd, threadfd = map(int, p.stdout.readline().split())
        assert pid != tid
        parent, _ = m.device_descriptors(pid, pid, {1}, remaining=1048576)
        thread, _ = m.device_descriptors(pid, tid, {1}, remaining=1048576)
        parent = next(r for r in parent if int(r[0]) == parentfd)
        thread = next(r for r in thread if int(r[0]) == threadfd)
        assert thread[3:] == (1, 5)
        assert parent[3:] == (1, 5 if shared else 3)
    finally:
        _, error = p.communicate("x\n", timeout=10)
        assert p.returncode == 0 and not error
