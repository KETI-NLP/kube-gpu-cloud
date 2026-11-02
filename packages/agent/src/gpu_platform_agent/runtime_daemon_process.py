"""Explicit original daemon launch, not member/native/OS/fence authority.

Installer-approved bytes and the held original creator only. No service
discovery, incoming request adoption, shell, ambient environment, preexec_fn,
auto restart, new journal/key/accountant or host configuration. Whole manager
loss still uses existing signed Owned recovery, never this fresh launch path.
"""

import ctypes
import fcntl
import hashlib
import json
import os
import re
import select
import signal
import subprocess
import threading
import time
import tomllib
from contextlib import contextmanager
from dataclasses import asdict

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.oci_deadline import bounded_read
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    file_bytes,
    opened,
    path_parts,
    sealed_binary,
)
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_private_manager import thread_namespaces


class DaemonProcessError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalDaemonProcessRejected")


def check(value):
    if not value:
        raise DaemonProcessError()


def diagnostic_leaf(creator):
    """Deterministic diagnostics for one original creator, never owner authority.

    S1 already records this exact creator identity. Keep the whole identity
    (including boot/PID/start ticks), not a reusable numerical PID. New explicit
    callers get separate logs; the same original caller still collides. Neither
    legacy diagnostics nor another execution's log is deleted or adopted.
    """
    check(type(creator) is ShimIdentity)
    return "original-daemon-" + digest(asdict(creator)) + ".private.log"


def image_store_request(value):
    """Installer-selected storage location, NEVER an image/native approval."""
    check(type(value) is dict and set(value) == {"root", "root_pin", "helper_sha256"})
    sha(value["helper_sha256"])
    path_parts(value["root"])
    pin = value["root_pin"]
    check(type(pin) is dict and set(pin) == {"device", "inode", "owner", "mode"})
    check(all(type(v) is int for v in pin.values()))
    check(pin["device"] >= 0 and pin["inode"] > 0 and pin["owner"] == 0)
    check(pin["mode"] == 0o40700)
    DirectoryPin(**pin)
    return json.loads(json.dumps(value, sort_keys=True, allow_nan=False))


def image_store_config(raw, prefix, root):
    """Derive a sealed config with ONLY the explicit store root changed.

    Original installed config/hash/handler/CNI/state are still independently
    checked. This does not admit the cache's images, containers or owners.
    """
    original = tomllib.loads(raw.decode())
    check(original["root"] == prefix + "/root")
    path_parts(root)
    # Current installer format only; ambiguous/quoted/duplicate root keys fail.
    pattern = rb'(?m)^root[ \t]*=[ \t]*"' + re.escape((prefix + "/root").encode()) + rb'"[ \t]*$'
    changed, count = re.subn(pattern, lambda _: b"root = " + json.dumps(root).encode(), raw)
    check(count == 1)
    expected = original | {"root": root}
    check(
        json.dumps(tomllib.loads(changed.decode()), sort_keys=True, allow_nan=False)
        == json.dumps(expected, sort_keys=True, allow_nan=False)
    )
    return changed


