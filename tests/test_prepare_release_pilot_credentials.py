import base64
import copy
import hashlib
import json
import os
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from gpu_platform.adapters.postgres.bootstrap import seed
from gpu_platform.adapters.postgres.database import migrate, provision_pilot_roles
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform.entrypoints.restore_database_audit import _table_state
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.rows import dict_row

from scripts import prepare_release_pilot_credentials as rotation
from scripts.local_postgres import LocalPostgres
from scripts.update_release_pilot_secret import CREDENTIAL_KEYS, decoded

NOW = datetime.now(UTC).replace(microsecond=0)
PASSWORDS = {role: f"{index:064x}" for index, role in enumerate(rotation.PROCESS_ROLES, 1)}


def pem_key(key):
    return key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )


def encoded(value):
    return base64.b64encode(value.encode() if isinstance(value, str) else value).decode()


@pytest.fixture(scope="module")
def tls():
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    api_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "fixture-ca")])
    ca = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(NOW - timedelta(days=1))
        .not_valid_after(NOW + timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
        .sign(ca_key, hashes.SHA256())
    )
    name = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "gpu-platform-api.pilot.svc.cluster.local")]
    )
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(ca_name)
        .public_key(api_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(NOW - timedelta(hours=1))
        .not_valid_after(NOW + timedelta(days=30, seconds=1))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("gpu-platform-api.pilot.svc.cluster.local")]),
            False,
        )
        .sign(ca_key, hashes.SHA256())
    )
    return (
        ca.public_bytes(serialization.Encoding.PEM),
        pem_key(ca_key),
        certificate.public_bytes(serialization.Encoding.PEM),
        pem_key(api_key),
    )


def fixture_secret(tls):
    ca, ca_key, certificate, api_key = tls
    config = {
        "contract": "gpu-platform-pilot-deployment/v1",
        "profile": "pilot",
        "schema_version": SCHEMA_VERSION,
        "release": {"manifest_sha256": "a" * 64},
        "database": {
            "ca_sha256": hashlib.sha256(b"fixture-db-ca").hexdigest(),
            "dsn_files": {role: f"/runtime/{role}.dsn" for role in rotation.PROCESS_ROLES},
        },
        "api_tls": {"certificate_sha256": hashlib.sha256(certificate).hexdigest()},
        "cursor_secret_file": "/runtime/cursor.secret",
        "oidc": {"issuer": "https://fixture.invalid"},
        "observation_archive": {"root": "/runtime/archive", "store_id": str(uuid4())},
    }
    data = {
        "config.json": encoded(json.dumps(config)),
        "api-ca.pem": encoded(ca),
        "api.crt": encoded(certificate),
        "api.key": encoded(api_key),
        "db-ca.pem": encoded("fixture-db-ca"),
        "cursor.secret": encoded("x" * 64),
        "release.json": encoded("unchanged-release"),
        "oidc-ca.pem": encoded("oidc-ca"),
        "bootstrap.json": encoded("unchanged-bootstrap"),
        "catalog.json": encoded("catalog"),
    }
    for role in rotation.PROCESS_ROLES:
        data[f"{role}.dsn"] = encoded(
            make_conninfo(
                host="postgres.pilot.svc.cluster.local",
                port="5432",
                dbname="gpu_platform_pilot",
                user=rotation.PRINCIPALS[role],
                password=PASSWORDS[role],
                sslmode="verify-full",
                sslrootcert="/runtime/db-ca.pem",
                gssencmode="disable",
            )
        )
    secret = {
        "apiVersion": "v1",
        "kind": "Secret",
        "type": "Opaque",
        "metadata": {
            "name": rotation.SECRET,
            "namespace": "pilot",
            "uid": str(uuid4()),
            "resourceVersion": "42",
        },
        "data": data,
    }
    return secret, ca_key


def synthetic_database():
    return {
        "contract": rotation.SNAPSHOT,
        "identity": {
            "system_identifier": "12345",
            "database_oid": 999,
            "database_name": "gpu_platform_pilot",
            "database_owner_oid": 100,
            "administrator": "postgres",
            "session_administrator": "postgres",
            "administrator_superuser": True,
        },
        "roles": sorted(
            [
                {
                    "oid": 100 + index,
                    "rolname": rotation.PRINCIPALS[role],
                    "rolpassword": rotation._scram(PASSWORDS[role], salt=b"a" * 16),
                    "rolconnlimit": -1,
                    "rolvaliduntil": None,
                    **rotation.FLAGS,
                }
                for index, role in enumerate(rotation.PROCESS_ROLES)
            ],
            key=lambda row: row["rolname"],
        ),
    }


def make_plan(tls, *, database=None):
    secret, ca_key = fixture_secret(tls)
    database = synthetic_database() if database is None else database
    plan = rotation.prepare(
        secret,
        database,
        ca_key,
        namespace="pilot",
        secret_uid=secret["metadata"]["uid"],
        database_pod_uid=str(uuid4()),
        now=NOW,
        compromised_api_key=False,
    )
    return secret, plan


