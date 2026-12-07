"""Retire one disconnected installer after a verified host-only parent stop.

This records kernel process exit. The incident reviewer must independently
qualify the original journal and devices before a reservation can be released.
"""

import base64
import fcntl
import hashlib
import json
import os
import re
import select
import signal
import stat
import sys
import time
from contextlib import ExitStack
from pathlib import Path

from gpu_platform_contracts.incident_custody import OriginalSystemdHolder
from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

from gpu_platform_agent import incident_native_retirement as retirement
from gpu_platform_agent import incident_s1_write_fence as fence
from gpu_platform_agent import incident_systemd_session as session
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.nri_s1_pilot_admission import _private_json
from gpu_platform_agent.oci_deadline import bounded_read, start_ticks
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_gpu_host_runtime import _configured
from gpu_platform_agent.runtime_native_fd_keeper import inspect_receipt, receipt_valid
from gpu_platform_agent.runtime_node_parent_stop import KEY, prerequisites
from gpu_platform_agent.scoped_runc import DirectoryPin, executable_sha256, opened
from gpu_platform_agent.strict_json import decode_json

INTENT = "incident-host-session-stop-intent.json"
RESULT = "incident-host-session-stop-result.json"
PROFILE = "incident-host-only-systemd-session-stop/v1"
REPLY = re.compile(r"reply-[0-9]{5}\.json")
PRESERVED_S1 = "incident-host-session-preserved-s1.sqlite"
PRESERVED_HANDLES = "incident-host-session-preserved-handles.json"
RETIRE_INTENT = "incident-host-session-retire-intent.json"
RETIRE_RESULT = "incident-host-session-retire-result.json"


def checked_history(journal, expected):
    state = journal.host_read()
    require(journal.read_only and state["node_bootstrap_only"] is True)
    require(state["event_head"] == expected)
    require(not state["unknown_request_outcome"])
    operations = state["operations"]
    prerequisites(operations, journal.header)
    require(KEY in operations)
    outcome = operations[KEY]
    require(outcome["response"]["result"] == "done")
    require(outcome["response"]["job"] == outcome["job"])
    return outcome


def retained_bootstrap(ready, journal):
    original = ready["originals"]
    kept = original["bootstrap_journal"]
    require(
        ready["event"] == "NativeExecutionBootstrapRetained" and ready["no_runtime_attempt"] is True
    )
    require(
        kept["directory"] == str(journal.directory)
        and kept["header_sha256"] == digest(journal.header)
    )
    require(kept["event_head"] == "0" * 64)
    path = journal.directory.parents[2] / (
        "service-control-" + journal.header["attempt_id"].replace("-", "")
    )
    return path


def completed_processes(handles):
    roles = {
        handle.fd: role
        for handle, role in zip(handles, ("wrapper", "worker", "keeper"), strict=True)
    }
    poller = select.poll()
    for fd in roles:
        poller.register(fd, select.POLLIN)
    deadline = time.monotonic() + 7
    exited = set()
    while roles and (remaining := deadline - time.monotonic()) > 0:
        for fd, mask in poller.poll(max(1, int(remaining * 1000))):
            if mask & select.POLLIN:
                exited.add(roles.pop(fd))
                poller.unregister(fd)
    return exited


def inactive_session(holder, marker, *, evidence_only=False):
    if evidence_only:
        require(os.getresuid() == os.getresgid() == (0, 0, 0))
        require(
            bounded_read("/proc/sys/kernel/random/boot_id").decode().strip() == marker["boot_id"]
        )
        require(os.path.samefile("/proc/self/ns/pid", "/proc/1/ns/pid"))
        require(os.path.samefile("/proc/self/ns/user", "/proc/1/ns/user"))
    else:
        session.on_current_boot(marker["boot_id"])
    unit = session.unit_properties(holder)
    if (
        unit["MainPID"] != "0"
        or unit["ActiveState"] not in {"inactive", "failed"}
        or unit["ControlGroup"] not in {"", holder.cgroup}
        or unit["InvocationID"] not in {"", "0" * 32, holder.invocation_id}
    ):
        return False
    try:
        cgroup = bounded_read("/sys/fs/cgroup" + holder.cgroup + "/cgroup.events")
    except FileNotFoundError:
        pass
    else:
        if b"populated 0" not in cgroup.splitlines():
            return False
    return session.unit_properties(holder) == unit


