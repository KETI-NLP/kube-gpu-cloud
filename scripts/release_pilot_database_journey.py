"""Exercise the installed pilot DB migration/bootstrap/check chain on a fresh fixture.

The PostgreSQL TLS terminator and local server are test infrastructure. Product
operations are performed only by console entry points from the supplied installed
environment; this does not claim a managed database or pilot host acceptance.
"""

import hashlib
import json
import os
import platform
import socket
import struct
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import cast
from uuid import uuid4

if __package__:
    from scripts.local_postgres import LocalPostgres
    from scripts.serving_composition_db_tls import DatabaseTLS
else:
    from local_postgres import LocalPostgres
    from serving_composition_db_tls import DatabaseTLS

CONTRACT = "gpu-platform-release-pilot-database-journey/v1"
PROCESS_ROLES = (
    "migration",
    "api",
    "worker",
    "user-serving-worker",
    "serving-scope-worker",
)
MAX_OUTPUT = 1024 * 1024

INSTALLED_SCHEMA = """import json
from gpu_platform.adapters.postgres.database import expected_migrations
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
print(json.dumps(dict(schema_version=SCHEMA_VERSION,migrations=expected_migrations())))
"""


def _validate_previous_profile(profile):
    from gpu_platform.entrypoints.restore_database_upgrade import _source_migrations

    if (
        not isinstance(profile, dict)
        or set(profile) != {"schema_version", "migrations"}
        or type(profile["schema_version"]) is not int
        or profile["schema_version"] != 62
        or profile["migrations"] != _source_migrations(62)
    ):
        raise ValueError("exact installed schema062 migration profile required")


def _validate_upgrade(result):
    denied = (
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "cluster_contacted",
        "host_changed",
        "support_accepted",
    )
    if (
        result.get("source_schema_version") != 62
        or result.get("target_schema_version") != 68
        or result.get("migrations_appended") != 6
        or result.get("new_empty_table_count") != 2
        or any(
            result.get(key) is not True
            for key in (
                "historical_state_preserved",
                "ledger_recomputed",
                "credit_recomputed",
                "balance_recomputed",
                "restore_quarantined",
                "database_read_only",
            )
        )
        or any(result.get(key) is not False for key in denied)
    ):
        raise ValueError("installed upgrade preservation or quarantine contract changed")


CERTIFICATE_SCRIPT = r"""import os,sys
from datetime import UTC,datetime,timedelta
from ipaddress import ip_address
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"localhost")])
cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name)
 .public_key(key.public_key()).serial_number(x509.random_serial_number())
 .not_valid_before(datetime.now(UTC)-timedelta(minutes=1))
 .not_valid_after(datetime.now(UTC)+timedelta(days=1))
 .add_extension(x509.BasicConstraints(ca=True,path_length=None),critical=True)
 .add_extension(x509.SubjectAlternativeName([
  x509.DNSName("localhost"),x509.IPAddress(ip_address("127.0.0.1"))]),critical=False)
 .sign(key,hashes.SHA256()))
for path,value,mode in (
 (sys.argv[1],cert.public_bytes(serialization.Encoding.PEM),0o644),
 (sys.argv[2],key.private_bytes(serialization.Encoding.PEM,
  serialization.PrivateFormat.PKCS8,serialization.NoEncryption()),0o600)):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
 try:
  os.write(fd,value);os.fsync(fd)
 finally: os.close(fd)
"""

DBA_SETUP = r"""import json,sys
import psycopg
from psycopg import sql
values=json.load(open(sys.argv[2],encoding="utf-8"))
with psycopg.connect(sys.argv[1],autocommit=True) as connection:
 for role in values["roles"]:
  connection.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
   sql.Identifier(role["principal"]),sql.Literal(role["password"])))
 connection.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(
  sql.Identifier(values["database"]),sql.Identifier(values["roles"][0]["principal"])))
"""

