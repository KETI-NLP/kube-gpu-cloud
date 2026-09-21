import hashlib
import json
import platform
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from ipaddress import ip_address
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.database import (
    migrate,
    provision_pilot_roles,
    verify_schema,
    verify_schema_connection,
)
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.deployment import deployment_plan, wheel_manifest
from gpu_platform.entrypoints.deployment_config import PILOT_CONTRACT, PROCESS_ROLES, load
from gpu_platform.entrypoints.main import RegisteredOnlyRuntime
from gpu_platform.transport.api import create_app
from psycopg import sql
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]


def private(path, value):
    path.write_text(value)
    path.chmod(0o600)
    return path


def deployment(tmp_path):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    certificate_value = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(minutes=1))
        .not_valid_after(datetime.now(UTC) + timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName("localhost"), x509.IPAddress(ip_address("127.0.0.1"))]
            ),
            critical=False,
        )
        .sign(private_key, hashes.SHA256())
    )
    certificate_bytes = certificate_value.public_bytes(serialization.Encoding.PEM)
    ca = tmp_path / "database-ca.pem"
    ca.write_bytes(certificate_bytes)
    ca.chmod(0o644)
    certificate = tmp_path / "api.pem"
    certificate.write_bytes(certificate_bytes)
    certificate.chmod(0o644)
    key = tmp_path / "api.key"
    key.write_bytes(
        private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    key.chmod(0o600)
    manifest = tmp_path / "release.json"
    python_version = ".".join(str(part) for part in sys.version_info[:3])
    manifest.write_text(
        json.dumps(
            {
                "contract": "gpu-platform-wheel-set/v1",
                "python_version": python_version,
                "architecture": platform.machine(),
                "packages": {
                    name: hashlib.sha256(name.encode()).hexdigest()
                    for name in (
                        "gpu-platform-agent",
                        "gpu-platform-cli",
                        "gpu-platform-client",
                        "gpu-platform-contracts",
                        "gpu-platform-evidence",
                        "gpu-platform-server",
                        "gpu-platform-training-sdk",
                    )
                },
            }
        )
    )
    manifest.chmod(0o644)
    cursor = private(tmp_path / "cursor.secret", "c" * 48)
    dsn_files = {}
    for index, role in enumerate(PROCESS_ROLES):
        dsn_files[role] = str(
            private(
                tmp_path / f"{role}.dsn",
                " ".join(
                    [
                        "host=database.example.test",
                        "dbname=gpu_platform",
                        f"user=pilot_{index}",
                        f"password=private-password-{index}",
                        "sslmode=verify-full",
                        f"sslrootcert={ca}",
                    ]
                ),
            )
        )
    value = {
        "contract": PILOT_CONTRACT,
        "profile": "pilot",
        "deployment_id": str(uuid4()),
        "schema_version": 57,
        "auth_mode": "oidc-access-token",
        "oidc": {
            "issuer": "https://identity.example.test/realm/gpu",
            "audience": "gpu-platform-api",
            "jwks_url": "https://identity.example.test/realm/gpu/keys",
        },
        "release": {
            "manifest_file": str(manifest),
            "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "python_version": python_version,
            "architecture": platform.machine(),
            "kubernetes_version": "v1.35.0",
            "volcano_version": "v1.13.1",
            "lws_version": "v0.7.0",
        },
        "database": {
            "ca_file": str(ca),
            "ca_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
            "dsn_files": dsn_files,
        },
        "cursor_secret_file": str(cursor),
        "api_tls": {
            "listen_host": "127.0.0.1",
            "listen_port": 8443,
            "certificate_file": str(certificate),
            "certificate_sha256": hashlib.sha256(certificate.read_bytes()).hexdigest(),
            "private_key_file": str(key),
        },
        "runtime_mode": "registered-agents-only",
        "bootstrap_authority": "database-owner-offline-v1",
        "user_serving_catalog": str(tmp_path / "serving-catalog.json"),
        "serving_scope_provisioner": str(tmp_path / "scope-provisioner.json"),
    }
    config = private(tmp_path / "pilot.json", json.dumps(value))
    return config, value


def test_private_pilot_configuration_resolves_distinct_process_credentials(tmp_path):
    config, value = deployment(tmp_path)
    seen = set()
    for index, role in enumerate(PROCESS_ROLES):
        result = load(config, role)
        assert result["profile"] == "pilot" and result["database_role"] == role
        assert f"user=pilot_{index}" in result["database_url"]
        assert result["database_url"] not in json.dumps(
            {key: item for key, item in result.items() if key != "database_url"}
        )
        seen.add(result["database_principals"][role])
    assert len(seen) == 5
    assert value["database"]["dsn_files"] == load(config, "migration")["database_dsn_files"]


def test_release_manifest_and_offline_plan_are_deterministic_and_secret_free(tmp_path):
    wheel_dir = tmp_path / "wheels"
    wheel_dir.mkdir()
    packages = (
        "gpu_platform_agent",
        "gpu_platform_cli",
        "gpu_platform_client",
        "gpu_platform_contracts",
        "gpu_platform_evidence",
        "gpu_platform_server",
        "gpu_platform_training_sdk",
    )
    for name in packages:
        path = wheel_dir / f"{name}-0.1.0-py3-none-any.whl"
        path.write_bytes((name + " wheel").encode())
        path.chmod(0o644)
    manifest = wheel_manifest(wheel_dir)
    assert manifest == wheel_manifest(wheel_dir)
    assert len(manifest["packages"]) == 7

    config, value = deployment(tmp_path)
    plan = deployment_plan(config)
    encoded = json.dumps(plan)
    assert plan["processes"] == list(PROCESS_ROLES)
    assert plan["automatic_migration"] is False and plan["local_fixture_seed"] is False
    assert "private-password" not in encoded
    assert not any(path in encoded for path in value["database"]["dsn_files"].values())

    value["gateway_tls"] = {
        "origin": "https://127.0.0.1:8443",
        "certificate_file": value["api_tls"]["certificate_file"],
        "private_key_file": value["api_tls"]["private_key_file"],
    }
    config.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="private-adapter acceptance"):
        load(config, "api")

    unexpected = wheel_dir / "unexpected-1.whl"
    unexpected.write_bytes(b"unexpected")
    unexpected.chmod(0o644)
    with pytest.raises(ValueError):
        wheel_manifest(wheel_dir)


