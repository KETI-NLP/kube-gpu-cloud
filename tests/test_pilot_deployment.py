import hashlib
import json
import os
import platform
import pwd
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from importlib.util import find_spec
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
    verify_pilot_role,
    verify_schema,
    verify_schema_connection,
)
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.deployment import (
    deployment_plan,
    process_preflight,
    remove_service_bundle,
    service_bundle,
    verify_service_bundle,
    wheel_manifest,
)
from gpu_platform.entrypoints.deployment_config import (
    PILOT_CONTRACT,
    PROCESS_ROLES,
    SCHEMA_VERSION,
    load,
)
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
    cluster_uid = str(uuid4())
    serving_token = private(tmp_path / "serving.token", "serving-token-value")
    scope_token = private(tmp_path / "scope.token", "scope-token-value")
    catalog = private(
        tmp_path / "serving-catalog.json",
        json.dumps(
            {
                "contract": "user-serving-transports-v1",
                "clusters": [
                    {
                        "cluster_uid": cluster_uid,
                        "server": "https://127.0.0.1:6443",
                        "ca_file": str(ca),
                        "ca_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
                        "token_file": str(serving_token),
                    }
                ],
            }
        ),
    )
    scope = private(
        tmp_path / "scope-provisioner.json",
        json.dumps(
            {
                "contract": "serving-scope-provisioner-v1",
                "cluster_uid": cluster_uid,
                "server": "https://127.0.0.1:6443",
                "ca_file": str(ca),
                "ca_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
                "token_file": str(scope_token),
            }
        ),
    )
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
        "schema_version": SCHEMA_VERSION,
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
        "serving_authority": "postgres-current-head-v1",
        "user_serving_catalog": str(catalog),
        "serving_scope_provisioner": str(scope),
    }
    config = private(tmp_path / "pilot.json", json.dumps(value))
    return config, value


def test_private_pilot_configuration_resolves_distinct_process_credentials(tmp_path):
    config, value = deployment(tmp_path)
    seen = set()
    for index, role in enumerate(PROCESS_ROLES):
        result = load(config, role)
        assert result["profile"] == "pilot" and result["database_role"] == role
        assert result["serving_authority"] == "postgres-current-head-v1"
        assert f"user=pilot_{index}" in result["database_url"]
        assert result["database_url"] not in json.dumps(
            {key: item for key, item in result.items() if key != "database_url"}
        )
        seen.add(result["database_principals"][role])
    assert len(seen) == 5
    assert value["database"]["dsn_files"] == load(config, "migration")["database_dsn_files"]

    unrelated = Path(value["database"]["dsn_files"]["worker"])
    unrelated.chmod(0)
    assert load(config, "api")["database_role"] == "api"
    with pytest.raises(ValueError):
        load(config, "check")
    unrelated.chmod(0o600)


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
    with pytest.raises(ValueError, match="gateway_tls requires"):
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
        "catalog-token-mode",
        "catalog-ca-drift",
        "scope-token-mode",
        "scope-contract",
        "wrong-serving-authority",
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
    elif fault == "missing-serving-config":
        value.pop("user_serving_catalog")
    elif fault == "catalog-token-mode":
        Path(tmp_path / "serving.token").chmod(0o644)
    elif fault == "catalog-ca-drift":
        catalog = json.loads(Path(value["user_serving_catalog"]).read_text())
        catalog["clusters"][0]["ca_sha256"] = "0" * 64
        Path(value["user_serving_catalog"]).write_text(json.dumps(catalog))
    elif fault == "scope-token-mode":
        Path(tmp_path / "scope.token").chmod(0o644)
    elif fault == "wrong-serving-authority":
        value["serving_authority"] = "request-body-evidence"
    else:
        scope = json.loads(Path(value["serving_scope_provisioner"]).read_text())
        scope["contract"] = "wrong"
        Path(value["serving_scope_provisioner"]).write_text(json.dumps(scope))
    if fault in {
        "shared-file",
        "raw-secret",
        "wrong-python",
        "insecure-issuer",
        "missing-serving-config",
        "wrong-serving-authority",
    }:
        config.write_text(json.dumps(value))
        config.chmod(0o600)
    process = (
        "check"
        if fault in {"shared-principal", "other-endpoint", "scope-token-mode", "scope-contract"}
        else "api"
    )
    with pytest.raises((ValueError, OSError)):
        load(config, process)


