import copy
import hashlib
import json
import os
import socket
import ssl
import subprocess
import sys
import threading
from contextlib import contextmanager, nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives import serialization
from gpu_platform.entrypoints.restore_database_audit import _table_state
from gpu_platform_evidence import canonical, digest
from psycopg.conninfo import make_conninfo
from test_prepare_release_pilot_credentials import PASSWORDS, encoded, pem_key
from test_prepare_release_pilot_credentials import database as _database
from test_prepare_release_pilot_credentials import database_server as _database_server
from test_prepare_release_pilot_credentials import tls as _tls
from test_release_pilot_credential_operator import FakeKubernetes, private, setup_plan, step

from scripts import prepare_release_pilot_credentials as credentials
from scripts import release_pilot_credential_checks as checks
from scripts import run_release_pilot_credential_operator as operator
from scripts.release_pilot_kubernetes_bundle import _certificate, _signed_server_certificate
from scripts.serving_composition_db_tls import DatabaseTLS

database, database_server, tls = _database, _database_server, _tls


@contextmanager
def health_server(directory, data, *, body=None):
    crt = private(directory / "server.crt", credentials.decoded(data, "api.crt"))
    key = private(directory / "server.key", credentials.decoded(data, "api.key"))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(crt, key)
    requests = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def do_GET(self):
            requests.append(self.path)
            raw = canonical(
                body
                if body is not None
                else {
                    "status": "alive" if self.path == "/health/live" else "ready",
                    "profile": "pilot",
                }
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    try:
        yield server.server_address[1], requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)
        assert not thread.is_alive()


def prepared(tls, tmp_path, snapshot=None):
    initial = setup_plan(tls, tmp_path, snapshot=snapshot)
    secret = copy.deepcopy(initial[-1].secret)
    db_ca, db_cert, db_key = _signed_server_certificate(
        "postgres", ["postgres.pilot.svc.cluster.local"]
    )
    secret["data"]["db-ca.pem"] = encoded(db_ca)
    config = json.loads(credentials.decoded(secret["data"], "config.json"))
    config["database"]["ca_sha256"] = hashlib.sha256(db_ca).hexdigest()
    secret["data"]["config.json"] = encoded(json.dumps(config))
    key, ca = _certificate("new-api-ca", ["fixture.invalid"], ca=True)
    rotation = credentials.prepare(
        secret,
        initial[1]._payload["original_database"],
        pem_key(key),
        namespace="pilot",
        secret_uid=secret["metadata"]["uid"],
        database_pod_uid=initial[1]._payload["database_pod_uid"],
        replacement_api_ca=ca.public_bytes(serialization.Encoding.PEM),
    )
    deployments = list(initial[-1].deployments.values())
    value = operator.prepare_plan(rotation, initial[0]["target"], deployments)
    directory = tmp_path / "checked-operator"
    operator.write_plan(directory, value)
    kubeconfig = private(directory / "kubeconfig", b"fixture-private-kubeconfig")
    parts = value, rotation, directory, kubeconfig, FakeKubernetes(value, deployments, secret)
    cert = private(directory / "db.crt", db_cert)
    key = private(directory / "db.key", db_key)
    inputs = {
        "contract": checks.CONTRACT,
        "operator_plan_sha256": value["plan_sha256"],
        "api": {"connect_address": "127.0.0.1", "port": 1},
        "database": {
            "hostaddr": "127.0.0.1",
            "port": 1,
            "ca_file": str(private(directory / "db-ca.pem", db_ca)),
        },
        "client_ca_file": str(
            private(
                directory / "client-api-ca.pem",
                credentials.decoded(rotation._payload["desired_data"], "api-ca.pem"),
            )
        ),
        "original_secret_file": str(
            private(directory / "original.private.json", canonical(secret))
        ),
    }
    return parts, inputs, (cert, key)


def args_for(parts, inputs, tmp_path):
    value, rotation, directory, kubeconfig, _runner = parts
    credentials.write_plan(
        tmp_path / "credentials",
        json.loads(Path(inputs["original_secret_file"]).read_bytes()),
        rotation,
    )
    administrator = private(
        directory / "administrator.dsn",
        make_conninfo(
            host="postgres.pilot.svc.cluster.local",
            hostaddr=inputs["database"]["hostaddr"],
            port=inputs["database"]["port"],
            dbname="gpu_platform_pilot",
            user="postgres",
            sslmode="verify-full",
            sslrootcert=inputs["database"]["ca_file"],
            gssencmode="disable",
        ).encode(),
    )
    return SimpleNamespace(
        action="execute",
        credential_plan=str(tmp_path / "credentials/rotation.private.json"),
        credential_plan_sha256=rotation.summary()["plan_sha256"],
        operation_plan=str(directory / "operator.private.json"),
        operation_plan_sha256=value["plan_sha256"],
        kubeconfig=str(kubeconfig),
        step="verify-credentials",
        apply=False,
        admin_dsn_file=str(administrator),
        verification_file=str(private(directory / "verification.private.json", canonical(inputs))),
        verification_sha256=digest(inputs),
    )


