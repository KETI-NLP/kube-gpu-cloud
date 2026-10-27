"""Read-only credential path checks; never equate a failed connection with revocation.

Native libpq performs authentication. Its bounded memory-only trace supplies the
server SQLSTATE when connection errors lack diagnostics. No trace, password,
private snapshot or raw server error is returned or written to a public receipt.
"""

from __future__ import annotations

import ctypes
import fcntl
import hashlib
import ipaddress
import os
import re
import select
import ssl
import time
from contextlib import contextmanager

import psycopg
from gpu_platform.adapters.postgres.database import verify_schema_connection
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform_agent.observation_remote import _LoopbackHTTPSConnection
from gpu_platform_evidence import digest
from psycopg import pq
from psycopg.conninfo import make_conninfo

from scripts import prepare_release_pilot_credentials as credentials
from scripts.exact_artifact_files import read_private
from scripts.run_release_pilot_scope_operator import _unique_json
from scripts.update_release_pilot_secret import _data_sha256, check, decoded

CONTRACT = "gpu-platform-pilot-credential-path-checks/v1"
MAX_TRACE = 128 * 1024
MAX_RESPONSE = 64 * 1024


def load_inputs(path, expected_sha256, operator_plan, rotation_plan):
    value = _unique_json(read_private(path, maximum=65536), "CredentialChecksInputInvalid")
    rotation = credentials._value(rotation_plan)
    check(
        isinstance(value, dict)
        and set(value)
        == {
            "contract",
            "operator_plan_sha256",
            "api",
            "database",
            "client_ca_file",
            "original_secret_file",
        }
        and value["contract"] == CONTRACT
        and value["operator_plan_sha256"] == operator_plan["plan_sha256"]
        and digest(value) == expected_sha256,
        "CredentialChecksInputChanged",
    )
    check(rotation["replace_api_ca"], "CredentialChecksNewApiCaRequired")
    for key, address in (("api", "connect_address"), ("database", "hostaddr")):
        route = value[key]
        check(
            isinstance(route, dict)
            and set(route) == ({"port", address} | ({"ca_file"} if key == "database" else set()))
            and type(route["port"]) is int
            and 1 <= route["port"] <= 65535
            and type(route[address]) is str
            and ipaddress.ip_address(route[address]).is_loopback,
            "CredentialChecksRouteInvalid",
        )
    original = _unique_json(
        read_private(value["original_secret_file"], maximum=credentials.MAX_PRIVATE),
        "CredentialChecksOriginalSecretInvalid",
    )
    credentials.prepare_secret(original, rotation_plan)
    check(
        _data_sha256(original["data"]) == rotation["original_data_sha256"],
        "CredentialChecksOriginalSecretChanged",
    )
    check(
        read_private(value["client_ca_file"], maximum=16384)
        == decoded(rotation["desired_data"], "api-ca.pem")
        and read_private(value["database"]["ca_file"], maximum=16384)
        == decoded(rotation["desired_data"], "db-ca.pem"),
        "CredentialChecksTrustChanged",
    )
    return value, original


@contextmanager
def _memory_file(name, raw, *, writable=False):
    # Linux pilot operator only. A fixed-size sealed memfd prevents a protocol
    # trace from growing without bound or becoming a filesystem/log artifact.
    create = ctypes.CDLL(None, use_errno=True).memfd_create
    create.argtypes, create.restype = [ctypes.c_char_p, ctypes.c_uint], ctypes.c_int
    fd = create(name.encode("ascii"), 1 | 2)  # MFD_CLOEXEC | MFD_ALLOW_SEALING
    check(fd >= 0, "CredentialChecksMemoryUnavailable")
    try:
        os.fchmod(fd, 0o600)
        if writable:
            os.ftruncate(fd, MAX_TRACE)
        else:
            check(os.write(fd, raw) == len(raw), "CredentialChecksMemoryWriteFailed")
        os.lseek(fd, 0, os.SEEK_SET)
        # Linux UAPI values; some Python builds omit these wrapper constants.
        seals = 0x0004 | 0x0002 | 0x0001  # GROW | SHRINK | SEAL
        if not writable:
            seals |= 0x0008  # WRITE
        fcntl.fcntl(fd, 1033, seals)  # F_ADD_SEALS = F_LINUX_SPECIFIC_BASE + 9
        yield fd
    finally:
        os.close(fd)


def _password_error_trace(raw):
    check(len(raw) < MAX_TRACE and raw.endswith(b"\n"), "CredentialChecksAuthenticationUnknown")
    errors = []
    for line in raw.splitlines():
        fields = line.split(b"\t", 3)
        if len(fields) == 4 and fields[0] == b"B" and fields[2] == b"ErrorResponse":
            errors.append(fields)
    # SQLSTATE precedes message text in native ErrorResponse tracing. Do not
    # match a translated message, NoticeResponse or an embedded code in M.
    check(
        len(errors) == 1
        and errors[0][1].isdigit()
        and re.match(rb'^ S "[^"\r\n]*" V "FATAL" C "28P01" M "', errors[0][3]) is not None
        and errors[0][3].endswith(b" \\x00"),
        "CredentialChecksAuthenticationUnknown",
    )