@pytest.mark.parametrize(
    "schema_version", [*range(SCHEMA_VERSION - 5, SCHEMA_VERSION), SCHEMA_VERSION + 1]
)
def test_noncurrent_schema_rejected_before_key_parsing_or_generation(
    tls, monkeypatch, schema_version
):
    secret, ca_key = fixture_secret(tls)
    config = json.loads(base64.b64decode(secret["data"]["config.json"]))
    config["schema_version"] = schema_version
    secret["data"]["config.json"] = encoded(json.dumps(config))
    before = copy.deepcopy(secret)

    def unexpected(*args, **kwargs):
        pytest.fail("noncurrent schema must be rejected before key parsing or generation")

    monkeypatch.setattr(rotation.x509, "load_pem_x509_certificate", unexpected)
    with pytest.raises(ValueError, match="^PilotCredentialConfigInvalid$"):
        rotation.prepare(
            secret,
            {},
            ca_key,
            namespace="pilot",
            secret_uid=secret["metadata"]["uid"],
            database_pod_uid=str(uuid4()),
            now=NOW,
            compromised_api_key=False,
        )
    assert secret == before


def test_offline_rotation_changes_only_exact_credentials_and_preserves_ca_tls_scope(tls):
    secret, plan = make_plan(tls)
    old = copy.deepcopy(secret)
    request, summary = rotation.prepare_secret(secret, plan)
    desired = request["data"]
    assert {key for key in desired if desired[key] != secret["data"][key]} == CREDENTIAL_KEYS | {
        "config.json"
    }
    for role in rotation.PROCESS_ROLES:
        before = conninfo_to_dict(decoded(secret["data"], f"{role}.dsn").decode())
        after = conninfo_to_dict(decoded(desired, f"{role}.dsn").decode())
        assert {k: v for k, v in before.items() if k != "password"} == {
            k: v for k, v in after.items() if k != "password"
        }
        assert len(after["password"]) == 64 and after["password"] != before["password"]
    ca = x509.load_pem_x509_certificate(decoded(desired, "api-ca.pem"))
    cert = x509.load_pem_x509_certificate(decoded(desired, "api.crt"))
    before_cert = x509.load_pem_x509_certificate(decoded(secret["data"], "api.crt"))
    cert.verify_directly_issued_by(ca)
    assert cert.subject == before_cert.subject and list(cert.extensions) == list(
        before_cert.extensions
    )
    assert cert.not_valid_after_utc == ca.not_valid_after_utc
    assert secret == old and summary["state"] == "original"
    assert summary["database_passwords_verified"] is False
    assert "PRIVATE KEY" not in repr(plan)
    assert not isinstance(plan, dict)
    with pytest.raises(TypeError):
        json.dumps(plan)
    public = json.dumps(plan.summary())
    assert all(value not in public for value in desired.values())
    assert all(PASSWORDS[role] not in public for role in rotation.PROCESS_ROLES)


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "schema",
        "dsn_role",
        "ssl",
        "host",
        "password",
        "flags",
        "owner",
        "system",
        "duplicate_role",
        "expired",
    ],
)
def test_prepare_refuses_target_tls_database_or_password_drift(tls, fault):
    secret, ca_key = fixture_secret(tls)
    database = synthetic_database()
    now = NOW
    if fault == "uid":
        secret["metadata"]["uid"] = str(uuid4())
    elif fault == "schema":
        config = json.loads(decoded(secret["data"], "config.json"))
        config["schema_version"] = 61
        secret["data"]["config.json"] = encoded(json.dumps(config))
    elif fault in {"dsn_role", "ssl", "host", "password"}:
        dsn = conninfo_to_dict(decoded(secret["data"], "api.dsn").decode())
        key, value = {
            "dsn_role": ("user", "postgres"),
            "ssl": ("sslmode", "disable"),
            "host": ("host", "foreign.invalid"),
            "password": ("password", "z" * 64),
        }[fault]
        dsn[key] = value
        secret["data"]["api.dsn"] = encoded(make_conninfo("", **dsn))
    elif fault == "flags":
        database["roles"][0]["rolsuper"] = True
    elif fault == "owner":
        database["identity"]["database_owner_oid"] += 1
    elif fault == "system":
        database["identity"]["system_identifier"] = "0"
    elif fault == "duplicate_role":
        database["roles"][0] = copy.deepcopy(database["roles"][1])
    else:
        now += timedelta(days=31)
    with pytest.raises(ValueError):
        rotation.prepare(
            secret,
            database,
            ca_key,
            namespace="pilot",
            secret_uid=str(uuid4()) if fault == "uid" else secret["metadata"]["uid"],
            database_pod_uid=str(uuid4()),
            now=now,
            compromised_api_key=False,
        )


