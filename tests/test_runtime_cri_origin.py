"""Real local socket/proc/pidfd/journal; managed creator/OS/GPU are fixtures."""

import hashlib
import json
import os
import select
import socket
import subprocess
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_cri_origin as origin
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical

PYTHON = "/usr/bin/python3"  # Actual trusted ELF, not group-writable dev venv.
CID = "a" * 64
SERVER = r"""import json,os,socket,struct,sys,threading
listener=socket.socket(fileno=int(sys.argv[1]))
mode=sys.argv[2];count=0;lock=threading.Lock()
def vi(v):
 out=bytearray()
 while v>=128:out.append((v&127)|128);v>>=7
 out.append(v);return bytes(out)
def field(n,v):return vi(n*8+2)+vi(len(v))+v
def exact(c,n):
 out=b''
 while len(out)<n:
  part=c.recv(n-len(out))
  if not part:return None
  out+=part
 return out
def serve():
 global count
 try:
  c,_=listener.accept()
  with c:
   while True:
    header=exact(c,10)
    if header is None:return
    length,stream,kind,flags=struct.unpack('>IIBB',header)
    body=exact(c,length)
    assert (stream,kind,flags)==(1,1,0)
    assert body.startswith(field(1,b'containerd.task.v3.Task')+field(2,b'Connect'))
    with lock:count+=1
    pid=os.getpid() if not mode.startswith('pid:') else int(mode[4:])
    result=vi(8)+vi(pid)
    if mode=='task':result+=vi(16)+vi(12345)
    response=field(1,b'')+field(2,result)
    if mode=='duplicate':response+=field(2,result)
    if mode=='status':response=field(1,vi(8)+vi(7)+field(2,b'private remote failure'))
    if mode=='unknown':response+=vi(24)+vi(1)
    if mode=='bad-payload':response=field(2,b'\x08\x80')
    if mode=='bad-pid':response=field(2,vi(8)+vi(2**31))
    if mode=='empty':response=b''
    frame=struct.pack('>IIBB',len(response),stream,2,0)+response
    if mode=='stream':frame=struct.pack('>IIBB',len(response),3,2,0)+response
    if mode=='kind':frame=struct.pack('>IIBB',len(response),stream,1,0)+response
    if mode=='flags':frame=struct.pack('>IIBB',len(response),stream,2,1)+response
    if mode=='oversize':frame=struct.pack('>IIBB',4097,stream,2,0)
    if mode=='truncated':c.sendall(frame[:-1]);return
    if mode=='blocked':threading.Event().wait(30);return
    if mode=='fragment':
     for b in frame:c.sendall(bytes([b]))
    else:c.sendall(frame)
 except (OSError,AssertionError):return
threading.Thread(target=serve,daemon=True).start()
print('ready',flush=True)
for line in sys.stdin:
 command=line.strip()
 if command=='stop':break
 if command=='close':listener.close()
 print(json.dumps({'command':command,'calls':count}),flush=True)
"""


def line(process, *, timeout=10):
    value = bytearray()
    while not value.endswith(b"\n"):
        assert select.select([process.stdout], [], [], timeout)[0]
        part = os.read(process.stdout.fileno(), 1)
        assert part and len(value) < 65536
        value.extend(part)
    return value.decode().strip()


def command(process, value):
    process.stdin.write(value + "\n")
    process.stdin.flush()
    return json.loads(line(process))


