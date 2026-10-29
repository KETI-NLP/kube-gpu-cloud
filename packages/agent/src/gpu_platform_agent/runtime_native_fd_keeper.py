"""Pre-ACK original FD mirror in a separate process, never a GPU authority.

The original custodian validates S1/native state BEFORE sending the pair here.
The original private control channel can retire it. After owner loss the fixed
private socket also accepts explicit unissued-only metadata disposal from the
existing current Root Owned cleanup, NOT replacement FDs/ownership,
native operations, physical-return facts or accounting. Host loss is not solved.
"""

import ctypes
import os
import select
import signal
import socket
import stat
import subprocess
import sys
import threading
from contextlib import ExitStack
from dataclasses import asdict, replace
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import shape, uuid

from gpu_platform_agent.runtime_cri_peer import (
    KernelProcessHandle,
    ShimIdentity,
    socket_peer_handle,
)
from gpu_platform_agent.runtime_cri_transport import peer, receive, send
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_kubelet_route import read_at, save_at
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-native-fd-keeper/v1"
LIMIT = 32768
_uncertain_starts = []  # Same original bootstrap only; never a replacement helper.
_BOOTSTRAP = """import ctypes,os,sys
os.umask(0o077)
if ctypes.CDLL(None,use_errno=True).prctl(38,1,0,0,0)!=0: raise SystemExit(1)
from gpu_platform_agent.runtime_native_fd_keeper import serve
serve(int(sys.argv[1]))
"""


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalNativeKeeperRejected")


def _socket_pin(info):
    check(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid())
    check(info.st_nlink == 1 and not info.st_mode & 0o077)
    return [info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode]


def _ready(fd):
    poll = select.poll()
    poll.register(fd, select.POLLIN)
    events = poll.poll(0)
    check(
        not events
        or (
            len(events) == 1
            and events[0][0] == fd
            and events[0][1] & select.POLLIN
            and not events[0][1] & ~(select.POLLIN | select.POLLHUP)
        )
    )
    return bool(events)


def _answer(query, **result):
    return dict(
        profile=PROFILE,
        request_sha256=digest(query),
        metadata_only=True,
        physical_release_verified=False,
        settlement_authorized=False,
        allocation_authority_verified=False,
        independent_deadline_verified=False,
        accounting_eligible=False,
        native_invoked=False,
        **result,
    )


def _response_valid(actual, expected):
    check(actual == expected)
    for key, value in expected.items():
        if type(value) is bool:
            check(actual[key] is value)


def keeper_paths(publication_path):
    """Same private attempt directory, never derive identity from a live PID."""
    path_parts(publication_path)
    directory = publication_path.rsplit("/", 1)[0]
    listener = directory + "/e-" + digest(publication_path)[:16] + ".sock"
    check(len(listener.encode()) <= 107)
    return listener, listener + ".json"


def receipt_valid(value):
    """Pure metadata grammar, also usable by an off-host installer."""
    shape(value, "profile path parent socket server")
    check(value["profile"] == PROFILE)
    path_parts(value["path"])
    check(len(value["path"].encode()) <= 107)
    shape(value["parent"], "device inode owner mode")
    check(all(type(v) is int and v >= 0 for v in value["parent"].values()))
    check(value["parent"]["inode"] > 0 and stat.S_ISDIR(value["parent"]["mode"]))
    check(not value["parent"]["mode"] & 0o077)
    server = identity(value["server"])
    pin = value["socket"]
    check(type(pin) is list and len(pin) == 5 and all(type(v) is int and v >= 0 for v in pin))
    check(pin[1] > 0 and stat.S_ISSOCK(pin[4]) and not pin[4] & 0o077)
    check(pin[2] == value["parent"]["owner"] == server.uid and pin[3] == server.gid)


def _drop_capabilities():
    """Lower only this helper after original receipt validation, before ACK."""

    class Header(ctypes.Structure):
        _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

    class Data(ctypes.Structure):
        _fields_ = [
            ("effective", ctypes.c_uint32),
            ("permitted", ctypes.c_uint32),
            ("inheritable", ctypes.c_uint32),
        ]

    lib = ctypes.CDLL(None, use_errno=True)
    header, data = Header(0x20080522, 0), (Data * 2)()
    check(lib.prctl(47, 4, 0, 0, 0) == 0)  # Clear only own ambient set.
    check(lib.capset(ctypes.byref(header), data) == 0)
    from gpu_platform_agent.runtime_kubelet_frontend import envelope

    fields = envelope(os.getpid())
    check(fields[b"NoNewPrivs"] == 1)
    check(all(fields[k] == 0 for k in (b"CapEff", b"CapPrm", b"CapInh", b"CapAmb")))


