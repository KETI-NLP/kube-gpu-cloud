"""Local BinaryName IPC to the ORIGINAL lifetime-owned native journal.

Linux private Unix seqpacket/peer credentials and exactly Create fd0/1/2. No
automatic listener/provider/journal/authority installation, fallback or retries.
Transport loss is uncertain; the SAME original journal retains native outcomes.
"""

import array
import os
import socket
import stat
import struct
import sys
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import asdict, dataclass
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, uuid

from gpu_platform_agent import runtime_cri as cri
from gpu_platform_agent.runtime_cri_stdio import bind_stdio, borrow_stdio
from gpu_platform_agent.runtime_handler import RuntimeHandler
from gpu_platform_agent.scoped_runc import DirectoryPin, file_bytes, opened, path_parts
from gpu_platform_agent.scoped_runtime_guard import RuntimeState
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-cri-unix/v1"
REQUEST_LIMIT = 40000
RESPONSE_LIMIT = 65536
IO_SECONDS = 10
# Connect/send and server packet IO are separate from waiting for the original
# server's full current/kernel/factory checks. Waiting cannot extend its native
# deadline, authorize retry, or cancel an effect whose outcome is unavailable.
RESPONSE_SECONDS = 60
RECEIPT_PATH = "/var/lib/gpu-platform/runtime-custody/cri-client.json"


class CRITransportError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIOutcomeUnavailable")


def check(value):
    if not value:
        raise CRITransportError()