def old_password_rejected(kwargs, *, timeout=5.0):
    check(pq.version() >= 140000, "CredentialChecksTraceUnsupported")
    with _memory_file("credential-auth-trace", b"", writable=True) as fd:
        connection = None
        try:
            connection = pq.PGconn.connect_start(make_conninfo(**kwargs).encode())
            connection.trace(fd)
            connection.set_trace_flags(pq.Trace.SUPPRESS_TIMESTAMPS)
            deadline = time.monotonic() + timeout
            while True:
                state = connection.connect_poll()
                if state == pq.PollingStatus.OK:
                    raise ValueError("CredentialChecksOldPasswordAccepted")
                if state == pq.PollingStatus.FAILED:
                    connection.untrace()
                    os.lseek(fd, 0, os.SEEK_SET)
                    raw = os.read(fd, MAX_TRACE).rstrip(b"\0")
                    _password_error_trace(raw)
                    return {"old_password_rejected": True, "server_sqlstate": "28P01"}
                remaining = deadline - time.monotonic()
                check(remaining > 0, "CredentialChecksAuthenticationUnknown")
                check(
                    state in {pq.PollingStatus.READING, pq.PollingStatus.WRITING},
                    "CredentialChecksAuthenticationUnknown",
                )
                select.select(
                    [connection.socket] if state == pq.PollingStatus.READING else [],
                    [connection.socket] if state == pq.PollingStatus.WRITING else [],
                    [],
                    remaining,
                )
        except ValueError:
            raise
        except Exception:
            raise ValueError("CredentialChecksAuthenticationUnknown") from None
        finally:
            if connection is not None:
                connection.untrace()
                connection.finish()


def role_positive_and_negative(kwargs, role, rotation, *, connector=psycopg.connect):
    try:
        with connector(**kwargs, autocommit=True, connect_timeout=5) as connection:
            check(
                connection.pgconn.ssl_in_use,
                "CredentialChecksDatabaseTlsMissing",
            )
            # A TLS connection via localhost pg_hba trust/certificate auth does
            # not exercise the rotated password. Native libpq reports whether
            # password authentication was actually used on this connection.
            check(
                connection.pgconn.used_password,
                "CredentialChecksPasswordAuthenticationNotUsed",
            )
            with connection.transaction():
                connection.execute("SET TRANSACTION READ ONLY")
                connection.execute("SET LOCAL statement_timeout='5s'")
                connection.execute("SET LOCAL lock_timeout='2s'")
                identity = connection.execute(
                    "SELECT current_database(),current_user,d.oid::bigint,d.datdba::bigint,"
                    "r.rolsuper,r.rolinherit,r.rolcreaterole,r.rolcreatedb,r.rolcanlogin,"
                    "r.rolreplication,r.rolbypassrls FROM pg_database d JOIN pg_roles r "
                    "ON r.rolname=current_user WHERE d.datname=current_database()"
                ).fetchone()
                check(
                    identity
                    == (
                        "gpu_platform_pilot",
                        credentials.PRINCIPALS[role],
                        rotation["desired_database"]["identity"]["database_oid"],
                        rotation["desired_database"]["identity"]["database_owner_oid"],
                        *credentials.FLAGS.values(),
                    ),
                    "CredentialChecksRoleIdentityChanged",
                )
                try:
                    schema_version = verify_schema_connection(connection)
                except RuntimeError:
                    raise ValueError("CredentialChecksSchemaChanged") from None
                check(schema_version == SCHEMA_VERSION, "CredentialChecksSchemaChanged")
                acl = connection.execute(
                    "SELECT has_schema_privilege(current_user,'control','USAGE'),"
                    "has_schema_privilege(current_user,'control','CREATE'),"
                    "has_schema_privilege(current_user,'fake_runtime','USAGE'),"
                    "has_database_privilege(current_user,current_database(),'CREATE')"
                ).fetchone()
                check(
                    acl
                    == (
                        (True, True, True, True)
                        if role == "migration"
                        else (True, False, False, False)
                    ),
                    "CredentialChecksRolePrivilegesChanged",
                )
                connection.execute("SELECT 1 FROM control.audit WHERE false").fetchall()
                try:
                    with connection.transaction():
                        connection.execute("SELECT rolpassword FROM pg_catalog.pg_authid LIMIT 0")
                except psycopg.errors.InsufficientPrivilege as error:
                    check(error.sqlstate == "42501", "CredentialChecksRoleNegativeUnknown")
                else:
                    raise ValueError("CredentialChecksRoleTooPrivileged")
        return {
            "role": role,
            "new_login_verified": True,
            "password_authentication_used": True,
            "forbidden_catalog_sqlstate": "42501",
        }
    except ValueError:
        raise
    except Exception:
        raise ValueError("CredentialChecksRoleConnectionUnknown") from None


