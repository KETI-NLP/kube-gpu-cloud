"""Same original Pod/sandbox file FDs, not a creator, source or native grant.

Creation/Start recheck current graph and original names. Owned cleanup only
closes our held descriptors; missing paths never mean GPU return or reclaim.
The original termination O_PATH object is borrowed, never reopened/adopted.
"""

import json
import os
import stat
from contextlib import ExitStack

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape
from gpu_platform_evidence.runtime_cri_wire import message

from gpu_platform_agent.runtime_link_mount import _filesystem
from gpu_platform_agent.runtime_member_requests import pod_view
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.runtime_termination_mount import OriginalTerminationMount
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts

PROFILE = "runtime-original-pod-native-mounts/v1"
DESTINATIONS = frozenset(
    {"/tmp", "/etc/hosts", "/dev/termination-log", "/etc/resolv.conf", "/etc/hostname"}
)


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalPodMountsRejected")


def declaration(value):
    value = json.loads(canonical(value))
    shape(value, "profile daemon_root daemon_root_pin")
    check(value["profile"] == PROFILE)
    path_parts(value["daemon_root"])
    pin = value["daemon_root_pin"]
    shape(pin, "device inode owner mode")
    check(all(type(v) is int and v >= 0 for v in pin.values()))
    check(pin["inode"] > 0 and pin["owner"] in {0, os.getuid()})
    check(stat.S_ISDIR(pin["mode"]) and not pin["mode"] & 0o022)
    DirectoryPin(**pin)
    return value


def metadata(info):
    # Scratch/log/hosts contents can change normally. This is object identity,
    # not an immutable-file digest, source observation or native acceptance.
    return info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode, info.st_rdev


def dns_bytes(config):
    output = ""
    for word, values, separator in (
        ("search", config.searches, " "),
        ("nameserver", config.servers, "\nnameserver "),
        ("options", config.options, " "),
    ):
        check(
            all(
                type(v) is str and v and not any(c.isspace() or c == "\x00" for c in v)
                for v in values
            )
        )
        if values:
            output += word + " " + separator.join(values) + "\n"
    return output.encode()