def peer(channel):
    check(type(channel) is socket.socket and channel.family == socket.AF_UNIX)
    check(channel.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_SEQPACKET)
    identity = struct.unpack("3i", channel.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    check(identity[0] > 0 and identity[1] >= 0 and identity[2] >= 0)
    return identity  # PID/UID/GID, NOT an allocation/fence credential.


@contextmanager
def receive(channel, limit):
    """Close EVERY received fd, including rejected/truncated/extra rights."""
    with ExitStack() as stack:
        raw, ancillary, flags, _ = channel.recvmsg(
            limit + 1, socket.CMSG_SPACE(16 * array.array("i").itemsize), socket.MSG_CMSG_CLOEXEC
        )
        fds, valid = [], True
        for level, kind, data in ancillary:
            if (level, kind) != (socket.SOL_SOCKET, socket.SCM_RIGHTS):
                valid = False
                continue
            handles = array.array("i")
            valid = valid and len(data) % handles.itemsize == 0
            handles.frombytes(data[: len(data) // handles.itemsize * handles.itemsize])
            for fd in handles:
                stack.callback(os.close, fd)
                fds.append(fd)
        check(all(not os.get_inheritable(fd) for fd in fds))
        check(valid and not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC))
        check(0 < len(raw) <= limit)
        value = decode_json(raw, "original CRI IPC")
        check(raw == canonical(value))
        yield value, tuple(fds)


def send(channel, value, limit, fds=()):
    raw = canonical(value)
    check(0 < len(raw) <= limit)
    ancillary = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", fds))] if fds else []
    check(channel.sendmsg([raw], ancillary) == len(raw))


def request(value):
    check(type(value) is dict and set(value) == {"profile", "nonce", "argv"})
    check(value["profile"] == PROFILE)
    uuid(value["nonce"])
    check(type(value["argv"]) is list)
    return cri.CRIInvocation.parse(value["argv"])


def response(value, query):
    call = request(query)
    check(type(value) is dict and set(value) == {"profile", "request_sha256", "result", "output"})
    check(value["profile"] == PROFILE and value["request_sha256"] == digest(query))
    result = value["result"]
    base = {
        "contract",
        "target_sha256",
        "operation",
        "native_exit_code",
        "native_invoked",
        "allocation_authority_verified",
        "independent_deadline_verified",
        "physical_release_verified",
        "settlement_authorized",
    }
    check(
        type(result) is dict
        and set(result) == base | ({"state"} if call.operation == "state" else set())
    )
    check(result["contract"] == "gpu-platform-scoped-runtime-invocation/v1")
    sha(result["target_sha256"])
    check(result["operation"] == call.operation and type(result["native_invoked"]) is bool)
    check(type(result["native_exit_code"]) is int and 0 <= result["native_exit_code"] <= 255)
    check(all(result[k] is False for k in base if k.endswith(("_verified", "_authorized"))))
    output = value["output"]
    check(type(output) is str)
    if call.operation == "state":
        state = RuntimeState(**result["state"])
        body = decode_json(output.encode(), "closed CRI state")
        check(canonical(body).decode() == output and state.container_id == call.container_id)
        check(type(body) is dict and set(body) == {"ociVersion", "id", "status", "pid", "bundle"})
        check(body["ociVersion"] == "1.0.2" and body["id"] == state.container_id)
        check(
            body["status"] == state.status and type(body["pid"]) is int and body["pid"] == state.pid
        )
        path_parts(body["bundle"])
    else:
        check(output == "")
    return result, output.encode()


@dataclass(frozen=True)
class SocketPin:
    device: int
    inode: int
    owner: int
    group: int
    mode: int

    @classmethod
    def capture(cls, path):
        """Installation receipt only; never grants source/native authority."""
        path_parts(path)
        parent, name = path.rsplit("/", 1)
        with opened(parent, directory=True) as fd:
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        value = cls(info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode)
        value.validate()
        return value

    def validate(self):
        check(all(type(v) is int and v >= 0 for v in asdict(self).values()))
        check(stat.S_ISSOCK(self.mode) and stat.S_IMODE(self.mode) == 0o600)
        check(self.owner == os.getuid())

    def matches(self, fd, name):
        self.validate()
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        check(
            (info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode)
            == tuple(asdict(self).values())
        )


class CRIServer:
    """Accepted socket port for the installed owner; scheduler owns concurrency.

    authorize(peer PID/UID/GID, target SHA, custody SHA, operation) MUST recheck
    current installed shim peer scope under the SAME original lease. Peer UID,
    socket inode or a callback alone is not native/exclusive/allocation authority.
    resolve_handler supplies the actual original sole creator/provider; no auto
    provision, journal reopen, default-positive provider or target registration.
    """

    def __init__(self, *, resolve_handler, authorize):
        check(callable(resolve_handler) and callable(authorize))
        self.resolve_handler, self.authorize, self.owner_pid = (
            resolve_handler,
            authorize,
            os.getpid(),
        )

    @contextmanager
    def _resolved(self, identity, call, connection):
        from gpu_platform_agent.runtime_cri_peer import (
            CRIFirstCreateAuthorizer,
            CRIShimAuthorizer,
            SandboxCRIShimAuthorizer,
            socket_peer_handle,
        )
        from gpu_platform_agent.runtime_host_owned_cri_worker import JointOwnedCRIShimAuthorizer

        if type(self.authorize) in {
            CRIShimAuthorizer,
            CRIFirstCreateAuthorizer,
            SandboxCRIShimAuthorizer,
            JointOwnedCRIShimAuthorizer,
        }:
            with (
                socket_peer_handle(connection) as fd,
                self.authorize.resolve_scope(
                    identity, call, self.resolve_handler, peer_fd=fd
                ) as resolved,
            ):
                yield resolved
        else:
            # Existing explicit callback port for trusted integrations/fixtures.
            # Resolver MUST be side-effect-free on this port. It does not claim
            # kernel incarnation authentication before resolution.
            handler = self.resolve_handler(call.container_id)
            check(type(handler) is RuntimeHandler)
            with handler.authority.lease(handler.native.target, call.operation):
                handler._binding()
                call.binding(handler.native)

                def recheck():
                    check(
                        self.authorize(
                            identity, handler.target_sha256, handler.custody_sha256, call.operation
                        )
                        is None
                    )

                recheck()
                yield handler, recheck

    def handle(self, connection):
        from gpu_platform_agent.runtime_host_owned_cri_worker import JointOwnedCRIShimAuthorizer

        try:
            with connection:
                check(os.getpid() == self.owner_pid)
                connection.settimeout(IO_SECONDS)
                identity = peer(connection)
                with receive(connection, REQUEST_LIMIT) as (query, fds):
                    call = request(query)
                    check(len(fds) == (3 if call.operation == "create" else 0))
                    with self._resolved(identity, call, connection) as (handler, recheck):
                        check(peer(connection) == identity)
                        scope = bind_stdio(handler.native, fds) if fds else nullcontext()
                        with scope:
                            result, output = cri.invoke(
                                query["argv"], resolve_handler=lambda _: handler
                            )
                        check(peer(connection) == identity)
                        recheck()
                        reply = {
                            "profile": PROFILE,
                            "request_sha256": digest(query),
                            "result": result,
                            "output": output.decode(),
                        }
                        response(reply, query)
                        # A send timeout does NOT cancel/retry the native effect.
                        if type(self.authorize) is not JointOwnedCRIShimAuthorizer:
                            connection.settimeout(IO_SECONDS)
                            send(connection, reply, RESPONSE_LIMIT)
                    if type(self.authorize) is JointOwnedCRIShimAuthorizer:
                        # Close request-scoped native flocks BEFORE sending ACK.
                        # The endpoint's post-RPC review needs those same flocks.
                        # Exact typed publication retains fresh kernel/current
                        # checks; never select this path for callbacks/legacy.
                        from gpu_platform_agent.runtime_cri_peer import socket_peer_handle

                        with socket_peer_handle(connection) as fd:
                            with self.authorize.publication_scope(identity, call, peer_fd=fd):
                                check(peer(connection) == identity)
                                connection.settimeout(IO_SECONDS)
                                send(connection, reply, RESPONSE_LIMIT)
                return result
        except Exception:
            connection.close()
            raise CRITransportError() from None


class CRIClient:
    """Pinned existing private socket, no abstract address/fallback/retry/rebase."""

    def __init__(self, path, parent_pin, socket_pin, *, peer_uid, peer_gid):
        path_parts(path)
        check(type(parent_pin) is DirectoryPin and type(socket_pin) is SocketPin)
        socket_pin.validate()
        check(all(type(v) is int and 0 <= v < 2**31 for v in (peer_uid, peer_gid)))
        check(socket_pin.owner == peer_uid and socket_pin.group == peer_gid)
        self.path, self.parent_pin, self.socket_pin = path, parent_pin, socket_pin
        self.peer_uid, self.peer_gid = peer_uid, peer_gid

    def invoke(self, argv, *, stdio=(0, 1, 2)):
        try:
            call = cri.CRIInvocation.parse(argv)
            query = {"profile": PROFILE, "nonce": str(uuid4()), "argv": list(argv)}
            check(type(stdio) is tuple and len(stdio) == 3)
            parent, name = self.path.rsplit("/", 1)
            with (
                borrow_stdio(stdio) if call.operation == "create" else nullcontext(()) as inputs,
                opened(parent, directory=True) as fd,
                socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel,
            ):
                self.parent_pin.matches(fd)
                self.socket_pin.matches(fd, name)
                channel.settimeout(IO_SECONDS)
                # Resolve only through this OPEN original parent, never cwd.
                channel.connect(f"/proc/self/fd/{fd}/{name}")
                identity = peer(channel)
                check(identity[1:] == (self.peer_uid, self.peer_gid))
                self.parent_pin.matches(fd)
                self.socket_pin.matches(fd, name)
                send(channel, query, REQUEST_LIMIT, inputs)
                channel.settimeout(RESPONSE_SECONDS)
                with receive(channel, RESPONSE_LIMIT) as (reply, handles):
                    check(not handles and peer(channel) == identity)
                    result = response(reply, query)
                self.parent_pin.matches(fd)
                self.socket_pin.matches(fd, name)
                return result
        except Exception:
            raise CRITransportError() from None


def client_from_receipt(path):
    """Read an existing installation-owned receipt, never recapture or create."""
    try:
        with opened(path, directory=False) as fd:
            raw = file_bytes(fd, 4096)
        value = decode_json(raw, "installed CRI client")
        check(raw == canonical(value))
        check(
            type(value) is dict
            and set(value)
            == {"profile", "socket_path", "parent_pin", "socket_pin", "peer_uid", "peer_gid"}
        )
        check(value["profile"] == PROFILE)
        return CRIClient(
            value["socket_path"],
            DirectoryPin(**value["parent_pin"]),
            SocketPin(**value["socket_pin"]),
            peer_uid=value["peer_uid"],
            peer_gid=value["peer_gid"],
        )
    except Exception:
        raise CRITransportError() from None


def main(argv=None, *, receipt_path=RECEIPT_PATH):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--help"]:
        print(
            "gpu-platform-runtime-cri: installed private Unix BinaryName bridge; requires original sole provider/custody; no fallback or automatic install"
        )
        return 0
    try:
        # Reject config/import/env flags BEFORE touching the installation receipt.
        cri.CRIInvocation.parse(argv)
        result, output = client_from_receipt(receipt_path).invoke(argv)
        if output:
            remaining = memoryview(output + b"\n")
            while remaining:
                size = os.write(1, remaining)
                check(size > 0)
                remaining = remaining[size:]
        return result["native_exit_code"]
    except Exception:
        try:
            os.write(2, b"RuntimeCRIOutcomeUnavailable\n")
        except Exception:
            pass
        return 1