def test_process_preflight_and_systemd_bundle_are_pinned_and_removable(tmp_path):
    config, value = deployment(tmp_path)
    for process in ("api", "worker", "user-serving-worker", "serving-scope-worker"):
        result = process_preflight(config, process)
        assert result["process"] == process
        assert result["database_credentials_read"] == 1
        assert result["database_contacted"] is False
        assert result["cluster_contacted"] is False
        assert result == process_preflight(config, process)
    assert process_preflight(config, "worker")["private_adapters"] == []
    assert process_preflight(config, "user-serving-worker")["private_adapters"] == [
        "user_serving_catalog"
    ]
    assert process_preflight(config, "serving-scope-worker")["private_adapters"] == [
        "serving_scope_provisioner"
    ]

    catalog_value = json.loads(Path(value["user_serving_catalog"]).read_text())
    cluster_uid = catalog_value["clusters"][0]["cluster_uid"]
    access_key = private(tmp_path / "access.key", "a" * 32)
    cluster_key = private(tmp_path / "cluster.key", "b" * 32)
    value["access_issuer"] = str(
        private(
            tmp_path / "access.json",
            json.dumps(
                {"issuer_id": str(uuid4()), "epoch": str(uuid4()), "key_file": str(access_key)}
            ),
        )
    )
    value["cluster_issuer"] = str(
        private(
            tmp_path / "cluster.json",
            json.dumps(
                {
                    "issuer_id": str(uuid4()),
                    "epoch": str(uuid4()),
                    "key_file": str(cluster_key),
                }
            ),
        )
    )
    namespace = "gpu-platform-dev-p-service"

    def provider(kind, token):
        return {
            "contract": kind,
            "id": str(uuid4()),
            "epoch": str(uuid4()),
            "agent_id": str(uuid4()),
            "source_id": str(uuid4()),
            "cluster_uid": cluster_uid,
            "namespace": namespace,
            "namespace_uid": str(uuid4()),
            "server": "https://127.0.0.1:6443",
            "ca_sha256": value["database"]["ca_sha256"],
            "service_account_uid": str(uuid4()),
            "ca_file": value["database"]["ca_file"],
            "token_file": str(token),
        }

    reader_token = private(tmp_path / "reader.token", "reader-token")
    log_token = private(tmp_path / "log.token", "log-token")
    reader_value = provider("restricted-watch-v2", reader_token)
    log_value = provider("restricted-log-v1", log_token)
    value["reader_provider"] = str(private(tmp_path / "reader.json", json.dumps(reader_value)))
    value["log_provider"] = str(private(tmp_path / "log.json", json.dumps(log_value)))
    config.write_text(json.dumps(value))
    config.chmod(0o600)
    api_preflight = process_preflight(config, "api")
    assert api_preflight["private_adapters"] == [
        "access_issuer",
        "cluster_issuer",
        "log_provider",
        "reader_provider",
        "user_serving_catalog",
    ]
    private(log_token, "reader-token")
    with pytest.raises(ValueError, match="independent dedicated log provider"):
        process_preflight(config, "api")
    private(log_token, "log-token")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "preflight",
            "--config",
            str(config),
            "--process",
            "api",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert "private-password" not in result.stdout + result.stderr
    assert not any(path in result.stdout for path in value["database"]["dsn_files"].values())

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("gpu-platform-server", "gpu-platform-deploy", "gpu-platform-bootstrap"):
        executable = bin_dir / name
        executable.write_text("#!/bin/sh\nexit 0\n")
        executable.chmod(0o755)
    output = tmp_path / "service-bundle"
    rendered = service_bundle(
        config,
        bin_dir,
        output,
        pwd.getpwuid(os.geteuid()).pw_name,
    )
    digest = rendered["bundle_sha256"]
    verified = verify_service_bundle(output, digest)
    assert verified["units_verified"] == 4
    assert rendered["logging"]["retention_owner"] == "external-operator-policy-not-accepted"
    assert rendered["backup"]["restore_gate"] == "P3-V2-not-accepted"
    assert rendered["lifecycle"]["uninstall"].startswith("remove only verified unit bundle")
    for unit in rendered["units"]:
        text = (output / unit).read_text()
        assert "Restart=on-failure" in text
        assert "NoNewPrivileges=true" in text
        assert "Environment=" not in text
    checked = subprocess.run(
        ["systemd-analyze", "verify", *[str(output / name) for name in rendered["units"]]],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert checked.returncode == 0, checked.stderr

    target = output / "gpu-platform-worker.service"
    original = target.read_bytes()
    target.write_bytes(original + b"# changed\n")
    with pytest.raises(ValueError, match="unit changed"):
        verify_service_bundle(output, digest)
    with pytest.raises(ValueError):
        remove_service_bundle(output, digest)
    target.write_bytes(original)
    sentinel = tmp_path / "user-data"
    sentinel.write_text("preserve")
    removed = remove_service_bundle(output, digest)
    assert removed["removed_files"] == 5 and removed["data_removed"] is False
    assert sentinel.read_text() == "preserve" and not output.exists()

    race_output = tmp_path / "service-bundle-race"

    def render_once(_):
        try:
            return service_bundle(
                config,
                bin_dir,
                race_output,
                pwd.getpwuid(os.geteuid()).pw_name,
            )
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        raced = list(executor.map(render_once, range(8)))
    winners = [item for item in raced if item is not None]
    assert len(winners) == 1
    verify_service_bundle(race_output, winners[0]["bundle_sha256"])
    remove_service_bundle(race_output, winners[0]["bundle_sha256"])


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
    assert verify_schema(h.dsn) == SCHEMA_VERSION
    with psycopg.connect(h.dsn, row_factory=dict_row) as connection:
        assert verify_schema_connection(connection) == SCHEMA_VERSION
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
    synthetic_attempt = uuid4()
    with psycopg.connect(migration_dsn) as connection:
        connection.execute(
            "INSERT INTO fake_runtime.executions(attempt_id,epoch,generation,desired) "
            "VALUES (%s,1,1,'Run')",
            (synthetic_attempt,),
        )
    for role in PROCESS_ROLES[1:]:
        dsn = h.dsn + f" user={principals[role]} dbname={database} password=password-{suffix}"
        assert verify_schema(dsn) == SCHEMA_VERSION
        with psycopg.connect(dsn) as connection:
            assert connection.execute("SELECT count(*) FROM control.tenants").fetchone()[0] == 0
            assert (
                connection.execute(
                    "SELECT control.reservation_has_fake_execution(%s)",
                    (synthetic_attempt,),
                ).fetchone()[0]
                is True
            )
            assert (
                connection.execute(
                    "SELECT control.reservation_has_fake_execution(%s)",
                    (uuid4(),),
                ).fetchone()[0]
                is False
            )
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                connection.execute("SELECT count(*) FROM fake_runtime.executions").fetchone()
            connection.rollback()


@pytest.fixture
def pilot_role_database(postgres):
    suffix = uuid4().hex[:8]
    principals = {
        role: "rolecheck_" + str(index) + suffix for index, role in enumerate(PROCESS_ROLES)
    }
    database = "rolecheck_" + suffix
    with psycopg.connect(postgres, autocommit=True) as connection:
        for principal in principals.values():
            connection.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(principal)))
        connection.execute(
            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(database), sql.Identifier(principals["migration"])
            )
        )
    admin = postgres + f" dbname={database}"
    owner = admin + f" user={principals['migration']}"
    try:
        migrate(owner)
        provision_pilot_roles(owner, principals)
        yield admin, owner, principals
    finally:
        with psycopg.connect(postgres, autocommit=True) as connection:
            connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(database)))
            for principal in principals.values():
                connection.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(principal)))


