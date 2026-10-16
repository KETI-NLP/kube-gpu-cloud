"""Install one original host-lifetime bpffs beneath the approved platform parent.

Standard-library bootstrap, usable from a freshly installed wheel or a pinned
deployment file. Existing/partial paths are NEVER adopted, removed or retried.
No key/journal/accountant, BPF program/link/pin, GPU operation or runtime grant.
The consuming runtime still validates its original signed custody/currentness.
"""

import argparse
import base64
import copy
import ctypes
import hashlib
import json
import os
import re
import select
import stat
import sys
from contextlib import ExitStack, contextmanager
from uuid import UUID

PROFILE = "gpu-platform-runtime-link-mount/v1"
FRESH_PROFILE = "gpu-platform-runtime-link-mount/v2"
BOOT_PROFILE = "gpu-platform-runtime-link-mount/v3"
PARENT = "/var/lib/gpu-platform"
LEAF = "runtime-link-pins-v0412"
FRESH_LEAF = "runtime-link-pins-v0415"
BOOT_LEAF = "runtime-link-pins-boot-"
PRIVATE = "original"
POINT = PARENT + "/" + LEAF
BPF_FS_MAGIC = 0xCAFE4A11
FLAGS = 2 | 4 | 8  # MS_NOSUID | MS_NODEV | MS_NOEXEC; no propagation/remount.
CAP_REQUIRED = (1 << 18) | (1 << 19) | (1 << 21)  # CHROOT, PTRACE, ADMIN.
SHA = re.compile(r"[a-f0-9]{64}\Z")


class LinkMountError(ValueError):
    def __init__(self):
        super().__init__("RuntimeLinkMountRejected")


def check(value):
    if not value:
        raise LinkMountError()


def unique(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result)
        result[key] = value
    return result


def shape(value, keys):
    check(type(value) is dict and set(value) == set(keys.split()))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def directory_pin(value):
    shape(value, "device inode owner mode")
    check(all(type(v) is int and v >= 0 for v in value.values()))
    check(value["inode"] > 0 and value["owner"] == 0 and stat.S_ISDIR(value["mode"]))
    check(not value["mode"] & 0o022)
    return value


def plan(value):
    shape(value, "profile scope host_init platform_parent_pin")
    check(value["profile"] in {PROFILE, FRESH_PROFILE, BOOT_PROFILE})
    shape(value["scope"], "cluster_uid node_uid boot_id")
    for v in value["scope"].values():
        check(type(v) is str and str(UUID(v)) == v)
    init = value["host_init"]
    shape(init, "start_ticks executable_sha256 user_namespace mount_namespace")
    check(SHA.fullmatch(init["executable_sha256"]) is not None)
    # Root PID1 may start in kernel tick0 (observed on the approved ARM host).
    # This is an exact birth pin, not a missing/default identity. Namespace
    # inode0 remains invalid; held pidfd/boot/ELF/current checks are unchanged.
    check(type(init["start_ticks"]) is int and 0 <= init["start_ticks"] < 2**64)
    check(all(type(init[k]) is int and init[k] > 0 for k in ("user_namespace", "mount_namespace")))
    directory_pin(value["platform_parent_pin"])
    return copy.deepcopy(value)


def output_leaf(value):
    """Closed output, never caller-selected or randomized to retry Unknown.

    A boot-specific name permits a NEW mount after actual host reboot while
    retaining every old output. Within one boot, existing/partial names remain
    consumed. This is not restoration of an old receipt or runtime authority.
    """
    value = plan(value)
    if value["profile"] == BOOT_PROFILE:
        return BOOT_LEAF + UUID(value["scope"]["boot_id"]).hex
    return FRESH_LEAF if value["profile"] == FRESH_PROFILE else LEAF


def pin(fd):
    i = os.fstat(fd)
    return dict(device=i.st_dev, inode=i.st_ino, owner=i.st_uid, mode=i.st_mode)