class OriginalNativeFDKeeper:
    """Same original parent control; uncertainty never retries or drops copies."""

    def __init__(self, path):
        path_parts(path)
        check(len(path.encode()) <= 107)
        directory, leaf = path.rsplit("/", 1)
        with opened(directory, directory=True) as fd:
            self.parent = DirectoryPin.capture(directory)
            check(not os.fstat(fd).st_mode & 0o077)
            try:
                os.stat(leaf, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                check(False)  # Never unlink/adopt an old listener.
        self.pid, self.lock = os.getpid(), threading.RLock()
        self.path, self.channel, self.child = path, None, None
        self.raw_pidfd = self.child_pin = None
        self.retained = self.retired = self.retire_attempted = self.failed = self.closed = False
        self.record = self.receipt = self.store_pin = None
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.channel = left
        try:
            left.settimeout(5)
            self.child = subprocess.Popen(
                [sys.executable, "-I", "-B", "-c", _BOOTSTRAP, str(right.fileno())],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                pass_fds=(right.fileno(),),
                close_fds=True,
                env={"LANG": "C"},
            )
            right.close()
            self.raw_pidfd = os.pidfd_open(self.child.pid, 0)
            self.child_pin = self.child, self.raw_pidfd, file_identity(os.fstat(self.raw_pidfd))
            self.policy = self._policy()
            owner = ShimIdentity.inspect_kernel(self.pid)
            with KernelProcessHandle(owner) as held:
                query = dict(
                    profile=PROFILE,
                    nonce=str(uuid4()),
                    operation="initialize",
                    path=path,
                    parent=asdict(self.parent),
                    owner=asdict(owner),
                )
                result = self._rpc(query, (held.fd,))
            receipt = result["receipt"]
            receipt_valid(receipt)
            check(receipt["profile"] == PROFILE and receipt["path"] == path)
            check(receipt["parent"] == asdict(self.parent))
            check(identity(receipt["server"]) == ShimIdentity.inspect_kernel(self.child.pid))
            with opened(directory, directory=True) as fd:
                self.parent.matches(fd)
                check(
                    receipt["socket"]
                    == _socket_pin(os.stat(leaf, dir_fd=fd, follow_symlinks=False))
                )
            self.receipt = canonical(receipt)
            with opened(directory, directory=True) as fd:
                raw, self.store_pin = read_at(fd, leaf + ".json")
                check(raw == self.receipt)
            self.policy = self._policy()
            self._owned()
        except BaseException:
            # No native pair can have been sent during construction.
            right.close()
            left.close()
            try:
                if self.child is not None:
                    self.child.wait(timeout=10)
            except BaseException:
                _uncertain_starts.append(
                    self
                )  # Retain own unknown child/pidfd; no PID lookup/kill.
            else:
                if self.raw_pidfd is not None:
                    os.close(self.raw_pidfd)
            raise

    def _policy(self):
        return (
            self.pid,
            self.lock,
            self.path,
            self.parent,
            self.channel,
            self.child,
            self.child_pin,
            self.receipt,
            self.store_pin,
            None if self.channel is None else file_identity(os.fstat(self.channel.fileno())),
        )

    def _owned(self, *, live=True, paths=True):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        assert self.raw_pidfd is not None
        check(
            self.child_pin == (self.child, self.raw_pidfd, file_identity(os.fstat(self.raw_pidfd)))
        )
        if live:
            check(not _ready(self.raw_pidfd))
        if paths and self.receipt is not None:
            directory, leaf = self.path.rsplit("/", 1)
            receipt = decode_json(self.receipt, "original keeper receipt")
            with opened(directory, directory=True) as fd:
                self.parent.matches(fd)
                check(
                    _socket_pin(os.stat(leaf, dir_fd=fd, follow_symlinks=False))
                    == receipt["socket"]
                )
                check(read_at(fd, leaf + ".json") == (self.receipt, self.store_pin))

    def _rpc(self, query, fds=()):
        self._owned()
        check(not self.failed)
        try:
            send(self.channel, query, LIMIT, fds)
            with receive(self.channel, LIMIT) as (result, received):
                check(not received and type(result) is dict)
                payload = (
                    {"receipt": result.get("receipt")}
                    if query["operation"] == "initialize"
                    else (
                        {}
                        if query["operation"] == "close"
                        else {
                            "record_sha256": digest(query["record"])
                            if query["operation"] == "retain"
                            else query["record_sha256"]
                        }
                    )
                )
                _response_valid(result, _answer(query, accepted=True, **payload))
            self._owned(live=query["operation"] != "close")
            return result
        except BaseException:
            self.failed = True
            raise  # Unknown response retains both sides, never resend.

    def check_current(self, record):
        """Deny-only pre-effect check; original native/current gates still apply."""
        check(self.pid == os.getpid())
        with self.lock:
            check(self.retained and not self.retired and not self.retire_attempted)
            check(self.record == canonical(record))
            return self._rpc(
                dict(
                    profile=PROFILE,
                    nonce=str(uuid4()),
                    operation="check",
                    record_sha256=digest(record),
                )
            )

    def retain(self, record, fds):
        check(self.pid == os.getpid())  # Before inherited mutex.
        with self.lock:
            self._owned()
            check(not self.retained and len(fds) == 2)
            shape(record, "reference kernel")
            self.record = canonical(record)
            self.retained = True  # Before send; unknown ACK cannot permit disposal.
            query = dict(profile=PROFILE, nonce=str(uuid4()), operation="retain", record=record)
            result = self._rpc(query, fds)
            check(result.get("record_sha256") == digest(record))
            return result

    def retire(self, record):
        check(self.pid == os.getpid())
        with self.lock:
            self._owned()
            check(self.record == canonical(record))
            if self.retired:
                return  # Only the original known ACK; callers recheck existing authority.
            check(self.retained and not self.retire_attempted)
            self.retire_attempted = True
            query = dict(
                profile=PROFILE,
                nonce=str(uuid4()),
                operation="retire",
                record_sha256=digest(record),
            )
            result = self._rpc(query)
            check(result.get("record_sha256") == digest(record))
            self.retired = True

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            check(not self.retained or self.retired)
            self._owned(live=False, paths=False)  # Own close is not a new admission/path gate.
            assert (
                self.channel is not None and self.child is not None and self.raw_pidfd is not None
            )
            self.channel.close()
            self.child.wait(timeout=10)
            os.close(self.raw_pidfd)
            self.closed = True  # Own listener leaf remains as immutable attempt metadata.


def inspect_keeper(receipt):
    """Read-only exact original listener/server; never receive/adopt kernel FDs."""
    receipt_valid(receipt)
    directory, leaf = receipt["path"].rsplit("/", 1)
    parent = DirectoryPin(**receipt["parent"])
    with opened(directory, directory=True) as directory_fd:
        parent.matches(directory_fd)
        check(
            _socket_pin(os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False))
            == receipt["socket"]
        )
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel:
            channel.settimeout(5)
            channel.connect(receipt["path"])
            expected = identity(receipt["server"])
            check(peer(channel) == (expected.pid, expected.uid, expected.gid))
            actual = ShimIdentity.inspect_kernel(expected.pid)
            # Kernel reparenting after original frame death only, never a new
            # native actor. All other process/boot/start/executable/ns pins stay.
            check(actual == replace(expected, parent_pid=actual.parent_pid))
            with socket_peer_handle(channel) as raw:
                with KernelProcessHandle(actual, kernel_fd=raw) as held:
                    query = dict(profile=PROFILE, nonce=str(uuid4()), operation="inspect")
                    send(channel, query, LIMIT)
                    with receive(channel, LIMIT) as (result, fds):
                        check(not fds and type(result) is dict)
                        inspect_result_valid(query, result)
                        held.inspect()
                    parent.matches(directory_fd)
                    check(
                        _socket_pin(os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False))
                        == receipt["socket"]
                    )
                    return result