def test_pilot_role_check_is_read_only_repeatable_concurrent_and_current(pilot_role_database):
    admin, owner, principals = pilot_role_database
    dsns = {role: admin + f" user={principal}" for role, principal in principals.items()}
    with psycopg.connect(owner) as connection:
        before = connection.execute("SELECT count(*) FROM control.audit").fetchone()
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert (
            list(pool.map(lambda n: verify_pilot_role(dsns["api"], principals, "api"), range(16)))
            == [SCHEMA_VERSION] * 16
        )
    for role, dsn in dsns.items():
        assert verify_pilot_role(dsn, principals, role) == SCHEMA_VERSION
        assert (
            verify_pilot_role(
                dsn + " options='-c default_transaction_read_only=on'", principals, role
            )
            == SCHEMA_VERSION
        )
    with pytest.raises(ValueError, match="identity or role separation"):
        verify_pilot_role(dsns["worker"], principals, "api")
    with psycopg.connect(owner) as connection:
        assert connection.execute("SELECT count(*) FROM control.audit").fetchone() == before


@pytest.mark.parametrize(
    "drift",
    [
        "REVOKE INSERT ON control.tenants FROM {}",
        "REVOKE USAGE ON SCHEMA control FROM {}",
        "GRANT CREATE ON SCHEMA control TO {}",
        "GRANT CREATE ON SCHEMA public TO PUBLIC",
        "GRANT USAGE ON SCHEMA fake_runtime TO PUBLIC",
        "GRANT UPDATE ON public.schema_migrations TO {}",
        "GRANT TRUNCATE ON control.tenants TO {}",
        "GRANT REFERENCES ON control.tenants TO {}",
        "GRANT TRIGGER ON control.tenants TO {}",
        "REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA control FROM PUBLIC, {}",
        "REVOKE USAGE ON ALL SEQUENCES IN SCHEMA control FROM {}",
        "ALTER TABLE control.tenants OWNER TO {}",
        "ALTER ROLE {} SUPERUSER",
        "ALTER ROLE {} CREATEDB",
        "ALTER ROLE {} CREATEROLE",
        "ALTER ROLE {} REPLICATION",
        "ALTER ROLE {} BYPASSRLS",
        "ALTER ROLE {} NOINHERIT",
    ],
)
def test_pilot_role_check_rejects_effective_privilege_drift_without_repair(
    pilot_role_database, drift
):
    admin, _, principals = pilot_role_database
    dsn = admin + f" user={principals['api']}"
    assert verify_pilot_role(dsn, principals, "api") == SCHEMA_VERSION
    with psycopg.connect(admin) as connection:
        connection.execute(sql.SQL(drift).format(sql.Identifier(principals["api"])))
    # A fresh connection / repeated check must still reject, not provision grants.
    for _ in range(2):
        with pytest.raises(ValueError, match="pilot"):
            verify_pilot_role(dsn, principals, "api")


