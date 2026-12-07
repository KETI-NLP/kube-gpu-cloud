"""Retire an exact, already fenced, pre-native host runtime instance."""

import base64
import fcntl
import hashlib
import os
import re
import signal
import subprocess
from contextlib import ExitStack, suppress
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_pre_native_closure as closure
from gpu_platform_evidence.node_observation import require

from gpu_platform_agent import incident_native_retirement as retirement
from gpu_platform_agent import incident_s1_write_fence as fence
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent.oci_deadline import bounded_read, start_ticks
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_kubelet_images import _BOOTSTRAP as IMAGE_BOOTSTRAP
from gpu_platform_agent.scoped_runc import DirectoryPin, opened
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import local_boot

STATUS = "OriginalSystemdTerminalUnconfirmed"
INTENT = "incident-systemd-session-stop-intent.json"
STREAM_EXIT_FIELDS = (
    "Id",
    "InvocationID",
    "ActiveState",
    "ControlGroup",
    "MainPID",
    "ExecMainPID",
    "ExecMainCode",
    "ExecMainStatus",
    "ExecMainStartTimestampMonotonic",
    "ExecMainExitTimestampMonotonic",
    "Result",
)


def read_unit(unit, keys):
    response = subprocess.run(
        [
            "/usr/bin/systemctl",
            "--system",
            "show",
            "--no-pager",
            *(f"--property={key}" for key in keys),
            unit,
        ],
        check=True,
        capture_output=True,
        timeout=5,
    )
    rows = response.stdout.decode().splitlines()
    values = dict(row.split("=", 1) for row in rows)
    require(len(rows) == len(keys) and set(values) == set(keys) and values["Id"] == unit)
    return values


def unit_properties(holder):
    return read_unit(
        holder.unit,
        (
            "Id",
            "ActiveState",
            "MainPID",
            "ControlGroup",
            "InvocationID",
            "FragmentPath",
            "DropInPaths",
            "TriggeredBy",
        ),
    )


def observe_stream(journal, raw_ready):
    require(journal.read_only)
    ready = decode_json(raw_ready, "original stream bootstrap")
    original = ready["originals"]
    actor = original["actor"]
    kept = original["bootstrap_journal"]
    attempt = journal.header["attempt_id"]
    boot = actor["boot_id"]
    require(journal.header["boot_id"] == local_boot() == boot)
    require(str(journal.directory) == kept["directory"])
    require(journal.directory.parts[-4:] == ("state", "journal", "host", attempt))
    require(digest(journal.header) == kept["header_sha256"])
    require(retirement.state_matches(journal.host_read(), {"S1_head": "0" * 64}))
    session = journal.directory.parents[2] / ("service-control-" + attempt.replace("-", ""))
    unit = actor["cgroup"].rsplit("/", 1)[-1]
    require(re.fullmatch(r"gpu-platform-runtime@[0-9]+-[0-9]+-[0-9]+\.service", unit) is not None)
    initial = read_unit(unit, STREAM_EXIT_FIELDS)
    with opened(str(session), directory=True) as parent:
        pin = DirectoryPin.capture(str(session))
        pin.matches(parent)
        records = {
            k: route.read_at(parent, name)
            for k, name in (
                ("launch_base64", "launch-intent.json"),
                ("stream_base64", "stream-intent.json"),
                ("terminal_base64", "terminal.json"),
            )
        }
        stream = decode_json(records["stream_base64"][0], "original stream intent")
        require(stream["directory_pin"] == [pin.device, pin.inode, pin.owner, pin.mode])
        names = sorted(name for name in os.listdir(parent) if name.startswith("reply-"))
        require(0 < len(names) <= 128)
        require(names == [f"reply-{index:05d}.json" for index in range(1, len(names) + 1)])
        hashes, sizes = [], []
        for name in names:
            raw, _ = route.read_at(parent, name)
            hashes.append(hashlib.sha256(raw).hexdigest())
            sizes.append(len(raw))
        proof = dict(
            **{k: base64.b64encode(item[0]).decode() for k, item in records.items()},
            reply_sha256=hashes,
            reply_sizes=sizes,
            systemd=initial,
        )
        closure.stream_terminal(proof, ready, hashlib.sha256(raw_ready).hexdigest())
        for key, name in (
            ("launch_base64", "launch-intent.json"),
            ("stream_base64", "stream-intent.json"),
            ("terminal_base64", "terminal.json"),
        ):
            require(records[key] == route.read_at(parent, name))
        pin.matches(parent)
    require(not original_alive(actor["pid"], actor["start_ticks"]))
    require(read_unit(unit, STREAM_EXIT_FIELDS) == initial and local_boot() == boot)
    return proof


def on_current_boot(boot):
    require(os.getuid() == os.geteuid() == os.getgid() == 0)
    require(local_boot() == boot)
    for namespace in ("pid", "mnt", "user"):
        require(os.path.samefile(f"/proc/self/ns/{namespace}", f"/proc/1/ns/{namespace}"))


