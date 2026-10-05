"""Closed shim call routing to the ORIGINAL native handler/custody.

Not a default provider, installation, or an alternative container execution.
The trusted sole creator resolves the original handler by container ID, verifies
CRI/image/mount/network custody and supplies the same inherited Create stdio.
Unknown commands/options/targets NEVER pass through to unguarded runc.
"""

import os
import re
import stat
from dataclasses import asdict, dataclass

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.scoped_runc import file_identity, opened, path_parts

PROFILE = "runtime-cri-native-io/v1"


class CRIRuntimeError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIInvocationRejected")


def check(value):
    if not value:
        raise CRIRuntimeError()


@dataclass(frozen=True)
class CRINativeOptions:
    """Trusted installation input; included in original custody and bootstrap.

    shim_root is a routing address only, never opened or used as native root.
    Actual execution uses the original owner-private native root/bundle pins.
    Non-TTY Create inherits ONLY fds 0/1/2; no console/extra-fd/exec support.
    The first profile uses cgroupfs under the original system-manager anchor,
    not runc's --systemd-cgroup mode. It does not change global node settings.
    """

    shim_root: str
    no_new_keyring: bool = False
    no_pivot: bool = False
    delete_force: bool = True
    kill_all: bool = True

    def __post_init__(self):
        try:
            path_parts(self.shim_root)
            check(len(self.shim_root) <= 4096)
            check(
                all(
                    type(getattr(self, n)) is bool
                    for n in ("no_new_keyring", "no_pivot", "delete_force", "kill_all")
                )
            )
        except Exception:
            raise CRIRuntimeError() from None

    def record(self):
        return asdict(self) | {"profile": PROFILE}

    @classmethod
    def from_record(cls, value):
        try:
            check(type(value) is dict and set(value) == {"profile", *cls.__dataclass_fields__})
            check(value["profile"] == PROFILE)
            return cls(**{k: v for k, v in value.items() if k != "profile"})
        except Exception:
            raise CRIRuntimeError() from None

    def create_args(self, bundle_fd):
        args = ["--pid-file", f"/proc/self/fd/{bundle_fd}/init.pid"]
        if self.no_new_keyring:
            args.append("--no-new-keyring")
        if self.no_pivot:
            args.append("--no-pivot")
        return args


def pid_at(bundle_fd, *, sync=False):
    """Bounded native PID handoff, NOT process identity or physical release.

    Never follows a link or writes/reconstructs a vanished handoff. A successful
    native Create without a valid durable handoff remains original Unresolved.
    The provider separately pins process/cgroup/boot and all generations.
    """
    fd = os.open("init.pid", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=bundle_fd)
    try:
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
        check(info.st_uid == os.getuid() and not info.st_mode & 0o6022)
        check(0 < info.st_size <= 11)
        raw = os.read(fd, 12)
        check(re.fullmatch(rb"[1-9][0-9]{0,9}\n?", raw) is not None)
        check(len(raw) == info.st_size and file_identity(os.fstat(fd)) == file_identity(info))
        pid = int(raw)
        check(0 < pid < 2**31)
        if sync:
            os.fsync(fd)
            os.fsync(bundle_fd)
        return pid
    finally:
        os.close(fd)


