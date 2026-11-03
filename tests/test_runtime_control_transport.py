"""Real loopback mTLS, ORIGINAL GPU journal/ELF; provider/OS/BPF are fixtures.

These tests do not deploy a cluster listener or prove actual GPU allocation.
"""

import hashlib
import socket
import ssl
import struct
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import test_runtime_gpu_node as nodes
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from gpu_platform_agent import runtime_control_transport as control

from scripts.release_pilot_kubernetes_bundle import _certificate

target = nodes.target
elf = nodes.elf
native_setup = nodes.native_setup
native_os = nodes.native_os
head = nodes.head
handler_setup = nodes.handler_setup
gpu_setup = nodes.gpu_setup
prepared = nodes.prepared


@pytest.fixture(scope="session")
def certificates(tmp_path_factory):
    directory = tmp_path_factory.mktemp("runtime-control-mtls")
    ca_key, ca = _certificate("runtime-control-fixture-ca", ["ca.invalid"], ca=True)
    ca_path = directory / "ca.pem"
    ca_path.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    ca_path.chmod(0o600)
    values = {"ca": str(ca_path)}
    for name, purpose in [
        ("server", ExtendedKeyUsageOID.SERVER_AUTH),
        ("controller", ExtendedKeyUsageOID.CLIENT_AUTH),
        ("stranger", ExtendedKeyUsageOID.CLIENT_AUTH),
        ("expired", ExtendedKeyUsageOID.CLIENT_AUTH),
    ]:
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        end = datetime.now(UTC) + timedelta(days=1)
        if name == "expired":
            end = datetime.now(UTC) - timedelta(hours=1)
        cert = (
            x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)]))
            .issuer_name(ca.subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(datetime.now(UTC) - timedelta(days=2))
            .not_valid_after(end)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(
                x509.SubjectAlternativeName([x509.DNSName("node.invalid")]), critical=False
            )
            .add_extension(x509.ExtendedKeyUsage([purpose]), critical=False)
            .sign(ca_key, hashes.SHA256())
        )
        cert_path, key_path = directory / (name + ".pem"), directory / (name + ".key")
        cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        key_path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        cert_path.chmod(0o600)
        key_path.chmod(0o600)
        values[name] = (
            str(cert_path),
            str(key_path),
            hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest(),
        )
    return values


def contexts(certificates, *, client="controller"):
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.minimum_version = ssl.TLSVersion.TLSv1_3
    server.verify_mode = ssl.CERT_REQUIRED
    server.load_verify_locations(certificates["ca"])
    server.load_cert_chain(*certificates["server"][:2])
    server.num_tickets = 0
    caller = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    caller.minimum_version = ssl.TLSVersion.TLSv1_3
    caller.load_verify_locations(certificates["ca"])
    if client is not None:
        caller.load_cert_chain(*certificates[client][:2])
    return server, caller


@contextmanager
def endpoint(n, certificates, *, client="controller", authorize=None, server_factory=None):
    server_context, client_context = contexts(certificates, client=client)
    calls = []

    def authorized(identity, target_sha, custody_sha, operation):
        calls.append((identity, target_sha, custody_sha, operation))
        assert n.handler.authority.mutex._is_owned()  # same original custody
        if authorize is not None:
            return authorize(identity, target_sha, custody_sha, operation)
        if identity != certificates["controller"][2]:
            raise ValueError("denied")
        assert target_sha == n.target_sha256 and custody_sha == n.custody_sha256

    server = (
        control.RuntimeControlServer(n, server_context, authorize=authorized)
        if server_factory is None
        else server_factory(server_context, authorize=authorized)
    )
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(32)
    listener.settimeout(0.05)
    address = listener.getsockname()
    stop, errors = threading.Event(), []
    with ThreadPoolExecutor(max_workers=16) as workers:

        def serve():
            while not stop.is_set():
                try:
                    conn, _ = listener.accept()
                except TimeoutError:
                    continue
                except OSError:
                    break
                workers.submit(handle, conn)

        def handle(conn):
            try:
                server.handle(conn)
            except control.RuntimeControlError as e:
                errors.append(str(e))

        thread = threading.Thread(target=serve)
        thread.start()
        try:
            caller = control.RuntimeControlClient(
                address,
                "node.invalid",
                certificates["server"][2],
                client_context,
            )
            yield caller, server, calls, errors
        finally:
            stop.set()
            listener.close()
            thread.join(timeout=2)
            assert not thread.is_alive()