def empty_native_root(ready):
    root = ready["originals"]["native_root"]
    require(Path(root["path"]).is_relative_to("/var/lib/gpu-platform"))
    with opened(root["path"], directory=True) as descriptor:
        DirectoryPin(**root["pin"]).matches(descriptor)
        require(not os.listdir(descriptor))


def route_inactive(ready, marker):
    directory = Path(ready["originals"]["route_directory"])
    require(directory == route.HOST / (".gpu-platform-route-" + marker["native_attempt_id"]))
    with route.operation(directory) as (own, target, value):
        require(value["host"] == str(route.HOST))
        require(all(value[key] == marker[key] for key in ("node_uid", "cluster_uid", "boot_id")))
        route.history(own, value)
        require(not route.exists(target, route.LEAF))
        if route.exists(own, "publish-intent.json"):
            require(route.exists(own, "retired.json"))
            route.original(own, "retained", value)


def verify_retained_socket_origin(holder, marker):
    """Prove the original accepted socket when systemd lost its trigger edge."""
    directory = Path(marker["original_directory"])
    attempt = marker["native_attempt_id"]
    require(directory.parts[-4:] == ("state", "journal", "host", attempt))
    session = directory.parents[2] / ("service-control-" + attempt.replace("-", ""))
    with opened(str(session), directory=True) as fd:
        pin = DirectoryPin.capture(str(session))
        pin.matches(fd)
        require(pin.owner == 0 and pin.mode == 0o40700)
        launch = decode_json(route.read_at(fd, "launch-intent.json")[0], "socket launch")
        stream = decode_json(route.read_at(fd, "stream-intent.json")[0], "socket stream")
        require(
            canonical(launch)
            == canonical(
                dict(
                    boot_id=marker["boot_id"],
                    wrapper_pid=holder.wrapper_pid,
                    automatic_retry=False,
                    credentials_recorded=False,
                    physical_authority=False,
                )
            )
        )
        require(
            canonical(stream)
            == canonical(
                dict(
                    profile="gpu-platform-retained-installer-stream/v1",
                    original_wrapper_pid=holder.wrapper_pid,
                    original_child_pid=holder.worker_pid,
                    directory_pin=[pin.device, pin.inode, pin.owner, pin.mode],
                    automatic_retry=False,
                    physical_return_or_settlement_authority=False,
                )
            )
        )
        pin.matches(fd)
    proc = Path("/proc") / str(holder.wrapper_pid)
    link = os.readlink(proc / "fd/0")
    match = re.fullmatch(r"socket:\[([1-9][0-9]*)\]", link)
    require(match is not None and os.readlink(proc / "fd/1") == link)
    assert match is not None
    inode = match[1].encode()
    rows = (line.split() for line in bounded_read(proc / "net/unix").splitlines())
    sockets = [row[4:] for row in rows if len(row) >= 7 and row[6] == inode]
    require(sockets == [[b"0001", b"03", inode, b"/run/gpu-platform-runtime/session.sock"]])
    require(os.readlink(proc / "fd/0") == os.readlink(proc / "fd/1") == link)


def intent(holder, marker):
    return {
        "profile": "incident-original-systemd-stop-intent/v1",
        "marker_sha256": digest(marker),
        "holder": holder.model_dump(mode="json"),
    }


def original_alive(pid, ticks):
    try:
        raw = bounded_read(f"/proc/{pid}/stat")
    except FileNotFoundError:
        return False
    return start_ticks(raw, pid) == ticks


def observe_exit(parent, holder, marker):
    on_current_boot(marker["boot_id"])
    dispatch = fence._stored(parent, INTENT)
    unit = unit_properties(holder)
    require(unit["MainPID"] == "0" and unit["ActiveState"] in {"inactive", "failed"})
    require(unit["ControlGroup"] in {"", holder.cgroup})
    if dispatch is None:
        # An independently ended service still needs a live systemd record
        # linking the inactive unit to the exact historical invocation.
        require(unit["InvocationID"] == holder.invocation_id)
    else:
        require(dispatch == intent(holder, marker))
        require(unit["InvocationID"] in {"", "0" * 32, holder.invocation_id})
    try:
        events = bounded_read("/sys/fs/cgroup" + holder.cgroup + "/cgroup.events")
    except FileNotFoundError:
        pass  # A removed cgroup is corroborated by systemd and the original process checks.
    else:
        require(b"populated 0" in events.splitlines())
    require(not original_alive(holder.wrapper_pid, holder.wrapper_start_ticks))
    require(not original_alive(holder.worker_pid, holder.worker_start_ticks))
    if holder.prepared_image_child is not None:
        child = holder.prepared_image_child
        require(not original_alive(child.pid, child.start_ticks))
    require(unit_properties(holder) == unit)
    on_current_boot(marker["boot_id"])
    return closure.systemd_exit_document(holder, marker["boot_id"])


