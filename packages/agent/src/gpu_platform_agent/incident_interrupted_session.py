"""Retire the exact original installer before an unanswered bootstrap can be readmitted."""

import fcntl
import hashlib
import os
import select
import signal
import socket
import stat
import time
from contextlib import ExitStack, suppress
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_host_only_closure as host_history
from gpu_platform_evidence import incident_pre_native_closure as closure
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape, uuid

from gpu_platform_agent import incident_host_session_stop as retained
from gpu_platform_agent import incident_s1_write_fence as fence
from gpu_platform_agent import incident_systemd_session as session
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent import runtime_native_fd_keeper as keeper_protocol
from gpu_platform_agent.oci_deadline import bounded_read, start_ticks
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_daemon_process import diagnostic_leaf
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_gpu_host_runtime import _configured
from gpu_platform_agent.runtime_kubelet_images import _BOOTSTRAP as IMAGE_BOOTSTRAP
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin, executable_sha256, opened

INTENT = "incident-interrupted-dispatch.json"
ARCHIVE = "incident-interrupted-s1.sqlite"
HANDLES = "incident-interrupted-handles.json"
EXIT = "incident-interrupted-exit.json"


def host_view(boot, *paths):
    require(os.getresuid() == os.getresgid() == (0, 0, 0))
    require(bounded_read("/proc/sys/kernel/random/boot_id").decode().strip() == boot)
    for namespace in ("pid", "user"):
        require(os.path.samefile(f"/proc/self/ns/{namespace}", f"/proc/1/ns/{namespace}"))
    for path in paths:
        require(os.path.samefile(path, "/proc/1/root" + str(path)))


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def original_state(journal, ready, parent, expected_head):
    boot = journal.header["boot_id"]
    host_view(boot, journal.directory, "/sys/fs/cgroup", route.HOST)
    root = ready["originals"]["native_root"]["path"]
    host_view(boot, root)
    session.route_inactive(
        ready,
        dict(
            native_attempt_id=journal.header["attempt_id"],
            boot_id=boot,
            node_uid=journal.header["node_uid"],
            cluster_uid=journal.header["cluster_uid"],
        ),
    )
    session.empty_native_root(ready)
    raw, pin = route.read_at(parent, "s1-install.sqlite")
    header, events = closure.read_store(raw, host_history=expected_head != ZERO)
    require(header == journal.header)
    if expected_head == ZERO:
        return raw, pin, None
    group, creator = host_history.unanswered_daemon(events, header, expected_head)
    prefix = Path(header["host_bootstrap"]["daemon"]["prefix"])
    require(prefix == journal.directory.parents[3])
    with opened(str(prefix), directory=True) as prefix_fd:
        DirectoryPin(**header["host_bootstrap"]["daemon"]["prefix_pin"]).matches(prefix_fd)
    with CgroupHandle(group["cgroup"], CgroupIdentity(**group["cgroup_identity"])) as anchor:
        require(asdict(anchor.inspect()) == group["cgroup_identity"])
        cgroup = Path("/sys/fs/cgroup" + group["cgroup"])
        state = session.read_unit(
            group["unit"], ("Id", "InvocationID", "ActiveState", "ControlGroup")
        )
        require(
            state["InvocationID"] == group["invocation"]
            and state["ControlGroup"] == group["cgroup"]
            and state["ActiveState"] == "active"
        )
        require(b"populated 0" in bounded_read(cgroup / "cgroup.events").splitlines())
        require(absent(Path("/sys/fs/cgroup" + creator["cgroup"])))
        require(absent(prefix / diagnostic_leaf(identity(creator["controller"]))))
        require(absent(prefix / "state/containerd.sock"))
        require(session.read_unit(group["unit"], tuple(state)) == state)
        require(asdict(anchor.inspect()) == group["cgroup_identity"])
    return (
        raw,
        pin,
        dict(
            parent_sha256=digest(group),
            creator_sha256=digest(creator),
            parent_empty=True,
            creator_absent=True,
            daemon_log_absent=True,
            daemon_socket_absent=True,
        ),
    )