def _api_connection(inputs, rotation, ca):
    context = ssl.create_default_context(cadata=ca.decode("ascii"))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return _LoopbackHTTPSConnection(
        f"gpu-platform-api.{rotation['namespace']}.svc.cluster.local",
        port=inputs["api"]["port"],
        connect_address=inputs["api"]["connect_address"],
        context=context,
        timeout=5,
    )


def api_health(inputs, rotation, path):
    connection = _api_connection(inputs, rotation, decoded(rotation["desired_data"], "api-ca.pem"))
    try:
        connection.connect()
        peer = connection.sock.getpeercert(binary_form=True)
        expected = ssl.PEM_cert_to_DER_cert(decoded(rotation["desired_data"], "api.crt").decode())
        check(peer == expected, "CredentialChecksApiLeafChanged")
        connection.request(
            "GET", path, headers={"Accept": "application/json", "Connection": "close"}
        )
        response = connection.getresponse()
        check(
            response.status == 200
            and response.getheader("Content-Type", "").split(";", 1)[0] == "application/json"
            and response.getheader("Transfer-Encoding") is None,
            "CredentialChecksApiHealthChanged",
        )
        length = response.getheader("Content-Length", "")
        check(
            length.isdigit() and int(length) <= MAX_RESPONSE, "CredentialChecksApiResponseInvalid"
        )
        body = response.read(MAX_RESPONSE + 1)
        check(len(body) == int(length), "CredentialChecksApiResponseInvalid")
        value = _unique_json(body, "CredentialChecksApiResponseInvalid")
        check(
            value == {"status": "alive" if path == "/health/live" else "ready", "profile": "pilot"},
            "CredentialChecksApiHealthChanged",
        )
        return {
            "path": path,
            "status": 200,
            "peer_certificate_sha256": hashlib.sha256(peer).hexdigest(),
        }
    except ssl.SSLError:
        raise ValueError("CredentialChecksApiConnectionUnknown") from None
    except ValueError:
        raise
    except Exception:
        raise ValueError("CredentialChecksApiConnectionUnknown") from None
    finally:
        connection.close()


def old_api_ca_refused(inputs, rotation, original):
    check(rotation["replace_api_ca"], "CredentialChecksNewApiCaRequired")
    connection = _api_connection(inputs, rotation, decoded(original["data"], "api-ca.pem"))
    try:
        connection.connect()
    except ssl.SSLCertVerificationError as error:
        check(error.verify_code in {18, 19, 20, 21}, "CredentialChecksOldTrustUnknown")
        return {"old_ca_current_endpoint_refused": True}
    except Exception:
        raise ValueError("CredentialChecksOldTrustUnknown") from None
    else:
        raise ValueError("CredentialChecksOldTrustAccepted")
    finally:
        connection.close()


def verify_paths(inputs, original, rotation_plan, *, current, runtime_verify):
    rotation = credentials._value(rotation_plan)
    runtime_verify()
    current()
    health = [api_health(inputs, rotation, "/health/live")]
    current()
    old_trust = old_api_ca_refused(inputs, rotation, original)
    roles = []
    with _memory_file("credential-db-ca", decoded(rotation["desired_data"], "db-ca.pem")) as ca_fd:
        for role in credentials.PROCESS_ROLES:
            current()
            kwargs = credentials._dsn(rotation["desired_data"], f"{role}.dsn")
            kwargs.update(
                hostaddr=inputs["database"]["hostaddr"],
                port=str(inputs["database"]["port"]),
                sslrootcert=f"/proc/self/fd/{ca_fd}",
                gssencmode="disable",
                ssl_min_protocol_version="TLSv1.2",
            )
            positive = role_positive_and_negative(kwargs, role, rotation)
            current()
            old = credentials._dsn(original["data"], f"{role}.dsn")["password"]
            negative = old_password_rejected({**kwargs, "password": old})
            current()
            role_positive_and_negative(kwargs, role, rotation)
            roles.append({**positive, **negative})
    current()
    health.append(api_health(inputs, rotation, "/health/ready"))
    runtime_verify()
    current()
    return {
        "step": "verify-credentials",
        "api_new_ca_and_exact_leaf_tls_verified": True,
        "api_health": health,
        **old_trust,
        "database_roles": roles,
        "database_tls_and_role_checks_verified": True,
        "all_external_clients_trust_handoff_verified": False,
        "credential_recovery_accepted": False,
        "physical_or_gpu_return_proven": False,
        "accounting_mutated": False,
    }
