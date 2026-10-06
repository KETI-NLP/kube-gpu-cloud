"""Fixed native transport behind the existing runtime guard, not a live authority.

Installation custody supplies directory pins and the binary hash. The provider
must serialize all writers, native effects and revocation in its existing lease.
This adapter neither supplies that lease nor installs an independent deadline.
Native exit codes and CLI process termination never prove physical GPU return.
"""

import ctypes
import fcntl
import hashlib
import math
import os
import signal
import stat
import subprocess
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.node_runtime import bounded_output
from gpu_platform_agent.strict_json import decode_json

_CREATE_COMPLETION = object()  # Same local transport frame, NOT a credential/grant.


class NativeTransportError(ValueError):
    def __init__(self):
        super().__init__("ScopedNativeTransportRejected")


def require(value):
    if not value:
        raise NativeTransportError()


def path_parts(path):
    require(type(path) is str and path.startswith("/") and "\x00" not in path)
    parts = path.split("/")[1:]
    require(bool(parts) and all(part not in {"", ".", ".."} for part in parts))
    return parts


def directory_identity(info):
    return info.st_dev, info.st_ino, info.st_uid, info.st_mode


def file_identity(info):
    return (
        *directory_identity(info),
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


@contextmanager
def opened(path, *, directory):
    """Walk every component without following symlinks, including ancestors."""
    with ExitStack() as stack:
        fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        stack.callback(os.close, fd)
        parts = path_parts(path)
        for index, part in enumerate(parts):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
            if index < len(parts) - 1 or directory:
                flags |= os.O_DIRECTORY
            fd = os.open(part, flags, dir_fd=fd)
            stack.callback(os.close, fd)
            info = os.fstat(fd)
            if index < len(parts) - 1:
                # Only the conventional sticky /tmp may be shared. Its owner
                # can be namespace-mapped on a development host. Private leaf
                # pins still prohibit rebasing after replacement/restart.
                sticky_tmp = index == 0 and part == "tmp" and stat.S_IMODE(info.st_mode) == 0o1777
                require(info.st_uid in {0, os.getuid()} or sticky_tmp)
                require(not info.st_mode & 0o022 or sticky_tmp)
        yield fd


@dataclass(frozen=True)
class DirectoryPin:
    device: int
    inode: int
    owner: int
    mode: int

    @classmethod
    def capture(cls, path):
        """Read an installation receipt; does not grant runtime ownership."""
        try:
            with opened(path, directory=True) as fd:
                info = os.fstat(fd)
                require(info.st_uid == os.getuid() and not info.st_mode & 0o077)
                return cls(*directory_identity(info))
        except Exception:
            raise NativeTransportError() from None

    def matches(self, fd):
        require(type(self) is DirectoryPin)
        require(
            directory_identity(os.fstat(fd)) == (self.device, self.inode, self.owner, self.mode)
        )
        require(self.owner == os.getuid() and not self.mode & 0o077)


def _validated_file(fd, maximum, *, executable=False, sealed_executable=False):
    before = os.fstat(fd)
    require(type(sealed_executable) is bool and (not sealed_executable or executable))
    require(stat.S_ISREG(before.st_mode))
    if sealed_executable and before.st_nlink == 0:
        # ONLY an explicitly requested kernel executable read may accept the
        # Linux memfd produced by sealed_binary. No deleted ordinary file or
        # partial seal fallback. Default path/config/input contracts stay nlink1.
        require(fcntl.fcntl(fd, 1034) & 0x000F == 0x000F)  # GET_SEALS: WRITE/GROW/SHRINK/SEAL.
    else:
        require(before.st_nlink == 1)
    require(0 < before.st_size <= maximum)
    require(before.st_uid in ({0, os.getuid()} if executable else {os.getuid()}))
    require(not before.st_mode & (0o6022 if executable else 0o077))
    require(not executable or before.st_mode & 0o111)
    return before


def file_bytes(fd, maximum, *, executable=False, sealed_executable=False):
    before = _validated_file(
        fd, maximum, executable=executable, sealed_executable=sealed_executable
    )
    raw = bytearray()
    while len(raw) <= maximum:
        part = os.read(fd, min(65536, maximum + 1 - len(raw)))
        if not part:
            break
        raw.extend(part)
    require(len(raw) == before.st_size and file_identity(os.fstat(fd)) == file_identity(before))
    return bytes(raw)


def executable_sha256(fd, maximum):
    """Fresh complete ELF hash with the SAME kernel executable file checks.

    No cache/mmap/seek, sampled bytes or new authority. Consume this original
    descriptor exactly as file_bytes does; reject short/over-limit/change/EOF.
    Bound temporary bytes to two 64KiB chunks instead of two complete ELFs.
    """
    before = _validated_file(fd, maximum, executable=True, sealed_executable=True)
    digest = hashlib.sha256()
    length, prefix = 0, b""
    while length <= maximum:
        part = os.read(fd, min(65536, maximum + 1 - length))
        if not part:
            break
        if len(prefix) < 4:
            prefix += part[: 4 - len(prefix)]
        length += len(part)
        digest.update(part)
    require(length == before.st_size and file_identity(os.fstat(fd)) == file_identity(before))
    require(prefix == b"\x7fELF")
    return digest.hexdigest()


@contextmanager
def sealed_binary(path, expected):
    """Execute exactly hashed ELF bytes, not a mutable pathname or script."""
    with opened(path, directory=False) as source:
        raw = file_bytes(source, 64 * 1024 * 1024, executable=True)
        require(raw.startswith(b"\x7fELF") and hashlib.sha256(raw).hexdigest() == expected)
    # Linux libc/UAPI, also supported by Python builds without os.memfd_create
    # or fcntl's seal constants. No unsealed/disk fallback on kernel rejection.
    create = ctypes.CDLL(None, use_errno=True).memfd_create
    create.argtypes, create.restype = [ctypes.c_char_p, ctypes.c_uint], ctypes.c_int
    fd = create(b"gpu-platform-native", 0x0001 | 0x0002)  # CLOEXEC | ALLOW_SEALING
    require(fd >= 0)
    try:
        view = memoryview(raw)
        while view:
            size = os.write(fd, view)
            require(size > 0)
            view = view[size:]
        os.fchmod(fd, 0o500)
        fcntl.fcntl(
            fd, 1033, 0x0008 | 0x0004 | 0x0002 | 0x0001
        )  # ADD_SEALS: WRITE/GROW/SHRINK/SEAL
        yield fd
    finally:
        os.close(fd)


class ScopedRunc:
    """No argv, target, extra flags, shell or authority can arrive per invocation.

    Trusted installation must persist pins, not recapture them on every restart.
    The exact spec's semantics/rootfs/dependencies must already be approved by
    the provider; hashing an arbitrary OCI spec is not approval. Shared runtime
    roots and ordinary user's writable bundles must not be configured here.
    """

    def __init__(
        self,
        target,
        *,
        authority,
        binary,
        binary_sha256,
        root,
        root_pin,
        bundle,
        bundle_pin,
        timeout=8,
        oci_deadline=None,
        gpu_spec=None,
        cri=None,
        sandbox_spec=None,
    ):
        try:
            from gpu_platform_agent.runtime_sandbox_execution import (
                SandboxExecutionTarget,
                SandboxSpec,
            )

            sandbox = type(target) is SandboxExecutionTarget
            require(
                type(target) in {guard.RuntimeTarget, SandboxExecutionTarget}
                and authority is not None
            )
            if sandbox:
                require(type(sandbox_spec) is SandboxSpec)
                require(sandbox_spec.sha256 == target.policy_sha256)
                require(sandbox_spec.bundle == bundle)
                require(gpu_spec is None)
                require((oci_deadline is None) == (sandbox_spec.deadline_parent_group is None))
                if oci_deadline is not None:
                    require(oci_deadline.parent_group == sandbox_spec.deadline_parent_group)
            else:
                require(sandbox_spec is None)
            self.sandbox_spec = sandbox_spec
            self.target = (
                target.detached()
                if sandbox
                else replace(
                    target,
                    binding=WorkloadBinding.model_validate_json(target.binding.model_dump_json()),
                )
            )
            for path in (binary, root, bundle):
                path_parts(path)
            require(
                root != bundle
                and not root.startswith(bundle + "/")
                and not bundle.startswith(root + "/")
            )
            require(not any(binary.startswith(path + "/") for path in (root, bundle)))
            require(type(root_pin) is DirectoryPin and type(bundle_pin) is DirectoryPin)
            sha(binary_sha256)
            require(type(timeout) in {float, int} and math.isfinite(timeout) and 0 < timeout <= 30)
            self.authority = authority
            self.binary, self.binary_sha256 = binary, binary_sha256
            self.root, self.root_pin = root, root_pin
            self.bundle, self.bundle_pin = bundle, bundle_pin
            self.timeout = timeout
            self.target_sha256 = self.target.sha256
            if oci_deadline is not None:
                from gpu_platform_agent.oci_deadline import OCIDeadline

                require(type(oci_deadline) is OCIDeadline)
                oci_deadline = replace(oci_deadline)
                require(oci_deadline.plan.target.sha256 == self.target_sha256)
            self.oci_deadline = oci_deadline
            if gpu_spec is not None:
                from gpu_platform_agent.gpu_device_spec import GPUSpec

                require(type(gpu_spec) is GPUSpec and gpu_spec.target_sha256 == self.target_sha256)
            self.gpu_spec = gpu_spec
            if cri is not None:
                from gpu_platform_agent.runtime_cri import CRINativeOptions

                require(
                    type(cri) is CRINativeOptions and self.target.binding.runtime_class is not None
                )
            self.cri = cri
            self._cri_stdio = ContextVar("original-cri-stdio", default=None)
            self._create_completion = ContextVar("original-native-create-completion", default=None)
        except Exception:
            raise NativeTransportError() from None

    def invoke(self, operation, *, clock=lambda: datetime.now(UTC)):
        return self._invoke(operation, clock=clock)

    def observe_state(self, *, on_state=None, clock=lambda: datetime.now(UTC)):
        """Fresh bounded native State; trusted consumer pins PID under custody.

        No raw native output/annotations escape. Consumer return is ignored and
        consumer must not publish or mutate authority. A failed post-check
        invalidates the read; it does not prove absence or free resources.
        """
        return self._invoke("state", clock=clock, observe=True, on_state=on_state)

    def _invoke(self, operation, *, clock, observe=False, on_state=None):
        # The sole public effect entry enters currentness and durable custody.
        try:
            transport_check = getattr(self.authority, "check_transport", None)
            if transport_check is not None:
                transport_check(self.custody_sha256)
        except Exception:
            raise guard.RuntimeGuardError("RuntimeGuardProviderFailed") from None
        return guard.invoke(
            self.target,
            operation,
            authority=self.authority,
            native=_Native(self, observe=observe),
            clock=clock,
            on_state=on_state,
        )

    @property
    def custody_sha256(self):
        deadline = (
            {}
            if self.oci_deadline is None
            else {
                "oci_deadline": {
                    "plan_sha256": self.oci_deadline.plan.sha256,
                    "parent_group": self.oci_deadline.parent_group,
                }
            }
        )
        return digest(
            {
                "binary": self.binary,
                "binary_sha256": self.binary_sha256,
                "root": self.root,
                "root_pin": asdict(self.root_pin),
                "bundle": self.bundle,
                "bundle_pin": asdict(self.bundle_pin),
                **deadline,
                **({} if self.gpu_spec is None else {"gpu_spec_sha256": self.gpu_spec.sha256}),
                **({} if self.cri is None else {"cri": self.cri.record()}),
                **(
                    {}
                    if self.sandbox_spec is None
                    else {"sandbox_spec_sha256": self.sandbox_spec.sha256}
                ),
            }
        )


class _Native:
    def __init__(self, owner, *, observe=False):
        self.owner = owner
        self.observe = observe

    def invoke_checked(self, target, operation, *, before_effect):
        owner = self.owner
        try:
            require(target.sha256 == owner.target_sha256)
            require(
                type(operation) is str
                and operation in guard.LAUNCH | guard.RECOVERY | guard.OBSERVE
            )
            require(not self.observe or operation == "state")
            with ExitStack() as stack:
                root_fd = stack.enter_context(opened(owner.root, directory=True))
                owner.root_pin.matches(root_fd)
                binary_fd = stack.enter_context(sealed_binary(owner.binary, owner.binary_sha256))
                args = [
                    f"/proc/self/fd/{binary_fd}",
                    "--root",
                    f"/proc/self/fd/{root_fd}",
                    "kill" if operation == "terminate" else operation,
                ]
                descriptors = [binary_fd, root_fd]
                # Launch validates the original spec even for Start. Recovery
                # and fresh State do not require a vanished original bundle.
                if operation in guard.LAUNCH:
                    bundle_fd = stack.enter_context(opened(owner.bundle, directory=True))
                    owner.bundle_pin.matches(bundle_fd)
                    spec_fd = os.open(
                        "config.json",
                        os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                        dir_fd=bundle_fd,
                    )
                    stack.callback(os.close, spec_fd)
                    raw_spec = file_bytes(spec_fd, 1024 * 1024)
                    require(hashlib.sha256(raw_spec).hexdigest() == target.spec_sha256)
                    if owner.cri is not None:
                        body = decode_json(raw_spec, "CRI native spec")
                        require(type(body.get("process")) is dict)
                        require(body["process"].get("terminal") is False)
                    if owner.oci_deadline is not None:
                        owner.oci_deadline.spec(raw_spec)
                    if owner.sandbox_spec is not None:
                        owner.sandbox_spec.spec(raw_spec, target, bundle=owner.bundle)
                    if owner.gpu_spec is not None:
                        from gpu_platform_agent.runtime_device_install import RuntimeDeviceInstaller

                        device = getattr(owner.authority, "device_gate", None)
                        require(
                            type(device) is RuntimeDeviceInstaller
                            and device.authority is owner.authority
                            and device.policy_sha256 == owner.gpu_spec.policy.sha256
                        )
                        owner.gpu_spec.spec(raw_spec, target, bundle=owner.bundle)
                    spec_info = file_identity(os.fstat(spec_fd))
                    descriptors.append(bundle_fd)
                    if operation == "create":
                        args.extend(["--bundle", f"/proc/self/fd/{bundle_fd}"])
                        if owner.cri is not None:
                            args.extend(owner.cri.create_args(bundle_fd))
                if owner.cri is not None:
                    if operation == "delete" and owner.cri.delete_force:
                        args.append("--force")
                    if operation in {"terminate", "kill"} and owner.cri.kill_all:
                        args.append("--all")
                args.extend(["--", target.container_id])
                if operation in {"terminate", "kill"}:
                    args.append("TERM" if operation == "terminate" else "KILL")
                before_effect()
                if operation == "create" and owner.cri is not None:
                    try:
                        os.stat("init.pid", dir_fd=bundle_fd, follow_symlinks=False)
                    except FileNotFoundError:
                        pass
                    else:
                        raise NativeTransportError()
                cri_create = operation == "create" and owner.cri is not None
                stdio = None
                if cri_create:
                    from gpu_platform_agent.runtime_cri_stdio import bound_descriptors

                    stdio = bound_descriptors(owner)
                # Only the bound non-TTY shim Create inherits stdio. Never
                # inherit environment/extra fds/shell/cwd or caller argv.
                with subprocess.Popen(
                    args,
                    pass_fds=tuple(descriptors),
                    stdin=(stdio[0] if stdio is not None else None)
                    if cri_create
                    else subprocess.DEVNULL,
                    stdout=(stdio[1] if stdio is not None else None)
                    if cri_create
                    else (subprocess.PIPE if self.observe else subprocess.DEVNULL),
                    stderr=(stdio[2] if stdio is not None else None)
                    if cri_create
                    else subprocess.DEVNULL,
                    cwd="/",
                    env={"PATH": "/usr/bin:/bin", "LANG": "C"},
                    start_new_session=True,
                ) as child:
                    try:
                        if self.observe:
                            raw, code = bounded_output(child, timeout=owner.timeout, limit=65536)
                        else:
                            code = child.wait(timeout=owner.timeout)
                    except BaseException:
                        # Stop only this CLI process group. A container may
                        # survive it; the durable outcome remains Unresolved.
                        # Captured reads already clean up through the shared
                        # bounded reader. Do not signal a reaped numeric PGID
                        # a second time after that cleanup.
                        if not self.observe:
                            try:
                                os.killpg(child.pid, signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                            child.wait()
                        raise
                require(type(code) is int and 0 <= code <= 255)
                with opened(owner.root, directory=True) as current_root:
                    owner.root_pin.matches(current_root)
                if operation in guard.LAUNCH:
                    with opened(owner.bundle, directory=True) as current_bundle:
                        owner.bundle_pin.matches(current_bundle)
                        current_spec = os.open(
                            "config.json",
                            os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                            dir_fd=current_bundle,
                        )
                        try:
                            require(file_identity(os.fstat(current_spec)) == spec_info)
                            require(
                                hashlib.sha256(file_bytes(current_spec, 1024 * 1024)).hexdigest()
                                == target.spec_sha256
                            )
                            if owner.gpu_spec is not None:
                                os.lseek(current_spec, 0, os.SEEK_SET)
                                owner.gpu_spec.spec(
                                    file_bytes(current_spec, 1024 * 1024),
                                    target,
                                    bundle=owner.bundle,
                                )
                            if owner.sandbox_spec is not None:
                                os.lseek(current_spec, 0, os.SEEK_SET)
                                owner.sandbox_spec.spec(
                                    file_bytes(current_spec, 1024 * 1024),
                                    target,
                                    bundle=owner.bundle,
                                )
                        finally:
                            os.close(current_spec)
                        if cri_create and code == 0:
                            from gpu_platform_agent.runtime_cri import pid_at

                            pid_at(current_bundle, sync=True)
                if self.observe:
                    require(code == 0)
                    value = decode_json(raw, "native State")
                    require(type(value) is dict and value.get("id") == target.container_id)
                    require(value.get("bundle") == owner.bundle)
                    return guard.RuntimeState(value["id"], value["status"], value["pid"])
                if operation == "create" and code == 0:
                    completed = getattr(owner.authority, "native_created", None)
                    if completed is not None:
                        token = owner._create_completion.set(_CREATE_COMPLETION)
                        try:
                            completed(owner)
                        finally:
                            owner._create_completion.reset(token)
                return code
        except Exception:
            raise NativeTransportError() from None