def inspect_member(pid, cgroup, boot):
    # /proc/PID/cgroup may be relative to the Job's cgroup namespace. Read
    # membership from the pinned host cgroup's cgroup.procs at each check.
    proc = Path("/proc") / str(pid)
    raw = bounded_read(proc / "stat")
    fields = raw.rpartition(b") ")[2].split()
    require(fields[0] not in {b"Z", b"X", b"x"})
    status = dict(row.split(b":", 1) for row in bounded_read(proc / "status").splitlines())
    require(status[b"Tgid"].split() == [str(pid).encode()])
    require(status[b"Uid"].split() == status[b"Gid"].split() == [b"0"] * 4)
    namespaces = tuple(
        (info.st_dev, info.st_ino)
        for info in ((proc / "ns" / name).stat() for name in ("mnt", "pid", "user"))
    )
    fd = os.open(proc / "exe", os.O_RDONLY | os.O_CLOEXEC)
    try:
        binary = executable_sha256(fd, 128 * 1024**2)
    finally:
        os.close(fd)
    ticks = start_ticks(raw, pid)
    require(start_ticks(bounded_read(proc / "stat"), pid) == ticks)
    return ShimIdentity(pid, int(fields[1]), ticks, boot, 0, 0, binary, cgroup, namespaces)


def inspect_empty_keeper(path, receipt, expected):
    parent = DirectoryPin(**receipt["parent"])
    require(path == Path(receipt["path"] + ".json"))
    listener = Path(receipt["path"])
    require(listener.parent == path.parent)
    with opened(str(path.parent), directory=True) as fd:
        parent.matches(fd)
        initial = route.read_at(fd, path.name)
        require(closure.document(initial[0]) == receipt)
        address = os.stat(listener.name, dir_fd=fd, follow_symlinks=False)
        require(keeper_protocol._socket_pin(address) == receipt["socket"])
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel:
            channel.settimeout(5)
            channel.connect(str(listener))
            require(keeper_protocol.peer(channel) == (expected.pid, 0, 0))
            with keeper_protocol.socket_peer_handle(channel) as peer_fd:
                pinned = retained.OriginalEvidenceWorker(expected, peer_fd)
                pinned.inspect()
                query = dict(
                    profile=keeper_protocol.PROFILE, nonce=str(uuid4()), operation="inspect"
                )
                keeper_protocol.send(channel, query, keeper_protocol.LIMIT)
                with keeper_protocol.receive(channel, keeper_protocol.LIMIT) as (result, received):
                    require(not received and type(result) is dict)
                    keeper_protocol.inspect_result_valid(query, result)
                    require(not result["retained"] and not result["original_owner_exited"])
                pinned.inspect()
        require(route.read_at(fd, path.name) == initial)
        require(keeper_protocol._socket_pin(listener.lstat()) == receipt["socket"])
        parent.matches(fd)