def _pid1():
    with open("/proc/1/comm") as stream:
        check(stream.read(128).strip() == "systemd")
    with open("/proc/1/stat") as stream:
        raw = stream.read(16384)
    fields = raw[raw.rindex(")") + 2 :].split()
    h = hashlib.sha256()
    with open("/proc/1/exe", "rb") as stream:
        check(stat.S_ISREG(os.fstat(stream.fileno()).st_mode))
        while chunk := stream.read(1048576):
            h.update(chunk)
    return dict(
        start_ticks=int(fields[19]),
        executable_sha256=h.hexdigest(),
        user_namespace=os.stat("/proc/1/ns/user").st_ino,
        mount_namespace=os.stat("/proc/1/ns/mnt").st_ino,
    )


def _privileges():
    check(os.getuid() == os.getgid() == os.geteuid() == os.getegid() == 0)
    check(os.stat("/proc/thread-self/ns/user").st_ino == os.stat("/proc/1/ns/user").st_ino)
    with open("/proc/thread-self/status") as stream:
        caps = [int(line.split()[1], 16) for line in stream if line.startswith("CapEff:")]
    check(len(caps) == 1 and caps[0] & CAP_REQUIRED == CAP_REQUIRED)


@contextmanager
def _host_root():
    # Intentional kernel proc magic-link, NOT a caller pathname/symlink escape.
    # Exact PID1 pidfd/boot/birth/ELF/user+mount namespace checked around all IO.
    fd = os.open("/proc/1/root", os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        check(pin(fd)["owner"] == 0)
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _child(parent, name):
    check(type(name) is str and name and "/" not in name and name not in {".", ".."})
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
    try:
        directory_pin(pin(fd))
        yield fd
    finally:
        os.close(fd)


def _filesystem(fd):
    libc = ctypes.CDLL(None, use_errno=True)
    raw = ctypes.create_string_buffer(256)
    check(libc.fstatfs(ctypes.c_int(fd), ctypes.byref(raw)) == 0)
    return ctypes.c_ulong.from_buffer(raw).value


def _mount(fd):
    # Exact held original directory, never a raced pathname or shared bpffs.
    check(type(fd) is int and fd >= 0)
    libc = ctypes.CDLL(None, use_errno=True)
    check(
        libc.mount(
            ctypes.c_char_p(b"bpf"),
            ctypes.c_char_p(f"/proc/self/fd/{fd}".encode()),
            ctypes.c_char_p(b"bpf"),
            ctypes.c_ulong(FLAGS),
            ctypes.c_char_p(b"mode=0700"),
        )
        == 0
    )


@contextmanager
def _host_namespace(expected):
    with ExitStack() as stack:
        host = os.open("/proc/1/ns/mnt", os.O_RDONLY | os.O_CLOEXEC)
        stack.callback(os.close, host)
        own = os.open("/proc/thread-self/ns/mnt", os.O_RDONLY | os.O_CLOEXEC)
        stack.callback(os.close, own)
        check(os.fstat(host).st_ino == expected)
        os.setns(host, 0)
        try:
            check(os.stat("/proc/thread-self/ns/mnt").st_ino == expected)
            yield
        finally:
            os.setns(own, 0)  # Our actor's view only. NEVER unmount an output.
            check(os.stat("/proc/thread-self/ns/mnt").st_ino == os.fstat(own).st_ino)


def _mount_record(point=POINT):
    check(type(point) is str)
    check(
        point in {POINT, PARENT + "/" + FRESH_LEAF}
        or re.fullmatch(re.escape(PARENT + "/" + BOOT_LEAF) + r"[a-f0-9]{32}", point) is not None
    )
    matches = []
    with open("/proc/1/mountinfo") as stream:
        for raw in stream:
            left, right = raw.rstrip().split(" - ", 1)
            fields, fs = left.split(), right.split()
            if fields[4] == point:
                check(fs[0] == "bpf" and fields[3] == "/")
                check({"nosuid", "nodev", "noexec"} <= set(fields[5].split(",")))
                matches.append(int(fields[0]))
    check(len(matches) == 1)
    return matches[0]


class OriginalRuntimeLinkMount:
    """Trusted deployment input; does not mint original runtime custody."""

    def __init__(self, value):
        self.plan = plan(value)
        self.pid, self.plan_sha256 = os.getpid(), digest(self.plan)
        self.leaf = output_leaf(self.plan)
        self.point = PARENT + "/" + self.leaf
        self.attempted = False
        self.init_fds = set()

    def _alive(self):
        for fd in self.init_fds:
            poll = select.poll()
            poll.register(fd, select.POLLIN)
            check(not poll.poll(0))

    def _current(self):
        check(self.pid == os.getpid() and self.plan_sha256 == digest(self.plan))
        check(self.leaf == output_leaf(self.plan))
        check(self.point == PARENT + "/" + self.leaf)
        _privileges()
        self._alive()
        with open("/proc/sys/kernel/random/boot_id") as stream:
            check(stream.read(128).strip() == self.plan["scope"]["boot_id"])
        check(_pid1() == self.plan["host_init"])
        self._alive()

    @contextmanager
    def _parent(self):
        self._current()
        with ExitStack() as stack:
            init = os.pidfd_open(1, 0)
            stack.callback(os.close, init)
            self.init_fds.add(init)
            stack.callback(self.init_fds.remove, init)
            self._current()
            fd = stack.enter_context(_host_root())
            for name in ("var", "lib", "gpu-platform"):
                fd = stack.enter_context(_child(fd, name))
            check(pin(fd) == self.plan["platform_parent_pin"])
            self._current()
            yield fd
            self._current()
            check(pin(fd) == self.plan["platform_parent_pin"])

    def _parent_current(self, fd):
        self._current()
        with self._parent() as actual:
            check(pin(actual) == pin(fd))

    def _record(self):
        return _mount_record() if self.plan["profile"] == PROFILE else _mount_record(self.point)

    def install(self):
        try:
            check(not self.attempted)
            self.attempted = True  # Deny-only; never clear after intent/effect failure.
            with self._parent() as parent:
                self._parent_current(parent)
                # Admission/capability masks alone do not prove setns permission.
                # Probe and restore this actor's view BEFORE any filesystem effect.
                with _host_namespace(self.plan["host_init"]["mount_namespace"]):
                    self._parent_current(parent)
                # Existing installer contract: exclusive output is the durable
                # consumed name. No matching-path adoption or new status store.
                os.mkdir(self.leaf, 0o700, dir_fd=parent)
                os.fsync(parent)
                with _child(parent, self.leaf) as original:
                    underlying = pin(original)
                    check(underlying["mode"] == 0o40700)
                    os.fsync(original)
                    self._parent_current(parent)
                    with _host_namespace(self.plan["host_init"]["mount_namespace"]):
                        self._parent_current(parent)
                        with _child(parent, self.leaf) as at:
                            check(pin(at) == underlying)
                        _mount(original)  # Once; no automatic retry/readback adoption.
                        self._parent_current(parent)
                        with _child(parent, self.leaf) as mounted:
                            check(_filesystem(mounted) == BPF_FS_MAGIC)
                            root = pin(mounted)
                            check(root["owner"] == 0 and root["mode"] & 0o777 == 0o700)
                            mount_id = self._record()
                            os.mkdir(PRIVATE, 0o700, dir_fd=mounted)
                            with _child(mounted, PRIVATE) as child:
                                private = pin(child)
                                check(
                                    private["mode"] == 0o40700
                                    and private["device"] == root["device"]
                                )
                            self._parent_current(parent)
                            check(self._record() == mount_id and pin(mounted) == root)
                receipt = dict(
                    profile=self.plan["profile"],
                    plan=copy.deepcopy(self.plan),
                    plan_sha256=self.plan_sha256,
                    mount_id=mount_id,
                    mount_root_pin=root,
                    private_directory_pin=private,
                    host_mount_namespace=True,
                    allocation_authority_verified=False,
                    physical_release_verified=False,
                    settlement_authorized=False,
                )
            self.verify(receipt)
            return receipt
        except Exception:
            raise LinkMountError() from None

    def verify(self, receipt):
        """Read original installation metadata only; not new adoption/authority."""
        try:
            receipt = copy.deepcopy(receipt)
            shape(
                receipt,
                "profile plan plan_sha256 mount_id mount_root_pin private_directory_pin "
                "host_mount_namespace allocation_authority_verified physical_release_verified settlement_authorized",
            )
            check(receipt["profile"] == self.plan["profile"] and receipt["plan"] == self.plan)
            check(receipt["plan_sha256"] == self.plan_sha256)
            check(type(receipt["mount_id"]) is int and receipt["mount_id"] > 0)
            check(receipt["host_mount_namespace"] is True)
            check(
                all(
                    receipt[k] is False
                    for k in (
                        "allocation_authority_verified",
                        "physical_release_verified",
                        "settlement_authorized",
                    )
                )
            )
            directory_pin(receipt["mount_root_pin"])
            directory_pin(receipt["private_directory_pin"])
            with self._parent() as parent, _child(parent, self.leaf) as root:
                check(self._record() == receipt["mount_id"])
                check(_filesystem(root) == BPF_FS_MAGIC and pin(root) == receipt["mount_root_pin"])
                with _child(root, PRIVATE) as child:
                    check(
                        _filesystem(child) == BPF_FS_MAGIC
                        and pin(child) == receipt["private_directory_pin"]
                    )
                    check(pin(child)["mode"] == 0o40700)
                self._parent_current(parent)
                check(self._record() == receipt["mount_id"])
                # Slow PID1/parent IO above must precede the final whole path pass.
                with (
                    _child(parent, self.leaf) as final_root,
                    _child(final_root, PRIVATE) as final_child,
                ):
                    check(pin(final_root) == receipt["mount_root_pin"])
                    check(pin(final_child) == receipt["private_directory_pin"])
                    check(_filesystem(final_root) == _filesystem(final_child) == BPF_FS_MAGIC)
                    check(self._record() == receipt["mount_id"])
            return receipt
        except Exception:
            raise LinkMountError() from None


# Root operator transport only. Hashes/operation stay in a SHORT exec argv;
# pinned code/input travel through stdin, not the Kubernetes exec URI. No
# imports from the development tree or host file writes are needed to bootstrap.
STDIN_CODE = """import base64,hashlib,io,json,sys
def require(v):
 if not v: raise ValueError('PinnedMountTransportRejected')
def unique(pairs):
 d={}
 for k,v in pairs:
  require(k not in d)
  d[k]=v
 return d
require(len(sys.argv)==4)
mh,op,ih=sys.argv[1:]
require(op in ('install','check'))
raw=sys.stdin.buffer.read(131073)
require(0<len(raw)<=131072)
v=json.loads(raw,object_pairs_hook=unique)
require(type(v) is dict and set(v)=={'module','input'})
module=base64.b64decode(v['module'],validate=True)
data=base64.b64decode(v['input'],validate=True)
require(0<len(module)<=65536 and 0<len(data)<=16384)
require(hashlib.sha256(module).hexdigest()==mh)
require(hashlib.sha256(data).hexdigest()==ih)
sys.argv=['runtime-link-mount',op,'--input-sha256',ih]
sys.stdin=io.TextIOWrapper(io.BytesIO(data))
exec(compile(module,'pinned-runtime-link-mount','exec'),{'__name__':'__main__'})
"""


def stdin_transport(operation, value, *, module, module_sha256):
    """Pure pinned deployment bytes; not a remote executor or authority grant."""
    check(operation in {"install", "check"})
    check(type(module) is bytes and 0 < len(module) <= 65536)
    check(type(module_sha256) is str and SHA.fullmatch(module_sha256))
    check(hashlib.sha256(module).hexdigest() == module_sha256)
    data = canonical(value)
    check(0 < len(data) <= 16384)
    payload = canonical(
        dict(module=base64.b64encode(module).decode(), input=base64.b64encode(data).decode())
    )
    check(len(payload) <= 131072)
    return dict(
        code=STDIN_CODE,
        argv=[module_sha256, operation, hashlib.sha256(data).hexdigest()],
        payload=payload,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "check"))
    parser.add_argument("--input-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.buffer.read(16385)
        check(0 < len(raw) <= 16384 and SHA.fullmatch(args.input_sha256))
        check(hashlib.sha256(raw).hexdigest() == args.input_sha256)
        value = json.loads(raw, object_pairs_hook=unique)
        if args.operation == "install":
            result = OriginalRuntimeLinkMount(value).install()
        else:
            result = OriginalRuntimeLinkMount(value["plan"]).verify(value)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:
        print("RuntimeLinkMountRejected", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
