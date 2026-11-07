"""Explicit mutual-TLS controller transport for one ORIGINAL GPU node custody.

No listener creation, credential generation, grants, provider defaults, retry,
accounting or CRI installation. Deployment owns listener/context/current peer
authorization and supplies the real cooperating runtime provider separately.
"""

import hashlib
import socket
import ssl
import struct
import time

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, uuid

from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-control-mtls/v1"
REQUEST_LIMIT = 1024
RESPONSE_LIMIT = 65536
IO_SECONDS = 10
# Receiving an original dispatch/flush result is distinct from request packet
# IO. This fixed wait cannot extend native/sensor/grant deadlines, authorize a
# retry or cancel an operation whose outcome is unavailable to its caller.
RESPONSE_SECONDS = 60
OBSERVATION_REFERENCE = "observation-reference"
OBSERVATION_AUTHORITY_FLAGS = (
    "allocation_authority_verified",
    "independent_deadline_verified",
    "physical_release_verified",
    "settlement_authorized",
    "accounting_eligible",
    "release_verified",
    "execution_enabled",
)
OPERATIONS = frozenset(
    {
        OBSERVATION_REFERENCE,
        "deadline-anchor",
        "deadline-timer",
        "device-allow",
        "device-deny",
        "allocation-observe",
        "allocation-flush",
        "allocation-close",
        "allocation-close-retired",
        "allocation-close-operational",
        "rm-history-finish-exited",
        "observation-flush",
        "claim-release",
        "release-deadline",
        "release-deadline-recover",
        "release-fence",
        "release-fence-recover",
        "release-physical",
        "release-physical-recover",
        "release-operational",
        "release-operational-recover",
        "release-operational-review",
        "release-operational-flush",
        "create",
        "start",
        "terminate",
        "kill",
        "delete",
        "state",
        "deadline-helper",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    }
)


class RuntimeControlError(ValueError):
    def __init__(self):
        # A failed response/connection NEVER tells a worker that an effect did
        # not occur. The same original journal owns Known/Unresolved recovery.
        super().__init__("RuntimeControlOutcomeUnavailable")


def check(value):
    if not value:
        raise RuntimeControlError()


def context_valid(context, *, server):
    check(type(context) is ssl.SSLContext)
    check(context.protocol == (ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT))
    check(context.verify_mode == ssl.CERT_REQUIRED)
    check(context.minimum_version >= ssl.TLSVersion.TLSv1_3)
    check(context.keylog_filename is None and not context.post_handshake_auth)
    check(not context.check_hostname if server else context.check_hostname)


def request_valid(request):
    if type(request) is dict and request.get("operation") == OBSERVATION_REFERENCE:
        # Authenticated metadata of THIS retained Node only, never a selector,
        # owner/FD adoption or permission to enumerate/reconstruct another Node.
        check(set(request) == {"operation"})
        return
    fields = {"operation", "target_sha256", "custody_sha256"}
    if type(request) is dict and request.get("operation") == "claim-release":
        fields.add("settlement_id")
        uuid(request.get("settlement_id"))
    check(type(request) is dict and set(request) == fields)
    check(type(request["operation"]) is str and request["operation"] in OPERATIONS)
    sha(request["target_sha256"])
    sha(request["custody_sha256"])


