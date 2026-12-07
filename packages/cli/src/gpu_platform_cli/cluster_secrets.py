"""Idempotent Day-0 TLS, database role, and deployment Secret synthesizer.

Generates a strict ``gpu-platform-pilot-deployment/v1`` (schema 68) Secret set
for a fresh cluster namespace without ever overwriting existing Secrets or
printing secret material.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import ipaddress
import json
import secrets
import subprocess
from pathlib import Path
from typing import Any
from uuid import uuid4

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

DB_ROLES = {
    "migration": "gp_migration",
    "api": "gp_api",
    "worker": "gp_worker",
    "user-serving-worker": "gp_user_serving_worker",
    "serving-scope-worker": "gp_serving_scope_worker",
}


def _generate_ca_and_server(
    common_name: str, dns_names: list[str], ip_addrs: list[str] | None = None
) -> tuple[bytes, bytes, bytes]:
    """Generate a fresh self-signed CA and server certificate/key PEM tuple."""
    now = datetime.datetime.now(datetime.UTC)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"{common_name}-ca")])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_subject)
        .issuer_name(ca_subject)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                key_encipherment=False,
                content_commitment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .sign(ca_key, hashes.SHA256())
    )

    srv_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    srv_subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    san_entries: list[x509.GeneralName] = [x509.DNSName(name) for name in dns_names]
    for addr in ip_addrs or []:
        san_entries.append(x509.IPAddress(ipaddress.ip_address(addr)))
    srv_cert = (
        x509.CertificateBuilder()
        .subject_name(srv_subject)
        .issuer_name(ca_subject)
        .public_key(srv_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=825))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256())
    )

    ca_pem = ca_cert.public_bytes(serialization.Encoding.PEM)
    srv_pem = srv_cert.public_bytes(serialization.Encoding.PEM)
    srv_key_pem = srv_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    return ca_pem, srv_pem, srv_key_pem


def _sha256_hex(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def build_day0_secrets(
    *,
    release: str,
    namespace: str,
    cluster_uid: str,
    kubernetes_version: str,
    release_manifest_raw: bytes,
    api_server_url: str,
    cluster_ca_pem: bytes,
    oidc_issuer_url: str = "",
    oidc_jwks_url: str = "",
    oidc_ca_pem: bytes | None = None,
    database_name: str = "gpu_platform",
    volcano_version: str = "detected",
    lws_version: str = "detected",
    api_port: int = 8443,
) -> dict[str, dict[str, bytes]]:
    """Build the three Day-0 Secret payloads in memory without touching disk."""
    manifest = json.loads(release_manifest_raw)
    manifest_sha = _sha256_hex(release_manifest_raw)
    db_host = f"{release}-postgres.{namespace}.svc.cluster.local"
    db_ca_pem, db_crt_pem, db_key_pem = _generate_ca_and_server(
        f"{release}-postgres",
        [
            f"{release}-postgres",
            f"{release}-postgres.{namespace}.svc",
            db_host,
        ],
    )
    api_host = f"{release}-api.{namespace}.svc.cluster.local"
    api_ca_pem, api_crt_pem, api_key_pem = _generate_ca_and_server(
        f"{release}-api",
        [
            f"{release}-api",
            f"{release}-api.{namespace}.svc",
            api_host,
            "localhost",
        ],
        ip_addrs=["127.0.0.1"],
    )

    superuser_password = secrets.token_hex(24)
    role_passwords = {role: secrets.token_hex(24) for role in DB_ROLES}
    sql_lines = [
        "-- Day-0 least-privilege PostgreSQL roles for gpu-platform-server migrate_pilot",
    ]
    for role_key, pg_user in DB_ROLES.items():
        pw = role_passwords[role_key]
        sql_lines.append(
            f"CREATE ROLE {pg_user} LOGIN NOSUPERUSER INHERIT NOCREATEDB NOCREATEROLE "
            f"NOREPLICATION NOBYPASSRLS PASSWORD '{pw}';"
        )
    sql_lines.extend(
        [
            f"ALTER DATABASE {database_name} OWNER TO {DB_ROLES['migration']};",
            f"ALTER SCHEMA public OWNER TO {DB_ROLES['migration']};",
            "REVOKE CREATE ON SCHEMA public FROM PUBLIC;",
        ]
    )
    init_roles_sql = ("\n".join(sql_lines) + "\n").encode()

    dsn_bytes: dict[str, bytes] = {}
    dsn_files: dict[str, str] = {}
    for role_key, pg_user in DB_ROLES.items():
        fname = f"{role_key}.dsn"
        dsn_files[role_key] = f"/runtime/{fname}"
        dsn = (
            f"host={db_host} port=5432 dbname={database_name} user={pg_user} "
            f"password={role_passwords[role_key]} sslmode=verify-full sslrootcert=/runtime/db-ca.pem"
        )
        dsn_bytes[fname] = (dsn + "\n").encode()

    effective_issuer = (
        oidc_issuer_url or f"https://{release}-oidc.{namespace}.svc.cluster.local:8444"
    )
    effective_jwks = oidc_jwks_url or f"{effective_issuer.rstrip('/')}/jwks.json"
    effective_oidc_ca = oidc_ca_pem if oidc_ca_pem is not None else api_ca_pem

    cursor_secret = (secrets.token_urlsafe(48) + "\n").encode()
    placeholder_token = (secrets.token_urlsafe(32) + "\n").encode()
    cluster_ca_sha = _sha256_hex(cluster_ca_pem)
    serving_catalog = json.dumps(
        {
            "contract": "user-serving-transports-v1",
            "clusters": [
                {
                    "cluster_uid": cluster_uid,
                    "server": api_server_url,
                    "ca_file": "/runtime/cluster-ca.pem",
                    "ca_sha256": cluster_ca_sha,
                    "token_file": "/runtime/cluster-transport.token",
                }
            ],
        },
        sort_keys=True,
    ).encode()
    scope_provisioner = json.dumps(
        {
            "contract": "serving-scope-provisioner-v1",
            "cluster_uid": cluster_uid,
            "server": api_server_url,
            "ca_file": "/runtime/cluster-ca.pem",
            "ca_sha256": cluster_ca_sha,
            "token_file": "/runtime/cluster-transport.token",
        },
        sort_keys=True,
    ).encode()

    config_doc = {
        "contract": "gpu-platform-pilot-deployment/v1",
        "profile": "pilot",
        "deployment_id": str(uuid4()),
        "schema_version": 68,
        "auth_mode": "oidc-access-token",
        "runtime_mode": "registered-agents-only",
        "bootstrap_authority": "database-owner-offline-v1",
        "serving_authority": "postgres-current-head-v1",
        "oidc": {
            "issuer": effective_issuer,
            "audience": "gpu-platform-api",
            "jwks_url": effective_jwks,
            "ca_file": "/runtime/oidc-ca.pem",
            "ca_sha256": _sha256_hex(effective_oidc_ca),
        },
        "release": {
            "manifest_file": "/runtime/release.json",
            "manifest_sha256": manifest_sha,
            "python_version": manifest["python_version"],
            "architecture": manifest["architecture"],
            "kubernetes_version": kubernetes_version,
            "volcano_version": volcano_version,
            "lws_version": lws_version,
        },
        "database": {
            "ca_file": "/runtime/db-ca.pem",
            "ca_sha256": _sha256_hex(db_ca_pem),
            "dsn_files": dsn_files,
        },
        "cursor_secret_file": "/runtime/cursor.secret",
        "api_tls": {
            "listen_host": "0.0.0.0",
            "listen_port": api_port,
            "certificate_file": "/runtime/api.crt",
            "certificate_sha256": _sha256_hex(api_crt_pem),
            "private_key_file": "/runtime/api.key",
        },
        "user_serving_catalog": "/runtime/serving-catalog.json",
        "serving_scope_provisioner": "/runtime/scope-provisioner.json",
    }
    config_bytes = json.dumps(config_doc, sort_keys=True, separators=(",", ":")).encode()

    private_inputs: dict[str, bytes] = {
        "config.json": config_bytes,
        "release.json": release_manifest_raw,
        "db-ca.pem": db_ca_pem,
        "api-ca.pem": api_ca_pem,
        "api.crt": api_crt_pem,
        "api.key": api_key_pem,
        "oidc-ca.pem": effective_oidc_ca,
        "cluster-ca.pem": cluster_ca_pem,
        "cluster-transport.token": placeholder_token,
        "cursor.secret": cursor_secret,
        "serving-catalog.json": serving_catalog,
        "scope-provisioner.json": scope_provisioner,
        **dsn_bytes,
    }
    return {
        "gpu-platform-db-credentials": {
            "password": superuser_password.encode(),
            "01-roles.sql": init_roles_sql,
        },
        "gpu-platform-db-tls": {
            "db-ca.pem": db_ca_pem,
            "db.crt": db_crt_pem,
            "db.key": db_key_pem,
        },
        "gpu-platform-private-inputs": private_inputs,
    }


def _kubectl_base(kubeconfig: Path, context: str | None) -> list[str]:
    cmd = ["kubectl", "--kubeconfig", str(kubeconfig)]
    if context:
        cmd.extend(["--context", context])
    return cmd


def _secret_exists(base: list[str], namespace: str, name: str) -> bool:
    proc = subprocess.run(
        [*base, "-n", namespace, "get", "secret", name],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def ensure_day0_secrets(
    *,
    kubeconfig: Path,
    context: str | None,
    namespace: str,
    release: str,
    preflight: dict[str, Any],
    release_manifest_raw: bytes,
    oidc_issuer_url: str = "",
    apply: bool = False,
) -> dict[str, Any]:
    """Ensure Day-0 Secrets exist in ``namespace`` without ever overwriting existing ones."""
    base = _kubectl_base(kubeconfig, context)
    endpoints = preflight["detected"].get("api_endpoints") or []
    api_server_url = (
        f"https://{endpoints[0]['ip']}:{endpoints[0]['port']}"
        if endpoints
        else "https://kubernetes.default.svc:443"
    )
    # Read cluster CA from kube-root-ca.crt ConfigMap if available; else use a fresh self-signed CA.
    cm_proc = subprocess.run(
        [
            *base,
            "-n",
            "default",
            "get",
            "cm",
            "kube-root-ca.crt",
            "-o",
            "jsonpath={.data.ca\\.crt}",
        ],
        capture_output=True,
        text=True,
    )
    if cm_proc.returncode == 0 and cm_proc.stdout.strip():
        cluster_ca_pem = cm_proc.stdout.encode()
    else:
        cluster_ca_pem, _, _ = _generate_ca_and_server(
            "cluster-placeholder", ["kubernetes.default.svc"]
        )

    secrets_map = build_day0_secrets(
        release=release,
        namespace=namespace,
        cluster_uid=str(preflight.get("cluster_uid") or uuid4()),
        kubernetes_version=str(preflight.get("kubernetes_version") or "v1.35.0"),
        release_manifest_raw=release_manifest_raw,
        api_server_url=api_server_url,
        cluster_ca_pem=cluster_ca_pem,
        oidc_issuer_url=oidc_issuer_url,
    )

    created: list[str] = []
    preserved: list[str] = []
    if apply:
        # Ensure namespace exists before creating secrets.
        ns_manifest = json.dumps(
            {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": namespace}}
        )
        subprocess.run(
            [*base, "apply", "-f", "-"],
            input=ns_manifest,
            text=True,
            check=True,
            capture_output=True,
        )

    for name, data_map in secrets_map.items():
        if _secret_exists(base, namespace, name):
            preserved.append(name)
            continue
        if apply:
            secret_obj = {
                "apiVersion": "v1",
                "kind": "Secret",
                "metadata": {"name": name, "namespace": namespace},
                "type": "Opaque",
                "data": {k: base64.b64encode(v).decode() for k, v in data_map.items()},
            }
            subprocess.run(
                [*base, "create", "-f", "-"],
                input=json.dumps(secret_obj),
                text=True,
                check=True,
                capture_output=True,
            )
        created.append(name)
    return {
        "applied": apply,
        "created": created,
        "preserved_existing": preserved,
        "release_manifest_sha256": _sha256_hex(release_manifest_raw),
    }
