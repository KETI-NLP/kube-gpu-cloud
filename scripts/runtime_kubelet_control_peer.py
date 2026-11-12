"""Fixed GPU-free RKE2 kubelet-only diagnostic peer, embedded in retained SSH.

Not a native installer, route activation, process owner adoption or authority.
Only exact declared root kubelet may receive one pidfd SIGTERM. No service,
containerd, agent, GPU, configuration, DB or accounting operation is offered.
"""

import hashlib
import json
import os
import select
import signal
import stat
import sys
import time
from pathlib import Path

PROFILE = "gpu-platform-kubelet-control-probe/v1"
CGROUP = "0::/system.slice/rke2-agent.service"
AUTHORITY = dict(GPU_invoked=False, physical_return_verified=False, settlement_authorized=False)


def require(value):
    if not value:
        raise ValueError("KubeletControlProbeRejected")


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def pairs(items):
    value = {}
    for key, item in items:
        require(key not in value)
        value[key] = item
    return value


def receive():
    raw = sys.stdin.buffer.readline(16385)
    require(0 < len(raw) <= 16384 and raw.endswith(b"\n"))
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda _: require(False))


def identity(pid, *, with_digest=True):
    require(type(pid) is int and pid > 1)
    root = Path("/proc") / str(pid)
    before = (root / "stat").read_text().rsplit(") ", 1)[1].split()
    status = (root / "status").read_text().splitlines()
    uids = next(row.split()[1:] for row in status if row.startswith("Uid:"))
    require(uids == ["0"] * 4)
    executable = root / "exe"
    with executable.open("rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
        digest = hashlib.file_digest(stream, "sha256").hexdigest() if with_digest else None
        after = os.fstat(stream.fileno())
        require(
            all(
                getattr(after, k) == getattr(info, k)
                for k in (
                    "st_dev",
                    "st_ino",
                    "st_mode",
                    "st_uid",
                    "st_size",
                    "st_mtime_ns",
                    "st_ctime_ns",
                )
            )
        )
    value = dict(
        pid=pid,
        parent_pid=int(before[1]),
        start_ticks=int(before[19]),
        comm=(root / "comm").read_text().strip(),
        cgroup=(root / "cgroup").read_text().strip(),
        executable_sha256=digest,
        executable_device=info.st_dev,
        executable_inode=info.st_ino,
        executable_size=info.st_size,
        executable_mtime_ns=info.st_mtime_ns,
        executable_ctime_ns=info.st_ctime_ns,
    )
    require((root / "stat").read_text().rsplit(") ", 1)[1].split()[19] == before[19])
    return value


class Held:
    """Fresh diagnostic pidfds; never used as historical GPU-owner custody."""

    def __init__(self, pid, start, comm, parent):
        self.fd = os.pidfd_open(pid)
        try:
            self.value = identity(pid)
            require(
                self.value["start_ticks"] == start
                and self.value["comm"] == comm
                and self.value["parent_pid"] == parent
                and self.value["cgroup"] == CGROUP
            )
            self.pin = os.fstat(self.fd)
            self.current()
        except BaseException:
            os.close(self.fd)
            raise

    def current(self):
        require(os.fstat(self.fd) == self.pin and not self.exited())
        current = identity(self.value["pid"], with_digest=False)
        require(current == dict(self.value, executable_sha256=None))
        # pidfd fdinfo independently binds the still-held descriptor to PID.
        rows = Path("/proc/self/fdinfo") / str(self.fd)
        require("Pid:\t" + str(self.value["pid"]) in rows.read_text().splitlines())

    def exited(self):
        return bool(select.select([self.fd], [], [], 0)[0])

    def close(self):
        os.close(self.fd)


def validate(value):
    require(type(value) is dict and set(value) == {"boot_id", "agent", "containerd", "kubelet"})
    require(value["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip())
    for name in ("agent", "containerd", "kubelet"):
        item = value[name]
        require(type(item) is dict and set(item) == {"pid", "start_ticks"})
        require(all(type(n) is int and n > 0 for n in item.values()))
    require(len({value[n]["pid"] for n in ("agent", "containerd", "kubelet")}) == 3)


def persist_intent(directory, value):
    """Exclusive intent synced before the one signal; never reopened or resumed."""
    directory = Path(directory)
    info = directory.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid())
    require(stat.S_IMODE(info.st_mode) == 0o700 and directory.resolve() == directory)
    fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        require(os.fstat(fd) == info)
        out = os.open(
            "kubelet-control-intent.json",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=fd,
        )
        try:
            raw = encoded(value) + b"\n"
            require(os.write(out, raw) == len(raw))
            os.fsync(out)
        finally:
            os.close(out)
        os.fsync(fd)
        linked = directory.lstat()
        require(
            (linked.st_dev, linked.st_ino, linked.st_mode)
            == (info.st_dev, info.st_ino, info.st_mode)
        )
    finally:
        os.close(fd)


def replacement(old, agent_pid):
    matches = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdecimal() or int(entry.name) == old["pid"]:
            continue
        try:
            if (entry / "comm").read_text().strip() != "kubelet":
                continue
            value = identity(int(entry.name))
        except (OSError, ValueError, StopIteration):
            continue
        if value["parent_pid"] == agent_pid and value["cgroup"] == CGROUP:
            require(
                all(
                    value[k] == old[k]
                    for k in ("executable_sha256", "executable_device", "executable_inode")
                )
            )
            matches.append(value)
    require(len(matches) <= 1)
    return matches[0] if matches else None


def restart_once(directory, token, agent, containerd, kubelet, *, seconds=45):
    agent.current()
    containerd.current()
    kubelet.current()
    persist_intent(
        directory,
        dict(
            profile=PROFILE, held_sha256=token, signal="SIGTERM", automatic_retry=False, **AUTHORITY
        ),
    )
    agent.current()
    containerd.current()
    kubelet.current()
    signal.pidfd_send_signal(kubelet.fd, signal.SIGTERM)
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        agent.current()
        containerd.current()
        if kubelet.exited():
            value = replacement(kubelet.value, agent.value["pid"])
            if value is not None:
                with_handle = Held(
                    value["pid"], value["start_ticks"], "kubelet", agent.value["pid"]
                )
                try:
                    with_handle.current()
                    agent.current()
                    containerd.current()
                    return dict(
                        state="ReplacementObserved", replacement=value, old_pidfd_exited=True
                    )
                finally:
                    with_handle.close()
        time.sleep(0.2)
    return dict(state="RestartUncertain", replacement=None, old_pidfd_exited=kubelet.exited())


def emit(value):
    sys.stdout.buffer.write(
        encoded(dict(profile=PROFILE, peer_pid=os.getpid(), **AUTHORITY, **value)) + b"\n"
    )
    sys.stdout.buffer.flush()


def main(directory):
    require(os.getuid() == os.geteuid() == 0)
    value = receive()
    validate(value)
    held = []
    try:
        for name, comm, parent in (
            ("agent", "rke2", 1),
            ("containerd", "containerd", value["agent"]["pid"]),
            ("kubelet", "kubelet", value["agent"]["pid"]),
        ):
            held.append(Held(value[name]["pid"], value[name]["start_ticks"], comm, parent))
        record = dict(boot_id=value["boot_id"], identities=[h.value for h in held])
        token = hashlib.sha256(encoded(record)).hexdigest()
        emit(dict(state="Held", held_sha256=token, **record))
        request = receive()
        require(type(request) is dict and set(request) == {"operation", "held_sha256"})
        require(
            request["held_sha256"] == token and request["operation"] in {"close", "restart-once"}
        )
        for item in held:
            item.current()
        if request["operation"] == "restart-once":
            Path(directory).mkdir(mode=0o700)  # Separate sibling; retained stream schema unchanged.
            parent = os.open(Path(directory).parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
            result = restart_once(directory, token, *held)
        else:
            result = dict(state="ClosedWithoutRestart")
        emit(dict(held_sha256=token, **result))
    finally:
        for item in reversed(held):
            item.close()