def open_processes(ready, holder, stack):
    worker = identity(ready["originals"]["actor"])
    wrapper = inspect_member(holder.wrapper_pid, holder.cgroup, worker.boot_id)
    require(worker.parent_pid == wrapper.pid and wrapper.parent_pid == 1)
    require(wrapper.start_ticks == holder.wrapper_start_ticks)
    require(worker.pid == holder.worker_pid and worker.start_ticks == holder.worker_start_ticks)
    require(wrapper.cgroup == worker.cgroup == holder.cgroup)
    require(
        wrapper.boot_id == worker.boot_id
        and wrapper.uid == wrapper.gid == worker.uid == worker.gid == 0
    )
    unit = session.unit_properties(holder)
    require(
        unit["ActiveState"] == "active"
        and unit["MainPID"] == str(wrapper.pid)
        and unit["InvocationID"] == holder.invocation_id
        and unit["ControlGroup"] == holder.cgroup
        and unit["FragmentPath"] == "/etc/systemd/system/gpu-platform-runtime@.service"
        and not unit["DropInPaths"]
    )
    keeper = Path(ready["originals"]["planned_native_keeper_receipt_path"])
    require(
        keeper.is_relative_to(Path(ready["originals"]["prepared_template"]["prefix"]) / "state")
    )
    child = holder.prepared_image_child
    if child is None:
        with opened(str(keeper.parent), directory=True) as directory:
            receipt = closure.document(route.read_at(directory, keeper.name)[0])
        keeper_protocol.receipt_valid(receipt)
        subordinate = identity(receipt["server"])
        inspect_empty_keeper(keeper, receipt, subordinate)
    else:
        require(absent(keeper))
        subordinate = inspect_member(child.pid, holder.cgroup, worker.boot_id)
        require(subordinate.start_ticks == child.start_ticks)
        argv = bounded_read(f"/proc/{child.pid}/cmdline").split(b"\0")
        require(
            len(argv) == 7
            and argv[1:5] == [b"-I", b"-B", b"-c", IMAGE_BOOTSTRAP.encode()]
            and argv[5].isdigit()
            and argv[6] == b""
        )
    require(subordinate.parent_pid == worker.pid and subordinate.cgroup == holder.cgroup)
    require(subordinate.boot_id == worker.boot_id and subordinate.uid == subordinate.gid == 0)
    cgroup = Path("/sys/fs/cgroup" + holder.cgroup)
    host_view(worker.boot_id, cgroup)
    with opened(str(cgroup), directory=True) as group_fd:
        group_pin = CgroupIdentity.read(group_fd)
    group_handle = stack.enter_context(CgroupHandle(holder.cgroup, group_pin))
    require(not any(entry.is_dir() for entry in cgroup.iterdir()))
    handles = []
    for item in (wrapper, worker, subordinate):
        fd = os.pidfd_open(item.pid)
        stack.callback(os.close, fd)
        handles.append(retained.OriginalEvidenceWorker(item, fd))

    def current():
        require(group_handle.inspect() == group_pin)
        require(session.unit_properties(holder) == unit)
        require(
            set(bounded_read(cgroup / "cgroup.procs").split())
            == {str(process.pid).encode() for process in (wrapper, worker, subordinate)}
        )
        for handle in handles:
            original = handle.inspect()
            require(inspect_member(original.pid, holder.cgroup, worker.boot_id) == original)
            handle.inspect()
        if child is None:
            inspect_empty_keeper(keeper, receipt, subordinate)

    current()
    return handles, current


def wait_exits(handles):
    poll = select.poll()
    pending = {handle.fd for handle in handles}
    for fd in pending:
        poll.register(fd, select.POLLIN)
    deadline = time.monotonic() + 8
    while pending and (remaining := deadline - time.monotonic()) > 0:
        for fd, event in poll.poll(max(1, int(remaining * 1000))):
            if event & select.POLLIN:
                pending.remove(fd)
                poll.unregister(fd)
    return not pending


def verify_reference(journal, raw_ready, binding, reference):
    ready = closure.document(raw_ready)
    holder = closure.original_systemd_holder(reference, ready)
    with opened(str(journal.directory), directory=True) as parent:
        DirectoryPin(**ready["originals"]["bootstrap_journal"]["directory_pin"]).matches(parent)
        proof = fence._stored(parent, EXIT)
        require(proof is not None and proof["profile"] == closure.INTERRUPTION_PROFILE)
        dispatch = fence._stored(parent, INTENT)
        require(proof["dispatch"] == dispatch)
        require(digest(proof) == reference["interruption_sha256"])
        require(
            dispatch["incident_id"] == binding["incident_id"]
            and dispatch["holder"] == reference["original_holder"]
            and dispatch["native_attempt_id"] == journal.header["attempt_id"]
        )
        require(proof["systemd_exit"] == closure.systemd_exit_document(holder, binding["boot_id"]))
        raw, pin, cut = original_state(journal, ready, parent, reference["S1_head"])
        require(cut == dispatch["host_cut"])
        archive, _ = route.read_at(parent, ARCHIVE)
        handles_raw, _ = route.read_at(parent, HANDLES)
        files = closure.document(handles_raw)
        require(handles_raw == canonical(files) + b"\n")
        require(
            archive == raw and hashlib.sha256(raw).hexdigest() == reference["S1_metadata_sha256"]
        )
        require(
            files["original_file"] == pin and digest(files) == dispatch["handle_inventory_sha256"]
        )
        require(retained.inactive_session(holder, dispatch, evidence_only=True))
        for process in files["processes"]:
            require(not session.original_alive(process["pid"], process["start_ticks"]))
        return proof


