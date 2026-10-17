"""One original own child receives one verified DMA-BUF FD; no authority.

SCM_RIGHTS is confined to a new private socketpair and original Popen/pidfd.
No incoming PID/FD adoption, inherited RM/control/trace FDs, or retry.
Opt-in reviewed importer code creates only the child's own new RM root.
Child exit is only a barrier: the original page/DMA observer proves its own facts.
"""

import array
import hashlib
import json
import os
import select
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import cast

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_dmabuf_references import OwnDMABufReferences, _identity

IMPORT_PROVIDERS = tuple(
    "gpu_platform_agent." + n
    for n in (
        "runtime_rm_client_probe",
        "runtime_rm_cleanup_probe",
        "runtime_rm_export_references",
        "runtime_rm_dmabuf_references",
        "runtime_rm_dmabuf_import",
        "runtime_rm_dmabuf_received_import",
    )
)


def _sources(value):
    check(type(value) is dict and set(value) == set(IMPORT_PROVIDERS))
    check(
        all(
            type(s) is str and 0 < len(s.encode()) <= 128 * 1024 and "\0" not in s
            for s in value.values()
        )
    )
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    check(len(raw) <= 96 * 1024)
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


# Trusted operator code only. Never accepts source, command, FD number, or PID
# from a tenant. Receive CLOEXEC atomically; finally closes only received rights.
CHILD = r"""
import array,contextlib,fcntl,hashlib,importlib,json,os,signal,socket,sys,threading,types
from pathlib import Path
signal.alarm(25)
s=socket.socket(fileno=int(sys.argv[1]));s.settimeout(10)
fds=[]
stack=contextlib.ExitStack()
try:
 v=json.loads(s.recv(128*1024))
 def current():
  assert os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0
  assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==v['boot']
  assert Path('/proc/self/cgroup').read_text().splitlines()==['0::'+v['group']]
  st=os.stat('/sys/fs/cgroup'+v['group'],follow_symlinks=False)
  assert [st.st_dev,st.st_ino]==v['group_identity']
 if 'import_sources' in v:
  source=v['import_sources']
  assert hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==v['import_sources_sha256']
  for full in v['import_order']:
   package,name=full.split('.');parent=importlib.import_module(package);module=types.ModuleType(full)
   sys.modules[full]=module;setattr(parent,name,module)
   exec(compile(source[full],'<reviewed-original-child-import:'+full+'>','exec'),module.__dict__)
 current();s.send(json.dumps(dict(phase='ready',pid=os.getpid())).encode())
 raw,anc,flags,_=s.recvmsg(2,socket.CMSG_SPACE(4),socket.MSG_CMSG_CLOEXEC)
 for level,kind,data in anc:
  assert (level,kind)==(socket.SOL_SOCKET,socket.SCM_RIGHTS)
  rights=array.array('i');rights.frombytes(data);fds.extend(rights)
 assert raw==b'F' and not flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC) and len(fds)==1
 fd=fds[0];st=os.fstat(fd)
 assert [st.st_dev,st.st_ino,st.st_size]==v['identity'] and st.st_size==16384
 assert fcntl.fcntl(fd,fcntl.F_GETFD)&fcntl.FD_CLOEXEC
 with Path('/proc/self/fdinfo/'+str(fd)).open() as f: raw=f.read(4097)
 assert len(raw)<=4096
 rows=[line.split(':',1) for line in raw.splitlines()]
 assert all(len(row)==2 for row in rows) and len({r[0] for r in rows})==len(rows)
 data={k:x.strip() for k,x in rows}
 assert data.get('size')=='16384' and data.get('exp_name')=='nv_dmabuf' and data.get('ino')==str(st.st_ino)
 held=dict(phase='held',pid=os.getpid(),identity=v['identity'])
 if 'import_sources' in v:
  from gpu_platform_agent.runtime_rm_dmabuf_received_import import ReceivedDMABufImport
  current()
  imported=stack.enter_context(ReceivedDMABufImport(fd,tuple(v['identity']),v['gpu_uuid'],current))
  assert imported.created
  fds.remove(fd);os.close(fd)
  held.update(import_input_fd=fd,import_creator_tid=threading.get_native_id(),input_FD_closed=True)
 current();s.send(json.dumps(held).encode())
 assert s.recv(2)==b'X'
 current()
finally:
 try:stack.close()
 finally:
  for fd in fds:os.close(fd)
  s.close()
  signal.alarm(0)
"""