DATABASE_PROBE = r'''import json,sys
from pathlib import Path
import psycopg
values=json.load(open(sys.argv[1],encoding="utf-8"))
roles={}
for item in values["roles"]:
 dsn=Path(item["dsn_file"]).read_text(encoding="utf-8").strip()
 with psycopg.connect(dsn) as connection:
  identity=connection.execute("""SELECT current_user,pg_get_userbyid(datdba),
   rolsuper,rolinherit,rolcreaterole,rolcreatedb,rolcanlogin,rolreplication,rolbypassrls
   FROM pg_database JOIN pg_roles ON rolname=current_user
   WHERE datname=current_database()""").fetchone()
  roles[item["role"]]={
   "principal_matches":identity[0]==item["principal"],
   "owner_matches":identity[1]==values["roles"][0]["principal"],
   "safe_login_flags":identity[2:]==(False,True,False,False,True,False,False),
   "schema_rows":connection.execute("SELECT count(*) FROM public.schema_migrations").fetchone()[0],
   "control_usage":connection.execute(
    "SELECT has_schema_privilege(current_user,'control','USAGE')").fetchone()[0],
   "control_create":connection.execute(
    "SELECT has_schema_privilege(current_user,'control','CREATE')").fetchone()[0],
   "fake_runtime_usage":connection.execute(
    "SELECT has_schema_privilege(current_user,'fake_runtime','USAGE')").fetchone()[0],
   "database_create":connection.execute(
    "SELECT has_database_privilege(current_user,current_database(),'CREATE')").fetchone()[0],
  }
migration=Path(values["roles"][0]["dsn_file"]).read_text(encoding="utf-8").strip()
with psycopg.connect(migration) as connection:
 counts=connection.execute("""SELECT
  (SELECT count(*) FROM control.operating_bootstraps),
  (SELECT count(*) FROM control.audit WHERE action='platform.bootstrap.offline'),
  (SELECT count(*) FROM control.tenants),
  (SELECT count(*) FROM control.credit_grants),
  (SELECT count(*) FROM control.credit_postings WHERE kind='Grant'),
  (SELECT count(*) FROM control.credit_enforcement)""").fetchone()
print(json.dumps({"roles":roles,"counts":dict(zip(
 ["bootstraps","bootstrap_audits","tenants","grants","grant_postings","enforcement"],counts
))},sort_keys=True))
'''


def _write(path: Path, value: bytes | str, mode: int = 0o600) -> Path:
    raw = value.encode() if isinstance(value, str) else value
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)
    return path


