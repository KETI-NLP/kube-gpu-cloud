"""Installer route activation/operational rollback, NEVER GPU authority.

Reuse the original route directory and immutable records, concrete bootstrap
HTTPS permission checks and held kernel pidfds. No process discovery, pid kill,
service restart, listener adoption, new source/journal/accounting or auto retry.
SIGTERM is one request; process death is NOT supervisor restart or node Ready.
"""

import argparse
import fcntl
import json
import os
import select
import signal
import socket
import stat
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from gpu_platform_evidence import canonical, digest

from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-kubelet-route-transition/v1"
DIRECTIONS = {"activate", "restore"}


def check(value):
    if not value:
        raise ValueError("KubeletRouteTransitionRejected")


@contextmanager
def locked(directory):
    with opened(str(directory), directory=True) as own:
        pin = DirectoryPin.capture(str(directory))
        pin.matches(own)
        fcntl.flock(own, fcntl.LOCK_EX)
        try:
            with opened(str(directory), directory=True) as current:
                pin.matches(current)
            value = route.plan(own)
            route.original(own, "body", value)
            route.history(own, value)
            yield own, value
        finally:
            fcntl.flock(own, fcntl.LOCK_UN)


def root():
    check(os.getuid() == os.getgid() == 0)


def process(handle, value):
    check(type(handle) is KernelProcessHandle)
    original = handle.inspect()
    check(original.pid not in {1, os.getpid()})
    check(original.boot_id == value["boot_id"] and original.uid == original.gid == os.getuid())
    check(value["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip())
    return json.loads(canonical(asdict(original)))


def compatible(original, retained):
    # No supervisor/path discovery. Expected parent PID metadata is NOT proof
    # of the supervisor's incarnation. The explicit fresh process is checked.
    keys = ("parent_pid", "boot_id", "uid", "gid", "executable_sha256", "cgroup", "namespaces")
    # Kernel dataclasses use tuples; immutable JSON records use arrays. Compare
    # their SAME canonical values, not Python container representation.
    check(canonical({k: original[k] for k in keys}) == canonical({k: retained[k] for k in keys}))


def bootstrap_current(bootstrap, value):
    check(type(bootstrap) is OriginalGPUNodeBootstrap)
    # Operational Ready/configz verification must NEVER reuse the guarded
    # transport-only health exception, even from a trusted direct caller.
    check(getattr(bootstrap, "transport_handoff", None) is None)
    check(not getattr(bootstrap, "transport_entry_only", False))
    target = bootstrap.declared["target"]
    check(all(target[k] == value[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    bootstrap.current()  # Existing current subject/access/node UID/boot/Ready.


def endpoint(bootstrap):
    target = bootstrap.declared["target"]
    row = bootstrap.transport.request("GET", "/api/v1/nodes/" + target["node"] + "/proxy/configz")
    value = row["kubeletconfig"]["containerRuntimeEndpoint"]
    check(type(value) is str and value.startswith("unix:///"))
    path_parts(value.removeprefix("unix://"))
    return value


def require_route_socket(endpoint_uri):
    path = endpoint_uri.removeprefix("unix://")
    try:
        before = os.stat(path, follow_symlinks=False)
        if not stat.S_ISSOCK(before.st_mode):
            raise ValueError("KubeletRouteSocketUnavailable")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(1)
            connection.connect(path)
        after = os.stat(path, follow_symlinks=False)
    except OSError as error:
        raise ValueError("KubeletRouteSocketUnavailable") from error
    if route.pin(before) != route.pin(after):
        raise ValueError("KubeletRouteSocketUnavailable")


def saved(own, value):
    result = decode_json(route.read_at(own, "transition.json")[0], PROFILE)
    check(
        type(result) is dict
        and set(result) == {"profile", "plan_sha256", "original", "baseline_endpoint", "sha256"}
    )
    check(result["profile"] == PROFILE and result["plan_sha256"] == value["sha256"])
    check(result["sha256"] == digest({k: v for k, v in result.items() if k != "sha256"}))
    original = identity(result["original"])
    check(original.boot_id == value["boot_id"] and original.uid == original.gid == os.getuid())
    check(
        type(result["baseline_endpoint"]) is str
        and result["baseline_endpoint"].startswith("unix:///")
    )
    path_parts(result["baseline_endpoint"].removeprefix("unix://"))
    check(result["baseline_endpoint"] != value["endpoint"])
    return result


def answer(value, direction, **extra):
    return dict(
        profile=PROFILE,
        plan_sha256=value["sha256"],
        direction=direction,
        supervisor_restart_verified=False,
        native_whole_route_verified=False,
        runtime_or_GPU_or_accounting_authority=False,
        **extra,
    )


def fd_pin(fd):
    check(type(fd) is int and fd > 2)
    check(os.readlink(f"/proc/self/fd/{fd}") == "anon_inode:[pidfd]")
    return route.pin(os.fstat(fd))


def intent_record(own, value, direction):
    check(direction in DIRECTIONS)
    event = decode_json(route.read_at(own, direction + "-signal-intent.json")[0], PROFILE)
    check(
        type(event) is dict
        and set(event) == {"plan_sha256", "transition_sha256", "original", "pidfd_pin"}
    )
    check(event["plan_sha256"] == value["sha256"])
    check(event["transition_sha256"] == saved(own, value)["sha256"])
    declared = identity(event["original"])
    check(declared.pid not in {1, os.getpid()} and declared.uid == declared.gid == os.getuid())
    check(declared.boot_id == value["boot_id"])
    compatible(event["original"], saved(own, value)["original"])
    p = event["pidfd_pin"]
    check(type(p) is dict and set(p) == {"device", "inode", "owner", "mode"})
    check(all(type(v) is int and v >= 0 for v in p.values()) and p["inode"] > 0)
    for suffix in ("returned", "exited"):
        name = direction + "-signal-" + suffix + ".json"
        if route.exists(own, name):
            expected = {"plan_sha256": value["sha256"], "signal_" + suffix: True}
            check(canonical(decode_json(route.read_at(own, name)[0], name)) == canonical(expected))
    return event


def observe_at(own, value, direction, fd):
    event = intent_record(own, value, direction)
    check(fd_pin(fd) == event["pidfd_pin"])
    poll = select.poll()
    poll.register(fd, select.POLLIN)

    def exited(timeout=0):
        check(fd_pin(fd) == event["pidfd_pin"])
        ready = poll.poll(timeout)
        check(fd_pin(fd) == event["pidfd_pin"])
        check(
            not ready
            or (
                len(ready) == 1
                and ready[0][0] == fd
                and ready[0][1] & select.POLLIN
                and not ready[0][1] & ~(select.POLLIN | select.POLLHUP)
            )
        )
        return bool(ready)

    ready = exited()
    if not ready:
        check(not route.exists(own, direction + "-signal-exited.json"))
        try:
            with KernelProcessHandle(identity(event["original"]), kernel_fd=fd) as held:
                check(fd_pin(held.fd) == event["pidfd_pin"])
                held.inspect()
        except Exception:
            # Exit can race the first poll and the full live identity read.
            # Only the STILL HELD original PID object's actual readiness can
            # establish exit; permission/identity/fd errors alone never do.
            # The process can be in the kernel's exit path (X/Z) before its
            # pidfd becomes readable. One bounded wait for THAT original FD,
            # not a signal retry, process lookup or timeout-as-exit inference.
            ready = exited(50)
            if not ready:
                raise
    if ready:
        # The STILL HELD original PID object, never a replacement process/PID.
        route.record(
            own,
            direction + "-signal-exited.json",
            {
                "plan_sha256": value["sha256"],
                "signal_exited": True,
            },
        )
    return answer(
        value,
        direction,
        signal_intent_durable=True,
        signal_return_recorded=route.exists(own, direction + "-signal-returned.json"),
        original_process_exited=bool(ready),
        automatic_signal_retry=False,
    )


def send_locked(own, target, value, direction, handle, *, bootstrap=None):
    original = process(handle, value)
    compatible(original, saved(own, value)["original"])
    event = dict(
        plan_sha256=value["sha256"],
        transition_sha256=saved(own, value)["sha256"],
        original=original,
        pidfd_pin=fd_pin(handle.fd),
    )
    name = direction + "-signal-intent.json"
    if route.exists(own, name):
        check(canonical(intent_record(own, value, direction)) == canonical(event))
        return observe_at(own, value, direction, handle.fd)  # NEVER resend.
    # Even operational rollback must not reload unexpectedly changed defaults.
    if direction == "activate":
        bootstrap_current(bootstrap, value)
    else:
        check(bootstrap is None)
    check(route.snapshot(Path(value["host"])) == value["expected"])
    route_current(own, target, value, direction)
    handle.inspect()
    route.record(own, name, event)  # fsync BEFORE the one syscall/ambiguity.
    if direction == "activate":
        bootstrap_current(bootstrap, value)
    check(route.snapshot(Path(value["host"])) == value["expected"])
    route_current(own, target, value, direction)
    handle.inspect()
    signal.pidfd_send_signal(handle.fd, signal.SIGTERM, None, 0)
    route.record(
        own,
        direction + "-signal-returned.json",
        {
            "plan_sha256": value["sha256"],
            "signal_returned": True,
        },
    )
    return observe_at(own, value, direction, handle.fd)


def activate(directory, bootstrap, handle, *, check_listener=None):
    root()
    with locked(directory) as (own, value):
        bootstrap_current(bootstrap, value)
        original = process(handle, value)
        check(not route.exists(own, "retire-intent.json"))
        # Check before publishing the drop-in so a missing listener cannot
        # strand kubelet on the next start. CRI protocol readiness is separate.
        if check_listener is not None:
            check_listener()
        elif not route.exists(own, "activate-signal-intent.json"):
            require_route_socket(value["endpoint"])
        if not route.exists(own, "transition.json"):
            check(not route.exists(own, "publish-intent.json"))
            before = endpoint(bootstrap)
            check(before == endpoint(bootstrap) and before != value["endpoint"])
            bootstrap_current(bootstrap, value)
            process(handle, value)
            declaration = dict(
                profile=PROFILE,
                plan_sha256=value["sha256"],
                original=original,
                baseline_endpoint=before,
            )
            declaration["sha256"] = digest(declaration)
            route.record(own, "transition.json", declaration)
        check(canonical(saved(own, value)["original"]) == canonical(original))
        bootstrap_current(bootstrap, value)
        route.publish(directory)
        bootstrap_current(bootstrap, value)
        process(handle, value)
        with route.operation(directory) as (_, target, _):
            return send_locked(own, target, value, "activate", handle, bootstrap=bootstrap)


def restore(directory, handle):
    """Minimal root-owned rollback, independent of DB/creator/Ready/new admission.

    Retire original bytes first, then request the caller-supplied current kernel
    incarnation's stop once. Refuse unknown config/process changes; no broad
    RKE2/containerd restart. The separate fresh check proves metadata recovery.
    """
    root()
    with locked(directory) as (own, value):
        saved(own, value)
        route.retire(directory)
        if not route.exists(own, "publish-intent.json"):
            return answer(value, "restore", route_bytes_retired=True, signal_intent_durable=False)
        with route.operation(directory) as (_, target, _):
            return send_locked(own, target, value, "restore", handle)


def route_current(own, target, value, direction):
    route.history(own, value)
    if direction == "activate":
        check(not route.exists(own, "retire-intent.json"))
        route.original(target, route.LEAF, value)
    else:
        check(route.exists(own, "retired.json") and not route.exists(target, route.LEAF))


def observe(directory, direction, fd):
    root()
    with locked(directory) as (own, value):
        return observe_at(own, value, direction, fd)


def check_ready(directory, direction, bootstrap, handle):
    root()
    with locked(directory) as (own, value):
        check(direction in DIRECTIONS)
        event = intent_record(own, value, direction)
        check(route.exists(own, direction + "-signal-exited.json"))
        fresh = process(handle, value)
        compatible(fresh, event["original"])
        check(
            (fresh["pid"], fresh["start_ticks"])
            != (event["original"]["pid"], event["original"]["start_ticks"])
        )
        # Older kernels give different pidfds the same anonymous inode. The
        # held live PID and its start ticks identify the replacement.
        if direction == "activate":
            check(not route.exists(own, "retire-intent.json"))
            with route.operation(directory) as (_, target, _):
                route.original(target, route.LEAF, value)
            expected = value["endpoint"]
        else:
            check(route.exists(own, "retired.json"))
            with route.operation(directory) as (_, target, _):
                check(not route.exists(target, route.LEAF))
            expected = saved(own, value)["baseline_endpoint"]
        check(route.snapshot(Path(value["host"])) == value["expected"])
        bootstrap_current(bootstrap, value)
        check(endpoint(bootstrap) == expected)
        process(handle, value)
        with route.operation(directory) as (_, target, _):
            route_current(own, target, value, direction)
            check(route.snapshot(Path(value["host"])) == value["expected"])
        bootstrap_current(bootstrap, value)
        check(endpoint(bootstrap) == expected)
        process(handle, value)
        with route.operation(directory) as (_, target, _):
            route_current(own, target, value, direction)
            check(route.snapshot(Path(value["host"])) == value["expected"])
        result = answer(
            value,
            direction,
            current_original_incarnation_checked=True,
            live_endpoint=expected,
            metadata_route_and_Ready_checked=True,
        )
        # Read-only current observation, never a persisted readiness lease.
        return result


class OriginalKubeletRouteHandoff:
    """Deny-only transport handoff, not user/native execution admission.

    Own a duplicate of the caller's already held fresh pidfd. Before the
    approved cgroup-view entry only fdinfo/incarnation declaration is checked;
    bind MUST check the full kernel identity, private actor custody and the
    already connected primary AFTER entry and BEFORE listener/S1 effects.
    An entry-only bootstrap cannot be installed as a host bootstrap.
    """

    def __init__(self, directory, value, startup, fd):
        from gpu_platform_agent.runtime_gpu_host_runtime import BOOTSTRAP_STARTUP_PROFILE
        from gpu_platform_agent.runtime_kubelet_command import WHOLE_BOUND_PROFILE

        root()
        check(value["profile"] == WHOLE_BOUND_PROFILE)
        check(startup["profile"] == BOOTSTRAP_STARTUP_PROFILE)
        check(fd not in {value["primary"]["fd"], value["primary"]["peer_fd"]})
        fd_pin(fd)
        self.closed = False
        self.pid = os.getpid()
        self.directory = str(directory)
        self.directory_pin = DirectoryPin.capture(self.directory)
        self.value = json.loads(canonical(value))
        self.declared = json.loads(canonical(startup["journal"]["host_bootstrap"]))
        self.bound = None
        self.bound_pin = None
        # Validate/copy the read-only inputs BEFORE owning a new descriptor.
        # Every operation after a successful dup is inside the cleanup guard.
        self.fd = os.dup(fd)
        try:
            with locked(self.directory) as (own, plan):
                self.directory_pin.matches(own)
                check(plan["host"] == str(route.HOST))
                self.plan_sha256 = plan["sha256"]
                event = intent_record(own, plan, "activate")
                check(route.exists(own, "activate-signal-exited.json"))
                fresh = identity(self.value["kubelet"]["identity"])
                compatible(asdict(fresh), event["original"])
                check(fresh.pid not in {1, self.pid})
                check(
                    (fresh.pid, fresh.start_ticks)
                    != (event["original"]["pid"], event["original"]["start_ticks"])
                )
                self.fd_identity = fd_pin(self.fd)
                # current() ties this descriptor to the live replacement via
                # fdinfo. Its stat pin need not differ from the exited pidfd.
                check(plan["endpoint"] == "unix://" + self.value["listener"]["path"])
            self.pin = (
                self.pid,
                self.fd,
                self.directory,
                self.directory_pin,
                self.plan_sha256,
                canonical(self.value),
                canonical(self.declared),
                canonical(self.fd_identity),
            )
            self.current(entry_only=True)
        except BaseException:
            self.close()
            raise

    def current(self, declared=None, *, entry_only=False):
        root()
        check(not self.closed and self.pid == os.getpid() and type(entry_only) is bool)
        check(
            self.pin
            == (
                os.getpid(),
                self.fd,
                self.directory,
                self.directory_pin,
                self.plan_sha256,
                canonical(self.value),
                canonical(self.declared),
                canonical(self.fd_identity),
            )
        )
        if declared is not None:
            check(canonical(declared) == canonical(self.declared))
        fresh = identity(self.value["kubelet"]["identity"])
        check(fd_pin(self.fd) == self.fd_identity)
        poll = select.poll()
        poll.register(self.fd, select.POLLIN)
        check(not poll.poll(0))
        info = Path(f"/proc/self/fdinfo/{self.fd}").read_text().splitlines()
        check([s.split()[1] for s in info if s.startswith("Pid:")] == [str(fresh.pid)])
        with locked(self.directory) as (own, plan):
            self.directory_pin.matches(own)
            check(plan["sha256"] == self.plan_sha256)
            target = self.declared["target"]
            check(all(target[k] == plan[k] for k in ("cluster_uid", "node_uid", "boot_id")))
            check(plan["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip())
            check(route.snapshot(Path(plan["host"])) == plan["expected"])
            event = intent_record(own, plan, "activate")
            check(route.exists(own, "activate-signal-exited.json"))
            compatible(asdict(fresh), event["original"])
            with route.operation(self.directory) as (_, destination, _):
                route_current(own, destination, plan, "activate")
        check(entry_only or self.bound is not None)
        if self.bound is not None:
            from gpu_platform_agent.runtime_host_owned_command import _Custody
            from gpu_platform_agent.runtime_kubelet_frontend import primary_pin

            check(self.bound is self.bound_pin)
            custody, handle, primary, pin = self.bound
            check(type(custody) is _Custody and type(handle) is KernelProcessHandle)
            custody.current()
            check(custody.actor == identity(self.value["actor"]))
            check(handle.inspect() == fresh and fd_pin(handle.fd) == self.fd_identity)
            check(primary_pin(primary) == pin)

    def bind(self, custody, handle, primary):
        from gpu_platform_agent.runtime_host_owned_command import _Custody
        from gpu_platform_agent.runtime_kubelet_frontend import primary_pin

        self.current(entry_only=True)
        check(self.bound is None and type(custody) is _Custody)
        check(type(handle) is KernelProcessHandle)
        custody.current()
        check(custody.actor == identity(self.value["actor"]))
        check(handle.inspect() == identity(self.value["kubelet"]["identity"]))
        check(fd_pin(handle.fd) == self.fd_identity)
        pin = primary_pin(primary)
        check(pin[-1] == identity(self.value["primary"]["identity"]))
        check(
            dict(device=pin[1], inode=pin[2], mode=pin[3])
            == self.value["primary"]["descriptor_pin"]
        )
        self.bound = custody, handle, primary, pin
        self.bound_pin = self.bound
        self.current()

    def close(self):
        if not self.closed:
            self.closed = True
            os.close(self.fd)  # Never close the caller's borrowed original FD.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("activate", "activate-checked", "restore", "observe", "check", "serve")
    )
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--direction", choices=sorted(DIRECTIONS))
    args = parser.parse_args()
    try:
        root()
        with opened(str(args.inputs.parent), directory=True) as parent:
            DirectoryPin.capture(str(args.inputs.parent)).matches(parent)
            raw = decode_json(route.read_at(parent, args.inputs.name)[0], PROFILE)
        needs_bootstrap = args.action in {"activate", "check"}
        check(
            type(raw) is dict
            and set(raw)
            == {"profile", "kubelet"}
            | ({"bootstrap", "credentials"} if needs_bootstrap else set())
            | ({"startup_file"} if args.action in {"serve", "activate-checked"} else set())
        )
        check(raw["profile"] == PROFILE)
        check((args.direction is not None) == (args.action in {"observe", "check"}))
        with locked(args.directory) as (_, value):
            check(value["host"] == str(route.HOST))
        p = raw["kubelet"]
        check(type(p) is dict and set(p) == {"fd", "identity"})
        fd_pin(p["fd"])
        if args.action in {"serve", "activate-checked"}:
            from gpu_platform_agent.runtime_kubelet_command import ACTIVATE_CHECKED, run

            path_parts(raw["startup_file"])
            # The existing command retains the original private file itself.
            # No outer context closes resources retained by uncertain drain.
            result = run(
                "--serve-kubelet" if args.action == "serve" else ACTIVATE_CHECKED,
                raw["startup_file"],
                route_directory=args.directory,
                kubelet_fd=p["fd"],
                kubelet_identity=p["identity"],
            )
            raise SystemExit(result)
        elif args.action == "observe":
            with locked(args.directory) as (own, value):
                check(
                    canonical(asdict(identity(p["identity"])))
                    == canonical(intent_record(own, value, args.direction)["original"])
                )
            answer_value = observe(args.directory, args.direction, p["fd"])
        else:
            bootstrap = (
                OriginalGPUNodeBootstrap(raw["bootstrap"], raw["credentials"])
                if needs_bootstrap
                else None
            )
            with KernelProcessHandle(identity(p["identity"]), kernel_fd=p["fd"]) as handle:
                if args.action == "activate":
                    answer_value = activate(args.directory, bootstrap, handle)
                elif args.action == "restore":
                    answer_value = restore(args.directory, handle)
                else:
                    answer_value = check_ready(args.directory, args.direction, bootstrap, handle)
        print(json.dumps(answer_value, sort_keys=True))
    except Exception as error:
        parser.error(type(error).__name__)


if __name__ == "__main__":
    main()
