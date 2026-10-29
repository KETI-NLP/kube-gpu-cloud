"""TEST-only process fixture. No actual host/PID1/native/GPU authority."""

import json
import os
import signal
import subprocess
import sys
import threading
from contextlib import ExitStack, closing, contextmanager
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan, from_record
from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs
from gpu_platform_agent.runtime_kubelet_manager import (
    OriginalKubeletManager,
    OriginalManagerLifetime,
)
from gpu_platform_agent.scoped_runc import file_identity
from gpu_platform_evidence import canonical
from gpu_platform_evidence.allocation_lifecycle import NodeScope


def emit(fd, value):
    os.write(fd, canonical(value) + b"\n")


def worker(value):
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())  # Same cooperative Event, not IO cancel.
    with ExitStack() as owned:
        manager = owned.enter_context(
            KernelProcessHandle(
                ShimIdentity(
                    **{
                        **value["manager"],
                        "namespaces": tuple(map(tuple, value["manager"]["namespaces"])),
                    }
                ),
                kernel_fd=value["manager_fd"],
            )
        )
        watch = owned.enter_context(OriginalManagerLifetime(manager, stop))
        journal = S1InstallJournal(**_journal_inputs(value["startup"]), existing_only=True)
        owned.callback(journal.close)
        before = journal.host_status()
        journal.c.execute("BEGIN IMMEDIATE")  # Real reserved SQLite writer; CPU stand-in for IO.

        def report():
            stop.wait()
            emit(
                value["status"],
                dict(event="Stopped", owner_exited=watch.owner_exited, failed=watch.failed),
            )

        reporter = threading.Thread(target=report, daemon=True)
        reporter.start()
        emit(value["status"], dict(event="Blocked", pid=os.getpid()))
        assert os.read(value["release"], 1) == b"R"  # Never released by owner loss/TERM/timeout.
        assert stop.is_set()
        journal.c.execute("ROLLBACK")
        assert journal.host_status() == before
        emit(value["status"], dict(event="Drained", original_S1_unchanged=True))


def controller(value):
    startup = value["startup"]
    real = ShimIdentity.inspect_kernel(os.getpid())
    startup["journal"]["host_bootstrap"]["target"]["boot_id"] = real.boot_id
    original_fd = os.pidfd_open(os.getpid())
    child = subprocess.Popen(
        [sys.executable, "-B", "-u", "-m", "runtime_independent_stop_fixture", "worker"],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        pass_fds=(original_fd, value["status"], value["release"]),
    )
    with closing(S1InstallJournal(**_journal_inputs(startup))) as journal:
        scope = NodeScope(*(journal.header[k] for k in ("cluster_uid", "node_uid", "boot_id")))
        # Only uid/gid/PID1/placement/driver data are TEST positives. Original
        # controller birth and manager pidfd supervision are real local CPU.
        init = ShimIdentity(1, 0, 1, real.boot_id, 0, 0, "a" * 64, "/", real.namespaces)
        plan = GPUHostPlan(
            scope,
            journal.header["attempt_id"],
            journal.header["manifest_digest"],
            replace(real, uid=0, gid=0),
            init,
        )
        group = dict(device=17, inode=19, owner=0, group=0, mode=0o40755)
        for role in ("parent", "creator"):
            response = dict(
                unit=plan.unit(role),
                invocation=("1" if role == "parent" else "2") * 32,
                cgroup=plan.group(role),
                cgroup_identity=group,
            )
            if role == "creator":
                response["controller"] = asdict(replace(plan.controller, cgroup=plan.group(role)))
            journal.begin_host_install(plan.record(), role)
            journal.record_host_response(plan.record(), role, response)
        request = startup["daemon"]
        daemon = replace(
            ShimIdentity.inspect_kernel(child.pid),
            uid=0,
            gid=0,
            cgroup=plan.group("creator"),
            executable_sha256=request["binary_sha256"],
        )
        journal.host_daemon_event(plan.record(), request, "HostDaemonIntent")
        journal.host_daemon_event(
            plan.record(), request, "HostDaemonKnown", dict(daemon=asdict(daemon))
        )
        if value.get("original_unknown", False):
            journal.host_daemon_event(plan.record(), request, "HostDaemonStopIntent")
    private = Path(value["private"])
    private.write_bytes(canonical(startup))
    private.chmod(0o600)
    child.stdin.write(
        canonical(
            dict(
                startup=startup,
                manager=asdict(real),
                manager_fd=original_fd,
                status=value["status"],
                release=value["release"],
            )
        )
        + b"\n"
    )
    child.stdin.flush()
    emit(1, dict(worker=child.pid))
    assert sys.stdin.buffer.read() == b""  # Real EOF, not a timeout/missing observation.
    manager = object.__new__(OriginalKubeletManager)
    manager.pid = os.getpid()
    manager.lock = threading.RLock()
    manager.stop_lock, manager.stop_requested = threading.RLock(), threading.Event()
    manager.stop_policy = manager.pid, manager.stop_lock, manager.stop_requested
    manager.closed = False
    manager.child = manager.spawned_child = child
    manager.stop_attempted = False
    manager.raw_pidfd = os.pidfd_open(child.pid)
    manager.child_pin = (child, manager.raw_pidfd, file_identity(os.fstat(manager.raw_pidfd)))
    driver = SimpleNamespace(manager=manager, stop_frontend=manager.stop)
    from scripts.runtime_original_native_frame import _retain_after_input_loss

    _retain_after_input_loss(driver, (driver, manager, object(), object(), ExitStack()))