def _run(command, *, env, success=True, private=(), phase="database"):
    if phase not in {
        "database",
        "upgrade.previous.migrate",
        "upgrade.previous.bootstrap",
        "upgrade.previous.check",
        "upgrade.snapshot",
        "upgrade.current.migrate",
        "upgrade.verify",
    }:
        raise ValueError("invalid database journey phase")
    try:
        result = subprocess.run(
            [str(item) for item in command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env=env,
            check=False,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("installed pilot database subprocess failed") from None
    output = result.stdout + result.stderr
    if len(output) > MAX_OUTPUT or any(value.encode() in output for value in private):
        raise ValueError("installed pilot database subprocess output was unsafe")
    if (result.returncode == 0) is not success:
        raise ValueError("installed pilot database subprocess result changed: " + phase)
    return result.stdout


def _json_command(command, *, env, private=(), phase="database"):
    raw = _run(command, env=env, private=private, phase=phase)
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("installed pilot database subprocess returned invalid JSON") from None
    if not isinstance(value, dict):
        raise ValueError("installed pilot database subprocess returned invalid JSON")
    return value


def _bootstrap_spec(issuer: str):
    identities = [str(uuid4()) for _ in range(26)]
    (
        bootstrap,
        tenant,
        admin,
        user,
        team,
        project,
        pool,
        physical,
        rate,
        agent,
        source,
        scope,
        namespace_uid,
        *quota_ids,
    ) = identities
    quota_scopes = [
        ("tenant", tenant),
        ("principal", admin),
        ("principal", user),
        ("team", team),
        ("project", project),
        ("pool", pool),
        ("physical", physical),
    ]
    classes = {"gpu": "gpu", "cpu": "cpu", "memory": "memory"}
    return {
        "contract": "operating-bootstrap-v1",
        "bootstrap_id": bootstrap,
        "tenant_id": tenant,
        "issuer": issuer,
        "administrator_id": admin,
        "reason": "installed pilot database journey",
        "principals": [
            {
                "id": admin,
                "subject": "release-operator",
                "oidc_subject": "release-operator-subject",
                "policy_admin": True,
            },
            {
                "id": user,
                "subject": "release-user",
                "oidc_subject": "release-user-subject",
                "policy_admin": False,
            },
        ],
        "teams": [{"id": team}],
        "projects": [
            {
                "id": project,
                "name": "release-project",
                "billing_team_id": team,
                "memberships": [
                    {"principal_id": admin, "role": "manager"},
                    {"principal_id": user, "role": "researcher"},
                ],
            }
        ],
        "pools": [{"id": pool, "physical_id": physical, "name": "release-pool"}],
        "quotas": [
            {
                "id": quota_ids[index],
                "scope_type": kind,
                "scope_id": identity,
                "gpu_cap": 2,
                "cpu_cap": 4000,
                "memory_cap": 8 * 1024**3,
                "max_elapsed_ms": 60000,
            }
            for index, (kind, identity) in enumerate(quota_scopes)
        ],
        "rate_version": {
            "id": rate,
            "effective_at": "2020-01-01T00:00:00Z",
            "rows": [
                {
                    "tier": "release",
                    "resource_class": meter,
                    "meter": meter,
                    "basis_quantity": 1,
                    "basis_ms": 1000,
                    "price_microcredits": 1 if meter == "gpu" else 0,
                }
                for meter in ("gpu", "cpu", "memory")
            ],
        },
        "bindings": [
            {
                "project_id": project,
                "kind": kind,
                "tier": "release",
                "classes": classes,
                "cleanup_margin_ms": 30000,
            }
            for kind in ("user-container", "user-lws")
        ],
        "budgets": [
            {"scope_type": kind, "scope_id": identity, "limit_microcredits": 1000000}
            for kind, identity in quota_scopes[:5]
        ],
        "grants": [{"project_id": project, "amount_microcredits": 1000000}],
        "workload_policies": [
            {
                "enabled": True,
                "policy": {
                    "contract": "user-workload-policy-v1",
                    "project_id": project,
                    "pool_id": pool,
                    "revision": 1,
                    "expires_at": "2099-01-01T00:00:00Z",
                    "allowed_adapters": ["container-v1", "lws-v1"],
                    "allowed_registries": ["registry.example.test"],
                    "allowed_architectures": ["amd64"],
                    "allowed_gpu_classes": ["gpu"],
                    "allowed_network_profiles": ["isolated"],
                    "ceiling": {
                        "nodes": 2,
                        "gpu": 2,
                        "cpu_millicores": 4000,
                        "memory_bytes": 8 * 1024**3,
                        "max_allocated_seconds": 60,
                    },
                },
            }
        ],
        "agents": [
            {
                "id": agent,
                "project_id": project,
                "source_id": source,
                "cluster_uid": "release-cluster",
                "namespace": "release-namespace",
                "token_sha256": "a" * 64,
                "runtime": "kubernetes-user-cpu-experimental",
                "routing": {
                    "contract": "user-cpu-route-v1",
                    "pool_id": pool,
                    "scope_id": scope,
                    "namespace_uid": namespace_uid,
                    "configuration_sha256": "b" * 64,
                    "architecture": "amd64",
                    "valid_until": "2099-01-01T00:00:00Z",
                },
            }
        ],
        "enable_credit": True,
    }


def _validate(plan, migrated, bootstrap, replay, checked, probe, stable):
    roles = probe.get("roles", {})
    counts = probe.get("counts", {})
    migration = roles.get("migration", {})
    runtime = [roles.get(role, {}) for role in PROCESS_ROLES[1:]]
    if (
        plan.get("automatic_migration") is not False
        or plan.get("local_fixture_seed") is not False
        or plan.get("processes") != list(PROCESS_ROLES)
        or migrated.get("schema_version") != 68
        or migrated.get("runtime_roles_verified") != 4
        or bootstrap.get("created") is not True
        or replay.get("created") is not False
        or bootstrap.get("plan_sha256") != replay.get("plan_sha256")
        or bootstrap.get("completed_at") != replay.get("completed_at")
        or checked.get("profile") != "pilot"
        or checked.get("schema_version") != 68
        or checked.get("database_roles_ready") != 5
        or set(roles) != set(PROCESS_ROLES)
        or not all(item.get("principal_matches") for item in roles.values())
        or not all(item.get("owner_matches") for item in roles.values())
        or not all(item.get("safe_login_flags") for item in roles.values())
        or not all(item.get("schema_rows") == 68 for item in roles.values())
        or migration.get("database_create") is not True
        or migration.get("control_create") is not True
        or any(item.get("database_create") is not False for item in runtime)
        or any(item.get("control_create") is not False for item in runtime)
        or any(item.get("control_usage") is not True for item in runtime)
        or any(item.get("fake_runtime_usage") is not False for item in runtime)
        or counts
        != {
            "bootstraps": 1,
            "bootstrap_audits": 1,
            "tenants": 1,
            "grants": 1,
            "grant_postings": 1,
            "enforcement": 1,
        }
        or stable != {"probe": probe, "check": checked}
    ):
        raise ValueError("installed pilot database journey contract changed")


def verify_release_pilot_database_journey(
    environment,
    root,
    manifest,
    *,
    base_env=None,
    include_process=False,
    include_host=False,
    include_recovery=False,
    previous_environment=None,
    previous_manifest=None,
):
    environment = Path(environment).resolve()
    root = Path(root).resolve()
    if not root.is_relative_to(Path("/tmp")):
        raise ValueError("installed pilot database journey requires a /tmp root")
    root.mkdir(mode=0o700, parents=True)
    env = {
        key: value
        for key, value in (base_env or os.environ).items()
        if key not in {"PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"}
    }
    installed_python = environment / "bin/python"
    server = environment / "bin/gpu-platform-server"
    bootstrap_command = environment / "bin/gpu-platform-bootstrap"
    deploy = environment / "bin/gpu-platform-deploy"
    if (previous_environment is None) != (previous_manifest is None):
        raise ValueError("previous environment and manifest must be supplied together")
    previous = Path(previous_environment).resolve() if previous_environment is not None else None
    if previous is not None:
        if previous == environment:
            raise ValueError("separate previous and current installations required")
        _validate_previous_profile(
            _json_command([previous / "bin/python", "-c", INSTALLED_SCHEMA], env=env)
        )
    ca = root / "database-ca.pem"
    key = root / "database.key"
    _run([installed_python, "-c", CERTIFICATE_SCRIPT, ca, key], env=env)
    release_manifest = _write(
        root / "release.json", json.dumps(manifest, sort_keys=True), mode=0o644
    )
    manifest_hash = hashlib.sha256(release_manifest.read_bytes()).hexdigest()
    database_fixture = tempfile.TemporaryDirectory(prefix="gp-pilot-db-", dir="/tmp")
    postgres = LocalPostgres(Path(database_fixture.name))
    owner_dsn = postgres.start()
    postgres_started = True
    proxy = None
    sentinel = None
    try:
        if include_process or include_host or include_recovery:
            if __package__:
                from scripts.release_pilot_process_journey import NoContactListener
            else:
                from release_pilot_process_journey import NoContactListener

            sentinel = NoContactListener()
        suffix = uuid4().hex[:12]
        database = "release_pilot_" + suffix
        roles = [
            {
                "role": role,
                "principal": "release_" + role.replace("-", "_") + "_" + suffix,
                "password": "private-" + role + "-" + uuid4().hex,
            }
            for role in PROCESS_ROLES
        ]
        setup = root / "database-setup.json"
        _write(setup, json.dumps({"database": database, "roles": roles}, sort_keys=True))
        private_values = tuple(
            [database, suffix]
            + [item["principal"] for item in roles]
            + [item["password"] for item in roles]
        )
        _run([installed_python, "-c", DBA_SETUP, owner_dsn, setup], env=env, private=private_values)
        postgres.data.joinpath("pg_hba.conf").write_text(
            "local all postgres trust\nlocal all all scram-sha-256\n"
        )
        _run(
            [postgres.bin / "pg_ctl", "-D", postgres.data, "reload"],
            env=env,
            private=private_values,
        )
        proxy = DatabaseTLS(
            "127.0.0.1",
            postgres.socket / ".s.PGSQL.5432",
            ca,
            key,
            {"127.0.0.1"},
        )
        dsn_files = {}
        for item in roles:
            path = root / (item["role"] + ".dsn")
            dsn = " ".join(
                (
                    "hostaddr=127.0.0.1",
                    "host=localhost",
                    f"port={proxy.port}",
                    f"dbname={database}",
                    f"user={item['principal']}",
                    f"password={item['password']}",
                    "sslmode=verify-full",
                    f"sslrootcert={ca}",
                    "gssencmode=disable",
                )
            )
            item["dsn_file"] = str(_write(path, dsn))
            dsn_files[item["role"]] = str(path)
        cursor = _write(root / "cursor.secret", "c" * 48)
        serving_token = _write(root / "serving.token", "serving-token-value")
        scope_token = _write(root / "scope.token", "scope-token-value")
        cluster_uid = str(uuid4())
        external_origin = sentinel.origin if sentinel is not None else "https://127.0.0.1:6443"
        catalog = _write(
            root / "serving-catalog.json",
            json.dumps(
                {
                    "contract": "user-serving-transports-v1",
                    "clusters": [
                        {
                            "cluster_uid": cluster_uid,
                            "server": external_origin,
                            "ca_file": str(ca),
                            "ca_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
                            "token_file": str(serving_token),
                        }
                    ],
                },
                sort_keys=True,
            ),
        )
        scope = _write(
            root / "scope-provisioner.json",
            json.dumps(
                {
                    "contract": "serving-scope-provisioner-v1",
                    "cluster_uid": cluster_uid,
                    "server": external_origin,
                    "ca_file": str(ca),
                    "ca_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
                    "token_file": str(scope_token),
                },
                sort_keys=True,
            ),
        )
        issuer = (
            sentinel.origin + "/issuer"
            if sentinel is not None
            else "https://identity.release.example.test/realm/gpu"
        )
        api_port = 8443
        if include_process or include_host or include_recovery:
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                api_port = listener.getsockname()[1]
        config_value = {
            "contract": "gpu-platform-pilot-deployment/v1",
            "profile": "pilot",
            "deployment_id": str(uuid4()),
            "schema_version": 68,
            "auth_mode": "oidc-access-token",
            "oidc": {
                "issuer": issuer,
                "audience": "gpu-platform-api",
                "jwks_url": (sentinel.origin if sentinel is not None else issuer) + "/keys",
            },
            "release": {
                "manifest_file": str(release_manifest),
                "manifest_sha256": manifest_hash,
                "python_version": platform.python_version(),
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
                "listen_port": api_port,
                "certificate_file": str(ca),
                "certificate_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
                "private_key_file": str(key),
            },
            "runtime_mode": "registered-agents-only",
            "bootstrap_authority": "database-owner-offline-v1",
            "serving_authority": "postgres-current-head-v1",
            "user_serving_catalog": str(catalog),
            "serving_scope_provisioner": str(scope),
        }
        config = _write(root / "pilot.json", json.dumps(config_value, sort_keys=True))
        spec = _write(root / "operating-bootstrap.json", json.dumps(_bootstrap_spec(issuer)))
        plan = _json_command([deploy, "plan", "--config", config], env=env, private=private_values)
        upgrade = None
        if previous is not None:
            old_manifest = _write(
                root / "previous-release.json", json.dumps(previous_manifest, sort_keys=True), 0o644
            )
            old_config = {
                **config_value,
                "schema_version": 62,
                "release": {
                    **cast(dict[str, str], config_value["release"]),
                    "manifest_file": str(old_manifest),
                    "manifest_sha256": hashlib.sha256(old_manifest.read_bytes()).hexdigest(),
                },
            }
            previous_config = _write(root / "previous-pilot.json", json.dumps(old_config))
            old_server = previous / "bin/gpu-platform-server"
            old_bootstrap = previous / "bin/gpu-platform-bootstrap"
            old_migrated = _json_command(
                [old_server, "migrate", "--config", previous_config],
                env=env,
                private=private_values,
                phase="upgrade.previous.migrate",
            )
            if old_migrated.get("schema_version") != 62:
                raise ValueError("previous installed migration did not produce schema062")
            bootstrap = _json_command(
                [old_bootstrap, "apply", "--config", previous_config, "--spec", spec],
                env=env,
                private=private_values,
                phase="upgrade.previous.bootstrap",
            )
            old_checked = _json_command(
                [old_server, "check", "--config", previous_config],
                env=env,
                private=private_values,
                phase="upgrade.previous.check",
            )
            if (
                old_checked.get("schema_version") != 62
                or old_checked.get("database_roles_ready") != 5
            ):
                raise ValueError("previous installed database roles were not ready")
            snapshot = root / "upgrade-source.json"
            before = _json_command(
                [
                    deploy,
                    "restore-database-upgrade-snapshot",
                    "--source-schema-version",
                    "62",
                    "--database-credential",
                    dsn_files["migration"],
                    "--output",
                    snapshot,
                ],
                env=env,
                private=private_values,
                phase="upgrade.snapshot",
            )
            _run(
                [server, "check", "--config", config],
                env=env,
                success=False,
                private=private_values,
            )
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(
                    pool.map(
                        lambda _: _json_command(
                            [server, "migrate", "--config", config],
                            env=env,
                            private=private_values,
                            phase="upgrade.current.migrate",
                        ),
                        range(2),
                    )
                )
            if results[0] != results[1]:
                raise ValueError("concurrent installed migrators returned different results")
            verify_command = [
                deploy,
                "verify-restored-database-upgrade",
                "--database-credential",
                dsn_files["migration"],
                "--snapshot",
                snapshot,
                "--snapshot-sha256",
                before["snapshot_sha256"],
            ]
            preserved = _json_command(
                verify_command, env=env, private=private_values, phase="upgrade.verify"
            )
            _validate_upgrade(preserved)
            _run(
                [old_server, "check", "--config", previous_config],
                env=env,
                success=False,
                private=private_values,
            )
            upgrade = (verify_command, preserved)
        migrated = _json_command(
            [server, "migrate", "--config", config], env=env, private=private_values
        )
        if previous is None:
            bootstrap = _json_command(
                [bootstrap_command, "apply", "--config", config, "--spec", spec],
                env=env,
                private=private_values,
            )
        replay = _json_command(
            [bootstrap_command, "apply", "--config", config, "--spec", spec],
            env=env,
            private=private_values,
        )
        checked = _json_command(
            [server, "check", "--config", config], env=env, private=private_values
        )
        probe_input = _write(
            root / "probe-input.json",
            json.dumps({"database": database, "roles": roles}, sort_keys=True),
        )
        probe = _json_command(
            [installed_python, "-c", DATABASE_PROBE, probe_input],
            env=env,
            private=private_values,
        )
        original = Path(dsn_files["worker"]).read_text()
        Path(dsn_files["worker"]).write_text(
            original.replace("sslmode=verify-full", "sslmode=disable")
        )
        before_fault = len(proxy.events)
        _run(
            [server, "check", "--config", config],
            env=env,
            success=False,
            private=private_values,
        )
        if len(proxy.events) != before_fault:
            raise ValueError("TLS downgrade reached the database")
        Path(dsn_files["worker"]).write_text(original)
        _json_command([server, "migrate", "--config", config], env=env, private=private_values)
        stable = {
            "probe": _json_command(
                [installed_python, "-c", DATABASE_PROBE, probe_input],
                env=env,
                private=private_values,
            ),
            "check": _json_command(
                [server, "check", "--config", config], env=env, private=private_values
            ),
        }
        _validate(plan, migrated, bootstrap, replay, checked, probe, stable)
        if upgrade is not None:
            verify_command, preserved = upgrade
            if _json_command(verify_command, env=env, private=private_values) != preserved:
                raise ValueError("installed upgrade state changed after bootstrap replay")
            original_pid = int((postgres.data / "postmaster.pid").read_text().splitlines()[0])
            postgres.stop()
            postgres_started = False
            postgres.start()
            postgres_started = True
            restarted_pid = int((postgres.data / "postmaster.pid").read_text().splitlines()[0])
            if restarted_pid == original_pid:
                raise ValueError("planned fixture restart did not replace PostgreSQL")
            if (
                _json_command(verify_command, env=env, private=private_values) != preserved
                or _json_command(
                    [server, "check", "--config", config], env=env, private=private_values
                )
                != checked
                or _json_command(
                    [installed_python, "-c", DATABASE_PROBE, probe_input],
                    env=env,
                    private=private_values,
                )
                != probe
            ):
                raise ValueError("installed upgrade state or roles changed across restart")
        with socket.create_connection(("127.0.0.1", proxy.port), timeout=3) as connection:
            connection.sendall(struct.pack("!II", 8, 196608))
            if connection.recv(1) != b"":
                raise ValueError("plaintext database startup was not rejected")
        if not proxy.events or any(
            event.get("tls") not in {"TLSv1.2", "TLSv1.3"} for event in proxy.events
        ):
            raise ValueError("installed pilot database TLS evidence changed")
        result = {
            "contract": CONTRACT,
            "fresh_tmp_postgresql_fixture": True,
            "test_only_tls_terminator": True,
            "installed_console_entry_points_only": True,
            "release_manifest_sha256": manifest_hash,
            "migration_schema_version": 68,
            "distinct_database_roles": len(PROCESS_ROLES),
            "migration_role_is_database_owner": True,
            "runtime_roles_unprivileged": True,
            "runtime_roles_exclude_fake_runtime": True,
            "operating_bootstrap_created_once": True,
            "operating_bootstrap_replay_stable": True,
            "existing_credit_paths_bootstrapped_once": True,
            "migration_replay_stable": True,
            "database_check_replay_stable": True,
            "tls_connections_observed": len(proxy.events),
            "plaintext_startup_rejected": True,
            "tls_downgrade_rejected_before_database_contact": True,
            "fixture_accounting_mutated": True,
            "production_accounting_mutated": False,
            "managed_database_contacted": False,
            "pilot_host_accepted": False,
            "cluster_contacted": False,
            "gpu_execution_attempted": False,
        }
        if upgrade is not None:
            result = {
                **result,
                "contract": "gpu-platform-release-pilot-upgrade-journey/v1",
                "source_schema_version": 62,
                "previous_release_manifest_sha256": hashlib.sha256(
                    old_manifest.read_bytes()
                ).hexdigest(),
                "previous_installed_migration_bootstrap_check": True,
                "current_check_rejected_before_upgrade": True,
                "old_check_rejected_after_upgrade": True,
                "installed_concurrent_migrators": 2,
                "historical_state_preserved_before_and_after_bootstrap_replay": True,
                "bootstrap_and_credit_not_recreated_on_upgrade": True,
                "planned_database_restart_verified": True,
                "restore_activation": False,
                "unknown_state_release_authorized": False,
            }
        if include_process or include_host or include_recovery:
            if __package__:
                from scripts.release_pilot_process_journey import (
                    verify_release_pilot_process_journey,
                )
            else:
                from release_pilot_process_journey import (
                    verify_release_pilot_process_journey,
                )

            assert sentinel is not None
            process_result = verify_release_pilot_process_journey(
                environment=environment,
                root=root,
                env=env,
                config=config,
                ca=ca,
                postgres=postgres,
                private_values=private_values,
                sentinel=sentinel,
                include_host=include_host or include_recovery,
                include_recovery=include_recovery,
            )
            result = {
                **result,
                "contract": (
                    "gpu-platform-release-pilot-recovery-journey/v1"
                    if include_recovery
                    else (
                        "gpu-platform-release-pilot-host-journey/v1"
                        if include_host
                        else "gpu-platform-release-pilot-process-journey/v1"
                    )
                ),
                "process_journey": process_result,
            }
        return result
    finally:
        if sentinel is not None:
            sentinel.close()
        if proxy is not None:
            proxy.close()
        if postgres_started:
            postgres.stop()
        database_fixture.cleanup()


if __name__ == "__main__":
    raise SystemExit("invoke through verify_release_install.py")