class OwnDMABufRecipient:
    def __init__(self, reference, *, boot_id, import_sources=None, gpu_uuid=None):
        check(type(reference) is OwnDMABufReferences)
        reference._bound()
        check(reference.verified and not reference.closed and reference.original is not None)
        self.reference, self.current, self.owner = reference, reference.current, reference.owner
        self.fd, self.identity = reference.original, reference.identity
        self.import_packet = None
        self.import_identity = None
        if import_sources is not None:
            from uuid import UUID

            check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
            check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
            sources, digest = _sources(import_sources)
            self.import_packet = dict(
                import_sources=sources,
                import_sources_sha256=digest,
                import_order=IMPORT_PROVIDERS,
                gpu_uuid=gpu_uuid,
            )
        else:
            check(gpu_uuid is None)
        check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == boot_id)
        self.boot_id = boot_id
        rows = Path("/proc/self/cgroup").read_text().splitlines()
        check(len(rows) == 1 and rows[0].startswith("0::/") and rows[0] != "0::/")
        self.group = rows[0][3:]
        st = os.stat("/sys/fs/cgroup" + self.group, follow_symlinks=False)
        self.group_identity = st.st_dev, st.st_ino
        self.child = self.sock = self.pidfd = None
        self.started = self.sent = self.held = self.finished = self.closed = False
        self.finish_attempted = self.cleanup_failed = False
        self.mode = None
        self._fresh()

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))

    def _fresh(self):
        self._owned()
        r = self.reference
        for _ in range(2):
            r._bound()
            check((r.owner, r.current, r.identity) == (self.owner, self.current, self.identity))
            check(r.verified and not r.cleanup_failed)
            check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == self.boot_id)
            check(Path("/proc/self/cgroup").read_text().splitlines() == ["0::" + self.group])
            st = os.stat("/sys/fs/cgroup" + self.group, follow_symlinks=False)
            check((st.st_dev, st.st_ino) == self.group_identity)
            if _ == 0:
                check(self.current() is None)

    def _events(self):
        poller = select.poll()
        poller.register(cast(int, self.pidfd), select.POLLIN)
        return poller.poll(0)

    def _live(self):
        check(cast(subprocess.Popen, self.child).poll() is None and not self._events())

    def _receive(self, phase, deadline):
        while True:
            self._fresh()
            self._live()
            check(time.monotonic() < deadline)
            if select.select([self.sock], [], [], 0.05)[0]:
                raw, _, flags, _ = cast(socket.socket, self.sock).recvmsg(4096)
                check(not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC))
                value = json.loads(raw)
                expected = dict(phase=phase, pid=cast(subprocess.Popen, self.child).pid)
                if phase == "held":
                    expected["identity"] = list(self.identity)
                    if self.import_packet is not None:
                        fd, tid = value.get("import_input_fd"), value.get("import_creator_tid")
                        check(
                            type(fd) is type(tid) is int
                            and 0 <= fd < 2**31
                            and tid == cast(subprocess.Popen, self.child).pid
                        )
                        check(value.get("input_FD_closed") is True)
                        expected.update(
                            import_input_fd=fd, import_creator_tid=tid, input_FD_closed=True
                        )
                check(value == expected)
                self._fresh()
                self._live()
                if phase == "held" and self.import_packet is not None:
                    self.import_identity = cast(subprocess.Popen, self.child).pid, tid, fd
                return

    def __enter__(self):
        self._fresh()
        check(not self.started and not self.closed)
        check(not self.reference.closed and self.reference.original == self.fd)
        check(_identity(self.fd) == self.identity)
        self.started = True  # No relaunch/retransfer after any ambiguous effect.
        peer = None
        try:
            self.sock, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
            self.child = subprocess.Popen(
                [sys.executable, "-I", "-B", "-u", "-c", CHILD, str(peer.fileno())],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                pass_fds=(peer.fileno(),),
                env={
                    k: v
                    for k, v in os.environ.items()
                    if k
                    not in {"LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT", "PYTHONPATH", "PYTHONHOME"}
                },
            )
            self.pidfd = os.pidfd_open(self.child.pid, 0)
            owned, peer = peer, None
            owned.close()
            packet = dict(
                boot=self.boot_id,
                group=self.group,
                group_identity=self.group_identity,
                identity=self.identity,
            )
            if self.import_packet is not None:
                packet.update(self.import_packet)
            self._fresh()
            self._live()
            raw = json.dumps(packet).encode()
            check(self.sock.send(raw) == len(raw))
            deadline = time.monotonic() + 10
            self._receive("ready", deadline)
            self._fresh()
            check(not self.reference.closed and self.reference.original == self.fd)
            check(_identity(self.fd) == self.identity)
            self.sent = True  # Including sendmsg success with lost acknowledgement.
            check(
                self.sock.sendmsg(
                    [b"F"], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [self.fd]))]
                )
                == 1
            )
            self._receive("held", time.monotonic() + 10)
            self.held = True
            return self
        except BaseException:
            self.close()
            raise
        finally:
            if peer is not None:
                peer.close()

    def finish(self, mode):
        check(type(mode) is str and mode in {"normal", "kill"})
        self._fresh()
        check(self.held and not self.finish_attempted and not self.closed)
        self._live()
        self.finish_attempted = True
        if mode == "normal":
            check(cast(socket.socket, self.sock).send(b"X") == 1)
        else:
            cast(subprocess.Popen, self.child).kill()  # Only original Popen, never incoming PID.
        check(
            cast(subprocess.Popen, self.child).wait(timeout=3)
            == (0 if mode == "normal" else -signal.SIGKILL)
        )
        events = self._events()
        check(len(events) == 1 and events[0][0] == self.pidfd)
        check(events[0][1] & select.POLLIN and not events[0][1] & ~(select.POLLIN | select.POLLHUP))
        self._fresh()
        self.mode, self.finished = mode, True

    def close(self):
        self._owned()
        if self.closed:
            return
        errors = []
        try:
            if self.child is not None and self.child.poll() is None:
                self.child.terminate()
                try:
                    self.child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.child.kill()
                    self.child.wait(timeout=3)
        except BaseException as error:
            errors.append(error)
        for name in ("sock", "pidfd"):
            owned, value = getattr(self, name), None
            setattr(self, name, value)  # Consume before close; never retry reused FD.
            if owned is not None:
                try:
                    owned.close() if name == "sock" else os.close(owned)
                except BaseException as error:
                    errors.append(error)
        self.closed = True
        self.cleanup_failed = bool(errors)
        if errors:
            raise RuntimeError("OwnDMABufRecipientCleanupIncomplete") from errors[0]

    def __exit__(self, *_):
        self.close()

    def report(self):
        self._fresh()
        check(self.held and self.finished and self.closed and not self.cleanup_failed)
        report = dict(
            profile="own-DMA-BUF-original-child-reference/v1",
            exit_mode=self.mode,
            original_pidfd_exit_verified=True,
            same_exporter_size_inode=True,
            child_import_or_compute=False,
            owned_recipient_resources_closed=True,
            physical_release_or_accounting_or_execution_authority=False,
        )
        if self.import_packet is not None:
            check(self.import_identity is not None)
            report.update(
                child_import_or_compute=True,
                child_compute=False,
                child_import_created=True,
                child_input_FD_closed_before_held=True,
                child_own_new_root=True,
                import_sources_sha256=self.import_packet["import_sources_sha256"],
            )
        return report