def test_controller_borrows_creator_metadata_before_journal_without_owner_lock_inversion(
    prepared, certificates, monkeypatch
):
    # Explicit TEST metadata lock port; this node fixture has no creator/issuer.
    # The original-issuer path is covered by terminal-history integration.
    with nodes.reopened(prepared) as n:
        metadata, entering = threading.RLock(), threading.Event()

        @contextmanager
        def borrowed(node):
            assert node is n
            entering.set()
            with metadata:
                yield

        monkeypatch.setattr(type(n), "_creator_metadata", borrowed)
        with endpoint(n, certificates) as (client, _, calls, _), ThreadPoolExecutor(1) as pool:
            with metadata:
                call = pool.submit(client.dispatch, nodes.request(n, "create"))
                assert entering.wait(3)
                acquired = n.handler.authority.mutex.acquire(timeout=1)
                if acquired:
                    n.handler.authority.mutex.release()
                assert acquired
            assert call.result(timeout=10)["native_invoked"] is True
            assert len(calls) == 1


def test_real_mutual_TLS_controller_reuses_original_GPU_handler(prepared, certificates):
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, calls, _):
        created = caller.dispatch(nodes.request(n, "create"))
        assert created["native_invoked"]
        assert not caller.dispatch(nodes.request(n, "create"))["native_invoked"]
        assert caller.dispatch(nodes.request(n, "start"))["native_invoked"]
        assert caller.dispatch(nodes.request(n, "terminate"))["native_invoked"]
        assert not caller.dispatch(nodes.request(n, "terminate"))["native_invoked"]
        assert caller.dispatch(nodes.request(n, "kill"))["native_invoked"]
        assert caller.dispatch(nodes.request(n, "delete"))["native_invoked"]
        assert len(calls) == 7
        assert all(
            not created[k]
            for k in [
                "allocation_authority_verified",
                "independent_deadline_verified",
                "physical_release_verified",
                "settlement_authorized",
            ]
        )


def test_32_actual_TLS_competitors_have_one_original_native_effect(prepared, certificates):
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, _, _):
        with ThreadPoolExecutor(max_workers=16) as workers:
            values = list(
                workers.map(lambda _: caller.dispatch(nodes.request(n, "create")), range(32))
            )
        assert sum(v["native_invoked"] for v in values) == 1


@pytest.mark.parametrize("identity", [None, "stranger", "expired", "server"])
def test_missing_wrong_scoped_expired_or_server_only_client_never_dispatches(
    prepared,
    certificates,
    identity,
):
    with (
        nodes.reopened(prepared) as n,
        endpoint(n, certificates, client=identity) as (caller, _, _, _),
    ):
        with pytest.raises(control.RuntimeControlError, match="^RuntimeControlOutcomeUnavailable$"):
            caller.dispatch(nodes.request(n, "create"))
        assert "create" not in n.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize("loss", ["server-pin", "hostname", "peer-revoked", "permission"])
def test_current_transport_and_original_permission_loss_never_become_allocation(
    prepared, certificates, loss
):
    def revoked(*_):
        raise ValueError("sensitive peer material must not escape")

    with (
        nodes.reopened(prepared) as n,
        endpoint(
            n,
            certificates,
            authorize=revoked if loss == "peer-revoked" else None,
        ) as (caller, _, _, _),
    ):
        if loss == "server-pin":
            caller.server_sha256 = "a" * 64
        elif loss == "hostname":
            caller.hostname = "another.invalid"
        elif loss == "permission":
            prepared[0][4][0] = replace(prepared[0][4][0], permission_current=False)
        with pytest.raises(control.RuntimeControlError, match="^RuntimeControlOutcomeUnavailable$"):
            caller.dispatch(nodes.request(n, "create"))
        assert "create" not in n.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize("shape", ["extra", "bool", "path", "operation", "target", "custody"])
def test_closed_request_and_original_target_checked_before_intent(prepared, certificates, shape):
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, _, _):
        r = nodes.request(n, "create")
        if shape == "extra":
            r["allocation_current"] = True
        elif shape == "bool":
            r["operation"] = True
        elif shape == "path":
            r["root"] = "/"
        elif shape == "operation":
            r["operation"] = "exec"
        else:
            r[shape + "_sha256"] = "a" * 64
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(r)
        assert "create" not in n.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize(
    "wire", [b"", b"{", b'{"profile":1,"profile":2}', b'{"x":NaN}', b'{ "x":1}', None]
)
def test_bounded_strict_wire_rejection_before_peer_scope_or_intent(prepared, certificates, wire):
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, calls, _):
        with socket.create_connection(caller.address, timeout=2) as sock:
            with caller.context.wrap_socket(sock, server_hostname=caller.hostname) as channel:
                if wire is None:
                    channel.sendall(struct.pack("!I", control.REQUEST_LIMIT + 1))
                else:
                    channel.sendall(struct.pack("!I", len(wire)) + wire)
                assert channel.recv(1) == b""
        assert not calls and "create" not in n.handler.authority.journal.state()["operations"]