def handle_inventory(worker):
    """Record kernel metadata without opening a foreign handle or reading its contents."""
    original = worker.inspect()
    proc = Path("/proc") / str(original.pid)
    numbers = os.listdir(proc / "fd")
    require(
        len(numbers) <= 512 and all(number.isascii() and number.isdecimal() for number in numbers)
    )
    records = []
    for number in sorted(numbers, key=int):
        path = proc / "fd" / number
        link = os.readlink(path)
        info = path.stat()
        entry = dict(
            fd=int(number),
            device=info.st_dev,
            inode=info.st_ino,
            mode=info.st_mode,
            special_device=info.st_rdev,
            target_sha256=hashlib.sha256(os.fsencode(link)).hexdigest(),
        )
        if link == "anon_inode:[pidfd]":
            rows = bounded_read(proc / "fdinfo" / number).splitlines()
            pids = [row.split(b":", 1)[1].strip() for row in rows if row.startswith(b"Pid:")]
            require(len(pids) == 1)
            pid = int(pids[0])
            require(pid == -1 or pid > 0)
            ticks = start_ticks(bounded_read(f"/proc/{pid}/stat"), pid) if pid > 0 else None
            entry.update(kind="pidfd", target_pid=pid, target_start_ticks=ticks)
        elif link.startswith("/sys/fs/cgroup/"):
            require(stat.S_ISDIR(info.st_mode))
            entry.update(kind="cgroup", detached=link.endswith(" (deleted)"))
        else:
            entry.update(kind="descriptor")
        require(os.readlink(path) == link)
        records.append(entry)
    require(worker.inspect() == original)
    return records


def preserve_evidence(parent, worker, intent, current):
    require(fence._stored(parent, INTENT) == intent)
    current()
    original, original_pin = route.read_at(parent, "s1-install.sqlite")
    require(hashlib.sha256(original).hexdigest() == intent["S1_metadata_sha256"])
    handles = handle_inventory(worker)
    current()
    require(route.read_at(parent, "s1-install.sqlite") == (original, original_pin))
    require(handle_inventory(worker) == handles)
    if not route.exists(parent, PRESERVED_S1):
        route.save_at(parent, PRESERVED_S1, original)
    require(route.read_at(parent, PRESERVED_S1)[0] == original)
    evidence = dict(
        profile="incident-host-session-preserved-evidence/v1",
        intent_sha256=digest(intent),
        boot_id=intent["boot_id"],
        native_attempt_id=intent["native_attempt_id"],
        worker_sha256=worker.original.sha256,
        S1_head=intent["S1_head"],
        S1_sha256=intent["S1_metadata_sha256"],
        S1_bytes=len(original),
        original_file=original_pin,
        handles=handles,
        physical_release_verified=False,
        settlement_authorized=False,
    )
    route.record(parent, PRESERVED_HANDLES, evidence)
    return dict(
        profile=evidence["profile"],
        evidence_sha256=digest(evidence),
        S1_sha256=evidence["S1_sha256"],
        handle_count=len(handles),
        preserved=True,
        stop_dispatched=False,
        settlement_authorized=False,
    )