def result_valid(result, request):
    check(type(result) is dict)
    if request["operation"] == OBSERVATION_REFERENCE:
        check(
            set(result)
            == {
                "operation",
                "target_sha256",
                "custody_sha256",
                "native_invoked",
                *OBSERVATION_AUTHORITY_FLAGS,
            }
        )
        check(result["operation"] == OBSERVATION_REFERENCE and result["native_invoked"] is False)
        sha(result["target_sha256"])
        sha(result["custody_sha256"])
        check(all(result[k] is False for k in OBSERVATION_AUTHORITY_FLAGS))
        return
    check(result.get("target_sha256") == request["target_sha256"])
    check(result.get("operation") == request["operation"])
    check(type(result.get("native_invoked")) is bool)
    if request["operation"] == "observation-flush":
        check(
            set(result)
            == {
                "target_sha256",
                "operation",
                "native_invoked",
                "sessions",
                "retained",
                "delivered",
                "allocation_authority_verified",
                "independent_deadline_verified",
                "physical_release_verified",
                "settlement_authorized",
                "accounting_eligible",
                "release_verified",
                "execution_enabled",
            }
        )
        check(result["native_invoked"] is False)
        check(
            all(
                type(result[k]) is int and result[k] >= 0
                for k in ("sessions", "retained", "delivered")
            )
        )
    if request["operation"] == "rm-history-finish-exited":
        from gpu_platform_evidence.runtime_gsp_diagnostic import CLIENT_STORAGE_MODE

        check(
            set(result)
            == {
                "target_sha256",
                "operation",
                "native_invoked",
                "mode",
                "raw_payload_sha256",
                "history_closed",
                "observation_copied",
                "allocation_authority_verified",
                "independent_deadline_verified",
                "physical_release_verified",
                "settlement_authorized",
                "accounting_eligible",
                "release_verified",
                "execution_enabled",
            }
        )
        check(result["native_invoked"] is False and result["mode"] == CLIENT_STORAGE_MODE)
        check(result["history_closed"] is result["observation_copied"] is True)
        sha(result["raw_payload_sha256"])
    if request["operation"] == "claim-release":
        check(
            result.get("profile")
            in {"runtime-gpu-claim-release/v1", "runtime-gpu-claim-release/operating-v1"}
        )
        check(result.get("settlement_id") == request["settlement_id"])
        check(result.get("claim_release_recorded") is True and result["native_invoked"] is False)
        sha(result.get("intent_sha256"))
    for field in OBSERVATION_AUTHORITY_FLAGS:
        if field in result:
            check(result[field] is False)


def _read(channel, count, end):
    data = bytearray()
    while len(data) < count:
        remaining = end - time.monotonic()
        check(remaining > 0)
        channel.settimeout(remaining)
        part = channel.recv(count - len(data))
        check(bool(part))
        data.extend(part)
    return bytes(data)


def read_frame(channel, limit, end):
    count = struct.unpack("!I", _read(channel, 4, end))[0]
    check(0 < count <= limit)
    raw = _read(channel, count, end)
    value = decode_json(raw, "runtime control")
    check(raw == canonical(value))
    return value


def write_frame(channel, value, limit, end):
    raw = canonical(value)
    check(0 < len(raw) <= limit)
    remaining = end - time.monotonic()
    check(remaining > 0)
    channel.settimeout(remaining)
    channel.sendall(struct.pack("!I", len(raw)) + raw)


def peer(channel, *, server):
    check(type(channel) is ssl.SSLSocket and channel.version() == "TLSv1.3")
    context_valid(channel.context, server=server)
    check(not channel.session_reused)
    certificate = channel.getpeercert(binary_form=True)
    check(type(certificate) is bytes and 0 < len(certificate) <= 16384)
    return hashlib.sha256(certificate).hexdigest()