@contextmanager
def managed(tmp_path, *, mode="normal", container_id=CID, bundle=None):
    """Separate shim owns inherited manager listener; never a GPU authority."""
    parent = tmp_path / "endpoint"
    parent.mkdir(mode=0o700)
    path = parent / "shim.sock"
    if bundle is None:
        bundle = tmp_path / container_id
        bundle.mkdir(mode=0o700)
    bootstrap = bundle / "bootstrap.json"
    bootstrap.write_bytes(
        canonical({"version": 3, "protocol": "ttrpc", "address": "unix://" + str(path)})
    )
    bootstrap.chmod(0o644)  # Original containerd file, not rewritten/hardened.
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    process = None
    try:
        listener.bind(str(path))
        path.chmod(0o600)
        listener.listen(4)
        process = subprocess.Popen(
            [PYTHON, "-I", "-c", SERVER, str(listener.fileno()), mode],
            pass_fds=(listener.fileno(),),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        assert line(process) == "ready"
        listener.close()  # Only the service now owns the inherited listening FD.
        identity = ShimIdentity.inspect(process.pid)
        endpoint = origin.ManagedShimEndpoint(
            container_id,
            str(bundle),
            DirectoryPin.capture(str(bundle)),
            hashlib.sha256(bootstrap.read_bytes()).hexdigest(),
            str(path),
            DirectoryPin.capture(str(parent)),
            SocketPin.capture(str(path)),
            identity.boot_id,
            identity.executable_sha256,
            identity.namespaces,
        )
        yield endpoint, process, identity
    finally:
        listener.close()
        if process is not None:
            if process.poll() is None:
                command(process, "count")
                process.stdin.write("stop\n")
                process.stdin.flush()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            process.stdin.close()
            process.stdout.close()


@pytest.mark.parametrize("mode", ["normal", "task", "fragment"])
def test_managed_service_not_listener_creator_and_only_pre_Create_Connect(tmp_path, mode):
    before = len(os.listdir("/proc/self/fd"))
    with managed(tmp_path, mode=mode) as (endpoint, process, identity):
        bootstrap = Path(endpoint.bundle, "bootstrap.json")
        raw, inode = bootstrap.read_bytes(), bootstrap.stat().st_ino
        with endpoint.scope() as birth:
            assert birth.identity == identity and birth.current() == identity
            assert birth.endpoint is endpoint
            for _ in range(16):
                assert birth.current() == identity  # NO RPC under native Create mutex.
            assert command(process, "count")["calls"] == 1
        assert birth.closed
        with pytest.raises(origin.CRIOriginError):
            birth.current()
        assert bootstrap.read_bytes() == raw and bootstrap.stat().st_ino == inode
        assert bootstrap.stat().st_mode & 0o777 == 0o644
        assert not Path(endpoint.bundle, "initial-custody.json").exists()
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize(
    "mode",
    [
        "duplicate",
        "status",
        "unknown",
        "bad-payload",
        "bad-pid",
        "empty",
        "stream",
        "kind",
        "flags",
        "oversize",
        "truncated",
    ],
)
def test_closed_Connect_rejection_no_retry_no_private_response_leak(tmp_path, mode):
    with managed(tmp_path, mode=mode) as (endpoint, process, _):
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(origin.CRIOriginError, match="^RuntimeCRIOriginRejected$"):
            with endpoint.scope():
                pytest.fail("invalid endpoint admitted")
        assert command(process, "count")["calls"] == 1
        assert len(os.listdir("/proc/self/fd")) == before
        assert not Path(endpoint.bundle, "initial-custody.json").exists()


@pytest.mark.parametrize(
    "field,value",
    [
        ("version", True),
        ("version", 2),
        ("protocol", "grpc"),
        ("address", "unix:///another/socket"),
        ("extra", "unapproved"),
    ],
)
def test_only_explicit_original_v3_endpoint_no_downgrade_or_redirect(tmp_path, field, value):
    with managed(tmp_path) as (endpoint, process, _):
        path = Path(endpoint.bundle, "bootstrap.json")
        body = json.loads(path.read_bytes())
        body[field] = value
        path.write_bytes(canonical(body))
        endpoint = replace(endpoint, bootstrap_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        with pytest.raises(origin.CRIOriginError):
            with endpoint.scope():
                pytest.fail("unapproved bootstrap admitted")
        assert command(process, "count")["calls"] == 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("boot_id", "11111111-1111-4111-8111-111111111111"),
        ("executable_sha256", "b" * 64),
        ("namespaces", ((1, 1),) * 3),
    ],
)
def test_root_endpoint_does_not_bypass_original_launch_policy(tmp_path, field, value):
    with managed(tmp_path) as (endpoint, _, _):
        endpoint = replace(endpoint, **{field: value})
        with pytest.raises(origin.CRIOriginError):
            with endpoint.scope():
                pytest.fail("launch policy drift admitted")


@pytest.mark.parametrize(
    "loss", ["bootstrap-inode", "bootstrap-content", "socket", "listener", "process", "reader"]
)
def test_current_original_origin_drift_retained_not_recaptured(tmp_path, loss):
    with managed(tmp_path) as (endpoint, process, _):
        with pytest.raises(origin.CRIOriginError):
            with endpoint.scope() as birth:
                if loss.startswith("bootstrap"):
                    path = Path(endpoint.bundle, "bootstrap.json")
                    raw = path.read_bytes()
                    if loss == "bootstrap-inode":
                        path.rename(path.with_name("bootstrap-retained.json"))
                    path.write_bytes(raw if loss == "bootstrap-inode" else b"{}")
                    path.chmod(0o644)
                elif loss == "socket":
                    Path(endpoint.socket_path).rename(
                        Path(endpoint.socket_path).with_name("retained.sock")
                    )
                elif loss == "listener":
                    command(process, "close")
                elif loss == "process":
                    process.terminate()
                    process.wait(timeout=5)
                else:
                    birth._reader = lambda: birth.identity
                birth.current()
        assert birth.closed
        assert not Path(endpoint.bundle, "initial-custody.json").exists()


def test_unrelated_live_approved_ELF_cannot_self_report_original_listener_ownership(tmp_path):
    other = subprocess.Popen([PYTHON, "-I", "-c", "import time; time.sleep(30)"])
    try:
        with managed(tmp_path, mode="pid:" + str(other.pid)) as (endpoint, _, _):
            with pytest.raises(origin.CRIOriginError):
                with endpoint.scope():
                    pytest.fail("unrelated process admitted")
    finally:
        other.terminate()
        other.wait(timeout=5)


def test_boolean_callback_cannot_construct_production_origin(tmp_path):
    with managed(tmp_path) as (endpoint, _, identity):
        with pytest.raises(origin.CRIOriginError):
            origin.ShimOrigin(endpoint, identity, lambda: identity)


def test_Connect_timeout_does_not_retry_or_create_a_journal(tmp_path):
    with managed(tmp_path, mode="blocked") as (endpoint, process, _):
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(origin.CRIOriginError):
            with endpoint.scope():
                pytest.fail("blocked endpoint admitted")
        assert command(process, "count")["calls"] == 1
        assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("bad", ["writable", "hardlink", "symlink"])
def test_original_bootstrap_custody_not_widened_or_followed(tmp_path, bad):
    with managed(tmp_path) as (endpoint, process, _):
        path = Path(endpoint.bundle, "bootstrap.json")
        if bad == "writable":
            path.chmod(0o666)
        elif bad == "hardlink":
            os.link(path, path.with_name("another"))
        else:
            retained = path.with_name("retained")
            path.rename(retained)
            path.symlink_to(retained)
        with pytest.raises(origin.CRIOriginError):
            with endpoint.scope():
                pytest.fail("changed file custody admitted")
        assert command(process, "count")["calls"] == 0


@pytest.mark.parametrize(
    "raw", [b"\x08\x80\x00", b"\x08" + b"\xff" * 10, b"\x00", b"\x0b", b"\x0a\x10x"]
)
def test_bounded_varint_duplicate_extension_subset_is_closed(raw):
    with pytest.raises(origin.CRIOriginError):
        origin._fields(raw)