class OriginalEvidenceWorker:
    """Pin the original process from a host PID view, without entering namespaces."""

    def __init__(self, original, fd):
        self.original = original
        self.fd = fd
        self.proc = Path("/proc") / str(original.pid)

    def inspect(self):
        original = self.original
        require(
            bounded_read("/proc/sys/kernel/random/boot_id").decode().strip() == original.boot_id
        )
        poller = select.poll()
        poller.register(self.fd, select.POLLIN)
        require(poller.poll(0) == [])
        fdinfo = bounded_read(f"/proc/self/fdinfo/{self.fd}").splitlines()
        require(
            [row[4:].strip() for row in fdinfo if row.startswith(b"Pid:")]
            == [str(original.pid).encode()]
        )
        raw = bounded_read(self.proc / "stat")
        require(start_ticks(raw, original.pid) == original.start_ticks)
        require(int(raw.rpartition(b") ")[2].split()[1]) == original.parent_pid)
        for name, expected in zip(("mnt", "pid", "user"), original.namespaces, strict=True):
            ns = (self.proc / "ns" / name).stat()
            require((ns.st_dev, ns.st_ino) == expected)
        require(poller.poll(0) == [])
        return original


def preserve_session(raw_ready, raw_holder, incident_id, expected_head):
    uuid(incident_id)
    sha(expected_head)
    holder = OriginalSystemdHolder.model_validate(raw_holder)
    require(holder.prepared_image_child is None)
    ready = decode_json(raw_ready, "retained installer bootstrap")
    original = ready["originals"]
    worker = identity(original["actor"])
    require((worker.pid, worker.start_ticks) == (holder.worker_pid, holder.worker_start_ticks))
    require(worker.parent_pid == holder.wrapper_pid and worker.cgroup == holder.cgroup)
    require(worker.uid == worker.gid == 0)

    journal, *_ = _configured(original["startup"], readonly=True)
    with ExitStack() as stack:
        stack.callback(journal.close)
        retained_bootstrap(ready, journal)
        parent = stack.enter_context(opened(str(journal.directory), directory=True))
        directory_pin = DirectoryPin(**original["bootstrap_journal"]["directory_pin"])
        directory_pin.matches(parent)
        fcntl.flock(parent, fcntl.LOCK_EX | fcntl.LOCK_NB)
        intent = fence._stored(parent, INTENT)
        require(intent is not None)
        require(
            intent["profile"] == PROFILE
            and intent["incident_id"] == incident_id
            and intent["holder"] == holder.model_dump(mode="json")
            and intent["S1_head"] == expected_head
            and intent["bootstrap_sha256"] == hashlib.sha256(raw_ready).hexdigest()
            and intent["original_directory"] == str(journal.directory)
        )
        require(
            all(
                intent[key] == journal.header[key] for key in ("node_uid", "cluster_uid", "boot_id")
            )
        )
        require(intent["native_attempt_id"] == journal.header["attempt_id"])
        require(intent["boot_id"] == worker.boot_id)
        fd = os.pidfd_open(worker.pid)
        stack.callback(os.close, fd)
        pin = OriginalEvidenceWorker(worker, fd)
        pin.inspect()
        executable = os.open(pin.proc / "exe", os.O_RDONLY | os.O_CLOEXEC)
        try:
            require(executable_sha256(executable, 64 * 1024**2) == worker.executable_sha256)
        finally:
            os.close(executable)

        def current():
            pin.inspect()
            directory_pin.matches(parent)
            require(
                digest(checked_history(journal, expected_head)["response"])
                == intent["parent_job_sha256"]
            )
            require(fence._stored(parent, INTENT) == intent)

        return preserve_evidence(parent, pin, intent, current)


def checked_preservation(parent, worker, intent, expected):
    sha(expected)
    require(fence._stored(parent, INTENT) == intent)
    evidence = decode_json(route.read_at(parent, PRESERVED_HANDLES)[0], "retained handle proof")
    require(digest(evidence) == expected)
    require(
        evidence["intent_sha256"] == digest(intent)
        and evidence["worker_sha256"] == worker.original.sha256
        and evidence["S1_head"] == intent["S1_head"]
    )
    live, pin = route.read_at(parent, "s1-install.sqlite")
    require(pin == evidence["original_file"])
    require(live == route.read_at(parent, PRESERVED_S1)[0])
    require(hashlib.sha256(live).hexdigest() == intent["S1_metadata_sha256"])
    handles = handle_inventory(worker)
    require(handles == evidence["handles"])
    # A GPU or other device descriptor would require the native recovery path.
    require(not any(stat.S_ISCHR(row["mode"]) or stat.S_ISBLK(row["mode"]) for row in handles))
    return evidence