def test_complete_read_only_operator_checks_use_real_local_tls_and_scram(
    tls, tmp_path, database, database_server
):
    admin, _dsn = database
    parts, inputs, (cert, key) = prepared(
        tls, tmp_path, credentials._private_database_snapshot(admin)
    )
    _value, rotation, directory, _, runner = parts
    before = _table_state(admin)
    for action in ("quiesce", "database", "secret", "trust", "resume"):
        step(parts, action, connection=admin)
    proxy = DatabaseTLS(
        "127.0.0.1",
        database_server[0].socket / ".s.PGSQL.5432",
        cert,
        key,
        {"127.0.0.1"},
        lifetime=120,
    )
    try:
        with health_server(directory, rotation._payload["desired_data"]) as (port, requests):
            inputs["api"]["port"], inputs["database"]["port"] = port, proxy.port
            args = args_for(parts, inputs, tmp_path)
            result = operator.run(args, runner=runner)
            assert result["api_new_ca_and_exact_leaf_tls_verified"] is True
            assert result["old_ca_current_endpoint_refused"] is True
            assert result["database_tls_and_role_checks_verified"] is True
            assert len(result["database_roles"]) == 5
            assert all(
                row["server_sqlstate"] == "28P01" and row["forbidden_catalog_sqlstate"] == "42501"
                for row in result["database_roles"]
            )
            assert result["credential_recovery_accepted"] is False
            assert result["all_external_clients_trust_handoff_verified"] is False
            assert result["accounting_mutated"] is False
            assert requests == ["/health/live", "/health/ready"]
            assert len(runner.effects) == 9 and _table_state(admin) == before
            assert len(proxy.events) == 16
            assert operator.run(args, runner=runner) == result
            assert len(proxy.events) == 32 and len(runner.effects) == 9
            assert _table_state(admin) == before
            assert all(event["tls"] in {"TLSv1.2", "TLSv1.3"} for event in proxy.events)
            assert all(
                v not in json.dumps(result)
                for v in [*runner.secret["data"].values(), *PASSWORDS.values()]
            )
    finally:
        proxy.close()


@pytest.mark.parametrize(
    "fault", ["pin", "original", "api_ca", "db_ca", "api_address", "db_address", "port"]
)
def test_input_or_trust_drift_refuses_before_contact(tls, tmp_path, fault):
    parts, inputs, _files = prepared(tls, tmp_path)
    args = args_for(parts, inputs, tmp_path)
    if fault == "pin":
        args.verification_sha256 = "a" * 64
    elif fault == "original":
        Path(inputs["original_secret_file"]).write_bytes(b"{}")
    elif fault in {"api_ca", "db_ca"}:
        Path(
            inputs["client_ca_file"] if fault == "api_ca" else inputs["database"]["ca_file"]
        ).write_bytes(b"foreign")
    else:
        if fault == "port":
            inputs["api"]["port"] = True
        else:
            inputs["api" if fault == "api_address" else "database"][
                "connect_address" if fault == "api_address" else "hostaddr"
            ] = "10.0.0.1"
        Path(args.verification_file).write_bytes(canonical(inputs))
        args.verification_sha256 = digest(inputs)
    with pytest.raises((ValueError, KeyError)):
        operator.run(
            args,
            runner=parts[-1],
            connector=lambda **kwargs: pytest.fail("unexpected DB connection"),
        )
    assert parts[-1].calls == 0


@pytest.mark.parametrize(
    "fault", ["notice", "message_code", "network", "truncated", "other_sqlstate", "frontend"]
)
def test_trace_requires_native_backend_invalid_password_not_text_or_connection_failure(fault):
    frame = b'B\t100\tErrorResponse\t S "FATAL" V "FATAL" C "28P01" M "fixture" \\x00\n'
    if fault == "notice":
        frame = frame.replace(b"ErrorResponse", b"NoticeResponse")
    elif fault == "message_code":
        frame = frame.replace(b'C "28P01"', b'C "08006"').replace(b'"fixture"', b'"28P01"')
    elif fault == "network":
        frame = b"connection failed\n"
    elif fault == "truncated":
        frame = frame[:-1]
    elif fault == "other_sqlstate":
        frame = frame.replace(b"28P01", b"28000")
    else:
        frame = frame.replace(b"B\t", b"F\t")
    with pytest.raises(ValueError, match="AuthenticationUnknown"):
        checks._password_error_trace(frame)


def test_trace_sqlstate_does_not_depend_on_translated_error_message():
    checks._password_error_trace(
        b'B\t100\tErrorResponse\t S "fatal-localized" V "FATAL" C "28P01" M "translated" \\x00\n'
    )