@pytest.mark.parametrize("fault", ["ca_key", "api_key", "certificate"])
def test_tls_key_mismatch_refuses_without_logging_private_values(tls, fault):
    secret, ca_key = fixture_secret(tls)
    foreign = pem_key(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    if fault == "ca_key":
        ca_key = foreign
    elif fault == "api_key":
        secret["data"]["api.key"] = encoded(foreign)
    else:
        secret["data"]["api.crt"] = encoded("malformed-public-cert")
    with pytest.raises(ValueError) as caught:
        rotation.prepare(
            secret,
            synthetic_database(),
            ca_key,
            namespace="pilot",
            secret_uid=secret["metadata"]["uid"],
            database_pod_uid=str(uuid4()),
            now=NOW,
            compromised_api_key=False,
        )
    assert str(caught.value).startswith("PilotCredential")
    assert "PRIVATE KEY" not in str(caught.value)


def test_secret_reconcile_after_lost_replace_response_and_stale_concurrent_write(tls):
    secret, plan = make_plan(tls)
    request, _ = rotation.prepare_secret(secret, plan)
    after = copy.deepcopy(request)
    after["metadata"]["resourceVersion"] = "43"
    same, summary = rotation.prepare_secret(after, plan)
    assert summary["state"] == "desired" and same["data"] == request["data"]
    for key in ("oidc-ca.pem", "cursor.secret", "api.dsn"):
        changed = copy.deepcopy(after)
        changed["data"][key] = encoded("foreign-private-fixture")
        with pytest.raises(ValueError, match="PilotCredentialSecretDrift"):
            rotation.prepare_secret(changed, plan)


@pytest.mark.parametrize("fault", ["namespace", "uid", "deleting", "rv"])
def test_secret_cas_target_replacement_refuses(tls, fault):
    secret, plan = make_plan(tls)
    if fault == "namespace":
        secret["metadata"]["namespace"] = "foreign"
    elif fault == "uid":
        secret["metadata"]["uid"] = str(uuid4())
    elif fault == "deleting":
        secret["metadata"]["deletionTimestamp"] = "now"
    else:
        secret["metadata"]["resourceVersion"] = ""
    with pytest.raises(ValueError, match="PilotCredentialSecretChanged"):
        rotation.prepare_secret(secret, plan)


def test_private_plan_reopen_exact_pin_and_no_regeneration_on_existing_directory(tls, tmp_path):
    secret, plan = make_plan(tls)
    directory = tmp_path / "rotation"
    summary = rotation.write_plan(directory, secret, plan)
    assert directory.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in directory.iterdir())
    loaded = rotation.load_plan(
        directory / "rotation.private.json", expected_sha256=summary["plan_sha256"]
    )
    assert loaded.summary() == summary
    with pytest.raises(FileExistsError):
        rotation.write_plan(directory, secret, plan)
    with pytest.raises(ValueError, match="PilotCredentialPlanChanged"):
        rotation.load_plan(directory / "rotation.private.json", expected_sha256="a" * 64)
    plan._payload["desired_data"]["api.key"] = encoded("changed-private-value")
    with pytest.raises(ValueError, match="PilotCredentialPlanChanged"):
        plan.summary()


@pytest.mark.parametrize("fault", ["mode", "symlink", "hardlink", "duplicate_json"])
def test_plan_file_requires_private_regular_unique_json(tls, tmp_path, fault):
    secret, plan = make_plan(tls)
    directory = tmp_path / "rotation"
    rotation.write_plan(directory, secret, plan)
    path = directory / "rotation.private.json"
    if fault == "mode":
        path.chmod(0o644)
    elif fault == "symlink":
        other = directory / "other"
        path.rename(other)
        path.symlink_to(other)
    elif fault == "hardlink":
        os.link(path, directory / "other")
    else:
        path.write_bytes(b'{"contract":"x","contract":"y"}')
    with pytest.raises(ValueError):
        rotation.load_plan(path, expected_sha256=plan.summary()["plan_sha256"])


@pytest.fixture(scope="module")
def database_server():
    with tempfile.TemporaryDirectory(prefix="gp251-db-") as directory:
        instance = LocalPostgres(Path(directory))
        try:
            root_dsn = instance.start()
            with psycopg.connect(root_dsn, autocommit=True) as c:
                c.execute("SET password_encryption='scram-sha-256'")
                for role, principal in rotation.PRINCIPALS.items():
                    c.execute(
                        sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                            sql.Identifier(principal), sql.Literal(PASSWORDS[role])
                        )
                    )
                c.execute("CREATE DATABASE gpu_platform_pilot OWNER gp_migration")
            (instance.data / "pg_hba.conf").write_text(
                "local all postgres trust\nlocal all all scram-sha-256\n", encoding="utf-8"
            )
            with psycopg.connect(root_dsn, autocommit=True) as c:
                c.execute("SELECT pg_reload_conf()")
            admin_dsn = make_conninfo(root_dsn, dbname="gpu_platform_pilot")
            migration_dsn = make_conninfo(
                admin_dsn, user="gp_migration", password=PASSWORDS["migration"]
            )
            migrate(migration_dsn)
            provision_pilot_roles(migration_dsn, rotation.PRINCIPALS)
            seed(
                migration_dsn,
                {
                    "alice": "rotation-fixture-alice",
                    "bob": "rotation-fixture-bob",
                    "operator": "rotation-fixture-admin",
                },
                "local",
            )
            yield instance, admin_dsn
        finally:
            instance.stop()