class RuntimeControlServer:
    """One bounded exchange per accepted connection; scheduler owns concurrency.

    authorize(peer DER SHA, target SHA, custody SHA, operation) must either return
    None or raise, under the SAME original runtime lease. It must recheck current
    controller scope/revocation, not merely CA membership or a cached grant.
    This callback is NOT the independent allocation/fence/runtime current reader.
    """

    def __init__(self, node, context, *, authorize):
        check(type(node) is GPUNode and callable(authorize))
        context_valid(context, server=True)
        self.node, self.context, self.authorize = node, context, authorize
        self.target_sha256, self.custody_sha256 = node.target_sha256, node.custody_sha256

    def _admit(self, channel, identity, request, issuer):
        # Caller holds original metadata THEN journal lease. Repeated after
        # unlocked delivery: CA membership/cached admission is not current scope.
        check(self.node.handler.authority.gpu_allocation_issuer is issuer)
        check(peer(channel, server=True) == identity)
        check(self.node.target_sha256 == self.target_sha256)
        check(self.node.custody_sha256 == self.custody_sha256)
        check(
            self.authorize(identity, self.target_sha256, self.custody_sha256, request["operation"])
            is None
        )

    def handle(self, connection):
        """Own/close an ALREADY accepted TCP socket; never bind an address here.

        Connection loss, dispatch rejection and response loss are deliberately
        indistinguishable to a caller. Do not blindly retry or infer release.
        """
        try:
            context_valid(self.context, server=True)
            end = time.monotonic() + IO_SECONDS
            with connection:
                connection.settimeout(IO_SECONDS)
                with self.context.wrap_socket(connection, server_side=True) as channel:
                    identity = peer(channel, server=True)
                    value = read_frame(channel, REQUEST_LIMIT, end)
                    check(type(value) is dict and set(value) == {"profile", "request"})
                    check(value["profile"] == PROFILE)
                    request = value["request"]
                    request_valid(request)
                    reference = request["operation"] == OBSERVATION_REFERENCE
                    if not reference:
                        check(request["target_sha256"] == self.target_sha256)
                        check(request["custody_sha256"] == self.custody_sha256)
                    # Same lifetime-owned journal/lease, not a transport journal.
                    issuer = self.node.handler.authority.gpu_allocation_issuer
                    result = None
                    if request["operation"] == "observation-flush":
                        with (
                            self.node._creator_metadata(),
                            self.node.handler.authority.lease(
                                self.node.handler.native.target, "state"
                            ),
                        ):
                            self._admit(channel, identity, request, issuer)
                        # This operation rechecks its original graph/current on
                        # both sides of IO and never holds those locks remotely.
                        result = self.node.dispatch(request)
                    with (
                        self.node._creator_metadata(),
                        self.node.handler.authority.lease(self.node.handler.native.target, "state"),
                    ):
                        self._admit(channel, identity, request, issuer)
                        if reference:
                            result = dict(
                                operation=OBSERVATION_REFERENCE,
                                target_sha256=self.target_sha256,
                                custody_sha256=self.custody_sha256,
                                native_invoked=False,
                                **{k: False for k in OBSERVATION_AUTHORITY_FLAGS},
                            )
                            # Metadata is not an authority receipt. A current
                            # loss after the snapshot must also deny the reply.
                            self._admit(channel, identity, request, issuer)
                        elif request["operation"] != "observation-flush":
                            result = self.node.dispatch(request)
                        result_valid(result, request)
                        # Response timeout is NOT a native operation deadline.
                        # Retain dispatch result even if this send cannot finish.
                        write_frame(
                            channel,
                            {
                                "profile": PROFILE,
                                "request_sha256": digest(value),
                                "result": result,
                                "allocation_fence_or_settlement_authorized": False,
                            },
                            RESPONSE_LIMIT,
                            time.monotonic() + IO_SECONDS,
                        )
            return {
                "profile": PROFILE,
                "response_sent": True,
                "allocation_fence_or_settlement_authorized": False,
            }
        except Exception:
            connection.close()
            raise RuntimeControlError() from None


class RuntimeControlClient:
    """Fixed IP/port, certificate hostname and exact server DER pin; no retries.

    This is an internal controller client, not a user API. On failure the existing
    worker must reconcile the SAME operation through the original node journal.
    An authenticated reply still is not allocation/release/settlement evidence.
    """

    def __init__(self, address, hostname, server_sha256, context):
        import ipaddress

        try:
            check(type(address) is tuple and len(address) == 2)
            ipaddress.ip_address(address[0])  # no proxy/environment/DNS routing
            check(type(address[1]) is int and 0 < address[1] < 65536)
            check(type(hostname) is str and 0 < len(hostname) <= 253)
            check(not any(c.isspace() or c in "/\\\x00" for c in hostname))
            sha(server_sha256)
            context_valid(context, server=False)
            self.address, self.hostname, self.server_sha256, self.context = (
                address,
                hostname,
                server_sha256,
                context,
            )
            self._endpoint = (address, hostname, server_sha256, context)
        except Exception:
            raise RuntimeControlError() from None

    def dispatch(self, request):
        try:
            # JSON-detach before connecting; no caller mutation during native I/O.
            request = decode_json(canonical(request), "runtime control")
            request_valid(request)
            value = {"profile": PROFILE, "request": request}
            check((self.address, self.hostname, self.server_sha256, self.context) == self._endpoint)
            context_valid(self.context, server=False)
            with socket.create_connection(self.address, timeout=IO_SECONDS) as connection:
                with self.context.wrap_socket(connection, server_hostname=self.hostname) as channel:
                    check(peer(channel, server=False) == self.server_sha256)
                    end = time.monotonic() + IO_SECONDS
                    write_frame(channel, value, REQUEST_LIMIT, end)
                    response = read_frame(
                        channel, RESPONSE_LIMIT, time.monotonic() + RESPONSE_SECONDS
                    )
                    check(
                        type(response) is dict
                        and set(response)
                        == {
                            "profile",
                            "request_sha256",
                            "result",
                            "allocation_fence_or_settlement_authorized",
                        }
                    )
                    check(
                        response["profile"] == PROFILE
                        and response["request_sha256"] == digest(value)
                    )
                    check(response["allocation_fence_or_settlement_authorized"] is False)
                    result_valid(response["result"], request)
                    return response["result"]
        except Exception:
            raise RuntimeControlError() from None