def test_sealed_memory_ca_cannot_be_modified_and_trace_cannot_grow():
    with checks._memory_file("fixture-ca", b"fixture-ca") as fd:
        with pytest.raises(OSError):
            os.write(fd, b"changed")
    with checks._memory_file("fixture-trace", b"", writable=True) as fd:
        os.lseek(fd, checks.MAX_TRACE, os.SEEK_SET)
        with pytest.raises(OSError):
            os.write(fd, b"x")


@pytest.mark.parametrize("fault", ["health", "wrong_ca", "wrong_leaf"])
def test_api_tls_or_health_drift_is_not_success(tls, tmp_path, fault):
    parts, inputs, _files = prepared(tls, tmp_path)
    rotation = copy.deepcopy(parts[1]._payload)
    original = json.loads(Path(inputs["original_secret_file"]).read_bytes())
    data = rotation["desired_data"] if fault == "health" else original["data"]
    body = {"status": "not-ready", "profile": "pilot"} if fault == "health" else None
    if fault == "wrong_leaf":
        rotation["desired_data"]["api-ca.pem"] = original["data"]["api-ca.pem"]
    with health_server(parts[2], data, body=body) as (port, requests):
        inputs["api"]["port"] = port
        with pytest.raises(ValueError, match="Api"):
            checks.api_health(inputs, rotation, "/health/ready")
        assert requests == (["/health/ready"] if fault == "health" else [])


def test_refused_socket_is_not_old_api_trust_rejection(tls, tmp_path):
    parts, inputs, _files = prepared(tls, tmp_path)
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        inputs["api"]["port"] = reserved.getsockname()[1]
        original = json.loads(Path(inputs["original_secret_file"]).read_bytes())
        with pytest.raises(ValueError, match="OldTrustUnknown"):
            checks.old_api_ca_refused(inputs, parts[1]._payload, original)


@contextmanager
def role_route(tls, tmp_path, database, database_server):
    admin, _dsn = database
    parts, inputs, (cert, key) = prepared(
        tls, tmp_path, credentials._private_database_snapshot(admin)
    )
    credentials.rotate_database(admin, parts[1])
    proxy = DatabaseTLS(
        "127.0.0.1",
        database_server[0].socket / ".s.PGSQL.5432",
        cert,
        key,
        {"127.0.0.1"},
        lifetime=120,
    )
    kwargs = credentials._dsn(parts[1]._payload["desired_data"], "api.dsn")
    kwargs.update(
        hostaddr="127.0.0.1",
        port=str(proxy.port),
        sslrootcert=inputs["database"]["ca_file"],
        gssencmode="disable",
        ssl_min_protocol_version="TLSv1.2",
    )
    try:
        yield parts, inputs, kwargs, admin
    finally:
        proxy.close()


@pytest.mark.parametrize("fault", ["accepted", "wrong_ca", "refused"])
def test_native_old_login_success_or_transport_failure_is_not_password_rejection(
    tls, tmp_path, database, database_server, fault
):
    with role_route(tls, tmp_path, database, database_server) as (parts, _inputs, kwargs, _admin):
        if fault == "wrong_ca":
            kwargs["sslrootcert"] = str(private(parts[2] / "foreign-ca.pem", tls[0]))
        elif fault == "refused":
            with socket.socket() as reserved:
                reserved.bind(("127.0.0.1", 0))
                kwargs["port"] = str(reserved.getsockname()[1])
                with pytest.raises(ValueError, match="AuthenticationUnknown"):
                    checks.old_password_rejected(kwargs)
                return
        with pytest.raises(
            ValueError,
            match="OldPasswordAccepted" if fault == "accepted" else "AuthenticationUnknown",
        ):
            checks.old_password_rejected(kwargs)


@pytest.mark.parametrize("fault", ["identity", "catalog_grant"])
def test_native_role_refuses_wrong_identity_or_forbidden_grant(
    tls, tmp_path, database, database_server, fault
):
    with role_route(tls, tmp_path, database, database_server) as (parts, _inputs, kwargs, admin):
        rotation = copy.deepcopy(parts[1]._payload)
        if fault == "identity":
            rotation["desired_database"]["identity"]["database_oid"] += 1
        else:
            admin.execute("GRANT SELECT ON pg_catalog.pg_authid TO gp_api")
        try:
            with pytest.raises(
                ValueError,
                match="RoleIdentityChanged" if fault == "identity" else "RoleTooPrivileged",
            ):
                checks.role_positive_and_negative(kwargs, "api", rotation)
        finally:
            if fault == "catalog_grant":
                admin.execute("REVOKE SELECT ON pg_catalog.pg_authid FROM gp_api")