@pytest.fixture
def database(database_server):
    _instance, dsn = database_server
    with psycopg.connect(dsn, autocommit=True, row_factory=dict_row) as connection:
        for role, principal in rotation.PRINCIPALS.items():
            connection.execute(
                sql.SQL("ALTER ROLE {} NOSUPERUSER LOGIN PASSWORD {}").format(
                    sql.Identifier(principal), sql.Literal(PASSWORDS[role])
                )
            )
        yield connection, dsn


def test_fresh_database_atomic_password_change_old_login_refusal_and_reopen(
    tls, database, tmp_path
):
    connection, dsn = database
    old_snapshot = rotation._private_database_snapshot(connection)
    secret, plan = make_plan(tls, database=old_snapshot)
    before = _table_state(connection)
    receipt = rotation.rotate_database(connection, plan)
    assert receipt["roles_altered"] == 5 and receipt["existing_sessions_revoked"] is False
    assert _table_state(connection) == before
    rotation.write_plan(tmp_path / "rotation", secret, plan)
    loaded = rotation.load_plan(
        tmp_path / "rotation/rotation.private.json", expected_sha256=plan.summary()["plan_sha256"]
    )
    with psycopg.connect(dsn, autocommit=True) as fresh_admin:
        replay = rotation.rotate_database(fresh_admin, loaded)
    assert replay["roles_altered"] == 0 and replay["reconciled_without_alter"] is True
    desired, _ = rotation.prepare_secret(secret, loaded)
    for role, principal in rotation.PRINCIPALS.items():
        with pytest.raises(psycopg.OperationalError):
            psycopg.connect(
                make_conninfo(dsn, user=principal, password=PASSWORDS[role]), connect_timeout=2
            )
        password = conninfo_to_dict(decoded(desired["data"], f"{role}.dsn").decode())["password"]
        with psycopg.connect(make_conninfo(dsn, user=principal, password=password)) as runtime:
            assert runtime.execute("SELECT current_user").fetchone()[0] == principal


def test_active_old_connection_is_not_revoked_by_password_commit(tls, database):
    connection, dsn = database
    secret, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    with psycopg.connect(make_conninfo(dsn, user="gp_api", password=PASSWORDS["api"])) as old:
        receipt = rotation.rotate_database(connection, plan)
        assert receipt["existing_sessions_revoked"] is False
        assert old.execute("SELECT current_user").fetchone()[0] == "gp_api"
    assert rotation.prepare_secret(secret, plan)[1]["database_passwords_verified"] is False


@pytest.mark.parametrize("fault", ["role_password", "role_flags", "partial", "identity"])
def test_database_drift_refuses_without_overwriting_any_other_role(tls, database, fault):
    connection, _dsn = database
    _, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    if fault == "role_password":
        connection.execute("ALTER ROLE gp_api PASSWORD 'foreign-fixture-password'")
    elif fault == "role_flags":
        connection.execute("ALTER ROLE gp_api SUPERUSER")
    elif fault == "partial":
        row = plan._payload["desired_database"]["roles"][0]
        connection.execute(
            sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(row["rolname"]), sql.Literal(row["rolpassword"])
            )
        )
    else:
        plan._payload["original_database"]["identity"]["system_identifier"] = "12345"
        plan._payload["desired_database"]["identity"]["system_identifier"] = "12345"
        plan._payload["plan_sha256"] = rotation.digest(
            {k: v for k, v in plan._payload.items() if k != "plan_sha256"}
        )
    before = rotation._private_database_snapshot(connection)
    with pytest.raises(ValueError, match="PilotCredentialDatabaseDrift"):
        rotation.rotate_database(connection, plan)
    assert rotation._private_database_snapshot(connection) == before


def test_cli_invalid_private_input_never_echoes_material(tmp_path):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    marker = "fixture-never-echo-this-password"
    for name in ("secret", "database", "key"):
        (private / name).write_text(marker)
        (private / name).chmod(0o600)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.prepare_release_pilot_credentials",
            "--secret-snapshot",
            str(private / "secret"),
            "--database-snapshot",
            str(private / "database"),
            "--api-ca-key-file",
            str(private / "key"),
            "--namespace",
            "pilot",
            "--secret-uid",
            str(uuid4()),
            "--database-pod-uid",
            str(uuid4()),
            "--output-directory",
            str(private / "output"),
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2 and marker.encode() not in result.stdout + result.stderr
    assert not (private / "output").exists()