@pytest.mark.parametrize(
    "fault",
    [
        "config-mode",
        "config-symlink",
        "release-drift",
        "ca-drift",
        "key-mode",
        "shared-file",
        "shared-principal",
        "other-endpoint",
        "plaintext-db",
        "client-key",
        "raw-secret",
        "wrong-python",
        "insecure-issuer",
        "missing-serving-config",
    ],
)
def test_pilot_configuration_faults_fail_closed(tmp_path, fault):
    config, value = deployment(tmp_path)
    if fault == "config-mode":
        config.chmod(0o644)
    elif fault == "config-symlink":
        target = config.with_suffix(".target")
        config.rename(target)
        config.symlink_to(target)
    elif fault == "release-drift":
        Path(value["release"]["manifest_file"]).write_text("changed")
    elif fault == "ca-drift":
        Path(value["database"]["ca_file"]).write_text("changed")
    elif fault == "key-mode":
        Path(value["api_tls"]["private_key_file"]).chmod(0o644)
    elif fault == "shared-file":
        value["database"]["dsn_files"]["api"] = value["database"]["dsn_files"]["worker"]
    elif fault == "shared-principal":
        path = Path(value["database"]["dsn_files"]["api"])
        path.write_text(path.read_text().replace("user=pilot_1", "user=pilot_2"))
    elif fault == "other-endpoint":
        path = Path(value["database"]["dsn_files"]["api"])
        path.write_text(path.read_text().replace("host=database.example.test", "host=other.test"))
    elif fault == "plaintext-db":
        path = Path(value["database"]["dsn_files"]["api"])
        path.write_text(path.read_text().replace("sslmode=verify-full", "sslmode=require"))
    elif fault == "client-key":
        path = Path(value["database"]["dsn_files"]["api"])
        path.write_text(path.read_text() + " sslkey=/unreviewed/private.key")
    elif fault == "raw-secret":
        value["database_url"] = "postgresql://secret@example.test/db"
    elif fault == "wrong-python":
        value["release"]["python_version"] = "3.12.0"
    elif fault == "insecure-issuer":
        value["oidc"]["issuer"] = "http://identity.example.test"
    else:
        value.pop("user_serving_catalog")
    if fault in {
        "shared-file",
        "raw-secret",
        "wrong-python",
        "insecure-issuer",
        "missing-serving-config",
    }:
        config.write_text(json.dumps(value))
        config.chmod(0o600)
    with pytest.raises((ValueError, OSError)):
        load(config, "api")


def test_cli_deployment_error_redacts_database_credentials(tmp_path):
    config, value = deployment(tmp_path)
    path = Path(value["database"]["dsn_files"]["api"])
    secret = "private-password-1"
    path.write_text(path.read_text().replace("sslmode=verify-full", "sslmode=require"))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.main",
            "check",
            "--config",
            str(config),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 2
    assert secret not in result.stdout + result.stderr
    assert "database.example.test" not in result.stdout + result.stderr


def test_schema_verification_readiness_and_registered_only_fallback(h):
    assert verify_schema(h.dsn) == 57
    with psycopg.connect(h.dsn, row_factory=dict_row) as connection:
        assert verify_schema_connection(connection) == 57
        connection.execute(
            "UPDATE public.schema_migrations SET checksum='tampered' WHERE name='057_operating_bootstrap.sql'"
        )
        with pytest.raises(RuntimeError):
            verify_schema_connection(connection)
        connection.rollback()
    runtime = RegisteredOnlyRuntime()
    with pytest.raises(Problem) as error:
        runtime.observe(uuid4())
    assert error.value.code == "RuntimeRouteMissing"