@pytest.mark.parametrize("other", ["migration", "worker"])
def test_pilot_role_check_rejects_set_role_owner_or_cross_process_membership(
    pilot_role_database, other
):
    admin, _, principals = pilot_role_database
    with psycopg.connect(admin) as connection:
        connection.execute(
            sql.SQL("GRANT {} TO {} WITH INHERIT FALSE").format(
                sql.Identifier(principals[other]), sql.Identifier(principals["api"])
            )
        )
    with pytest.raises(ValueError, match="assume another"):
        verify_pilot_role(admin + f" user={principals['api']}", principals, "api")


def test_pilot_role_check_rejects_wrong_database_owner(pilot_role_database):
    admin, _, principals = pilot_role_database
    with psycopg.connect(admin) as connection:
        name = connection.execute("SELECT current_database()").fetchone()[0]
        connection.execute(
            sql.SQL("ALTER DATABASE {} OWNER TO {}").format(
                sql.Identifier(name), sql.Identifier(principals["worker"])
            )
        )
    with pytest.raises(ValueError, match="identity or role separation"):
        verify_pilot_role(admin + f" user={principals['api']}", principals, "api")


def test_restored_data_match_does_not_hide_stripped_runtime_grants(pilot_role_database, tmp_path):
    from gpu_platform.entrypoints.restore_database_audit import (
        database_snapshot,
        verify_restored_database,
    )

    admin, owner, principals = pilot_role_database
    package = find_spec("pgserver")
    assert package is not None and package.origin is not None
    binaries = Path(package.origin).parent / "pginstall/bin"
    with psycopg.connect(owner) as connection:
        connection.execute("INSERT INTO control.tenants(id) VALUES (%s)", (uuid4(),))
    credential = private(tmp_path / "source.dsn", owner)
    snapshot = tmp_path / "source.json"
    before = database_snapshot(credential, snapshot)
    dump = private(tmp_path / "backup.dump", "")
    subprocess.run(
        [str(binaries / "pg_dump"), "--format=custom", "--file", str(dump), owner],
        check=True,
        capture_output=True,
    )
    name = "restore_rolecheck_" + uuid4().hex[:8]
    candidate = admin + f" dbname={name} user={principals['migration']}"
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(
            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(name), sql.Identifier(principals["migration"])
            )
        )
    try:
        subprocess.run(
            [
                str(binaries / "pg_restore"),
                "--exit-on-error",
                "--no-owner",
                "--no-privileges",
                "--dbname",
                candidate,
                str(dump),
            ],
            check=True,
            capture_output=True,
        )
        candidate_credential = private(tmp_path / "restored.dsn", candidate)
        data = verify_restored_database(candidate_credential, snapshot, before["snapshot_sha256"])
        assert data["restore_quarantined"] and not data["normal_process_start_allowed"]
        assert verify_schema(candidate) == SCHEMA_VERSION
        api = admin + f" dbname={name} user={principals['api']}"
        with pytest.raises((ValueError, psycopg.errors.InsufficientPrivilege)):
            verify_pilot_role(api, principals, "api")
        # An explicit existing owner provisioning step, never an automatic check repair.
        provision_pilot_roles(candidate, principals)
        assert verify_pilot_role(api, principals, "api") == SCHEMA_VERSION
        assert verify_restored_database(candidate_credential, snapshot, before["snapshot_sha256"])
    finally:
        with psycopg.connect(admin, autocommit=True) as connection:
            connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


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
        assert (
            migrated["schema_version"] == SCHEMA_VERSION and migrated["runtime_roles_verified"] == 4
        )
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
        # An exact schema is not proof of usable, separated restored DB roles.
        # This drift used to pass `check` even though the API could not write.
        with psycopg.connect(owner_dsn + f" dbname=pilot_{suffix}") as connection:
            connection.execute(
                sql.SQL("REVOKE INSERT ON control.tenants FROM {}").format(
                    sql.Identifier(principals["api"])
                )
            )
        rejected = subprocess.run(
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
            timeout=60,
        )
        assert rejected.returncode != 0
        assert suffix not in rejected.stdout + rejected.stderr
        with psycopg.connect(owner_dsn + f" dbname=pilot_{suffix}") as connection:
            connection.execute(
                sql.SQL("GRANT INSERT ON control.tenants TO {}").format(
                    sql.Identifier(principals["api"])
                )
            )
        assert command("check")["database_roles_ready"] == 5
        assert len(proxy.events) >= 10
        assert all(event["tls"] in {"TLSv1.2", "TLSv1.3"} for event in proxy.events)
    finally:
        if proxy is not None:
            proxy.close()
        pg.stop()