def test_explicit_new_ca_never_changes_db_ca_oidc_or_signing_key_custody(tls):
    secret, _old_key = fixture_secret(tls)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "reviewed-replacement-ca")])
    ca = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(NOW - timedelta(minutes=5))
        .not_valid_after(NOW + timedelta(days=20))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
        .sign(key, hashes.SHA256())
    ).public_bytes(serialization.Encoding.PEM)
    plan = rotation.prepare(
        secret,
        synthetic_database(),
        pem_key(key),
        namespace="pilot",
        secret_uid=secret["metadata"]["uid"],
        database_pod_uid=str(uuid4()),
        now=NOW,
        replacement_api_ca=ca,
    )
    request, summary = rotation.prepare_secret(secret, plan)
    assert summary["api_ca_replacement_requested"] is True
    assert plan.summary()["api_ca_preserved"] is False
    for field in ("db-ca.pem", "oidc-ca.pem", "release.json", "bootstrap.json"):
        assert request["data"][field] == secret["data"][field]
    certificate = x509.load_pem_x509_certificate(decoded(request["data"], "api.crt"))
    certificate.verify_directly_issued_by(x509.load_pem_x509_certificate(ca))
    assert certificate.not_valid_after_utc == NOW + timedelta(days=20)
    assert encoded(pem_key(key)) not in json.dumps(plan._payload)
    with pytest.raises(ValueError, match="PilotCredentialConfigChanged"):
        rotation.prepare_rotated_credentials(
            secret,
            request["data"],
            namespace="pilot",
            expected_uid=secret["metadata"]["uid"],
            expected_original_data_sha256=rotation._data_sha256(secret["data"]),
        )


@pytest.mark.parametrize("replacement", ["absent", "same_ca_key"])
def test_compromised_key_cannot_use_original_trust_key(tls, replacement):
    secret, ca_key_raw = fixture_secret(tls)
    replacement_ca = None
    if replacement == "same_ca_key":
        key = serialization.load_pem_private_key(ca_key_raw, password=None)
        old_ca = x509.load_pem_x509_certificate(tls[0])
        replacement_ca = (
            x509.CertificateBuilder()
            .subject_name(old_ca.subject)
            .issuer_name(old_ca.subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(NOW - timedelta(hours=1))
            .not_valid_after(NOW + timedelta(days=20))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
            .sign(key, hashes.SHA256())
        ).public_bytes(serialization.Encoding.PEM)
    with pytest.raises(ValueError, match="PilotCredentialCompromiseRequiresNewApiCa"):
        rotation.prepare(
            secret,
            synthetic_database(),
            ca_key_raw,
            namespace="pilot",
            secret_uid=secret["metadata"]["uid"],
            database_pod_uid=str(uuid4()),
            now=NOW,
            replacement_api_ca=replacement_ca,
        )


def memory_tls_handshake(ca, certificate, key, directory):
    """Real OpenSSL handshake over MemoryBIO; no network or pilot credentials."""
    directory.mkdir(mode=0o700)
    cert_path, key_path = directory / "cert.pem", directory / "key.pem"
    cert_path.write_bytes(certificate)
    key_path.write_bytes(key)
    cert_path.chmod(0o600)
    key_path.chmod(0o600)
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.load_cert_chain(cert_path, key_path)
    client_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    client_context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    client_context.load_verify_locations(cadata=ca.decode())
    server_in, server_out = ssl.MemoryBIO(), ssl.MemoryBIO()
    client_in, client_out = ssl.MemoryBIO(), ssl.MemoryBIO()
    server = server_context.wrap_bio(server_in, server_out, server_side=True)
    client = client_context.wrap_bio(
        client_in, client_out, server_hostname="gpu-platform-api.pilot.svc.cluster.local"
    )
    complete = [False, False]
    for _ in range(20):
        for index, (endpoint, output, other_input) in enumerate(
            ((client, client_out, server_in), (server, server_out, client_in))
        ):
            if not complete[index]:
                try:
                    endpoint.do_handshake()
                    complete[index] = True
                except ssl.SSLWantReadError:
                    pass
            data = output.read()
            if data:
                other_input.write(data)
        if all(complete):
            return
    pytest.fail("fixture TLS handshake did not complete")


def test_same_ca_rotation_does_not_revoke_old_leaf_and_new_trust_rejects_it(tls, tmp_path):
    secret, plan = make_plan(tls)
    desired, _ = rotation.prepare_secret(secret, plan)
    assert plan.summary()["compromised_api_key_recovery_requested"] is False
    assert plan.summary()["previous_api_certificate_revoked"] is False
    memory_tls_handshake(tls[0], tls[2], tls[3], tmp_path / "old")
    memory_tls_handshake(
        tls[0],
        decoded(desired["data"], "api.crt"),
        decoded(desired["data"], "api.key"),
        tmp_path / "planned-new",
    )
    new_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "new-fixture-trust")])
    new_ca = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(new_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(NOW - timedelta(hours=1))
        .not_valid_after(NOW + timedelta(days=20))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
        .sign(new_key, hashes.SHA256())
    ).public_bytes(serialization.Encoding.PEM)
    with pytest.raises(ssl.SSLCertVerificationError):
        memory_tls_handshake(new_ca, tls[2], tls[3], tmp_path / "rejected-old")
    recovery = rotation.prepare(
        secret,
        synthetic_database(),
        pem_key(new_key),
        namespace="pilot",
        secret_uid=secret["metadata"]["uid"],
        database_pod_uid=str(uuid4()),
        now=NOW,
        replacement_api_ca=new_ca,
    )
    request, _ = rotation.prepare_secret(secret, recovery)
    memory_tls_handshake(
        new_ca,
        decoded(request["data"], "api.crt"),
        decoded(request["data"], "api.key"),
        tmp_path / "recovery-new",
    )
    assert recovery.summary()["previous_api_certificate_revoked"] is False