def test_lost_response_keeps_Known_original_operation_across_node_restart(
    prepared, certificates, monkeypatch
):
    real = control.write_frame

    def lost(channel, value, limit, end):
        if limit == control.RESPONSE_LIMIT:
            raise OSError("lost response")
        return real(channel, value, limit, end)

    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, _, _):
        with monkeypatch.context() as patch:
            patch.setattr(control, "write_frame", lost)
            with pytest.raises(control.RuntimeControlError):
                caller.dispatch(nodes.request(n, "create"))
        assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] == 0
    with (
        nodes.reopened(prepared, recovery_only=True) as n,
        endpoint(n, certificates) as (caller, _, _, _),
    ):
        assert not caller.dispatch(nodes.request(n, "create"))["native_invoked"]
        assert caller.dispatch(nodes.request(n, "kill"))["native_invoked"]


def test_original_processing_response_has_its_own_bound_not_a_new_request_IO_grant(
    prepared, certificates, monkeypatch
):
    actor, observed = threading.get_ident(), []
    real_write, real_read = control.write_frame, control.read_frame
    real_dispatch = control.GPUNode.dispatch
    monkeypatch.setattr(control, "IO_SECONDS", 0.5)
    monkeypatch.setattr(control, "RESPONSE_SECONDS", 3)

    def write(channel, value, limit, end):
        if threading.get_ident() == actor:
            observed.append(("write", time.monotonic(), end))
        return real_write(channel, value, limit, end)

    def read(channel, limit, end):
        if threading.get_ident() == actor:
            observed.append(("read", time.monotonic(), end))
        return real_read(channel, limit, end)

    def delayed(node, request):
        time.sleep(0.75)  # Explicit TEST processing delay, never a new native deadline.
        return real_dispatch(node, request)

    monkeypatch.setattr(control, "write_frame", write)
    monkeypatch.setattr(control, "read_frame", read)
    monkeypatch.setattr(control.GPUNode, "dispatch", delayed)
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, calls, _):
        result = caller.dispatch(nodes.request(n, "create"))
        assert result["native_invoked"] and result["native_exit_code"] == 0 and calls
        assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] == 0
    assert [row[0] for row in observed] == ["write", "read"]
    assert 0 < observed[0][2] - observed[0][1] <= 0.5
    assert 2.5 < observed[1][2] - observed[1][1] <= 3
    assert observed[1][2] - observed[0][2] > 2


def test_response_timeout_preserves_original_Known_and_reopen_never_redispatches(
    prepared, certificates, monkeypatch
):
    real_dispatch = control.GPUNode.dispatch
    committed, release = threading.Event(), threading.Event()
    monkeypatch.setattr(control, "IO_SECONDS", 0.75)
    monkeypatch.setattr(control, "RESPONSE_SECONDS", 0.25)

    def after_effect(node, request):
        result = real_dispatch(node, request)
        committed.set()
        assert release.wait(10)  # TEST only; original dispatch has already committed.
        return result

    with nodes.reopened(prepared) as n:
        with monkeypatch.context() as patch, endpoint(n, certificates) as (caller, _, _, _):
            patch.setattr(control.GPUNode, "dispatch", after_effect)
            try:
                with pytest.raises(control.RuntimeControlError) as failure:
                    caller.dispatch(nodes.request(n, "create"))
                assert isinstance(failure.value.__context__, TimeoutError)
                assert committed.wait(5)
            finally:
                release.set()  # Drain the SAME handler; never cancel/retry its native effect.
        assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] == 0
    monkeypatch.setattr(control, "RESPONSE_SECONDS", 3)
    with (
        nodes.reopened(prepared, recovery_only=True) as n,
        endpoint(n, certificates) as (caller, _, _, _),
    ):
        result = caller.dispatch(nodes.request(n, "create"))
        assert not result["native_invoked"] and result["native_exit_code"] == 0
        assert (Path(n.handler.native.root) / "calls").read_text().splitlines() == ["create"]


def test_lost_native_receipt_is_Unresolved_after_authenticated_reopen(
    prepared, certificates, monkeypatch
):
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, _, _):
        old = n.handler.authority.journal.append

        def lost(kind, *args):
            if kind == "Receipt" and args[-1].get("operation") == "create":
                raise OSError("lost")
            return old(kind, *args)

        monkeypatch.setattr(n.handler.authority.journal, "append", lost)
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(nodes.request(n, "create"))
    with (
        nodes.reopened(prepared, recovery_only=True) as n,
        endpoint(n, certificates) as (caller, _, _, _),
    ):
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(nodes.request(n, "create"))
        assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] is None
        assert caller.dispatch(nodes.request(n, "kill"))["native_invoked"]