def image_store_inventory(value, prefix, root_fd):
    """Read-only artifact inspection; no View adoption/cleanup or GPU grant."""
    profile = "gpu-platform-offline-image-store-inventory/v2"
    info = os.fstat(root_fd)
    plan = dict(
        profile=profile,
        root=value["root"],
        root_fd=root_fd,
        root_pin=dict(
            device=info.st_dev,
            inode=info.st_ino,
            owner=info.st_uid,
            group=info.st_gid,
            mode=info.st_mode,
        ),
    )
    raw = json.dumps(plan, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"
    with sealed_binary(
        prefix + "/bin/containerd-shim-gpu-platform-v1", value["helper_sha256"]
    ) as binary:
        result = subprocess.run(
            ["/proc/self/fd/" + str(binary), "--gpu-platform-image-store-inventory"],
            input=raw,
            capture_output=True,
            timeout=20,
            pass_fds=(binary, root_fd),
            env={"PATH": "/usr/bin:/bin", "LANG": "C"},
        )
    check(result.returncode == 0 and len(result.stdout) <= 4096)
    reply = decode_json(result.stdout, "original image store inventory")
    check(
        type(reply) is dict
        and set(reply)
        == {
            "profile",
            "plan_sha256",
            "cache_only",
            "namespace",
            "images",
            "committed_snapshots",
            "retained_readonly_views",
            "native_authority",
        }
    )
    check(reply["profile"] == profile and reply["plan_sha256"] == hashlib.sha256(raw).hexdigest())
    check(
        reply["cache_only"] is True
        and reply["native_authority"] is False
        and reply["namespace"] == "k8s.io"
    )
    check(type(reply["committed_snapshots"]) is int and 0 < reply["committed_snapshots"] <= 16)
    check(type(reply["images"]) is int and reply["images"] == 2 * reply["committed_snapshots"])
    check(
        type(reply["retained_readonly_views"]) is int
        and 0 <= reply["retained_readonly_views"] <= 256
    )


def runtime_handler_options(raw, prefix, handler):
    """Author independent Options from the SAME validated installer config.

    Read no host file and inspect no incoming request. Exact handler/backend
    checks remain in runtime_handler_config; this is not native readiness.
    """
    from gpu_platform_agent.runtime_cri import CRINativeOptions
    from gpu_platform_agent.runtime_cri_options import native_options

    runtime_handler_config(raw, prefix, handler)
    return native_options(
        prefix + "/python/bin/gpu-platform-runtime-cri",
        CRINativeOptions(prefix + "/native", no_new_keyring=True, no_pivot=True),
    )


def runtime_handler_config(raw, prefix, handler):
    """Deny-only FIRST startup check; not a config rewrite or native grant.

    The actual current member selects its independently approved handler.
    Preserve legacy capsule decoding, but never dispatch its full original Run
    to a missing handler or a different backend/options. Owned/read/cleanup do
    not depend on a new creation config or current Pod.
    """
    try:
        check(type(raw) is bytes and 0 < len(raw) <= 1048576)
        path_parts(prefix)
        check(type(handler) is str and bool(handler))
        table = tomllib.loads(raw.decode())["plugins"]["io.containerd.cri.v1.runtime"]["containerd"]
        check(table["default_runtime_name"] == "gpu-platform")
        expected = dict(
            runtime_type="io.containerd.gpu-platform.v1",
            runtime_path=prefix + "/bin/containerd-shim-gpu-platform-v1",
            sandboxer="podsandbox",
            snapshotter="native",
            options=dict(
                BinaryName=prefix + "/python/bin/gpu-platform-runtime-cri",
                Root=prefix + "/native",
                SystemdCgroup=False,
                NoNewKeyring=True,
                NoPivotRoot=True,
                IoUid=0,
                IoGid=0,
            ),
        )
        want = json.dumps(expected, sort_keys=True, separators=(",", ":"))
        for name in ("gpu-platform", handler):
            check(
                json.dumps(table["runtimes"][name], sort_keys=True, separators=(",", ":")) == want
            )
    except Exception:
        raise DaemonProcessError() from None


# Installer-selected execution envelope, never a member/allocation grant.
# No caller-selected mask. Rootful CNI needs namespace/mount, network setup and
# raw sockets; the independently guarded native caller keeps its own envelope.
METADATA_ONLY = "metadata-only-v1"
ROOTFUL_CNI = "rootful-cni-v1"
CNI_CAPS = (1 << 21) | (1 << 12) | (1 << 13)
NATIVE_IMAGES = "rootful-native-images-v1"
# Original UID/GID, access, chmod/utime and foreign-group set-ID preservation.
# No SETFCAP, arbitrary mask or tenant-selected profile. Existing CNI is intact.
NATIVE_IMAGE_CAPS = CNI_CAPS | sum(1 << bit for bit in (0, 1, 3, 4))
CNI_PROFILES = frozenset({ROOTFUL_CNI, NATIVE_IMAGES})
_SETPCAP = 1 << 8  # Bootstrap bounding-set reduction only, NOT daemon authority.


def execution_capabilities(profile):
    check(type(profile) is str and profile in {METADATA_ONLY, *CNI_PROFILES})
    return (
        NATIVE_IMAGE_CAPS if profile == NATIVE_IMAGES else CNI_CAPS if profile == ROOTFUL_CNI else 0
    )


def validate_execution_envelope(profile):
    """Read-only invoking-thread check, before FIRST writable host custody.

    This is a necessary launch condition, never permission, admission or a
    native positive. Repeat it on the original creator immediately before
    launch; the early check must not become a cached capability grant.
    Metadata inspection and Owned cleanup must not call this preflight.
    """
    mask = execution_capabilities(profile)
    if mask:
        from gpu_platform_agent.runtime_sandbox_current import capabilities

        check(os.getuid() == os.getgid() == 0)
        required = mask | _SETPCAP
        check(all(value & required == required for value in capabilities()))


# Executed in a NEW interpreter, never in the parent's post-fork Python state.
# No preexec_fn deadlock with source/gRPC threads. These bytes are product code,
# not an incoming argv/program. Three inherited FDs and the closed installer
# profile vary; neither incoming CRI requests nor an arbitrary mask select it.
_BOOTSTRAP = """import ctypes,os,sys
if os.read(0,1)!=b'1': raise RuntimeError('OriginalDaemonBootstrapRejected')
os.close(0)
class H(ctypes.Structure):
 _fields_=[('version',ctypes.c_uint32),('pid',ctypes.c_int)]
class D(ctypes.Structure):
 _fields_=[('effective',ctypes.c_uint32),('permitted',ctypes.c_uint32),('inheritable',ctypes.c_uint32)]
lib=ctypes.CDLL(None,use_errno=True)
if lib.prctl(38,1,0,0,0)!=0: raise RuntimeError('OriginalDaemonBootstrapRejected')
binary,config,creator,profile=sys.argv[1:]
mask=0
if profile in ('rootful-cni-v1','rootful-native-images-v1'):
 mask=(1<<21)|(1<<12)|(1<<13)
 if profile=='rootful-native-images-v1': mask|=(1<<0)|(1<<1)|(1<<3)|(1<<4)
 if os.getuid()!=0 or os.getgid()!=0: raise RuntimeError('OriginalDaemonBootstrapRejected')
 if lib.prctl(47,4,0,0,0)!=0: raise RuntimeError('OriginalDaemonBootstrapRejected')
 for bit in range(64):
  present=lib.prctl(23,bit,0,0,0)
  if present<0:
   if ctypes.get_errno()==22: break
   raise RuntimeError('OriginalDaemonBootstrapRejected')
  if not mask&(1<<bit) and present and lib.prctl(24,bit,0,0,0)!=0:
   raise RuntimeError('OriginalDaemonBootstrapRejected')
elif profile!='metadata-only-v1': raise RuntimeError('OriginalDaemonBootstrapRejected')
h=H(0x20080522,0);d=(D*2)()
d[0].effective=d[0].permitted=mask
if lib.capset(ctypes.byref(h),d)!=0: raise RuntimeError('OriginalDaemonBootstrapRejected')
binary,config,creator=map(int,(binary,config,creator))
os.execve('/proc/self/fd/'+str(binary),
 ['containerd','--config','/proc/self/fd/'+str(config)],os.environ)
"""


@contextmanager
def _sealed_config(raw):
    create = ctypes.CDLL(None, use_errno=True).memfd_create
    create.argtypes, create.restype = [ctypes.c_char_p, ctypes.c_uint], ctypes.c_int
    fd = create(b"gpu-platform-original-daemon-config", 0x0001 | 0x0002)
    check(fd >= 0)
    try:
        view = memoryview(raw)
        while view:
            size = os.write(fd, view)
            check(size > 0)
            view = view[size:]
        os.fchmod(fd, 0o400)
        fcntl.fcntl(fd, 1033, 0x0008 | 0x0004 | 0x0002 | 0x0001)
        yield fd
    finally:
        os.close(fd)


class OriginalDaemonProcess:
    """One installer-created child; expose the SAME held daemon to the service.

    The independent installer approves the complete config and original v5
    pair. A digest is integrity, NOT semantic approval or proof of that build.
    Default start proves only approved ELF, CapE/P/I=0 and NNP=1. Explicit
    rootful-cni-v1 retains ONLY SYS_ADMIN/NET_ADMIN/NET_RAW in E/P/bounding,
    inheritable/ambient=0 and NNP=1, with private installed CNI paths.
    rootful-native-images-v1 additionally retains CHOWN/DAC_OVERRIDE/FOWNER/
    FSETID for original native image metadata; no allocation/fence authority;
    it does not attest a gRPC wire, readiness, member or native execution.
    Borrowed creator stays open. Stop is explicit original-child SIGTERM only;
    no retry/replacement, native cancellation, fence or reservation release.
    """

    def __init__(
        self,
        *,
        creator,
        binary,
        binary_sha256,
        config,
        config_sha256,
        prefix,
        prefix_pin,
        timeout=20,
        execution_profile=METADATA_ONLY,
        image_store=None,
    ):
        self.pid, self.closed, self.attempted = os.getpid(), False, False
        self.lock = threading.RLock()
        self.child = self.raw_pidfd = self.daemon_handle = None
        self.store_fd = self.store_fd_pin = None
        try:
            check(type(creator) is KernelProcessHandle)
            check(type(prefix_pin) is DirectoryPin)
            for path in (binary, config, prefix):
                path_parts(path)
            sha(binary_sha256)
            sha(config_sha256)
            check(binary == prefix + "/bin/containerd" and config == prefix + "/runtime.toml")
            check(type(timeout) in {int, float} and 0 < timeout <= 60)
            check(
                type(execution_profile) is str
                and execution_profile in {METADATA_ONLY, *CNI_PROFILES}
            )
            self.execution_profile = execution_profile
            self.image_store = None if image_store is None else image_store_request(image_store)
            self.image_store_policy = json.dumps(self.image_store, sort_keys=True)
            self.creator, self.binary, self.binary_sha256 = creator, binary, binary_sha256
            self.config, self.config_sha256 = config, config_sha256
            self.prefix, self.prefix_pin, self.timeout = prefix, prefix_pin, timeout
            self.default_store_pin = DirectoryPin.capture(prefix + "/root")
            self.original = creator.inspect()
            check(self.original.pid == self.pid)
            check((self.original.uid, self.original.gid) == (os.getuid(), os.getgid()))
            self.log_leaf = diagnostic_leaf(self.original)
            self.policy = self._policy()
            self._inputs()
        except Exception:
            raise DaemonProcessError() from None

    def __repr__(self):
        return "OriginalDaemonProcess()"

    def _policy(self):
        return (
            self.creator,
            self.binary,
            self.binary_sha256,
            self.config,
            self.config_sha256,
            self.prefix,
            self.prefix_pin,
            self.timeout,
            self.execution_profile,
            self.original,
            self.pid,
            self.lock,
            self.image_store_policy,
            self.default_store_pin,
            self.log_leaf,
        )

    def _creator(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        check(self.creator.inspect() == self.original)
        check(json.dumps(self.image_store, sort_keys=True) == self.image_store_policy)
        check((self.store_fd is None) == (self.store_fd_pin is None))
        if self.attempted or self.child is not None:
            check(self.store_fd is not None)
        root, expected = self._store()
        with opened(root, directory=True) as fd:
            expected.matches(fd)
        if self.store_fd is not None:
            info = os.fstat(self.store_fd)
            check(self.store_fd_pin == (self.store_fd, info.st_dev, info.st_ino))
            expected.matches(self.store_fd)
        # Reuse the original native caller-view rule BEFORE any daemon effects.
        # A process identity alone does not pin a different worker's namespace.
        check(thread_namespaces() == self.original.namespaces)
        check(
            bounded_read("/proc/thread-self/cgroup")
            == b"0::" + self.original.cgroup.encode() + b"\n"
        )
        validate_execution_envelope(self.execution_profile)

    def _inputs(self):
        self._creator()
        with opened(self.prefix, directory=True) as fd:
            self.prefix_pin.matches(fd)
        with opened(self.config, directory=False) as fd:
            raw = file_bytes(fd, 1048576)
        check(hashlib.sha256(raw).hexdigest() == self.config_sha256)
        config = tomllib.loads(raw.decode())
        check(type(config["version"]) is int and config["version"] == 3)
        check(config["root"] == self.prefix + "/root")
        check(config["state"] == self.prefix + "/state")
        check(config.get("imports", []) == [])
        check(config["grpc"]["address"] == self.prefix + "/state/containerd.sock")
        check(not config["grpc"].get("tcp_address"))
        check(not config.get("debug", {}).get("address"))
        check(not config.get("metrics", {}).get("address"))
        if self.execution_profile in CNI_PROFILES:
            runtime = config["plugins"]["io.containerd.cri.v1.runtime"]
            check(runtime["netns_mounts_under_state_dir"] is True)
            check(runtime["cni"]["conf_dir"] == self.prefix + "/cni/conf")
            check(runtime["cni"]["bin_dirs"] == [self.prefix + "/cni/bin"])
        self._creator()
        return (
            raw
            if self.image_store is None
            else image_store_config(raw, self.prefix, self.image_store["root"])
        )

    def _store(self):
        if self.image_store is None:
            return self.prefix + "/root", self.default_store_pin
        return self.image_store["root"], DirectoryPin(**self.image_store["root_pin"])

    def _hold_image_store(self):
        check(self.store_fd is None and self.store_fd_pin is None)
        root, expected = self._store()
        with opened(root, directory=True) as fd:
            expected.matches(fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            held = os.dup(fd)
            try:
                os.set_inheritable(held, False)
                info = os.fstat(held)
            except BaseException:
                os.close(held)
                raise
            self.store_fd = held
            self.store_fd_pin = held, info.st_dev, info.st_ino
        self._creator()

    def start(self):
        check(self.pid == os.getpid())  # Before any inherited lock.
        try:
            with self.lock:
                check(not self.attempted)
                raw = self._inputs()
                # Preserve the final pre-effect creator/envelope recheck.
                # Lock/helper uncertainty consumes an attempt, early denial does not.
                self._creator()
                self.attempted = True  # Before lock/helper IO; no uncertain replay.
                self._hold_image_store()
                if self.image_store is not None:
                    image_store_inventory(self.image_store, self.prefix, self.store_fd)
                    self._creator()
                with (
                    sealed_binary(self.binary, self.binary_sha256) as binary,
                    _sealed_config(raw) as config,
                ):
                    self._creator()
                    with opened(self.prefix, directory=True) as directory:
                        self.prefix_pin.matches(directory)
                        log = os.open(
                            self.log_leaf,
                            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                            0o600,
                            dir_fd=directory,
                        )
                    try:
                        # Intentional original kernel executable, not a supplied path/symlink.
                        env = {
                            "PATH": self.prefix + "/bin:/usr/bin:/bin",
                            "LANG": "C",
                            "TMPDIR": self.prefix + "/tmp",
                            "GPU_PLATFORM_ORIGINAL_CREATOR_PIDFD": str(self.creator.fd),
                        }
                        if self.store_fd is not None:
                            env["GPU_PLATFORM_ORIGINAL_IMAGE_STORE_FD"] = str(self.store_fd)
                        self.child = subprocess.Popen(
                            [
                                "/proc/self/exe",
                                "-I",
                                "-S",
                                "-B",
                                "-c",
                                _BOOTSTRAP,
                                str(binary),
                                str(config),
                                str(self.creator.fd),
                                self.execution_profile,
                            ],
                            stdin=subprocess.PIPE,
                            stdout=log,
                            stderr=log,
                            env=env,
                            pass_fds=(binary, config, self.creator.fd)
                            + (() if self.store_fd is None else (self.store_fd,)),
                            close_fds=True,
                        )
                        # The unreaped child PID cannot be reused. Hold its kernel object
                        # BEFORE polling/waiting; never reopen a later numerical PID.
                        try:
                            self.raw_pidfd = os.pidfd_open(self.child.pid, 0)
                            info = os.fstat(self.raw_pidfd)
                            self.raw_pin = (info.st_dev, info.st_ino, info.st_mode)
                            self.child_policy = (self.child, self.raw_pidfd, self.raw_pin)
                            self._creator()
                            assert self.child.stdin is not None
                            self.child.stdin.write(b"1")
                            self.child.stdin.flush()
                        finally:
                            # Failed original pidfd capture never starts the Go daemon:
                            # EOF aborts bootstrap; no numerical-PID signal fallback.
                            assert self.child.stdin is not None
                            self.child.stdin.close()
                    finally:
                        os.close(log)
                expires = time.monotonic() + self.timeout
                while True:
                    self._creator()
                    poll = select.poll()
                    poll.register(self.raw_pidfd, select.POLLIN)
                    check(not poll.poll(0) and time.monotonic() < expires)
                    identity = ShimIdentity.inspect_kernel(self.child.pid)
                    if identity.executable_sha256 == self.binary_sha256:
                        check(
                            identity.parent_pid == self.pid
                            and identity.boot_id == self.original.boot_id
                        )
                        check(
                            identity.namespaces == self.original.namespaces
                            and identity.cgroup == self.original.cgroup
                        )
                        check(
                            (identity.uid, identity.gid) == (self.original.uid, self.original.gid)
                        )
                        self.daemon_handle = KernelProcessHandle(identity, kernel_fd=self.raw_pidfd)
                        self.daemon_policy = (self.daemon_handle, identity)
                        self.current()
                        return self.daemon_handle
                    check(identity.executable_sha256 == self.original.executable_sha256)
                    time.sleep(0.01)  # Bounded bootstrap observation; no admission/native retry.
        except Exception:
            raise DaemonProcessError() from None

    def current(self):
        try:
            check(self.pid == os.getpid())
            with self.lock:
                self._creator()
                check(type(self.daemon_handle) is KernelProcessHandle)
                assert self.daemon_handle is not None
                identity = self.daemon_handle.inspect()
                check((self.daemon_handle, identity) == self.daemon_policy)
                self._same_child()
                fields = {}
                for row in bounded_read(f"/proc/{identity.pid}/status").splitlines():
                    key, _, value = row.partition(b":")
                    if key in {
                        b"CapEff",
                        b"CapPrm",
                        b"CapInh",
                        b"CapBnd",
                        b"CapAmb",
                        b"NoNewPrivs",
                    }:
                        check(key not in fields)
                        fields[key] = int(value.strip(), 10 if key == b"NoNewPrivs" else 16)
                mask = execution_capabilities(self.execution_profile)
                check(
                    fields.keys()
                    == {b"CapEff", b"CapPrm", b"CapInh", b"CapBnd", b"CapAmb", b"NoNewPrivs"}
                )
                check(
                    fields[b"CapEff"] == fields[b"CapPrm"] == mask
                    and fields[b"CapInh"] == fields[b"CapAmb"] == 0
                    and fields[b"NoNewPrivs"] == 1
                )
                if self.execution_profile in CNI_PROFILES:
                    check(fields[b"CapBnd"] == mask)
                self.daemon_handle.inspect()
                self._creator()
        except Exception:
            raise DaemonProcessError() from None

    def _same_child(self):
        check(self.child is not None and self.raw_pidfd is not None)
        assert self.raw_pidfd is not None
        check((self.child, self.raw_pidfd, self.raw_pin) == self.child_policy)
        info = os.fstat(self.raw_pidfd)
        check((info.st_dev, info.st_ino, info.st_mode) == self.raw_pin)

    def stop(self, *, timeout=10):
        """Explicit owned daemon termination, even after input/current revocation.

        Never signal a reused PID or native children. Timeout retains original
        handles/logs/uncertainty, not SIGKILL/respawn/fence or physical release.
        """
        check(self.pid == os.getpid() and type(timeout) in {int, float} and 0 < timeout <= 60)
        try:
            with self.lock:
                check(not self.closed and self.child is not None and self.raw_pidfd is not None)
                assert self.child is not None and self.raw_pidfd is not None
                self._same_child()
                poll = select.poll()
                poll.register(self.raw_pidfd, select.POLLIN)
                if not poll.poll(0):
                    signal.pidfd_send_signal(self.raw_pidfd, signal.SIGTERM)
                return self.child.wait(timeout=timeout)
        except Exception:
            raise DaemonProcessError() from None

    def close(self):
        """Close only own terminal-child handles, never a running original child."""
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            check(self.child is None or self.child.poll() is not None)
            if self.daemon_handle is not None:
                self.daemon_handle.close()
            if self.raw_pidfd is not None:
                os.close(self.raw_pidfd)
                self.raw_pidfd = None
            if self.store_fd is not None:
                info = os.fstat(self.store_fd)
                check(self.store_fd_pin == (self.store_fd, info.st_dev, info.st_ino))
                os.close(self.store_fd)
                self.store_fd = None
            self.closed = True