def verify_archived_exit(raw_ready, incident_id, expected_head, expected_evidence):
    uuid(incident_id)
    sha(expected_head)
    sha(expected_evidence)
    ready = decode_json(raw_ready, "retained installer bootstrap")
    original = ready["originals"]
    journal, *_ = _configured(original["startup"], readonly=True)
    with ExitStack() as stack:
        stack.callback(journal.close)
        retained_bootstrap(ready, journal)
        parent = stack.enter_context(opened(str(journal.directory), directory=True))
        DirectoryPin(**original["bootstrap_journal"]["directory_pin"]).matches(parent)
        boot = bounded_read("/proc/sys/kernel/random/boot_id").decode().strip()
        require(boot == journal.header["boot_id"])
        intent = fence._stored(parent, INTENT)
        require(
            intent and intent["incident_id"] == incident_id and intent["S1_head"] == expected_head
        )
        require(intent["bootstrap_sha256"] == hashlib.sha256(raw_ready).hexdigest())
        request = fence._stored(parent, RETIRE_INTENT)
        result = fence._stored(parent, RETIRE_RESULT)
        require(request and result and result["intent_sha256"] == digest(request))
        require(request["original_stop_sha256"] == digest(intent))
        require(request["preserved_evidence_sha256"] == expected_evidence)
        require(
            result["full_session_exit_verified"] is True
            and result["settlement_authorized"] is False
        )
        archived = decode_json(route.read_at(parent, PRESERVED_HANDLES)[0], "retained handle proof")
        require(digest(archived) == expected_evidence)
        require(archived["intent_sha256"] == digest(intent) and archived["boot_id"] == boot)
        raw_s1, file_pin = route.read_at(parent, "s1-install.sqlite")
        require(
            file_pin == archived["original_file"]
            and raw_s1 == route.read_at(parent, PRESERVED_S1)[0]
        )
        require(hashlib.sha256(raw_s1).hexdigest() == intent["S1_metadata_sha256"])
        require(
            digest(checked_history(journal, expected_head)["response"])
            == intent["parent_job_sha256"]
        )
        return dict(
            profile=PROFILE,
            S1_sha256=intent["S1_metadata_sha256"],
            preserved_evidence_sha256=expected_evidence,
            retirement_result_sha256=digest(result),
            full_session_exit_verified=True,
            physical_release_verified=False,
            settlement_authorized=False,
        )