@pytest.mark.parametrize(
    "loss", ["verify", "version", "keylog", "post-auth", "hostname", "protocol"]
)
def test_mutated_or_insecure_TLS_context_rejected_without_dispatch(
    prepared, certificates, tmp_path, loss
):
    server, client = contexts(certificates)
    if loss == "verify":
        server.verify_mode = ssl.CERT_NONE
    elif loss == "version":
        server.minimum_version = ssl.TLSVersion.TLSv1_2
    elif loss == "keylog":
        server.keylog_filename = str(tmp_path / "keylog")
    elif loss == "post-auth":
        server.post_handshake_auth = True
    elif loss == "hostname":
        client.check_hostname = False
    else:
        client = server
    with nodes.reopened(prepared) as n:
        with pytest.raises(control.RuntimeControlError):
            if loss in {"hostname", "protocol"}:
                control.RuntimeControlClient(
                    ("127.0.0.1", 443), "node.invalid", certificates["server"][2], client
                )
            else:
                control.RuntimeControlServer(n, server, authorize=lambda *_: None)
        assert "create" not in n.handler.authority.journal.state()["operations"]


def test_wrong_response_binding_or_authority_escalation_is_not_accepted(
    prepared, certificates, monkeypatch
):
    real = control.write_frame

    def replaced(channel, value, limit, end):
        if limit == control.RESPONSE_LIMIT:
            value = dict(
                value, request_sha256="a" * 64, allocation_fence_or_settlement_authorized=True
            )
        return real(channel, value, limit, end)

    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, _, _):
        monkeypatch.setattr(control, "write_frame", replaced)
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(nodes.request(n, "create"))
        # Native may have succeeded; the client must NOT say it had no effect.
        assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] == 0


def test_peer_scope_cannot_return_a_boolean_grant(prepared, certificates):
    with (
        nodes.reopened(prepared) as n,
        endpoint(n, certificates, authorize=lambda *_: True) as (caller, _, _, _),
    ):
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(nodes.request(n, "create"))
        assert "create" not in n.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize("operation", ["create", "kill", "delete"])
def test_peer_revocation_rechecked_for_known_and_owned_operations(
    prepared, certificates, operation
):
    active = [True]

    def authorized(*_):
        if not active[0]:
            raise ValueError("revoked")

    with (
        nodes.reopened(prepared) as n,
        endpoint(n, certificates, authorize=authorized) as (caller, _, calls, _),
    ):
        assert caller.dispatch(nodes.request(n, "create"))["native_invoked"]
        active[0] = False
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(nodes.request(n, operation))
        assert len(calls) == 2
        assert (
            len(
                n.handler.authority.journal.state()["operations"].keys()
                & {"create", "kill", "delete"}
            )
            == 1
        )


@pytest.mark.parametrize("wire", [b"\x00", struct.pack("!I", 20) + b"{", None])
def test_partial_or_silent_TLS_request_expires_without_intent(
    prepared, certificates, monkeypatch, wire
):
    monkeypatch.setattr(control, "IO_SECONDS", 0.2)
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, calls, _):
        with socket.create_connection(caller.address, timeout=2) as sock:
            with caller.context.wrap_socket(sock, server_hostname=caller.hostname) as channel:
                channel.settimeout(2)
                if wire is not None:
                    channel.sendall(wire)
                assert channel.recv(1) == b""
        assert not calls and "create" not in n.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize(
    "change", ["inner-target", "inner-operation", "inner-authority", "result-size"]
)
def test_remote_reply_mismatch_or_escalation_cannot_hide_known_native_effect(
    prepared, certificates, monkeypatch, change
):
    real = control.write_frame

    def altered(channel, value, limit, end):
        if limit == control.RESPONSE_LIMIT:
            value = dict(value)
            value["result"] = dict(value["result"])
            if change == "inner-target":
                value["result"]["target_sha256"] = "b" * 64
            elif change == "inner-operation":
                value["result"]["operation"] = "start"
            elif change == "inner-authority":
                value["result"]["settlement_authorized"] = True
            else:
                channel.sendall(struct.pack("!I", control.RESPONSE_LIMIT + 1))
                return
        return real(channel, value, limit, end)

    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, _, _):
        monkeypatch.setattr(control, "write_frame", altered)
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(nodes.request(n, "create"))
        assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] == 0


def test_original_device_and_deadline_known_results_use_same_authenticated_port(
    prepared, certificates
):
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, calls, _):
        for operation in ["device-allow", "deadline-anchor", "deadline-timer"]:
            result = caller.dispatch(nodes.request(n, operation))
            assert result["operation"] == operation and not result["native_invoked"]
            assert result["accounting_eligible"] is False
        assert len(calls) == 3


def test_context_downgrade_after_constructor_rejected_before_dispatch(prepared, certificates):
    with nodes.reopened(prepared) as n, endpoint(n, certificates) as (caller, _, _, _):
        caller.context.minimum_version = ssl.TLSVersion.TLSv1_2
        with pytest.raises(control.RuntimeControlError):
            caller.dispatch(nodes.request(n, "create"))
        assert "create" not in n.handler.authority.journal.state()["operations"]