def test_secret_rotation_preserves_ownership_finalizers_and_immutable_false(tls):
    secret, plan = make_plan(tls)
    secret["metadata"].update(
        {
            "ownerReferences": [
                {
                    "apiVersion": "v1",
                    "kind": "ConfigMap",
                    "name": "owner",
                    "uid": str(uuid4()),
                    "controller": True,
                }
            ],
            "finalizers": ["fixture.invalid/preserve"],
            "annotations": {"fixture.invalid/note": "preserve"},
        }
    )
    secret["immutable"] = False
    request, _ = rotation.prepare_secret(secret, plan)
    assert request["metadata"] == secret["metadata"] and request["immutable"] is False
    request["metadata"]["finalizers"].append("fixture.invalid/independent-copy")
    assert len(secret["metadata"]["finalizers"]) == 1
    secret["immutable"] = True
    with pytest.raises(ValueError, match="PilotCredentialSecretImmutable"):
        rotation.prepare_secret(secret, plan)


def test_output_symlink_parent_refuses_before_any_private_write(tls, tmp_path):
    secret, plan = make_plan(tls)
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    with pytest.raises(ValueError, match="PilotCredentialDirectoryInvalid"):
        rotation.write_plan(link / "rotation", secret, plan)
    assert list(real.iterdir()) == []


class FaultConnection:
    def __init__(self, connection, *, fail_alter=None, lose_commit=False):
        self.connection = connection
        self.fail_alter = fail_alter
        self.lose_commit = lose_commit
        self.alters = 0

    def __getattr__(self, key):
        return getattr(self.connection, key)

    def execute(self, query, *args, **kwargs):
        text = query.as_string(self.connection) if isinstance(query, sql.Composed) else query
        if text.startswith("ALTER ROLE"):
            self.alters += 1
            if self.alters == self.fail_alter:
                raise psycopg.OperationalError("synthetic failure before role update")
        return self.connection.execute(query, *args, **kwargs)

    @contextmanager
    def transaction(self):
        with self.connection.transaction():
            yield
        if self.lose_commit:
            raise psycopg.OperationalError("synthetic response loss after actual fixture commit")


def test_third_role_failure_rolls_back_all_passwords_and_preserves_graph(tls, database):
    connection, _dsn = database
    before_roles = rotation._private_database_snapshot(connection)
    _, plan = make_plan(tls, database=before_roles)
    before_graph = _table_state(connection)
    with pytest.raises(ValueError, match="PilotCredentialDatabaseStepFailedOrOutcomeUnknown"):
        rotation.rotate_database(FaultConnection(connection, fail_alter=3), plan)
    assert rotation._private_database_snapshot(connection) == before_roles
    assert _table_state(connection) == before_graph
    assert rotation.rotate_database(connection, plan)["roles_altered"] == 5


def test_fixture_commit_response_loss_reopens_and_reconciles_without_alter(tls, database):
    connection, dsn = database
    _, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    lost = FaultConnection(connection, lose_commit=True)
    with pytest.raises(ValueError, match="PilotCredentialDatabaseStepFailedOrOutcomeUnknown"):
        rotation.rotate_database(lost, plan)
    assert lost.alters == 5
    with psycopg.connect(dsn, autocommit=True) as reopened:
        retry = FaultConnection(reopened)
        result = rotation.rotate_database(retry, plan)
        assert result["roles_altered"] == retry.alters == 0


def test_two_competing_operators_rotate_exactly_one_set(tls, database):
    connection, dsn = database
    _, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    barrier = threading.Barrier(2)

    def run():
        with psycopg.connect(dsn, autocommit=True) as current:
            barrier.wait(timeout=5)
            return rotation.rotate_database(current, plan)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.submit(run), pool.submit(run)
        results = [first.result(timeout=10), second.result(timeout=10)]
    assert sorted(value["roles_altered"] for value in results) == [0, 5]


def test_outer_transaction_refuses_before_any_password_change(tls, database):
    connection, _dsn = database
    before = rotation._private_database_snapshot(connection)
    _, plan = make_plan(tls, database=before)
    with connection.transaction():
        with pytest.raises(ValueError, match="PilotCredentialDatabaseTransactionAlreadyActive"):
            rotation.rotate_database(connection, plan)
    assert rotation._private_database_snapshot(connection) == before