def test_tls_without_password_authentication_cannot_prove_rotated_login():
    connection = SimpleNamespace(
        pgconn=SimpleNamespace(ssl_in_use=True, used_password=False),
        transaction=lambda: pytest.fail("trust authentication must be rejected before SQL"),
    )
    with pytest.raises(ValueError, match="PasswordAuthenticationNotUsed"):
        checks.role_positive_and_negative(
            {}, "api", {}, connector=lambda **kwargs: nullcontext(connection)
        )


@pytest.mark.parametrize("fault", ["missing", "checksum", "unexpected"])
def test_native_role_rejects_schema_drift_without_repair(
    tls, tmp_path, database, database_server, fault
):
    with role_route(tls, tmp_path, database, database_server) as (parts, _inputs, kwargs, admin):
        statement = "SELECT name,checksum FROM public.schema_migrations ORDER BY name"
        original = admin.execute(statement).fetchall()
        name, checksum = original[0]["name"], original[0]["checksum"]
        if fault == "missing":
            admin.execute("DELETE FROM public.schema_migrations WHERE name=%s", (name,))
        elif fault == "checksum":
            admin.execute(
                "UPDATE public.schema_migrations SET checksum=%s WHERE name=%s", ("0" * 64, name)
            )
        else:
            admin.execute(
                "INSERT INTO public.schema_migrations VALUES ('999_TEST.sql',%s)", ("0" * 64,)
            )
        changed = admin.execute(statement).fetchall()
        try:
            assert changed != original
            with pytest.raises(ValueError, match="CredentialChecksSchemaChanged"):
                checks.role_positive_and_negative(kwargs, "api", parts[1]._payload)
            assert admin.execute(statement).fetchall() == changed
        finally:
            if fault == "missing":
                admin.execute(
                    "INSERT INTO public.schema_migrations VALUES (%s,%s)", (name, checksum)
                )
            elif fault == "checksum":
                admin.execute(
                    "UPDATE public.schema_migrations SET checksum=%s WHERE name=%s",
                    (checksum, name),
                )
            else:
                admin.execute("DELETE FROM public.schema_migrations WHERE name='999_TEST.sql'")
        assert admin.execute(statement).fetchall() == original


def test_admin_and_role_routes_match_before_connection(tls, tmp_path):
    parts, inputs, _files = prepared(tls, tmp_path)
    args = args_for(parts, inputs, tmp_path)
    inputs["database"]["port"] = 2
    Path(args.verification_file).write_bytes(canonical(inputs))
    args.verification_sha256 = digest(inputs)
    with pytest.raises(ValueError, match="DatabaseRouteChanged"):
        operator.run(
            args, runner=parts[-1], connector=lambda **kwargs: pytest.fail("unexpected DB contact")
        )
    assert parts[-1].effects == []


def test_input_change_between_checks_aborts(tls, tmp_path, database, database_server, monkeypatch):
    admin, _dsn = database
    parts, inputs, (cert, key) = prepared(
        tls, tmp_path, credentials._private_database_snapshot(admin)
    )
    for action in ("quiesce", "database", "secret", "trust", "resume"):
        step(parts, action, connection=admin)
    proxy = DatabaseTLS(
        "127.0.0.1",
        database_server[0].socket / ".s.PGSQL.5432",
        cert,
        key,
        {"127.0.0.1"},
        lifetime=120,
    )
    try:
        with health_server(parts[2], parts[1]._payload["desired_data"]) as (port, _requests):
            inputs["api"]["port"], inputs["database"]["port"] = port, proxy.port
            args = args_for(parts, inputs, tmp_path)
            original = checks.old_password_rejected

            def drift(kwargs):
                result = original(kwargs)
                Path(args.verification_file).write_bytes(b"{}")
                return result

            monkeypatch.setattr(checks, "old_password_rejected", drift)
            with pytest.raises(ValueError, match="InputChanged"):
                operator.run(args, runner=parts[-1])
            assert len(parts[-1].effects) == 9
    finally:
        proxy.close()


def test_missing_verification_input_cli_has_generic_error(tls, tmp_path):
    parts, inputs, _files = prepared(tls, tmp_path)
    args = args_for(parts, inputs, tmp_path)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.run_release_pilot_credential_operator",
            "execute",
            "--credential-plan",
            args.credential_plan,
            "--credential-plan-sha256",
            args.credential_plan_sha256,
            "--operation-plan",
            args.operation_plan,
            "--operation-plan-sha256",
            args.operation_plan_sha256,
            "--kubeconfig",
            args.kubeconfig,
            "--step",
            "verify-credentials",
        ],
        capture_output=True,
    )
    assert result.returncode == 2 and b"CredentialOperatorFailedOrOutcomeUnknown" in result.stderr
    assert all(
        v.encode() not in result.stderr + result.stdout for v in parts[-1].secret["data"].values()
    )