class OriginalPodMounts:
    """Retained metadata on the SAME execution, never a snapshot to re-adopt."""

    def __init__(self, execution):
        from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
        from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI
        from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation

        check(type(execution) is OriginalGPUHostExecution)
        execution._local()
        check(execution.pod_mounts is None)
        check(type(execution.preparation) is OriginalSandboxMemberPreparation)
        check(type(execution.network) is OriginalSandboxCNI)
        check(type(execution.termination_mount) is OriginalTerminationMount)
        self.execution, self.preparation, self.termination, self.network = (
            execution,
            execution.preparation,
            execution.termination_mount,
            execution.network,
        )
        self.policy = declaration(execution.value["rpc"]["native_pod_mounts"])
        self.target = execution.target
        check(type(self.target) is SandboxMemberTarget)
        check(self.termination.pod_uid == self.target.pod_uid)
        self.request, self.template = (
            execution.materialized_request,
            execution.materialized_template,
        )
        check(type(self.request) is type(self.template) is bytes)
        self.sandbox = execution.sandbox_wire()
        check(type(self.sandbox) is bytes)
        self.cid = execution.sandbox_target.container_id
        self.base = canonical(execution.value["gpu"]["mounts"])
        check(not {m["destination"] for m in json.loads(self.base)} & DESTINATIONS)
        self.pid, self.closed = os.getpid(), False
        self.stack = ExitStack()
        self.files: tuple[tuple[str, str, bool, int, tuple[int, ...]], ...] = ()
        self.record = canonical((self.policy, self.target.record(), self.base.decode()))
        self.originals = (
            self.execution,
            self.preparation,
            self.termination,
            self.network,
            self.request,
            self.template,
            self.sandbox,
            self.cid,
            self.pid,
            self.stack,
        )
        try:
            self.preparation.current()
            pod = json.loads(self.preparation.observed_pod(execution.value["rpc"]["pod_name"]))
            self.pod = pod_view(pod)
            self._pod(pod)
            self.termination.current()
            self.network.bound_path(self.cid)
            config = message("RunPodSandboxRequest").FromString(self.sandbox).config
            self.hostname = config.hostname
            check(self.hostname == pod["metadata"]["name"] and 0 < len(self.hostname) <= 63)
            self.dns = dns_bytes(config.dns_config)
            root = self.stack.enter_context(opened(self.policy["daemon_root"], directory=True))
            DirectoryPin(**self.policy["daemon_root_pin"]).matches(root)
            check(os.fstat(root).st_uid == os.getuid())
            self.root, self.root_pin = root, metadata(os.fstat(root))
            pod_root = self.termination.policy["pods_directory"] + "/" + self.target.pod_uid
            sandbox_root = (
                self.policy["daemon_root"] + "/io.containerd.grpc.v1.cri/sandboxes/" + self.cid
            )
            paths = [
                ("/tmp", pod_root + "/volumes/kubernetes.io~empty-dir/scratch", False),
                ("/etc/hosts", pod_root + "/etc-hosts", True),
                ("/dev/termination-log", self.termination.path, False),
                ("/etc/resolv.conf", sandbox_root + "/resolv.conf", True),
                ("/etc/hostname", sandbox_root + "/hostname", True),
            ]
            # Scratch/hosts/log are from the SAME original Create, not names
            # discovered on the host. DNS/hostname are daemon defaults and may
            # be absent from that packet; if present they must agree too.
            request = message("CreateContainerRequest").FromString(self.request)
            mounts = {m.container_path: m for m in request.config.mounts}
            check(len(mounts) == len(request.config.mounts))
            check({"/tmp", "/etc/hosts", "/dev/termination-log"} <= mounts.keys())
            for destination, path, _readonly in paths:
                if destination in mounts:
                    check(mounts[destination].host_path == path)
                    check(not mounts[destination].recursive_read_only)
            files = []
            for destination, path, readonly in paths:
                fd = (
                    self.termination.fd
                    if destination == "/dev/termination-log"
                    else self.stack.enter_context(opened(path, directory=destination == "/tmp"))
                )
                check(type(fd) is int)
                info = os.fstat(fd)
                check(info.st_uid == os.getuid())
                if destination == "/tmp":
                    check(stat.S_ISDIR(info.st_mode) and not info.st_mode & 0o4000)
                    check(info.st_gid == self.target.binding.run_as_group)
                    check(stat.S_IMODE(info.st_mode) & 0o070 == 0o070)
                    check(_filesystem(fd) == 0x01021994)
                elif destination != "/dev/termination-log":
                    check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
                    check(not info.st_mode & 0o6022)
                files.append((destination, path, readonly, fd, metadata(info)))
            self.files = tuple(files)
            self.held = (
                self.originals,
                self.record,
                self.root,
                self.root_pin,
                self.files,
                self.pod,
                self.hostname,
                self.dns,
            )
            self.current()
        except BaseException:
            self.stack.close()
            raise

    def __repr__(self):
        return "OriginalPodMounts()"

    def _pod(self, pod):
        check(pod["metadata"]["uid"] == self.target.pod_uid)
        spec = pod["spec"]
        check(spec["securityContext"]["fsGroup"] == self.target.binding.run_as_group)
        scratch = [v for v in spec["volumes"] if v["name"] == "scratch"]
        check(len(scratch) == 1 and scratch[0]["emptyDir"]["medium"] == "Memory")
        mounts = spec["containers"][0]["volumeMounts"]
        check(
            [v for v in mounts if v["mountPath"] == "/tmp"]
            == [dict(name="scratch", mountPath="/tmp")]
        )
        check(not any(v["mountPath"] in DESTINATIONS - {"/tmp"} for v in mounts))

    def _held(self, *, closing=False):
        check(self.pid == os.getpid() and not self.closed)
        check(
            self.originals
            == (
                self.execution,
                self.preparation,
                self.termination,
                self.network,
                self.request,
                self.template,
                self.sandbox,
                self.cid,
                self.pid,
                self.stack,
            )
        )
        check(self.record == canonical((self.policy, self.target.record(), self.base.decode())))
        check(
            self.held
            == (
                self.originals,
                self.record,
                self.root,
                self.root_pin,
                self.files,
                self.pod,
                self.hostname,
                self.dns,
            )
        )
        for fd, pin in [(self.root, self.root_pin), *[(r[3], r[4]) for r in self.files]]:
            actual = os.fstat(fd)
            info = metadata(actual)
            check(info[:2] == pin[:2] if closing else info == pin)
            if not closing and not stat.S_ISDIR(actual.st_mode):
                check(actual.st_nlink == 1)

    def _content(self, destination, fd):
        expected = (
            self.dns if destination == "/etc/resolv.conf" else (self.hostname + "\n").encode()
        )
        before = os.fstat(fd)
        check(0 <= before.st_size <= 65536)
        check(os.pread(fd, 65537, 0) == expected)
        check(file_identity(os.fstat(fd)) == file_identity(before))

    def current(self):
        self._held()
        e = self.execution
        e._local()
        check(
            e.preparation is self.preparation
            and e.termination_mount is self.termination
            and e.network is self.network
        )
        check(e.materialized_request is self.request and e.materialized_template is self.template)
        check(e.sandbox_wire() == self.sandbox and e.sandbox_target.container_id == self.cid)
        self.preparation.current()
        check(
            pod_view(json.loads(self.preparation.observed_pod(e.value["rpc"]["pod_name"])))
            == self.pod
        )
        self.termination.current()
        self.network.bound_path(self.cid)
        with opened(self.policy["daemon_root"], directory=True) as root:
            check(metadata(os.fstat(root)) == self.root_pin)
        for destination, path, _readonly, fd, pin in self.files:
            if destination != "/dev/termination-log":
                with opened(path, directory=destination == "/tmp") as fresh:
                    check(metadata(os.fstat(fresh)) == pin)
            if destination in {"/etc/resolv.conf", "/etc/hostname"}:
                self._content(destination, fd)
        self._held()

    def compose(self, base):
        self.current()
        check(canonical(base) == self.base)
        return json.loads(self.base) + [
            dict(
                destination=destination,
                type="bind",
                source=path,
                options=["bind", "nosuid", "nodev", "ro" if readonly else "rw"],
            )
            for destination, path, readonly, _fd, _pin in self.files
        ]

    def check(self, target, mounts):
        from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget

        check(type(target) in {RuntimeTarget, SandboxMemberTarget})
        expected = SandboxMemberTarget(
            target.binding,
            target.group_id,
            target.generation,
            target.rank,
            target.boot_id,
            target.pod_uid,
            target.start_before,
        )
        check(expected.record() == self.target.record())
        check(canonical(mounts) == canonical(self.compose(json.loads(self.base))))

    def source_pin(self, path):
        self._held()
        selected = [row for row in self.files if row[1] == path]
        if selected:
            check(len(selected) == 1)
            destination, _, _, fd, pin = selected[0]
            if destination == "/dev/termination-log":
                self.termination.current()
            else:
                with opened(path, directory=destination == "/tmp") as fresh:
                    check(metadata(os.fstat(fresh)) == pin)
            check(metadata(os.fstat(fd)) == pin)
            return selected[0][4]
        from gpu_platform_agent.runtime_provision import source_pin

        return source_pin(path)

    def close(self):
        check(self.pid == os.getpid())
        if not self.closed:
            self._held(closing=True)  # No fresh Pod/name/DNS/current admission.
            self.stack.close()  # Borrowed original termination FD is NOT ours.
            self.closed = True