def inspect_result_valid(query, result):
    """Detached metadata only; no truthy integers or extra authority fields."""
    keys = "retained retired original_owner_exited original_anchor_exited record".split()
    payload = {key: result.get(key) for key in keys}
    _response_valid(result, _answer(query, accepted=True, **payload))
    check(result["accepted"] is result["metadata_only"] is True)
    for key in keys[:3]:
        check(type(payload[key]) is bool)
    for key in (
        "physical_release_verified",
        "settlement_authorized",
        "allocation_authority_verified",
        "independent_deadline_verified",
        "accounting_eligible",
        "native_invoked",
    ):
        check(result[key] is False)
    if not payload["retained"]:
        check(not payload["retired"] and payload["record"] is None)
    else:
        shape(payload["record"], "reference kernel")
    if not payload["retained"] or payload["retired"]:
        check(payload["original_anchor_exited"] is None)
    else:
        check(type(payload["original_anchor_exited"]) is bool)


def inspect_receipt(path):
    """Exact original immutable bootstrap receipt, read-only/no FD export."""
    path_parts(path)
    directory, leaf = path.rsplit("/", 1)
    with opened(directory, directory=True) as fd:
        parent = DirectoryPin.capture(directory)
        raw, pin = read_at(fd, leaf)
        receipt = decode_json(raw, "native keeper receipt")
        check(canonical(receipt) == raw)
        receipt_valid(receipt)
        check(receipt["parent"] == asdict(parent) and path == receipt["path"] + ".json")
        result = inspect_keeper(receipt)
        check(read_at(fd, leaf) == (raw, pin))
        parent.matches(fd)
        return result