def test_non_administrator_cannot_use_rotation_helper(tls, database):
    connection, dsn = database
    before = rotation._private_database_snapshot(connection)
    _, plan = make_plan(tls, database=before)
    with psycopg.connect(
        make_conninfo(dsn, user="gp_api", password=PASSWORDS["api"]), autocommit=True
    ) as limited:
        with pytest.raises(ValueError, match="PilotCredentialDatabaseAdministratorInvalid"):
            rotation.rotate_database(limited, plan)
    assert rotation._private_database_snapshot(connection) == before


def test_revocation_targets_only_five_roles_and_absence_requires_readback(tls, database):
    connection, dsn = database
    _, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    before = _table_state(connection)
    old = [
        psycopg.connect(
            make_conninfo(dsn, user=principal, password=PASSWORDS[role]), autocommit=True
        )
        for role, principal in rotation.PRINCIPALS.items()
    ]
    outsider = psycopg.connect(dsn, autocommit=True)
    try:
        rotation.rotate_database(connection, plan)
        assert (
            rotation.verify_database_sessions_absent(connection, plan)["credential_role_sessions"]
            == 5
        )
        result = rotation.request_database_session_revocation(connection, plan)
        assert result["session_termination_requests_accepted"] == 5
        assert result["role_sessions_absence_proven"] is False
        deadline = time.monotonic() + 5
        while True:
            result = rotation.verify_database_sessions_absent(connection, plan)
            if result["role_sessions_absence_proven"] or time.monotonic() >= deadline:
                break
        assert result["role_sessions_absence_proven"] is True
        assert result["physical_or_gpu_return_proven"] is False
        assert outsider.execute("SELECT current_user").fetchone()[0] == "postgres"
        assert (
            rotation.request_database_session_revocation(connection, plan)[
                "session_termination_requests_accepted"
            ]
            == 0
        )
        assert _table_state(connection) == before
    finally:
        for current in old:
            current.close()
        outsider.close()


def test_session_revocation_before_password_commit_refuses_without_killing(tls, database):
    connection, dsn = database
    _, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    with psycopg.connect(make_conninfo(dsn, user="gp_api", password=PASSWORDS["api"])) as old:
        with pytest.raises(ValueError, match="PilotCredentialDatabaseDrift"):
            rotation.request_database_session_revocation(connection, plan)
        assert old.execute("SELECT current_user").fetchone()[0] == "gp_api"


def test_invalid_dsn_error_never_echoes_private_fixture_marker(tls):
    secret, ca_key = fixture_secret(tls)
    marker = "synthetic-private-marker-not-for-error-output"
    secret["data"]["api.dsn"] = encoded(f"{marker}=secret")
    with pytest.raises(ValueError, match="PilotCredentialDsnInvalid") as caught:
        rotation.prepare(
            secret,
            synthetic_database(),
            ca_key,
            namespace="pilot",
            secret_uid=secret["metadata"]["uid"],
            database_pod_uid=str(uuid4()),
            now=NOW,
            compromised_api_key=False,
        )
    assert marker not in str(caught.value)


@pytest.mark.parametrize("key", ["user", "host", "sslmode"])
def test_secret_rotation_cannot_change_dsn_scope_even_with_valid_original_hash(tls, key):
    secret, plan = make_plan(tls)
    request, _summary = rotation.prepare_secret(secret, plan)
    dsn = conninfo_to_dict(decoded(request["data"], "api.dsn").decode())
    dsn[key] = {"user": "postgres", "host": "foreign.invalid", "sslmode": "disable"}[key]
    request["data"]["api.dsn"] = encoded(make_conninfo("", **dsn))
    with pytest.raises(ValueError, match="PilotCredentialDsnScopeChanged"):
        rotation.prepare_rotated_credentials(
            secret,
            request["data"],
            namespace="pilot",
            expected_uid=secret["metadata"]["uid"],
            expected_original_data_sha256=rotation._data_sha256(secret["data"]),
        )


@pytest.mark.parametrize("failure", ["write_second", "directory_fsync"])
def test_private_prepare_failure_preserves_first_durable_plan_without_regeneration(
    tls, tmp_path, monkeypatch, failure
):
    secret, plan = make_plan(tls)
    directory = tmp_path / "rotation"
    real_write = rotation._write_new
    calls = 0

    def write(path, *args):
        nonlocal calls
        calls += 1
        if failure == "write_second" and calls == 2:
            raise OSError("synthetic fixture ENOSPC")
        return real_write(path, *args)

    real_fsync = rotation.os.fsync

    def fsync(fd):
        import stat

        if failure == "directory_fsync" and stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("synthetic fixture directory fsync failure")
        return real_fsync(fd)

    monkeypatch.setattr(rotation, "_write_new", write)
    monkeypatch.setattr(rotation.os, "fsync", fsync)
    with pytest.raises(OSError):
        rotation.write_plan(directory, secret, plan)
    loaded = rotation.load_plan(
        directory / "rotation.private.json", expected_sha256=plan.summary()["plan_sha256"]
    )
    assert loaded.summary() == plan.summary()
    with pytest.raises(FileExistsError):
        rotation.write_plan(directory, secret, plan)