def stop(raw_ready, raw_holder, incident_id, expected_head, *, apply=False, preserved_sha=None):
    uuid(incident_id)
    sha(expected_head)
    require(type(apply) is bool and (preserved_sha is None or type(preserved_sha) is str))
    require(type(raw_ready) is bytes and 0 < len(raw_ready) <= 65536)
    shape(
        raw_holder,
        "unit invocation_id wrapper_pid wrapper_start_ticks worker_pid worker_start_ticks prepared_image_child",
    )
    holder = OriginalSystemdHolder.model_validate(raw_holder)
    require(holder.prepared_image_child is None)
    ready = decode_json(raw_ready, "retained installer bootstrap")
    original = ready["originals"]
    worker = identity(original["actor"])
    require((worker.pid, worker.start_ticks) == (holder.worker_pid, holder.worker_start_ticks))
    require(worker.parent_pid == holder.wrapper_pid and worker.cgroup == holder.cgroup)

    journal, *_ = _configured(original["startup"], readonly=True)
    require(type(journal) is S1InstallJournal)
    with ExitStack() as stack:
        stack.callback(journal.close)
        path = retained_bootstrap(ready, journal)
        prefix = Path(original["prepared_template"]["prefix"])
        require(path.parent == prefix / "state")
        parent = stack.enter_context(opened(str(journal.directory), directory=True))
        DirectoryPin(**original["bootstrap_journal"]["directory_pin"]).matches(parent)
        fcntl.flock(parent, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stream = stack.enter_context(opened(str(path), directory=True))
        stream_pin = DirectoryPin.capture(str(path))
        require(stream_pin.owner == 0 and stream_pin.mode == 0o40700)
        replies = [name for name in os.listdir(stream) if REPLY.fullmatch(name)]
        require(0 < len(replies) <= 128)
        require(sum(route.read_at(stream, name)[0] == raw_ready for name in replies) == 1)
        require(not route.exists(stream, "terminal.json"))
        marker = dict(
            incident_id=incident_id,
            boot_id=journal.header["boot_id"],
            cluster_uid=journal.header["cluster_uid"],
            node_uid=journal.header["node_uid"],
            native_attempt_id=journal.header["attempt_id"],
            original_directory=str(journal.directory),
        )
        session.on_current_boot(marker["boot_id"])
        require(worker.boot_id == marker["boot_id"])
        parent_stop = checked_history(journal, expected_head)
        store = retirement._raw_s1(journal)
        unit = session.unit_properties(holder)
        require(
            unit["ActiveState"] == "active"
            and unit["MainPID"] == str(holder.wrapper_pid)
            and unit["InvocationID"] == holder.invocation_id
            and unit["ControlGroup"] == holder.cgroup
            and unit["FragmentPath"] == "/etc/systemd/system/gpu-platform-runtime@.service"
            and unit["DropInPaths"] == ""
            and unit["TriggeredBy"] in {"", "gpu-platform-runtime.socket"}
        )
        session.verify_retained_socket_origin(holder, marker)
        wrapper = ShimIdentity.inspect_kernel(holder.wrapper_pid)
        require(wrapper.start_ticks == holder.wrapper_start_ticks and wrapper.parent_pid == 1)
        require(wrapper.boot_id == worker.boot_id and wrapper.cgroup == worker.cgroup)
        require(wrapper.uid == wrapper.gid == worker.uid == worker.gid == 0)
        keeper_path = Path(original["planned_native_keeper_receipt_path"])
        require(keeper_path.is_relative_to(prefix / "state"))
        with opened(str(keeper_path.parent), directory=True) as keeper_directory:
            raw_keeper, _ = route.read_at(keeper_directory, keeper_path.name)
        keeper_receipt = decode_json(raw_keeper, "original empty keeper")
        receipt_valid(keeper_receipt)
        keeper = identity(keeper_receipt["server"])
        require(keeper.parent_pid == worker.pid and keeper.cgroup == worker.cgroup)
        require(keeper.boot_id == worker.boot_id and keeper.uid == keeper.gid == 0)
        handles = [
            stack.enter_context(KernelProcessHandle(process))
            for process in (wrapper, worker, keeper)
        ]
        cgroup = Path("/sys/fs/cgroup" + holder.cgroup)

        def current():
            session.on_current_boot(marker["boot_id"])
            session.route_inactive(ready, marker)
            session.empty_native_root(ready)
            require(session.unit_properties(holder) == unit)
            require(not any(entry.is_dir() for entry in cgroup.iterdir()))
            require(
                set(bounded_read(cgroup / "cgroup.procs").split())
                == {
                    str(wrapper.pid).encode(),
                    str(worker.pid).encode(),
                    str(keeper.pid).encode(),
                }
            )
            metadata = inspect_receipt(str(keeper_path))
            require(not metadata["retained"] and not metadata["original_owner_exited"])
            require(checked_history(journal, expected_head) == parent_stop)
            require(retirement._raw_s1(journal) == store)
            stream_pin.matches(stream)
            for handle in handles:
                handle.inspect()

        current()
        intent = dict(
            profile=PROFILE,
            **marker,
            S1_head=expected_head,
            S1_metadata_sha256=store[1],
            parent_job_sha256=digest(parent_stop["response"]),
            bootstrap_sha256=hashlib.sha256(raw_ready).hexdigest(),
            holder=holder.model_dump(mode="json"),
            keeper_sha256=digest(keeper_receipt),
            physical_release_verified=False,
            settlement_authorized=False,
        )
        if preserved_sha is None:
            require(fence._stored(parent, INTENT) is None and fence._stored(parent, RESULT) is None)
            intent_name, result_name, request = INTENT, RESULT, intent
            stop_signal = signal.SIGTERM
        else:
            checked_preservation(parent, handles[1], intent, preserved_sha)
            require(fence._stored(parent, RETIRE_INTENT) is None)
            require(fence._stored(parent, RETIRE_RESULT) is None)
            previous = fence._stored(parent, RESULT)
            require(previous is None or previous["original_worker_exited"] is False)
            intent_name, result_name = RETIRE_INTENT, RETIRE_RESULT
            request = dict(
                profile=PROFILE,
                original_stop_sha256=digest(intent),
                preserved_evidence_sha256=preserved_sha,
                worker_sha256=worker.sha256,
                signal="SIGKILL",
                physical_release_verified=False,
                settlement_authorized=False,
            )
            stop_signal = signal.SIGKILL
        if not apply:
            return dict(
                profile=PROFILE,
                original_session_verified=True,
                preserved_evidence_sha256=preserved_sha,
                stop_dispatched=False,
            )
        fence._put(journal, parent, intent_name, request)
        current()
        if preserved_sha is not None:
            checked_preservation(parent, handles[1], intent, preserved_sha)
        signal.pidfd_send_signal(handles[1].fd, stop_signal)
        # Preserve the wrapper so it can record the original subprocess status.
        exited = completed_processes(handles)
        full_exit = exited == {"wrapper", "worker", "keeper"} and inactive_session(holder, marker)
        result = dict(
            profile=PROFILE,
            intent_sha256=digest(request),
            original_worker_exited="worker" in exited,
            full_session_exit_verified=full_exit,
            physical_release_verified=False,
            settlement_authorized=False,
        )
        if preserved_sha is not None:
            require(
                preserved_sha
                == digest(
                    decode_json(
                        route.read_at(parent, PRESERVED_HANDLES)[0], "retained handle proof"
                    )
                )
            )
            require(retirement._raw_s1(journal) == store)
        fence._put(journal, parent, result_name, result)
        return result


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    actions = {"--check", "--stop", "--preserve", "--check-retirement", "--retire"}
    if len(argv) != 2 or argv[0] not in actions:
        print(
            "incident_host_session_stop: --check | --stop | --preserve | "
            "--check-retirement | --retire PRIVATE_FILE",
            file=sys.stderr,
        )
        return 2
    try:
        value = _private_json(argv[1], 131072, "host-only session stop")
        retiring = argv[0] in {"--check-retirement", "--retire"}
        shape(
            value,
            "incident_id S1_head bootstrap_base64 holder"
            + (" preserved_sha256" if retiring else ""),
        )
        if retiring:
            sha(value["preserved_sha256"])
        inputs = (
            base64.b64decode(value["bootstrap_base64"], validate=True),
            value["holder"],
            value["incident_id"],
            value["S1_head"],
        )
        result = (
            preserve_session(*inputs)
            if argv[0] == "--preserve"
            else stop(
                *inputs,
                apply=argv[0] in {"--stop", "--retire"},
                preserved_sha=value.get("preserved_sha256"),
            )
        )
        print(json.dumps(result))
        return 1 if result.get("full_session_exit_verified") is False else 0
    except (ValueError, OSError, RuntimeError, KeyError):
        print("IncidentHostSessionStopRejectedOrUncertain", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