def retire(journal, remote, raw_ready, *, status_only=False):
    require(journal.read_only and type(remote) is retirement.RetirementRemote)
    view = remote.view()
    marker = retirement._body(journal.header, view, raw_ready)
    require(retirement.status(journal)["marker"] == marker)
    (reference,) = [
        value
        for value in view["custody"]["custody"]["custody"]["nodes"]
        if value["node"]["uid"] == marker["node_uid"]
    ]
    require(reference.get("terminal_status") == STATUS)
    ready = decode_json(raw_ready, "original systemd bootstrap")
    holder = closure.original_systemd_holder(reference, ready)
    on_current_boot(marker["boot_id"])
    with opened(str(journal.directory), directory=True) as parent:
        fcntl.flock(parent, fcntl.LOCK_EX)
        DirectoryPin(**marker["original_directory_pin"]).matches(parent)
        route_inactive(ready, marker)
        empty_native_root(ready)
        result = fence._stored(parent, fence.RESULT)
        require(result is not None and result["marker_sha256"] == digest(marker))
        with opened(str(journal.directory / "s1-install.sqlite"), directory=False) as fd:
            with fence.read_lease(fd) as current:
                require(fence._file(fd, journal, marker) == result["original_file"])
                require(
                    fence.flags(fd) == result["desired_flags"] and fence.flags(fd) & fence.IMMUTABLE
                )
                fence._writer_denied(parent)
                state = journal.host_read()
                require(state["operations"] == {} and state["event_head"] == marker["S1_head"])
                current()
                if status_only:
                    return observe_exit(parent, holder, marker)
                require(fence._stored(parent, INTENT) is None)
                unit = unit_properties(holder)
                require(
                    unit["ActiveState"] == "active" and unit["MainPID"] == str(holder.wrapper_pid)
                )
                require(
                    unit["ControlGroup"] == holder.cgroup
                    and unit["InvocationID"] == holder.invocation_id
                )
                require(unit["FragmentPath"] == "/etc/systemd/system/gpu-platform-runtime@.service")
                require(unit["DropInPaths"] == "")
                require(unit["TriggeredBy"] in {"", "gpu-platform-runtime.socket"})
                pids = [holder.wrapper_pid, holder.worker_pid]
                child = holder.prepared_image_child
                if child is not None:
                    pids.append(child.pid)
                cgroup = Path("/sys/fs/cgroup" + holder.cgroup)
                with ExitStack() as process_stack:
                    handles = [
                        process_stack.enter_context(
                            KernelProcessHandle(ShimIdentity.inspect_kernel(pid))
                        )
                        for pid in pids
                    ]
                    wrapper, worker, *children = handles
                    a, b = wrapper.inspect(), worker.inspect()
                    require(a.start_ticks == holder.wrapper_start_ticks)
                    require(b.start_ticks == holder.worker_start_ticks and b.parent_pid == a.pid)
                    require(
                        a.boot_id == b.boot_id == marker["boot_id"]
                        and a.cgroup == b.cgroup == holder.cgroup
                    )
                    require(a.uid == a.gid == b.uid == b.gid == 0)
                    if not unit["TriggeredBy"]:
                        verify_retained_socket_origin(holder, marker)
                    if child is not None:
                        c = children[0].inspect()
                        require(c.parent_pid == b.pid and c.start_ticks == child.start_ticks)
                        require(
                            all(
                                getattr(c, k) == getattr(b, k)
                                for k in (
                                    "boot_id",
                                    "cgroup",
                                    "executable_sha256",
                                    "uid",
                                    "gid",
                                    "namespaces",
                                )
                            )
                        )
                        argv = bounded_read(f"/proc/{c.pid}/cmdline").split(b"\0")
                        require(
                            len(argv) == 7
                            and argv[1:5] == [b"-I", b"-B", b"-c", IMAGE_BOOTSTRAP.encode()]
                            and argv[5].isdigit()
                            and argv[6] == b""
                        )
                    require(retirement._body(journal.header, remote.view(), raw_ready) == marker)
                    require(unit_properties(holder) == unit)
                    require(not any(path.is_dir() for path in cgroup.iterdir()))
                    require(
                        set(bounded_read(cgroup / "cgroup.procs").split())
                        == {str(pid).encode() for pid in pids}
                    )
                    for handle in handles:
                        handle.inspect()
                    current()
                    fence._put(journal, parent, INTENT, intent(holder, marker))
                    # The pinned process objects prevent PID reuse from redirecting the signals.
                    current()
                    for handle in reversed(handles):
                        with suppress(ProcessLookupError):
                            signal.pidfd_send_signal(handle.fd, signal.SIGTERM)
                return {"profile": closure.SYSTEMD_EXIT_PROFILE, "stop_requested": True}
