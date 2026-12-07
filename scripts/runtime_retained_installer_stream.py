"""Original child stream custody; durable replies BEFORE delivery, never replay.

Importable/embeddable stdlib-only host wrapper. No listener, process discovery,
restart, signals, command adoption, credentials in journals or GPU authority.
An uncertain store/send retains the original child for explicit recovery.
"""

import hashlib
import json
import os
import select
import signal
import stat
import subprocess
import sys
import threading
from pathlib import Path

MAX_REPLY = 2 * 1024**2
MAX_RECORDS = 4096
MAX_TOTAL = 64 * 1024**2
STREAM_PROFILE = "gpu-platform-retained-installer-stream/v1"


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def require(value):
    if not value:
        raise ValueError("RetainedInstallerStreamRejected")


def pin(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path and ".." not in path.parts)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid())
    require(stat.S_IMODE(info.st_mode) == 0o700)
    return info.st_dev, info.st_ino, info.st_uid, info.st_mode


class ReplyStore:
    """Exclusive append-only files; no read-as-permission or repair interface."""

    def __init__(self, directory):
        self.directory = Path(directory)
        parent = pin(self.directory.parent)
        os.mkdir(self.directory, 0o700)  # Existing/partial session is consumed forever.
        require(pin(self.directory.parent) == parent)
        self.identity = pin(self.directory)
        self.pid = os.getpid()
        self.lock = threading.RLock()
        self.index = self.total = 0
        self.reply_hashes = []
        self.claimed = False
        self.stream_intent_sha256 = None
        self.poisoned = False
        self.fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self._sync()
        fd = os.open(self.directory.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _sync(self):
        info = os.fstat(self.fd)
        require((info.st_dev, info.st_ino, info.st_uid, info.st_mode) == self.identity)
        os.fsync(self.fd)

    def close(self):
        os.close(self.fd)

    def current(self):
        require(os.getpid() == self.pid and not self.poisoned)
        require(pin(self.directory) == self.identity)
        info = os.fstat(self.fd)
        require((info.st_dev, info.st_ino, info.st_uid, info.st_mode) == self.identity)

    def put(self, name, raw):
        with self.lock:
            self.current()
            require(type(name) is str and "/" not in name and name.endswith(".json"))
            require(type(raw) is bytes and 0 < len(raw) <= MAX_REPLY + 1)
            try:
                fd = os.open(
                    name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600,
                    dir_fd=self.fd,
                )
                try:
                    view = memoryview(raw)
                    while view:
                        count = os.write(fd, view)
                        require(count > 0)
                        view = view[count:]
                    os.fsync(fd)
                    written = os.fstat(fd)
                    require(
                        stat.S_ISREG(written.st_mode) and stat.S_IMODE(written.st_mode) == 0o600
                    )
                    require(
                        written.st_uid == os.geteuid()
                        and written.st_nlink == 1
                        and written.st_size == len(raw)
                    )
                finally:
                    os.close(fd)
                self._sync()
                self.current()
                linked = os.stat(name, dir_fd=self.fd, follow_symlinks=False)
                require(
                    all(
                        getattr(linked, key) == getattr(written, key)
                        for key in (
                            "st_dev",
                            "st_ino",
                            "st_uid",
                            "st_gid",
                            "st_mode",
                            "st_nlink",
                            "st_size",
                            "st_mtime_ns",
                            "st_ctime_ns",
                        )
                    )
                )
            except BaseException:
                self.poisoned = True
                raise  # Never repair/retry after partial write, fsync or name loss.

    def event(self, name, value):
        self.put(name, encoded(value))

    def claim(self, child):
        """Consumed BEFORE input forwarding, never a reconstructible process handle."""
        with self.lock:
            self.current()
            require(not self.claimed)
            self.claimed = True
            raw = encoded(
                dict(
                    profile=STREAM_PROFILE,
                    original_wrapper_pid=self.pid,
                    original_child_pid=child.pid,
                    directory_pin=list(self.identity),
                    automatic_retry=False,
                    physical_return_or_settlement_authority=False,
                )
            )
            self.put("stream-intent.json", raw)
            self.stream_intent_sha256 = hashlib.sha256(raw).hexdigest()

    def reply(self, raw):
        require(type(raw) is bytes and raw.endswith(b"\n") and len(raw) <= MAX_REPLY + 1)
        require(self.index < MAX_RECORDS and self.total + len(raw) <= MAX_TOTAL)
        self.index += 1
        self.total += len(raw)
        self.put(f"reply-{self.index:05d}.json", raw)
        self.reply_hashes.append(hashlib.sha256(raw).hexdigest())


def relay(child, incoming, outgoing, store, *, preparation_body_limit=None):
    """Same Popen/pipe, no reconnect/resend. Responses stay even after output loss.

    Input is NOT journaled: the two bootstrap lines may contain credentials.
    EOF closes only the original stdin, allowing its existing input-loss guard
    to retain unresolved custody. Never wait with a termination timeout.
    """
    require(
        type(child) is subprocess.Popen and child.stdin is not None and child.stdout is not None
    )
    require(not child.text_mode and child.poll() is None and type(store) is ReplyStore)
    store.claim(child)
    owner = os.getpid()
    failure = threading.Event()
    finished = threading.Event()
    input_done = threading.Event()
    input_errors = []
    try:
        input_fd = incoming.fileno()
    except (AttributeError, OSError):
        input_fd = None  # In-memory TEST input, never a remote socket fallback.
    buffered = b""
    os.set_blocking(child.stdin.fileno(), False)

    def line(maximum):
        nonlocal buffered
        if input_fd is None:
            return incoming.readline(maximum + 1)
        while b"\n" not in buffered:
            if finished.is_set() or failure.is_set():
                return b""
            require(len(buffered) <= maximum)
            if not select.select([input_fd], [], [], 0.1)[0]:
                continue
            raw = os.read(input_fd, min(65536, maximum + 1 - len(buffered)))
            if not raw:
                require(not buffered)  # Partial packet is never completed/retried.
                return b""
            buffered += raw
        raw, buffered = buffered.split(b"\n", 1)
        return raw + b"\n"

    def write_child(raw):
        require(os.getpid() == owner and not failure.is_set())
        store.current()
        view = memoryview(raw)
        while view:
            require(not failure.is_set() and not finished.is_set())
            if not select.select([], [child.stdin.fileno()], [], 0.1)[1]:
                continue
            try:
                count = os.write(child.stdin.fileno(), view)
            except BlockingIOError:
                continue
            require(count > 0)
            view = view[count:]

    def forward_body(size):
        # line() may already hold the body and part of the following command.
        nonlocal buffered
        while size:
            require(not failure.is_set() and not finished.is_set())
            limit = min(size, 65536)
            if buffered:
                chunk, buffered = buffered[:limit], buffered[limit:]
            elif input_fd is None:
                chunk = incoming.read(limit)
            else:
                if not select.select([input_fd], [], [], 0.1)[0]:
                    continue
                chunk = os.read(input_fd, limit)
            require(chunk)
            write_child(chunk)
            size -= len(chunk)

    def feed():
        try:
            lines = 0
            while not failure.is_set() and not finished.is_set():
                maximum = MAX_REPLY if lines < 2 else 32768
                raw = line(maximum)
                if not raw:
                    break
                require(len(raw) <= maximum and raw.endswith(b"\n"))
                size = 0
                if preparation_body_limit is not None and raw.startswith(b"bind-template "):
                    length = raw[len(b"bind-template ") : -1]
                    require(0 < len(length) <= 8 and length.isdigit() and length[0] != ord("0"))
                    size = int(length)
                    require(size <= preparation_body_limit)
                write_child(raw)
                if size:
                    forward_body(size)
                lines += 1
        except BaseException:
            input_errors.append("OriginalInputUncertain")
            failure.set()
        finally:
            child.stdin.close()  # Only the original descriptor, not a discovered process.
            input_done.set()

    thread = threading.Thread(target=feed, name="original-installer-input", daemon=True)
    thread.start()
    delivery_lost = False
    try:
        while True:
            raw = child.stdout.readline(MAX_REPLY + 2)
            if not raw:
                break
            store.reply(raw)  # fsync file + directory before ANY delivery of this reply.
            if not delivery_lost:
                try:
                    view = memoryview(raw)
                    while view:
                        count = outgoing.write(view)
                        require(type(count) is int and count > 0)
                        view = view[count:]
                    outgoing.flush()
                except (BrokenPipeError, ConnectionError, OSError):
                    delivery_lost = True
                    failure.set()  # No more new input forwarded after delivery ambiguity.
                    # Still drain the SAME child's output to durable original files.
        code = child.wait()
        finished.set()
        thread.join(timeout=2)
        require(not thread.is_alive())  # No buffered-reader daemon at interpreter exit.
        store.event(
            "terminal.json",
            dict(
                profile=STREAM_PROFILE,
                stream_intent_sha256=store.stream_intent_sha256,
                reply_inventory_sha256=hashlib.sha256(encoded(store.reply_hashes)).hexdigest(),
                original_child_exit_code=code,
                replies=store.index,
                response_bytes=store.total,
                delivery_lost=delivery_lost,
                input_closed=input_done.is_set(),
                input_uncertain=bool(input_errors),
                physical_return_or_settlement_authority=False,
            ),
        )
        return code
    except BaseException:
        failure.set()  # Store failure cannot leave a feeder accepting new effects.
        store.poisoned = True  # Even invalid/oversized replies consumed original stream bytes.
        raise  # Original child is never killed/restarted/adopted here.


def remote_main(config, launcher, *, authentication_token=None, preparation_body_limit=None):
    """Exact root host namespace over existing SSH, before private bootstrap."""
    require(set(config) == {"boot_id", "prefix", "manifest_sha256", "session", "stage"})
    require(os.geteuid() == os.getuid() == os.getgid() == 0)
    require(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == config["boot_id"])
    me, init = os.stat("/proc/self/ns/pid"), os.stat("/proc/1/ns/pid")
    require((me.st_dev, me.st_ino) == (init.st_dev, init.st_ino))
    require("kubepods" not in Path("/proc/self/cgroup").read_text())
    prefix = Path(config["prefix"])
    require(
        prefix.parent == Path("/var/lib/gpu-platform") and prefix.name.startswith("runtime-pilot-")
    )
    require(Path(sys.prefix) == prefix / "python")
    require(
        hashlib.sha256((prefix / "manifest.json").read_bytes()).hexdigest()
        == config["manifest_sha256"]
    )
    require(Path(config["session"]).parent == prefix / "state")
    require(Path(config["stage"]).parent == Path("/run"))
    require(Path(config["stage"]).name.startswith("gp-original-ssh-stage-"))
    if authentication_token is not None:
        require(
            type(authentication_token) is str
            and len(authentication_token) == 32
            and all(c in "0123456789abcdef" for c in authentication_token)
        )
        # Root/boot/host namespace/prefix/manifest checked BEFORE accepting
        # bootstrap input. No stdout credential or child/session exists yet.
        sys.stdout.buffer.write(("GP_SUDO_READY_" + authentication_token + "\n").encode())
        sys.stdout.buffer.flush()
    # Keep original response collection alive after SSH channel HUP. EOF is
    # handled by the existing frame lifetime, NOT a restart or GPU release.
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    store = ReplyStore(config["session"])
    store.event(
        "launch-intent.json",
        dict(
            boot_id=config["boot_id"],
            wrapper_pid=os.getpid(),
            automatic_retry=False,
            credentials_recorded=False,
            physical_authority=False,
        ),
    )
    os.mkdir(config["stage"], 0o700)  # Native frame verifies root TMPFS on this exact FD.
    error_fd = os.open(
        store.directory / "stderr.private.log", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
    )
    try:
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", launcher],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=error_fd,
            bufsize=0,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
        )
    finally:
        os.close(error_fd)
    store.event(
        "launched.json",
        dict(
            original_child_pid=child.pid,
            original_wrapper_pid=os.getpid(),
            automatic_retry=False,
            physical_authority=False,
        ),
    )
    return relay(
        child,
        sys.stdin.buffer,
        sys.stdout.buffer,
        store,
        preparation_body_limit=preparation_body_limit,
    )