@dataclass(frozen=True)
class CRIInvocation:
    operation: str
    container_id: str
    global_options: tuple
    options: tuple

    @classmethod
    def parse(cls, argv):
        """Accept go-runc's separate or '=' value spelling, not arbitrary flags."""
        try:
            check(type(argv) in {list, tuple} and 1 <= len(argv) <= 32)
            check(all(type(v) is str and v and "\x00" not in v for v in argv))
            check(sum(len(v.encode()) for v in argv) <= 32768)
            items = list(argv)

            def options(valued, boolean):
                values = {}
                while items and items[0].startswith("--"):
                    token = items.pop(0)
                    if token == "--":
                        break
                    name, sep, value = token.partition("=")
                    check(name not in values)
                    if name in boolean:
                        check(not sep)
                        values[name] = True
                    else:
                        check(name in valued)
                        if not sep:
                            check(bool(items))
                            value = items.pop(0)
                        check(bool(value) and not value.startswith("--"))
                        values[name] = value
                return tuple(sorted(values.items()))

            global_options = options({"--root", "--log", "--log-format"}, set())
            check(bool(items))
            operation = items.pop(0)
            check(operation in {"create", "start", "kill", "delete", "state"})
            valued = {"--bundle", "--pid-file"} if operation == "create" else set()
            boolean = {
                "create": {"--no-new-keyring", "--no-pivot"},
                "delete": {"--force"},
                "kill": {"--all"},
            }.get(operation, set())
            operation_options = options(valued, boolean)
            check(len(items) == (2 if operation == "kill" else 1))
            container = items.pop(0)
            sha(container)
            if operation == "kill":
                check(items[0] in {"9", "KILL", "SIGKILL", "15", "TERM", "SIGTERM"})
                if items[0] in {"15", "TERM", "SIGTERM"}:
                    operation = "terminate"
            else:
                check(not items)
            return cls(operation, container, global_options, operation_options)
        except Exception:
            raise CRIRuntimeError() from None

    def binding(self, native):
        self._binding(native.target, native.bundle, native.cri)

    def _binding(self, target, bundle, cri):
        """Same closed routing checks, also BEFORE first custody exists."""
        try:
            check(type(cri) is CRINativeOptions)
            check(target.binding.runtime_class is not None)
            check(self.container_id == target.container_id)
            global_options = dict(self.global_options)
            check(global_options.pop("--root", None) == cri.shim_root)
            if global_options:
                check(global_options == {"--log": bundle + "/log.json", "--log-format": "json"})
            expected = {}
            if self.operation == "create":
                expected = {"--bundle": bundle, "--pid-file": bundle + "/init.pid"}
                if cri.no_new_keyring:
                    expected["--no-new-keyring"] = True
                if cri.no_pivot:
                    expected["--no-pivot"] = True
            elif self.operation == "delete" and cri.delete_force:
                expected = {"--force": True}
            elif self.operation in {"terminate", "kill"} and cri.kill_all:
                expected = {"--all": True}
            check(dict(self.options) == expected)
        except Exception:
            raise CRIRuntimeError() from None


def invoke(argv, *, resolve_handler):
    """Route a trusted shim invocation to the SAME handler, never auto-provision.

    Resolver is installation-owned, not an import/path/env/request parameter.
    Its original lease must exclude competing creation, mount/spec writers and
    revocation. CLI log options are validated but not opened or forwarded; only
    a closed State projection is returned. Create container stdio is inherited.
    This library is not yet a deployed BinaryName executable/native provider.
    """
    try:
        from gpu_platform_agent.runtime_handler import RuntimeHandler, SandboxRuntimeHandler
        from gpu_platform_agent.scoped_runtime_guard import aware, validate_current

        call = CRIInvocation.parse(argv)
        check(callable(resolve_handler))
        handler = resolve_handler(call.container_id)
        check(type(handler) in {RuntimeHandler, SandboxRuntimeHandler})
        if type(handler) is SandboxRuntimeHandler:
            check(handler.owner_pid == os.getpid())  # Before an inherited journal mutex.
        native, authority = handler.native, handler.authority
        with authority.lease(native.target, call.operation) as lease:
            handler._binding()
            call.binding(native)
            if call.operation == "state":
                result = handler.observe_state()
                state = result["state"]
                output = canonical(
                    {
                        "ociVersion": "1.0.2",
                        "id": state["container_id"],
                        "status": state["status"],
                        "pid": state["pid"],
                        "bundle": native.bundle,
                    }
                )
            else:
                result = handler.invoke(call.operation)
                before_handoff = aware(handler.clock())
                if call.operation == "create" and result["native_exit_code"] == 0:
                    with opened(native.bundle, directory=True) as fd:
                        native.bundle_pin.matches(fd)
                        pid_at(fd)  # Known replay cannot fabricate a missing PID file.
                output = b""
            if call.operation == "state":
                before_handoff = aware(handler.clock())
            current = lease.current()
            final = aware(handler.clock())
            check(final >= before_handoff)
            validate_current(current, native.target, launch=False, now=final)
            return result, output
    except Exception:
        raise CRIRuntimeError() from None


def entry(argv, *, resolve_handler, write=os.write):
    """Installation-owned BinaryName host entry, no env/import-selected resolver.

    The deployment must embed its actual original provider and approved binary
    policy. There is deliberately no standalone permissive default executable.
    A failed response write does not erase a Known/Unresolved native outcome.
    """
    try:
        result, output = invoke(argv, resolve_handler=resolve_handler)
        if output:
            remaining = memoryview(output + b"\n")
            while remaining:
                size = write(1, remaining)
                check(type(size) is int and 0 < size <= len(remaining))
                remaining = remaining[size:]
        return result["native_exit_code"]
    except Exception:
        try:
            write(2, b"RuntimeCRIInvocationRejected\n")
        except Exception:
            pass
        return 1