def cli(path, operation, group_directory, effects, mode):
    from gpu_platform_agent import runtime_gpu_host_stop as command
    from gpu_platform_agent import runtime_sandbox_kernel as kernel
    from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager

    startup = json.loads(Path(path).read_bytes())
    with closing(S1InstallJournal(**_journal_inputs(startup), read_only=True)) as journal:
        snapshot = journal.host_status()
        plan = from_record(snapshot["operations"]["creator"]["plan"])
    actor = replace(
        plan.controller,
        pid=os.getpid(),
        parent_pid=os.getppid(),
        start_ticks=ShimIdentity.inspect_kernel(os.getpid()).start_ticks,
        cgroup="/TEST/independent-recovery",
    )
    role = "parent" if operation == "--stop-node-parent" else "creator"
    kept = snapshot["operations"][role]["response"]
    job = "/org/freedesktop/systemd1/job/" + ("901" if role == "parent" else "900")

    def init(manager, p, policy, **_):
        manager.plan, manager.TEST_watched = p, False
        manager._boot = lambda: None  # Explicit Root/PID1 TEST current port, not production rights.

    def call(manager, argv):
        if mode == "missing":
            raise ValueError("TEST unit absent; not a job result")
        if "GetUnit" in argv:
            assert argv[-1] == kept["unit"]
            return canonical(dict(type="o", data=["/org/freedesktop/systemd1/unit/TESToriginal"]))
        props = dict(
            Id=("s", kept["unit"]),
            Description=("s", plan.description(role)),
            InvocationID=("ay", list(bytes.fromhex(kept["invocation"]))),
            ActiveState=("s", "active"),
            SubState=("s", "active" if role == "parent" else "running"),
            ControlGroup=("s", kept["cgroup"]),
            KillMode=("s", "control-group"),
            KillSignal=("i", 15),
            SendSIGKILL=("b", False),
            TimeoutStopUSec=("t", 5_000_000),
        )
        signature, data = props[argv[-1]]
        return canonical(dict(type=signature, data=data))

    def watch(manager, *, role):
        assert role == ("parent" if operation == "--stop-node-parent" else "creator")
        manager.TEST_watched = True

    def dispatch(manager):
        assert manager.TEST_watched
        with open(effects, "ab", buffering=0) as out:
            out.write((role + "\n").encode())
            os.fsync(out.fileno())
        return job  # TEST PID1 effect port, never actual systemd or GPU call.

    def result(manager, accepted, *, timeout):
        assert accepted == job and timeout > 0
        if mode == "lost-job":
            raise TimeoutError("TEST original JobRemoved lost")
        return dict(id=901 if role == "parent" else 900, job=job, unit=kept["unit"], result="done")

    @contextmanager
    def opened(path, *, directory):
        assert directory and path == "/sys/fs/cgroup" + plan.group(role)
        fd = os.open(group_directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    def lost_output(*_a, **_k):
        raise OSError("TEST CLI response lost after durable Result")

    with ExitStack() as stack:
        for target, value in [
            ("__init__", init),
            ("__call__", call),
            ("close", lambda _: None),
            ("_watch_gpu_host_stop", watch),
            ("_stop_gpu_host_creator", dispatch),
            ("_stop_gpu_host_parent", dispatch),
            ("_gpu_host_stop_result", result),
        ]:
            stack.enter_context(patch.object(PrivateSystemdManager, target, value))
        stack.enter_context(patch.object(ShimIdentity, "inspect_kernel", lambda _: actor))
        stack.enter_context(patch.object(kernel, "opened", opened))
        stack.enter_context(
            patch.object(
                kernel.CgroupIdentity,
                "read",
                lambda _: kernel.CgroupIdentity(**kept["cgroup_identity"]),
            )
        )
        if mode == "lost-output":
            stack.enter_context(patch.object(command, "print", lost_output, create=True))
        return command.main([operation, path])


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "cli":
        raise SystemExit(cli(*sys.argv[2:]))
    value = json.loads(sys.stdin.buffer.readline())
    if action == "controller":
        controller(value)
    else:
        worker(value)