def serve(control_fd):
    """Original control/metadata listener; no native effects or source calls."""
    from gpu_platform_agent.runtime_native_fd_custody import RetainedNativeHandles
    from gpu_platform_agent.runtime_orphan_retirement import Retirement
    from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity

    with ExitStack() as stack:
        control = stack.enter_context(socket.socket(fileno=control_fd))
        control.settimeout(5)
        with receive(control, LIMIT) as (query, fds):
            shape(query, "profile nonce operation path parent owner")
            uuid(query["nonce"])
            check(
                query["profile"] == PROFILE and query["operation"] == "initialize" and len(fds) == 1
            )
            owner = identity(query["owner"])
            check(peer(control) == (owner.pid, owner.uid, owner.gid))
            owner_handle = stack.enter_context(KernelProcessHandle(owner, kernel_fd=fds[0]))
        directory, leaf = query["path"].rsplit("/", 1)
        path_parts(query["path"])
        with opened(directory, directory=True) as fd:
            parent = DirectoryPin(**query["parent"])
            parent.matches(fd)
            check(not os.fstat(fd).st_mode & 0o077)
            listener = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET))
            listener.bind(query["path"])  # Existing leaf rejects; never unlink/rebind.
            os.chmod(query["path"], 0o600, follow_symlinks=False)
            socket_pin = _socket_pin(os.stat(leaf, dir_fd=fd, follow_symlinks=False))
            listener.listen(4)
            receipt = dict(
                profile=PROFILE,
                path=query["path"],
                parent=asdict(parent),
                socket=socket_pin,
                server=asdict(ShimIdentity.inspect_kernel(os.getpid())),
            )
            receipt_valid(receipt)
            save_at(fd, leaf + ".json", canonical(receipt))  # Exclusive/fsynced before first ACK.
            receipt_raw, receipt_pin = read_at(fd, leaf + ".json")
            send(control, _answer(query, accepted=True, receipt=receipt), LIMIT)

        def store_current():
            with opened(directory, directory=True) as fd:
                parent.matches(fd)
                check(_socket_pin(os.stat(leaf, dir_fd=fd, follow_symlinks=False)) == socket_pin)
                check(read_at(fd, leaf + ".json") == (receipt_raw, receipt_pin))

        held = record = None
        retirement = Retirement()
        retired = False
        control_live = True
        # A TERM is not permission to discard original native custody. This
        # helper's normal close is possible only before retain/after retirement.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        try:
            while True:
                ready, _, _ = select.select(
                    [listener] + ([control] if control_live else []), [], [], 0.2
                )
                if control_live and control in ready:
                    try:
                        with receive(control, LIMIT) as (request, fds):
                            check(not _ready(owner_handle.fd))
                            store_current()
                            check(request.get("profile") == PROFILE)
                            uuid(request["nonce"])
                            operation = request.get("operation")
                            if operation == "retain":
                                shape(request, "profile nonce operation record")
                                check(held is None and record is None and len(fds) == 2)
                                shape(request["record"], "reference kernel")
                                # Mirror validates ONLY exact kernel objects. Strict
                                # GPU/S1/native authorization ran in original parent.
                                # It cannot become a second native authority here.
                                kernel = request["record"]["kernel"]
                                received = RetainedNativeHandles(
                                    identity(kernel["anchor"]),
                                    CgroupIdentity(**kernel["cgroup"]),
                                    fds,
                                )
                                held, record = received, canonical(request["record"])
                                held.live()  # Retained before ACK; never auto-close on failed send.
                                _drop_capabilities()
                                store_current()
                                send(
                                    control,
                                    _answer(
                                        request,
                                        accepted=True,
                                        record_sha256=digest(request["record"]),
                                    ),
                                    LIMIT,
                                )
                            elif operation in {"check", "retire"}:
                                shape(request, "profile nonce operation record_sha256")
                                check(not fds and held is not None and not retired)
                                assert held is not None and record is not None
                                check(
                                    request["record_sha256"]
                                    == digest(decode_json(record, "native keeper record"))
                                )
                                held.pins()
                                if operation == "retire":
                                    held.close()
                                    retired = True
                                store_current()
                                send(
                                    control,
                                    _answer(
                                        request,
                                        accepted=True,
                                        record_sha256=request["record_sha256"],
                                    ),
                                    LIMIT,
                                )
                            else:
                                shape(request, "profile nonce operation")
                                uuid(request["nonce"])
                                check(
                                    operation == "close" and not fds and (held is None or retired)
                                )
                                send(control, _answer(request, accepted=True), LIMIT)
                                return
                    except BaseException:
                        control_live = False  # Bad/EOF/unknown control never drops accepted copies.
                        control.close()
                        if held is None or retired:
                            return
                if listener in ready:
                    client, _ = listener.accept()
                    with client:
                        try:
                            client.settimeout(1)
                            check(peer(client)[1:] == (os.getuid(), os.getgid()))
                            with receive(client, LIMIT) as (request, fds):
                                if request.get("operation") in {
                                    "retire-unissued-orphan",
                                    "retire-settled-orphan",
                                }:
                                    check(not fds and held is not None and record is not None)
                                    with opened(directory, directory=True) as directory_fd:
                                        value = retirement.retire(
                                            request,
                                            receipt=receipt,
                                            record=decode_json(record, "native keeper record"),  # type: ignore[arg-type]
                                            held=held,
                                            owner_handle=owner_handle,
                                            current=store_current,
                                            directory_fd=directory_fd,
                                            leaf=leaf,
                                        )
                                    retired = True
                                    # Durable derived metadata precedes ACK and helper exit.
                                    # It never becomes native/S1/physical authority.
                                    send(
                                        client,
                                        _answer(request, accepted=True, retirement=value),
                                        LIMIT,
                                    )
                                    return
                                shape(request, "profile nonce operation")
                                check(
                                    request["profile"] == PROFILE
                                    and request["operation"] == "inspect"
                                    and not fds
                                )
                                store_current()
                                disposed = retired or (held is not None and held.closed)
                                if held is not None and not disposed:
                                    held.pins()
                                result = dict(
                                    accepted=True,
                                    retained=held is not None,
                                    retired=disposed,
                                    original_owner_exited=_ready(owner_handle.fd),
                                    original_anchor_exited=None
                                    if held is None or disposed
                                    else _ready(held.anchor.fd),
                                    record=None
                                    if record is None
                                    else decode_json(record, "native keeper record"),
                                )
                                store_current()
                                send(client, _answer(request, **result), LIMIT)
                        except Exception:
                            # If close succeeded but publication failed, retain cached
                            # result and accept ONLY an explicit metadata retry. A lost
                            # ACK after durable publication may exit normally.
                            if retired:
                                return
        finally:
            if held is not None and not held.closed:
                # Even unexpected local supervisor errors cannot unwind originals.
                # Whole helper/host SIGKILL remains outside this fault domain.
                while True:
                    select.select([], [], [], 60)


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(
        description="Inspect original native FD keeper metadata; not physical authority"
    )
    parser.add_argument("--inspect-receipt", required=True)
    args = parser.parse_args(argv)
    result = inspect_receipt(args.inspect_receipt)
    sys.stdout.buffer.write(canonical(result) + b"\n")


if __name__ == "__main__":
    from gpu_platform_agent.runtime_native_fd_keeper import main as canonical_main

    canonical_main()