@pytest.mark.parametrize("planned", [False, True])
def test_offline_cli_success_only_prints_public_summary(tls, tmp_path, planned):
    private = tmp_path / "inputs"
    private.mkdir(mode=0o700)
    secret, ca_key = fixture_secret(tls)
    replacement_ca = None
    if not planned:
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "fixture-cli-new-ca")])
        replacement_ca = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(NOW - timedelta(minutes=5))
            .not_valid_after(NOW + timedelta(days=20))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
            .sign(key, hashes.SHA256())
        ).public_bytes(serialization.Encoding.PEM)
        ca_key = pem_key(key)
    values = {
        "secret": json.dumps(secret).encode(),
        "database": json.dumps(synthetic_database()).encode(),
        "key": ca_key,
    }
    if replacement_ca is not None:
        values["ca"] = replacement_ca
    for name, raw in values.items():
        (private / name).write_bytes(raw)
        (private / name).chmod(0o600)
    output = private / "rotation"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.prepare_release_pilot_credentials",
            "--secret-snapshot",
            str(private / "secret"),
            "--database-snapshot",
            str(private / "database"),
            "--api-ca-key-file",
            str(private / "key"),
            "--namespace",
            "pilot",
            "--secret-uid",
            secret["metadata"]["uid"],
            "--database-pod-uid",
            str(uuid4()),
            "--output-directory",
            str(output),
            *(
                ["--planned-rotation"]
                if planned
                else ["--replacement-api-ca-file", str(private / "ca")]
            ),
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["cluster_or_database_mutation_performed"] is False
    assert summary["api_ca_preserved"] is planned
    assert summary["compromised_api_key_recovery_requested"] is not planned
    assert summary["previous_api_certificate_revoked"] is False
    assert all(
        value.encode() not in result.stdout + result.stderr for value in secret["data"].values()
    )
    assert all(
        password.encode() not in result.stdout + result.stderr for password in PASSWORDS.values()
    )
    assert json.loads((output / "summary.json").read_bytes()) == summary


class RevocationCursor:
    def __init__(self, cursor, state):
        self.cursor = cursor
        self.state = state
        self.last = ""

    def __enter__(self):
        self.cursor.__enter__()
        return self

    def __exit__(self, *args):
        return self.cursor.__exit__(*args)

    def __getattr__(self, name):
        return getattr(self.cursor, name)

    def execute(self, query, *args, **kwargs):
        self.last = query
        if "pg_terminate_backend" in query:
            self.state["calls"] += 1
            if self.state.get("fail_second") and self.state["calls"] == 2:
                raise psycopg.OperationalError("synthetic failure after one termination request")
        self.cursor.execute(query, *args, **kwargs)
        return self

    def fetchall(self):
        values = self.cursor.fetchall()
        if self.state.get("stale_start") and "SELECT pid,backend_start" in self.last:
            for row in values:
                row["backend_start"] += timedelta(seconds=1)
        return values


class RevocationConnection(FaultConnection):
    def __init__(self, connection, **faults):
        super().__init__(connection)
        self.state = {"calls": 0, **faults}

    def cursor(self, **kwargs):
        return RevocationCursor(self.connection.cursor(**kwargs), self.state)


def test_stale_backend_start_does_not_terminate_replacement_identity(tls, database):
    connection, dsn = database
    _, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    with psycopg.connect(
        make_conninfo(dsn, user="gp_api", password=PASSWORDS["api"]), autocommit=True
    ) as old:
        rotation.rotate_database(connection, plan)
        result = rotation.request_database_session_revocation(
            RevocationConnection(connection, stale_start=True), plan
        )
        assert result["session_termination_requests_accepted"] == 0
        assert old.execute("SELECT current_user").fetchone()[0] == "gp_api"
        assert (
            rotation.verify_database_sessions_absent(connection, plan)[
                "role_sessions_absence_proven"
            ]
            is False
        )


def test_partial_session_termination_requires_readback_before_resuming(tls, database):
    connection, dsn = database
    _, plan = make_plan(tls, database=rotation._private_database_snapshot(connection))
    old = [
        psycopg.connect(
            make_conninfo(dsn, user=rotation.PRINCIPALS[role], password=PASSWORDS[role]),
            autocommit=True,
        )
        for role in ("api", "worker")
    ]
    try:
        rotation.rotate_database(connection, plan)
        failed = RevocationConnection(connection, fail_second=True)
        with pytest.raises(
            ValueError, match="PilotCredentialSessionRevocationPartiallyAppliedOrOutcomeUnknown"
        ):
            rotation.request_database_session_revocation(failed, plan)
        deadline = time.monotonic() + 5
        while True:
            result = rotation.verify_database_sessions_absent(connection, plan)
            if result["credential_role_sessions"] == 1 or time.monotonic() >= deadline:
                break
        assert (
            result["credential_role_sessions"] == 1
            and result["role_sessions_absence_proven"] is False
        )
        assert (
            rotation.request_database_session_revocation(connection, plan)[
                "session_termination_requests_accepted"
            ]
            == 1
        )
    finally:
        for current in old:
            current.close()
