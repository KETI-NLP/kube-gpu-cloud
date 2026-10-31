"""Prepare private pilot credential rotation and reconcile DB-only steps.

The CLI is offline and never applies a plan. DB helpers require an independently
authorized current administrator connection and a stopped-runtime barrier from
the operator. Neither private snapshots nor receipts authorize cluster writes,
prove physical return, or settle accounting. No new database tables are used.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import psycopg
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.adapters.postgres.database import verify_schema_connection  # noqa: E402
from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, SCHEMA_VERSION  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _private_output_directory,
    _write_new,
)
from scripts.run_release_pilot_scope_operator import _unique_json  # noqa: E402
from scripts.update_release_pilot_secret import (  # noqa: E402
    SECRET,
    _data_sha256,
    check,
    decoded,
    prepare_rotated_credentials,
)

CONTRACT = "gpu-platform-pilot-credential-rotation-plan/v1"
SNAPSHOT = "gpu-platform-pilot-credential-database-snapshot/v1"
PRINCIPALS = {role: "gp_" + role.replace("-", "_") for role in PROCESS_ROLES}
FLAGS = {
    "rolsuper": False,
    "rolinherit": True,
    "rolcreaterole": False,
    "rolcreatedb": False,
    "rolcanlogin": True,
    "rolreplication": False,
    "rolbypassrls": False,
}
PASSWORD = re.compile(r"[A-Za-z0-9._~-]{32,256}\Z")
MAX_PRIVATE = 4 * 1024 * 1024


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _b64(raw):
    return base64.b64encode(raw).decode()


def _dsn(data, name):
    try:
        return conninfo_to_dict(decoded(data, name).decode().strip())
    except (psycopg.Error, ValueError, TypeError, UnicodeError):
        raise ValueError("PilotCredentialDsnInvalid") from None


def _scram(password, *, salt=None):
    salt = secrets.token_bytes(16) if salt is None else salt
    salted = hashlib.pbkdf2_hmac("sha256", password.encode("ascii"), salt, 4096)
    stored = hashlib.sha256(hmac.digest(salted, b"Client Key", "sha256")).digest()
    server = hmac.digest(salted, b"Server Key", "sha256")
    return f"SCRAM-SHA-256$4096:{_b64(salt)}${_b64(stored)}:{_b64(server)}"


def _matches(password, verifier):
    try:
        mechanism, iteration_salt, keys = verifier.split("$")
        iterations, salt = iteration_salt.split(":")
        stored, server = keys.split(":")
        salt = base64.b64decode(salt, validate=True)
        stored = base64.b64decode(stored, validate=True)
        server = base64.b64decode(server, validate=True)
        iterations = int(iterations)
        if (
            mechanism != "SCRAM-SHA-256"
            or not PASSWORD.fullmatch(password)
            or not 4096 <= iterations <= 65536
            or not 16 <= len(salt) <= 64
            or len(stored) != 32
            or len(server) != 32
        ):
            return False
        salted = hashlib.pbkdf2_hmac("sha256", password.encode("ascii"), salt, iterations)
        expected_stored = hashlib.sha256(hmac.digest(salted, b"Client Key", "sha256")).digest()
        expected_server = hmac.digest(salted, b"Server Key", "sha256")
        return hmac.compare_digest(stored, expected_stored) and hmac.compare_digest(
            server, expected_server
        )
    except (ValueError, TypeError, AttributeError, UnicodeError):
        return False


def _private_database_snapshot(connection, *, lock=False):
    """Private catalog snapshot containing password verifiers; never print it."""
    with connection.cursor(row_factory=dict_row) as cursor:
        identity = cursor.execute(
            """SELECT s.system_identifier::text, d.oid::bigint AS database_oid,
            d.datname AS database_name,d.datdba::bigint AS database_owner_oid,
            current_user AS administrator,session_user AS session_administrator,
            r.rolsuper AS administrator_superuser
            FROM pg_control_system() s CROSS JOIN pg_database d
            JOIN pg_roles r ON r.rolname=current_user WHERE d.datname=current_database()"""
        ).fetchone()
        check(identity is not None, "PilotCredentialDatabaseIdentityInvalid")
        check(
            identity["administrator"] == identity["session_administrator"] == "postgres"
            and identity["administrator_superuser"] is True,
            "PilotCredentialDatabaseAdministratorInvalid",
        )
        verify_schema_connection(connection)
        rows = cursor.execute(
            """SELECT oid::bigint,rolname,rolpassword,rolsuper,rolinherit,rolcreaterole,
            rolcreatedb,rolcanlogin,rolreplication,rolbypassrls,rolconnlimit,
            rolvaliduntil::text FROM pg_authid WHERE rolname=ANY(%s) ORDER BY rolname"""
            + (" FOR UPDATE" if lock else ""),
            (list(PRINCIPALS.values()),),
        ).fetchall()
    return {"contract": SNAPSHOT, "identity": dict(identity), "roles": [dict(row) for row in rows]}


def _validate_snapshot(value, database_name):
    check(
        isinstance(value, dict)
        and set(value) == {"contract", "identity", "roles"}
        and value["contract"] == SNAPSHOT,
        "PilotCredentialDatabaseSnapshotInvalid",
    )
    identity = value["identity"]
    rows = value["roles"]
    check(
        isinstance(identity, dict)
        and set(identity)
        == {
            "system_identifier",
            "database_oid",
            "database_name",
            "database_owner_oid",
            "administrator",
            "session_administrator",
            "administrator_superuser",
        }
        and identity["database_name"] == database_name
        and type(identity["system_identifier"]) is str
        and identity["system_identifier"].isdigit()
        and int(identity["system_identifier"]) > 0
        and type(identity["database_oid"]) is int
        and identity["database_oid"] > 0
        and identity["administrator"] == identity["session_administrator"] == "postgres"
        and identity["administrator_superuser"] is True
        and isinstance(rows, list)
        and len(rows) == 5,
        "PilotCredentialDatabaseSnapshotInvalid",
    )
    check(
        all(isinstance(row, dict) for row in rows)
        and {row.get("rolname") for row in rows} == set(PRINCIPALS.values())
        and all(
            set(row) == {"oid", "rolname", "rolpassword", "rolconnlimit", "rolvaliduntil", *FLAGS}
            and type(row["oid"]) is int
            and row["oid"] > 0
            and type(row["rolpassword"]) is str
            and all(row.get(k) is v for k, v in FLAGS.items())
            and type(row["rolconnlimit"]) is int
            and row["rolconnlimit"] >= -1
            and (row["rolvaliduntil"] is None or type(row["rolvaliduntil"]) is str)
            for row in rows
        )
        and len({row["oid"] for row in rows}) == 5
        and next(row["oid"] for row in rows if row["rolname"] == PRINCIPALS["migration"])
        == identity["database_owner_oid"],
        "PilotCredentialDatabaseRolesInvalid",
    )


@dataclass(frozen=True, repr=False)
class PrivateRotationPlan:
    _payload: dict

    def summary(self):
        value = _value(self)
        return {
            "contract": CONTRACT,
            "plan_sha256": value["plan_sha256"],
            "secret_uid": value["secret_uid"],
            "database_pod_uid": value["database_pod_uid"],
            "roles": list(PROCESS_ROLES),
            "desired_secret_data_sha256": _data_sha256(value["desired_data"]),
            "api_certificate_sha256": _sha(decoded(value["desired_data"], "api.crt")),
            "api_ca_preserved": not value["replace_api_ca"],
            "api_ca_replacement_requested": value["replace_api_ca"],
            "compromised_api_key_recovery_requested": value["compromised_api_key"],
            "previous_api_certificate_revoked": False,
            "api_ca_sha256": _sha(decoded(value["desired_data"], "api-ca.pem")),
            "release_oidc_archive_inputs_preserved": True,
            "cluster_or_database_mutation_performed": False,
            "existing_sessions_revoked": False,
        }


def _value(plan):
    check(isinstance(plan, PrivateRotationPlan), "PilotCredentialPrivatePlanRequired")
    value = plan._payload
    check(
        isinstance(value, dict) and value.get("contract") == CONTRACT, "PilotCredentialPlanInvalid"
    )
    check(
        value.get("plan_sha256") == digest({k: v for k, v in value.items() if k != "plan_sha256"}),
        "PilotCredentialPlanChanged",
    )
    check(
        set(value)
        == {
            "contract",
            "namespace",
            "secret_uid",
            "database_pod_uid",
            "original_data_sha256",
            "desired_data",
            "original_database",
            "desired_database",
            "plan_sha256",
            "replace_api_ca",
            "compromised_api_key",
        },
        "PilotCredentialPlanInvalid",
    )
    _validate_snapshot(value["original_database"], "gpu_platform_pilot")
    check(type(value["replace_api_ca"]) is bool, "PilotCredentialCaReplacementInvalid")
    check(
        type(value["compromised_api_key"]) is bool
        and (not value["compromised_api_key"] or value["replace_api_ca"]),
        "PilotCredentialCompromiseRequiresNewApiCa",
    )
    _validate_snapshot(value["desired_database"], "gpu_platform_pilot")
    check(
        value["original_database"]["identity"] == value["desired_database"]["identity"],
        "PilotCredentialDatabaseIdentityInvalid",
    )
    original_rows = {row["rolname"]: row for row in value["original_database"]["roles"]}
    for row in value["desired_database"]["roles"]:
        check(
            {k: v for k, v in row.items() if k != "rolpassword"}
            == {k: v for k, v in original_rows[row["rolname"]].items() if k != "rolpassword"},
            "PilotCredentialDatabaseRolesInvalid",
        )
        role = next(role for role, name in PRINCIPALS.items() if name == row["rolname"])
        dsn = _dsn(value["desired_data"], f"{role}.dsn")
        check(
            dsn.get("user") == row["rolname"]
            and _matches(dsn.get("password"), row["rolpassword"])
            and row["rolpassword"] != original_rows[row["rolname"]]["rolpassword"],
            "PilotCredentialDesiredPasswordInvalid",
        )
    return value


def prepare(
    secret,
    database,
    ca_key_raw,
    *,
    namespace,
    secret_uid,
    database_pod_uid,
    now=None,
    replacement_api_ca=None,
    compromised_api_key=True,
):
    now = datetime.now(UTC) if now is None else now
    try:
        check(
            type(compromised_api_key) is bool
            and (not compromised_api_key or replacement_api_ca is not None),
            "PilotCredentialCompromiseRequiresNewApiCa",
        )
        check(
            re.fullmatch(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?", namespace) is not None,
            "PilotCredentialNamespaceInvalid",
        )
        check(
            str(UUID(secret_uid)) == secret_uid and str(UUID(database_pod_uid)) == database_pod_uid,
            "PilotCredentialTargetInvalid",
        )
        metadata = secret["metadata"]
        data = secret["data"]
        check(
            secret.get("apiVersion") == "v1"
            and secret.get("kind") == "Secret"
            and secret.get("type") == "Opaque"
            and metadata.get("name") == SECRET
            and metadata.get("namespace") == namespace
            and metadata.get("uid") == secret_uid
            and not metadata.get("deletionTimestamp")
            and type(metadata.get("resourceVersion")) is str
            and metadata["resourceVersion"],
            "PilotCredentialSecretChanged",
        )
        config = _unique_json(decoded(data, "config.json"), "PilotCredentialConfigInvalid")
        check(
            config.get("contract") == "gpu-platform-pilot-deployment/v1"
            and config.get("profile") == "pilot"
            and config.get("schema_version") == SCHEMA_VERSION
            and config["database"]["dsn_files"]
            == {role: f"/runtime/{role}.dsn" for role in PROCESS_ROLES}
            and config.get("cursor_secret_file") == "/runtime/cursor.secret",
            "PilotCredentialConfigInvalid",
        )
        old_ca = x509.load_pem_x509_certificate(decoded(data, "api-ca.pem"))
        ca = (
            old_ca
            if replacement_api_ca is None
            else x509.load_pem_x509_certificate(replacement_api_ca)
        )
        old_cert = x509.load_pem_x509_certificate(decoded(data, "api.crt"))
        old_key = serialization.load_pem_private_key(decoded(data, "api.key"), password=None)
        ca_key = serialization.load_pem_private_key(ca_key_raw, password=None)
        if not isinstance(ca_key, rsa.RSAPrivateKey) or not isinstance(old_key, rsa.RSAPrivateKey):
            raise ValueError("PilotCredentialTlsInvalid")

        def public(key):
            return key.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )

        try:
            leaf_constraints = old_cert.extensions.get_extension_for_class(
                x509.BasicConstraints
            ).value
        except x509.ExtensionNotFound:
            leaf_constraints = None
        check(
            isinstance(ca_key, rsa.RSAPrivateKey)
            and ca_key.key_size >= 2048
            and ca.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            == public(ca_key)
            and old_cert.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            == public(old_key)
            and ca.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
            and (leaf_constraints is None or not leaf_constraints.ca)
            and ca.not_valid_before_utc <= now < ca.not_valid_after_utc
            and old_cert.not_valid_before_utc <= now < old_cert.not_valid_after_utc
            and _sha(decoded(data, "api.crt")) == config["api_tls"]["certificate_sha256"],
            "PilotCredentialTlsInvalid",
        )
        old_cert.verify_directly_issued_by(old_ca)
        check(
            not compromised_api_key
            or ca.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            != old_ca.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            ),
            "PilotCredentialCompromiseRequiresNewApiCa",
        )
        names = old_cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        check(
            f"gpu-platform-api.{namespace}.svc.cluster.local"
            in names.get_values_for_type(x509.DNSName),
            "PilotCredentialTlsInvalid",
        )
        dsns = {role: _dsn(data, f"{role}.dsn") for role in PROCESS_ROLES}
        common = {k: v for k, v in dsns["migration"].items() if k not in {"user", "password"}}
        check(
            common.get("sslmode") == "verify-full"
            and common.get("sslrootcert") == "/runtime/db-ca.pem"
            and common.get("host") == f"postgres.{namespace}.svc.cluster.local"
            and common.get("port") == "5432"
            and common.get("dbname") == "gpu_platform_pilot"
            and all(
                dsn.get("user") == PRINCIPALS[role]
                and {k: v for k, v in dsn.items() if k not in {"user", "password"}} == common
                for role, dsn in dsns.items()
            )
            and _sha(decoded(data, "db-ca.pem")) == config["database"]["ca_sha256"],
            "PilotCredentialDsnInvalid",
        )
        _validate_snapshot(database, common["dbname"])
        by_name = {row["rolname"]: row for row in database["roles"]}
        check(
            all(
                _matches(dsn.get("password"), by_name[PRINCIPALS[role]]["rolpassword"])
                for role, dsn in dsns.items()
            ),
            "PilotCredentialOriginalPasswordMismatch",
        )
        desired_data = copy.deepcopy(data)
        if replacement_api_ca is not None:
            check(
                replacement_api_ca != decoded(data, "api-ca.pem"),
                "PilotCredentialCaReplacementInvalid",
            )
            desired_data["api-ca.pem"] = _b64(replacement_api_ca)
        desired_database = copy.deepcopy(database)
        desired_rows = {row["rolname"]: row for row in desired_database["roles"]}
        for role, dsn in dsns.items():
            password = secrets.token_hex(32)
            desired_data[f"{role}.dsn"] = _b64(
                make_conninfo("", **{**dsn, "password": password}).encode()
            )
            desired_rows[PRINCIPALS[role]]["rolpassword"] = _scram(password)
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        builder = (
            x509.CertificateBuilder()
            .subject_name(old_cert.subject)
            .issuer_name(ca.subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(max(old_cert.not_valid_before_utc, ca.not_valid_before_utc))
            .not_valid_after(min(old_cert.not_valid_after_utc, ca.not_valid_after_utc))
        )
        for extension in old_cert.extensions:
            value = extension.value
            if isinstance(value, x509.SubjectKeyIdentifier):
                value = x509.SubjectKeyIdentifier.from_public_key(key.public_key())
            elif isinstance(value, x509.AuthorityKeyIdentifier):
                value = x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key())
            builder = builder.add_extension(value, extension.critical)
        certificate = builder.sign(ca_key, hashes.SHA256()).public_bytes(serialization.Encoding.PEM)
        desired_data["api.crt"] = _b64(certificate)
        desired_data["api.key"] = _b64(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        desired_data["cursor.secret"] = _b64(secrets.token_urlsafe(48).encode())
        config = copy.deepcopy(config)
        config["api_tls"]["certificate_sha256"] = _sha(certificate)
        desired_data["config.json"] = _b64(canonical(config))
        payload = {
            "contract": CONTRACT,
            "namespace": namespace,
            "secret_uid": secret_uid,
            "database_pod_uid": database_pod_uid,
            "replace_api_ca": replacement_api_ca is not None,
            "compromised_api_key": compromised_api_key,
            "original_data_sha256": _data_sha256(data),
            "desired_data": desired_data,
            "original_database": copy.deepcopy(database),
            "desired_database": desired_database,
        }
        payload["plan_sha256"] = digest(payload)
        plan = PrivateRotationPlan(payload)
        prepare_secret(secret, plan)
        return plan
    except (KeyError, TypeError, AttributeError, UnicodeError, x509.ExtensionNotFound):
        raise ValueError("PilotCredentialPreparationInvalid") from None
    except ValueError as error:
        if str(error).startswith("PilotCredential"):
            raise
        raise ValueError("PilotCredentialPreparationInvalid") from None


def prepare_secret(current, plan):
    value = _value(plan)
    return prepare_rotated_credentials(
        current,
        value["desired_data"],
        namespace=value["namespace"],
        expected_uid=value["secret_uid"],
        expected_original_data_sha256=value["original_data_sha256"],
        replace_api_ca=value["replace_api_ca"],
    )


def rotate_database(connection, plan):
    """Atomic role-password CAS, or read-only reconcile after a lost commit response.

    This is not session revocation and never modifies platform/control tables.
    Live subject/target/access and runtime Pod0 barrier must be verified outside
    this DB transaction by the authorized operator. There is no apply CLI.
    """
    value = _value(plan)
    check(
        connection.info.transaction_status == TransactionStatus.IDLE,
        "PilotCredentialDatabaseTransactionAlreadyActive",
    )
    changed = False
    try:
        with connection.transaction():
            connection.execute("SET LOCAL lock_timeout='2s'")
            connection.execute("SET LOCAL statement_timeout='5s'")
            current = _private_database_snapshot(connection, lock=True)
            check(
                current in (value["original_database"], value["desired_database"]),
                "PilotCredentialDatabaseDrift",
            )
            if current == value["original_database"]:
                for row in value["desired_database"]["roles"]:
                    connection.execute(
                        sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                            sql.Identifier(row["rolname"]), sql.Literal(row["rolpassword"])
                        )
                    )
                changed = True
            check(
                _private_database_snapshot(connection) == value["desired_database"],
                "PilotCredentialDatabaseAfterChanged",
            )
    except psycopg.Error:
        raise ValueError("PilotCredentialDatabaseStepFailedOrOutcomeUnknown") from None
    return {
        "plan_sha256": value["plan_sha256"],
        "database_passwords_committed": True,
        "roles_altered": 5 if changed else 0,
        "reconciled_without_alter": not changed,
        "existing_sessions_revoked": False,
        "platform_accounting_mutated": False,
    }


def request_database_session_revocation(connection, plan):
    """Request termination only for exact current PID/start/role identities.

    The operator must revalidate live authority/target and runtime Pod0 before
    this step. Termination is not transactional: a later error can leave partial
    effects. Never infer absence from signal acceptance; use the read-only check.
    """
    value = _value(plan)
    check(
        connection.info.transaction_status == TransactionStatus.IDLE,
        "PilotCredentialDatabaseTransactionAlreadyActive",
    )
    requested = 0
    try:
        with connection.transaction():
            connection.execute("SET LOCAL lock_timeout='2s'")
            connection.execute("SET LOCAL statement_timeout='5s'")
            check(
                _private_database_snapshot(connection, lock=True) == value["desired_database"],
                "PilotCredentialDatabaseDrift",
            )
            with connection.cursor(row_factory=dict_row) as cursor:
                rows = cursor.execute(
                    "SELECT pid,backend_start,usename FROM pg_stat_activity "
                    "WHERE usename=ANY(%s) AND pid<>pg_backend_pid() ORDER BY pid",
                    (list(PRINCIPALS.values()),),
                ).fetchall()
                for row in rows:
                    cursor.execute("SELECT pg_stat_clear_snapshot()")
                    result = cursor.execute(
                        "SELECT pg_terminate_backend(pid) AS requested FROM pg_stat_activity "
                        "WHERE pid=%s AND backend_start=%s AND usename=%s AND usename=ANY(%s)",
                        (
                            row["pid"],
                            row["backend_start"],
                            row["usename"],
                            list(PRINCIPALS.values()),
                        ),
                    ).fetchone()
                    requested += bool(result and result["requested"])
    except psycopg.Error:
        raise ValueError(
            "PilotCredentialSessionRevocationPartiallyAppliedOrOutcomeUnknown"
        ) from None
    return {
        "plan_sha256": value["plan_sha256"],
        "session_termination_requests_accepted": requested,
        "role_sessions_absence_proven": False,
        "physical_or_gpu_return_proven": False,
        "platform_accounting_mutated": False,
    }


def verify_database_sessions_absent(connection, plan):
    """Observe current database roles and connections; no terminate/retry/write."""
    value = _value(plan)
    check(
        connection.info.transaction_status == TransactionStatus.IDLE,
        "PilotCredentialDatabaseTransactionAlreadyActive",
    )
    try:
        with connection.transaction():
            connection.execute("SET TRANSACTION READ ONLY")
            connection.execute("SET LOCAL statement_timeout='5s'")
            check(
                _private_database_snapshot(connection) == value["desired_database"],
                "PilotCredentialDatabaseDrift",
            )
            with connection.cursor(row_factory=dict_row) as cursor:
                count = cursor.execute(
                    "SELECT count(*) AS count FROM pg_stat_activity WHERE usename=ANY(%s)",
                    (list(PRINCIPALS.values()),),
                ).fetchone()["count"]
    except psycopg.Error:
        raise ValueError("PilotCredentialSessionVerificationFailed") from None
    return {
        "plan_sha256": value["plan_sha256"],
        "credential_role_sessions": count,
        "role_sessions_absence_proven": count == 0,
        "physical_or_gpu_return_proven": False,
        "platform_accounting_mutated": False,
    }


def write_plan(directory, secret, plan):
    value = _value(plan)
    request, _summary = prepare_secret(secret, plan)
    path = Path(directory)
    check(
        path.is_absolute() and ".." not in path.parts and path.resolve() == path,
        "PilotCredentialDirectoryInvalid",
    )
    directory = _private_output_directory(path)
    _write_new(directory / "rotation.private.json", canonical(value), 0o600)
    _write_new(directory / "secret-request.private.json", canonical(request), 0o600)
    _write_new(directory / "summary.json", canonical(plan.summary()), 0o600)
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return plan.summary()


def load_plan(path, *, expected_sha256):
    value = _unique_json(read_private(path, maximum=MAX_PRIVATE), "PilotCredentialPlanInvalid")
    plan = PrivateRotationPlan(value)
    _value(plan)
    check(value["plan_sha256"] == expected_sha256, "PilotCredentialPlanChanged")
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--secret-snapshot", required=True)
    parser.add_argument("--database-snapshot", required=True)
    parser.add_argument("--api-ca-key-file", required=True)
    parser.add_argument("--replacement-api-ca-file")
    parser.add_argument(
        "--planned-rotation",
        action="store_true",
        help="Routine rotation only; does not revoke a compromised API certificate.",
    )
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--secret-uid", required=True)
    parser.add_argument("--database-pod-uid", required=True)
    parser.add_argument("--output-directory", required=True)
    args = parser.parse_args()
    try:
        secret = _unique_json(
            read_private(args.secret_snapshot, maximum=MAX_PRIVATE),
            "PilotCredentialSecretSnapshotInvalid",
        )
        database = _unique_json(
            read_private(args.database_snapshot, maximum=MAX_PRIVATE),
            "PilotCredentialDatabaseSnapshotInvalid",
        )
        plan = prepare(
            secret,
            database,
            read_private(args.api_ca_key_file, maximum=16384),
            namespace=args.namespace,
            secret_uid=args.secret_uid,
            database_pod_uid=args.database_pod_uid,
            replacement_api_ca=(
                read_private(args.replacement_api_ca_file, maximum=16384)
                if args.replacement_api_ca_file
                else None
            ),
            compromised_api_key=not args.planned_rotation,
        )
        result = write_plan(args.output_directory, secret, plan)
    except Exception:
        parser.error("PilotCredentialPreparationFailed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