def finish(raw_ready, value):
    shape(value, "incident_id S1_head S1_metadata_sha256 holder mode prepared_sha256")
    uuid(value["incident_id"])
    sha(value["S1_head"])
    sha(value["S1_metadata_sha256"])
    require(value["mode"] in {"check", "apply", "verify"})
    ready = closure.document(raw_ready)
    holder = closure.original_systemd_holder(
        dict(original_holder=value["holder"], boot_id=ready["originals"]["actor"]["boot_id"]), ready
    )
    journal, *_ = _configured(ready["originals"]["startup"], readonly=True)
    with ExitStack() as stack:
        stack.callback(journal.close)
        retained.retained_bootstrap(ready, journal)
        parent = stack.enter_context(opened(str(journal.directory), directory=True))
        DirectoryPin(**ready["originals"]["bootstrap_journal"]["directory_pin"]).matches(parent)
        fcntl.flock(parent, fcntl.LOCK_EX | fcntl.LOCK_NB)
        raw, pin, cut = original_state(journal, ready, parent, value["S1_head"])
        require(hashlib.sha256(raw).hexdigest() == value["S1_metadata_sha256"])
        dispatch = dict(
            incident_id=value["incident_id"],
            **{key: journal.header[key] for key in ("cluster_uid", "node_uid", "boot_id")},
            native_attempt_id=journal.header["attempt_id"],
            S1_head=value["S1_head"],
            S1_metadata_sha256=value["S1_metadata_sha256"],
            bootstrap_ready_sha256=hashlib.sha256(raw_ready).hexdigest(),
            holder=holder.model_dump(mode="json"),
            host_cut=cut,
        )
        if value["mode"] == "verify":
            proof = fence._stored(parent, EXIT)
            require(proof is not None and digest(proof["dispatch"]) == value["prepared_sha256"])
            reference = dict(
                original_holder=dispatch["holder"],
                interruption_sha256=digest(proof),
                S1_head=dispatch["S1_head"],
                S1_metadata_sha256=dispatch["S1_metadata_sha256"],
                boot_id=dispatch["boot_id"],
            )
            verify_reference(journal, raw_ready, dispatch, reference)
            return proof
        require(fence._stored(parent, INTENT) is None and fence._stored(parent, EXIT) is None)
        handles, current = open_processes(ready, holder, stack)
        session.verify_retained_socket_origin(
            holder, dict(dispatch, original_directory=str(journal.directory))
        )
        files = dict(
            original_file=pin,
            processes=[asdict(handle.inspect()) for handle in handles],
            worker_fds=retained.handle_inventory(handles[1]),
        )
        # Only this bootstrap supports a stopped installer without native ownership.
        # Character FDs are typically /dev/null, but no GPU device is allowed.
        for item in files["worker_fds"]:
            if stat.S_ISCHR(item["mode"]):
                require(item["special_device"] == os.makedev(1, 3))
            require(not stat.S_ISBLK(item["mode"]))
        dispatch["handle_inventory_sha256"] = digest(files)
        prepared = digest(dispatch)
        if value["mode"] == "check":
            return dict(prepared_sha256=prepared, original_session_verified=True)
        require(value["prepared_sha256"] == prepared)
        route.record(parent, HANDLES, files)
        if not route.exists(parent, ARCHIVE):
            route.save_at(parent, ARCHIVE, raw)
        require(route.read_at(parent, ARCHIVE)[0] == raw)
        require(original_state(journal, ready, parent, value["S1_head"]) == (raw, pin, cut))
        require(retained.handle_inventory(handles[1]) == files["worker_fds"])
        current()
        fence._put(journal, parent, INTENT, dispatch)
        # The retained worker explicitly masks SIGTERM. Leave the original
        # wrapper alive to reap it and record the actual status.
        current()
        with suppress(ProcessLookupError):
            signal.pidfd_send_signal(handles[2].fd, signal.SIGTERM)
        signal.pidfd_send_signal(handles[1].fd, signal.SIGKILL)
        require(wait_exits(handles))
        require(retained.inactive_session(holder, dispatch, evidence_only=True))
        require(original_state(journal, ready, parent, value["S1_head"]) == (raw, pin, cut))
        proof = dict(
            profile=closure.INTERRUPTION_PROFILE,
            dispatch=dispatch,
            systemd_exit=closure.systemd_exit_document(holder, dispatch["boot_id"]),
        )
        fence._put(journal, parent, EXIT, proof)
        return proof