def test_health_separates_process_liveness_from_database_readiness(h):
    app = create_app(
        Service(h.db.uow),
        h.db.run,
        "pilot-readiness-cursor-secret-at-least-32",
        "pilot",
        readiness=lambda: (_ for _ in ()).throw(OSError("database unavailable")),
    )
    client = TestClient(app)
    assert client.get("/health/live").json() == {"status": "alive", "profile": "pilot"}
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "not-ready", "profile": "pilot"}


def test_pilot_database_roles_are_distinct_idempotent_and_cannot_use_fake_runtime(h):
    suffix = uuid4().hex[:8]
    principals = {role: "pilot_" + role.replace("-", "_") + "_" + suffix for role in PROCESS_ROLES}
    database = "pilot_roles_" + suffix
    with psycopg.connect(h.dsn, autocommit=True) as connection:
        for name in principals.values():
            connection.execute(
                sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(name)),
            )
        connection.execute(
            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(database), sql.Identifier(principals["migration"])
            )
        )
    migration_dsn = h.dsn + f" user={principals['migration']} dbname={database}"
    migrate(migration_dsn)
    provision_pilot_roles(migration_dsn, principals)
    provision_pilot_roles(migration_dsn, principals)
    for role in PROCESS_ROLES[1:]:
        dsn = h.dsn + f" user={principals[role]} dbname={database} password=password-{suffix}"
        assert verify_schema(dsn) == 57
        with psycopg.connect(dsn) as connection:
            assert connection.execute("SELECT count(*) FROM control.tenants").fetchone()[0] == 0
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                connection.execute("SELECT count(*) FROM fake_runtime.executions").fetchone()
            connection.rollback()


def test_pilot_migrate_and_check_use_verify_full_tls_and_distinct_roles(tmp_path):
    from test_operating_bootstrap import specification

    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        from local_postgres import LocalPostgres
        from serving_composition_db_tls import DatabaseTLS
    finally:
        sys.path.pop(0)
    config, value = deployment(tmp_path)
    bootstrap = specification()
    value["oidc"]["issuer"] = bootstrap["issuer"]
    pg = LocalPostgres(tmp_path / "postgres")
    owner_dsn = pg.start()
    proxy = None
    suffix = uuid4().hex[:8]
    principals = {
        role: "install_" + role.replace("-", "_") + "_" + suffix for role in PROCESS_ROLES
    }
    try:
        with psycopg.connect(owner_dsn, autocommit=True) as connection:
            for role, name in principals.items():
                password = "private-" + role + "-" + suffix
                connection.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(name), sql.Literal(password)
                    )
                )
            connection.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier("pilot_" + suffix), sql.Identifier(principals["migration"])
                )
            )
        pg.data.joinpath("pg_hba.conf").write_text(
            "local all postgres trust\nlocal all all scram-sha-256\n"
        )
        subprocess.run(
            [str(pg.bin / "pg_ctl"), "-D", str(pg.data), "reload"],
            check=True,
            capture_output=True,
        )
        proxy = DatabaseTLS(
            "127.0.0.1",
            pg.socket / ".s.PGSQL.5432",
            value["api_tls"]["certificate_file"],
            value["api_tls"]["private_key_file"],
            {"127.0.0.1"},
        )
        for role, path_value in value["database"]["dsn_files"].items():
            private(
                Path(path_value),
                " ".join(
                    [
                        "hostaddr=127.0.0.1",
                        "host=localhost",
                        f"port={proxy.port}",
                        f"dbname=pilot_{suffix}",
                        f"user={principals[role]}",
                        f"password=private-{role}-{suffix}",
                        "sslmode=verify-full",
                        f"sslrootcert={value['database']['ca_file']}",
                        "gssencmode=disable",
                    ]
                ),
            )
        config.write_text(json.dumps(value))
        config.chmod(0o600)
        assert load(config, "migrate")["database_principals"] == principals

        def command(action):
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gpu_platform.entrypoints.main",
                    action,
                    "--config",
                    str(config),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            assert result.returncode == 0, result.stderr
            assert suffix not in result.stdout + result.stderr
            return json.loads(result.stdout)

        migrated = command("migrate")
        assert migrated["schema_version"] == 57 and migrated["runtime_roles_verified"] == 4
        spec_file = private(tmp_path / "bootstrap.json", json.dumps(bootstrap))
        applied = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform.entrypoints.operating_bootstrap",
                "apply",
                "--config",
                str(config),
                "--spec",
                str(spec_file),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert applied.returncode == 0, applied.stderr
        assert json.loads(applied.stdout)["created"] is True
        assert suffix not in applied.stdout + applied.stderr
        checked = command("check")
        assert checked["database_roles_ready"] == 5 and checked["profile"] == "pilot"
        assert len(proxy.events) >= 10
        assert all(event["tls"] in {"TLSv1.2", "TLSv1.3"} for event in proxy.events)
    finally:
        if proxy is not None:
            proxy.close()
        pg.stop()
