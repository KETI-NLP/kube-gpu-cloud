"""Render a private, phased Kubernetes bundle for the P2 pilot journey.

The bundle deliberately provisions a dedicated PostgreSQL StatefulSet.  It is
not evidence of a managed database, backup custody, or P3 acceptance.  Applying
and deleting the rendered objects remain separate, explicit operations.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import stat
import sys
import time
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from ipaddress import ip_address
from pathlib import Path
from uuid import UUID, uuid4

import jwt
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CONTRACT = "gpu-platform-release-pilot-kubernetes-bundle/v1"
SCHEMA_VERSION = 68
PROCESS_ROLES = (
    "migration",
    "api",
    "worker",
    "user-serving-worker",
    "serving-scope-worker",
)
SAFE_NAME = set("abcdefghijklmnopqrstuvwxyz0123456789-.")
RELEASE = "v0.244"
INSTANCE = "pilot-v0244"
DATABASE_INSTANCE = "pilot-v0235"
DEFAULT_CONTROL_NODE = "workstation1"
ARCHIVE_PVC_NAME = "observation-archive"
ARCHIVE_MOUNT = "/var/lib/gpu-platform/observation-archive"
ARCHIVE_ROOT = ARCHIVE_MOUNT + "/objects"
OIDC_SERVER = """import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

JWKS = open("/issuer/jwks.json", "rb").read()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def do_GET(self):
        if self.path == "/keys":
            body = JWKS
            status = 200
            content_type = "application/json"
        elif self.path == "/health/live":
            body = b"ok\\n"
            status = 200
            content_type = "text/plain"
        else:
            body = b"not found\\n"
            status = 404
            content_type = "text/plain"
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


server = ThreadingHTTPServer(("0.0.0.0", 9443), Handler)
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.minimum_version = ssl.TLSVersion.TLSv1_2
context.load_cert_chain("/issuer/tls.crt", "/issuer/tls.key")
server.socket = context.wrap_socket(server.socket, server_side=True)
server.serve_forever()
"""


def _check(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _write_new(path: Path, value: bytes, mode: int) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        mode,
    )
    try:
        offset = 0
        while offset < len(value):
            written = os.write(descriptor, value[offset:])
            _check(written > 0, "pilot bundle write failed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _private_output_directory(path: Path) -> Path:
    _check(path.is_absolute() and path.is_relative_to(Path("/tmp")), "private /tmp output required")
    path.mkdir(mode=0o700, parents=False, exist_ok=False)
    info = path.stat()
    _check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "owner-private output required",
    )
    return path


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _b64(raw: bytes | str) -> str:
    if isinstance(raw, str):
        raw = raw.encode()
    return base64.b64encode(raw).decode()


def _certificate(common_name: str, dns_names: list[str], *, ca: bool = False):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    builder = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(minutes=5))
        .not_valid_after(datetime.now(UTC) + timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
    )
    names: list[x509.GeneralName] = [x509.DNSName(value) for value in dns_names]
    if common_name == "localhost":
        names.append(x509.IPAddress(ip_address("127.0.0.1")))
    certificate = builder.add_extension(x509.SubjectAlternativeName(names), critical=False).sign(
        key, hashes.SHA256()
    )
    return key, certificate


def _signed_server_certificate(common_name: str, dns_names: list[str]):
    ca_key, ca = _certificate("gpu-platform-pilot-ca", ["pilot-ca.invalid"], ca=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, dns_names[0])])
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(minutes=5))
        .not_valid_after(datetime.now(UTC) + timedelta(days=30))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName(value) for value in dns_names]),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256())
    )

    def pem(cert):
        return cert.public_bytes(serialization.Encoding.PEM)

    def key_pem(value):
        return value.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )

    return pem(ca), pem(certificate), key_pem(key)


def _metadata(name: str, namespace: str | None = None, component: str | None = None):
    value: dict = {
        "name": name,
        "labels": {
            "app.kubernetes.io/name": "gpu-platform",
            "app.kubernetes.io/instance": INSTANCE,
            "gpu-platform.example/release": RELEASE,
        },
    }
    if namespace is not None:
        value["namespace"] = namespace
    if component is not None:
        value["labels"]["app.kubernetes.io/component"] = component
    return value


def _object(api: str, kind: str, metadata: dict, **fields):
    return {"apiVersion": api, "kind": kind, "metadata": metadata, **fields}


def _secret(name: str, namespace: str, values: Mapping[str, bytes | str], component: str):
    return _object(
        "v1",
        "Secret",
        _metadata(name, namespace, component),
        type="Opaque",
        data={key: _b64(value) for key, value in sorted(values.items())},
    )


def _list(items: list[dict]):
    return {"apiVersion": "v1", "kind": "List", "items": items}


def _volume_materializer(image: str, input_secret: str, *, database_role: str | None = None):
    _check(
        database_role is None or database_role in PROCESS_ROLES[1:],
        "runtime database role required",
    )
    copy_inputs = (
        "cp --no-preserve=mode /input/* /runtime/; "
        if database_role is None
        else (
            "for pilot_existing in /runtime/*.dsn; do "
            '[ -e "$pilot_existing" ] || [ -L "$pilot_existing" ] || continue; '
            f'[ ! -L "$pilot_existing" ] && [ "$pilot_existing" = "/runtime/{database_role}.dsn" ] || exit 1; '
            'done; for pilot_input in /input/*; do case "$pilot_input" in '
            f'/input/{database_role}.dsn) cp --no-preserve=mode "$pilot_input" /runtime/ ;; '
            '/input/*.dsn) ;; *) cp --no-preserve=mode "$pilot_input" /runtime/ ;; esac; done; '
        )
    )
    return {
        "name": "materialize-private-inputs",
        "image": image,
        "imagePullPolicy": "Never",
        "securityContext": {
            "runAsUser": 10001,
            "runAsGroup": 10001,
            "runAsNonRoot": True,
            "allowPrivilegeEscalation": False,
            "capabilities": {"drop": ["ALL"]},
            "seccompProfile": {"type": "RuntimeDefault"},
        },
        "command": [
            "/bin/sh",
            "-ec",
            "umask 077; " + copy_inputs + ": > /runtime/route.token; "
            "chmod 0600 /runtime/*; "
            "chmod 0644 /runtime/release.json "
            "/runtime/db-ca.pem /runtime/cluster-ca.pem /runtime/oidc-ca.pem /runtime/api.crt",
        ],
        "volumeMounts": [
            {"name": "private-inputs", "mountPath": "/input", "readOnly": True},
            {"name": "runtime", "mountPath": "/runtime"},
        ],
    }


def _route_token_materializer(image: str, *, sidecar: bool) -> dict:
    script = (
        "while true; do cp /projected/ca.crt /runtime/.cluster-ca.pem.next; "
        "chmod 0644 /runtime/.cluster-ca.pem.next; "
        "mv /runtime/.cluster-ca.pem.next /runtime/cluster-ca.pem; "
        "cp /projected/token /runtime/.route.token.next; "
        "chmod 0600 /runtime/.route.token.next; "
        "mv /runtime/.route.token.next /runtime/route.token; sleep 30; done"
        if sidecar
        else (
            "cp /projected/ca.crt /runtime/cluster-ca.pem; "
            "chmod 0644 /runtime/cluster-ca.pem; "
            "cp /projected/token /runtime/route.token; chmod 0600 /runtime/route.token"
        )
    )
    value = {
        "name": "refresh-route-token" if sidecar else "materialize-route-token",
        "image": image,
        "imagePullPolicy": "Never",
        "command": ["/bin/sh", "-ec", script],
        "securityContext": {
            "runAsUser": 10001,
            "runAsGroup": 10001,
            "runAsNonRoot": True,
            "allowPrivilegeEscalation": False,
            "readOnlyRootFilesystem": True,
            "capabilities": {"drop": ["ALL"]},
            "seccompProfile": {"type": "RuntimeDefault"},
        },
        "resources": {
            "requests": {"cpu": "5m", "memory": "16Mi"},
            "limits": {"cpu": "50m", "memory": "32Mi"},
        },
        "volumeMounts": [
            {"name": "projected-route-token", "mountPath": "/projected", "readOnly": True},
            {"name": "runtime", "mountPath": "/runtime"},
        ],
    }
    if not sidecar:
        value.pop("resources")
    return value


def _runtime_secret_projection(input_secret, database_role, api_private_keys=()):
    """Exclude other-role DSNs and API private material at the Secret mount itself."""
    from scripts.pilot_api_access_inputs import CLUSTER_FILES, PROBE_FILES

    private = frozenset(api_private_keys)
    _check(
        not private
        or database_role == "api"
        and private in {CLUSTER_FILES, CLUSTER_FILES | PROBE_FILES},
        "API-only complete access material required",
    )
    _check(len(private) == len(api_private_keys), "duplicate access input filename")
    value = {"secretName": input_secret, "defaultMode": 0o440}
    if database_role is not None:
        _check(database_role in PROCESS_ROLES[1:], "runtime database role required")
        common = {
            "config.json",
            "release.json",
            "db-ca.pem",
            "cluster-ca.pem",
            "oidc-ca.pem",
            "api.crt",
            database_role + ".dsn",
        }
        extra = {
            "api": {"api-ca.pem", "api.key", "cursor.secret", "serving-catalog.json", *private},
            "worker": set(),
            "user-serving-worker": {"serving-catalog.json"},
            "serving-scope-worker": {"scope-provisioner.json"},
        }[database_role]
        value["items"] = [{"key": name, "path": name} for name in sorted(common | extra)]
    return value


def _product_pod_spec(
    image: str,
    input_secret: str,
    command: list[str],
    *,
    restart="Never",
    route_identity: str | None = None,
    observation_archive: bool = False,
    database_role: str | None = None,
    api_private_keys=(),
    control_node: str = DEFAULT_CONTROL_NODE,
):
    _check(
        database_role is None or command[:2] == ["gpu-platform-server", database_role],
        "runtime database role does not match process",
    )
    value = {
        "automountServiceAccountToken": False,
        "nodeName": control_node,
        "restartPolicy": restart,
        "securityContext": {
            "runAsNonRoot": True,
            "runAsUser": 10001,
            "runAsGroup": 10001,
            "fsGroup": 10001,
            "fsGroupChangePolicy": "OnRootMismatch",
            "seccompProfile": {"type": "RuntimeDefault"},
        },
        "initContainers": [_volume_materializer(image, input_secret, database_role=database_role)],
        "containers": [
            {
                "name": "product",
                "image": image,
                "imagePullPolicy": "Never",
                "command": command,
                "securityContext": {
                    "runAsNonRoot": True,
                    "runAsUser": 10001,
                    "runAsGroup": 10001,
                    "allowPrivilegeEscalation": False,
                    "readOnlyRootFilesystem": True,
                    "capabilities": {"drop": ["ALL"]},
                },
                "resources": {
                    "requests": {"cpu": "50m", "memory": "128Mi"},
                    "limits": {"cpu": "1", "memory": "1Gi"},
                },
                "volumeMounts": [{"name": "runtime", "mountPath": "/runtime", "readOnly": True}],
            }
        ],
        "volumes": [
            {
                "name": "private-inputs",
                "secret": _runtime_secret_projection(input_secret, database_role, api_private_keys),
            },
            {"name": "runtime", "emptyDir": {"medium": "Memory", "sizeLimit": "16Mi"}},
        ],
    }
    if route_identity:
        value["serviceAccountName"] = route_identity
        value["initContainers"].append(_route_token_materializer(image, sidecar=False))
        if restart == "Always":
            value["containers"].append(_route_token_materializer(image, sidecar=True))
        value["volumes"].append(
            {
                "name": "projected-route-token",
                "projected": {
                    "defaultMode": 0o440,
                    "sources": [
                        {
                            "serviceAccountToken": {
                                "path": "token",
                                "expirationSeconds": 3600,
                            }
                        },
                        {
                            "configMap": {
                                "name": "kube-root-ca.crt",
                                "items": [{"key": "ca.crt", "path": "ca.crt"}],
                            }
                        },
                    ],
                },
            }
        )
    if observation_archive:
        _check(command[:2] == ["gpu-platform-server", "api"], "archive mount is API-only")
        value["volumes"].append(
            {
                "name": ARCHIVE_PVC_NAME,
                "persistentVolumeClaim": {"claimName": ARCHIVE_PVC_NAME},
            }
        )
        value["containers"][0]["volumeMounts"].append(
            {"name": ARCHIVE_PVC_NAME, "mountPath": ARCHIVE_MOUNT, "readOnly": False}
        )
    return value


def observation_archive_pvc(namespace: str, store_id: str):
    """Dedicated storage request, not proof of durability, ownership or backup."""
    _check(
        type(namespace) is str
        and bool(namespace)
        and set(namespace) <= SAFE_NAME - {"."}
        and namespace[0].isalnum()
        and namespace[-1].isalnum()
        and len(namespace) <= 63,
        "safe namespace required",
    )
    _check(
        type(store_id) is str and str(UUID(store_id)) == store_id,
        "canonical observation archive store UUID required",
    )
    value = _object(
        "v1",
        "PersistentVolumeClaim",
        _metadata(ARCHIVE_PVC_NAME, namespace, "observation-archive"),
        spec={
            "accessModes": ["ReadWriteOnce"],
            "volumeMode": "Filesystem",
            "storageClassName": "longhorn",
            "resources": {"requests": {"storage": "1Gi"}},
        },
    )
    value["metadata"]["annotations"] = {"gpu-platform.dev/archive-store-id": store_id}
    return value


def _job(namespace: str, name: str, component: str, spec: dict):
    labels = _metadata(name, namespace, component)["labels"]
    return _object(
        "batch/v1",
        "Job",
        _metadata(name, namespace, component),
        spec={
            "backoffLimit": 0,
            "ttlSecondsAfterFinished": 3600,
            "template": {"metadata": {"labels": labels}, "spec": spec},
        },
    )


def _deployment(namespace: str, name: str, component: str, spec: dict, *, port=None):
    labels = _metadata(name, namespace, component)["labels"]
    container = spec["containers"][0]
    if port is not None:
        container["ports"] = [{"name": "https", "containerPort": port}]
        container["readinessProbe"] = {
            "tcpSocket": {"port": "https"},
            "initialDelaySeconds": 3,
            "periodSeconds": 5,
            "failureThreshold": 12,
        }
    return _object(
        "apps/v1",
        "Deployment",
        _metadata(name, namespace, component),
        spec={
            "replicas": 1,
            "strategy": {"type": "Recreate"},
            "selector": {"matchLabels": {"app.kubernetes.io/component": component}},
            "template": {"metadata": {"labels": labels}, "spec": spec},
        },
    )


def _bootstrap_spec(
    issuer: str, cluster_uid: str, route_namespace: str, route_namespace_uid: str, token: str
):
    values = [str(uuid4()) for _ in range(26)]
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
        *quota,
    ) = values
    scopes = [
        ("tenant", tenant),
        ("principal", admin),
        ("principal", user),
        ("team", team),
        ("project", project),
        ("pool", pool),
        ("physical", physical),
    ]
    return {
        "contract": "operating-bootstrap-v1",
        "bootstrap_id": bootstrap,
        "tenant_id": tenant,
        "issuer": issuer,
        "administrator_id": admin,
        "reason": "dedicated Kubernetes pilot bootstrap",
        "principals": [
            {
                "id": admin,
                "subject": "pilot-operator",
                "oidc_subject": "pilot-operator-subject",
                "policy_admin": True,
            },
            {
                "id": user,
                "subject": "pilot-user",
                "oidc_subject": "pilot-user-subject",
                "policy_admin": False,
            },
        ],
        "teams": [{"id": team}],
        "projects": [
            {
                "id": project,
                "name": "pilot-project",
                "billing_team_id": team,
                "memberships": [
                    {"principal_id": admin, "role": "manager"},
                    {"principal_id": user, "role": "researcher"},
                ],
            }
        ],
        "pools": [{"id": pool, "physical_id": physical, "name": "pilot-pool"}],
        "quotas": [
            {
                "id": quota[index],
                "scope_type": kind,
                "scope_id": identity,
                "gpu_cap": 2,
                "cpu_cap": 4000,
                "memory_cap": 8 * 1024**3,
                "max_elapsed_ms": 60000,
            }
            for index, (kind, identity) in enumerate(scopes)
        ],
        "rate_version": {
            "id": rate,
            "effective_at": "2020-01-01T00:00:00Z",
            "rows": [
                {
                    "tier": "pilot",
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
                "tier": "pilot",
                "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
                "cleanup_margin_ms": 30000,
            }
            for kind in ("user-container", "user-lws")
        ],
        "budgets": [
            {"scope_type": kind, "scope_id": identity, "limit_microcredits": 1_000_000}
            for kind, identity in scopes[:5]
        ],
        "grants": [{"project_id": project, "amount_microcredits": 1_000_000}],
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
                "cluster_uid": cluster_uid,
                "namespace": route_namespace,
                "token_sha256": _sha(token.encode()),
                "runtime": "kubernetes-user-cpu-experimental",
                "routing": {
                    "contract": "user-cpu-route-v1",
                    "pool_id": pool,
                    "scope_id": scope,
                    "namespace_uid": route_namespace_uid,
                    "configuration_sha256": "b" * 64,
                    "architecture": "amd64",
                    "valid_until": "2099-01-01T00:00:00Z",
                },
            }
        ],
        "enable_credit": True,
    }


def _bind_release_labels(document: dict, release: str) -> None:
    """Bind this new bundle's labels/selectors, without mutating legacy globals.

    Secret payloads and bootstrap/accounting inputs are not label projections.
    The default preserves the historical renderer byte contract.
    """
    if release == RELEASE:
        return
    instance = "pilot-v" + release.removeprefix("v").replace(".", "")

    def visit(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"labels", "matchLabels", "selector"} and isinstance(child, dict):
                    if child.get("app.kubernetes.io/instance") in {INSTANCE, DATABASE_INSTANCE}:
                        child["app.kubernetes.io/instance"] = instance
                    if child.get("gpu-platform.example/release") == RELEASE:
                        child["gpu-platform.example/release"] = release
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(document)


def _prepare_check_route_identity(phases: dict, image: str) -> None:
    """Supply administrative role checks with identity before runtime starts.

    This is not a runtime RBAC grant. One-shot jobs have no perpetual sidecar.
    """
    runtime = phases["50-runtime.json"]["items"]
    route = [
        item
        for item in runtime
        if item["kind"] == "ServiceAccount" and item["metadata"]["name"] == "gpu-platform-route"
    ]
    _check(len(route) == 1, "one unissued route identity required")
    for phase, command in (("20-migrate.json", "migrate"), ("40-check.json", "check")):
        jobs = [item for item in phases[phase]["items"] if item["kind"] == "Job"]
        _check(len(jobs) == 1, "one administrative job required")
        job = jobs[0]
        pod = job["spec"]["template"]["spec"]
        _check("serviceAccountName" not in pod, "administrative identity already prepared")
        _check(
            pod["containers"][0]["command"][:2] == ["gpu-platform-server", command],
            "administrative job required",
        )
        job["spec"]["template"]["spec"] = _product_pod_spec(
            image,
            "gpu-platform-private-inputs",
            pod["containers"][0]["command"],
            route_identity="gpu-platform-route",
        )
    runtime.remove(route[0])
    phases["20-migrate.json"]["items"].insert(1, route[0])


def render(args) -> dict:
    release_version = getattr(args, "release_version", RELEASE)
    _check(
        type(release_version) is str
        and re.fullmatch(r"v0\.[1-9][0-9]{0,3}", release_version) is not None,
        "bounded canonical release version required",
    )
    namespace = args.namespace
    _check(
        namespace
        and set(namespace) <= SAFE_NAME - {"."}
        and namespace[0].isalnum()
        and namespace[-1].isalnum()
        and len(namespace) <= 63,
        "safe namespace required",
    )
    UUID(args.cluster_uid)
    UUID(args.route_namespace_uid)
    UUID(args.kubernetes_service_uid)
    UUID(args.kubernetes_endpoint_slice_uid)
    control_node = getattr(args, "control_node", DEFAULT_CONTROL_NODE)
    _check(
        type(control_node) is str
        and len(control_node) <= 253
        and all(
            re.fullmatch(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?", label)
            for label in control_node.split(".")
        ),
        "valid Kubernetes control node name required",
    )
    archive_store_id = getattr(args, "observation_archive_store_id", None)
    archive_pvc = (
        observation_archive_pvc(namespace, archive_store_id)
        if archive_store_id is not None
        else None
    )
    kubernetes_service_ip = ip_address(args.kubernetes_service_ip)
    kubernetes_endpoint_ip = ip_address(args.kubernetes_endpoint_ip)
    _check(
        kubernetes_service_ip.version == 4
        and kubernetes_endpoint_ip.version == 4
        and 1 <= args.kubernetes_endpoint_port <= 65535,
        "bounded IPv4 Kubernetes API endpoints required",
    )
    release_raw = Path(args.release_manifest).read_bytes()
    release = json.loads(release_raw)
    _check(release.get("contract") == "gpu-platform-wheel-set/v1", "release manifest required")
    _check(release.get("architecture") == "x86_64", "amd64 release required")
    cluster_ca = Path(args.kubernetes_ca_file).read_bytes()
    _check(0 < len(cluster_ca) <= 1024 * 1024, "bounded Kubernetes CA required")
    try:
        x509.load_pem_x509_certificate(cluster_ca)
    except ValueError:
        raise ValueError("valid in-cluster Kubernetes route CA required") from None
    output = _private_output_directory(Path(args.output_directory))

    passwords = {role: secrets.token_hex(24) for role in PROCESS_ROLES}
    postgres_password = secrets.token_hex(24)
    cursor_secret = secrets.token_urlsafe(48)
    agent_registration_token = secrets.token_urlsafe(48)
    db_host = f"postgres.{namespace}.svc.cluster.local"
    db_ca, db_cert, db_key = _signed_server_certificate(
        db_host, ["postgres", f"postgres.{namespace}", f"postgres.{namespace}.svc", db_host]
    )
    api_host = f"gpu-platform-api.{namespace}.svc.cluster.local"
    api_ca, api_cert, api_key = _signed_server_certificate(
        api_host,
        [
            "gpu-platform-api",
            f"gpu-platform-api.{namespace}",
            f"gpu-platform-api.{namespace}.svc",
            api_host,
        ],
    )
    oidc_host = f"pilot-oidc.{namespace}.svc.cluster.local"
    oidc_ca, oidc_cert, oidc_key = _signed_server_certificate(
        oidc_host,
        ["pilot-oidc", f"pilot-oidc.{namespace}", f"pilot-oidc.{namespace}.svc", oidc_host],
    )
    signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    signing_key_raw = signing_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    signing_kid = "pilot-v" + release_version.removeprefix("v").replace(".", "") + "-key-1"
    signing_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key()))
    signing_jwk.update({"kid": signing_kid, "alg": "RS256", "use": "sig", "key_ops": ["verify"]})
    jwks_raw = json.dumps({"keys": [signing_jwk]}, sort_keys=True, separators=(",", ":"))
    principals = {role: "gp_" + role.replace("-", "_") for role in PROCESS_ROLES}
    dsn = {
        role: (
            f"host={db_host} port=5432 dbname=gpu_platform_pilot user={principals[role]} "
            f"password={passwords[role]} sslmode=verify-full sslrootcert=/runtime/db-ca.pem "
            "gssencmode=disable"
        )
        for role in PROCESS_ROLES
    }
    issuer = f"https://pilot-issuer.{namespace}.invalid"
    jwks_url = f"https://{oidc_host}:9443/keys"
    issued_at = int(time.time())

    def access_token(subject: str, client_id: str) -> str:
        return jwt.encode(
            {
                "iss": issuer,
                "sub": subject,
                "aud": "gpu-platform-api",
                "iat": issued_at,
                "exp": issued_at + 3600,
                "jti": str(uuid4()),
                "client_id": client_id,
            },
            signing_key,
            algorithm="RS256",
            headers={"kid": signing_kid, "typ": "at+jwt"},
        )

    operator_token = access_token("pilot-operator-subject", "pilot-operator-cli")
    user_token = access_token("pilot-user-subject", "pilot-user-cli")
    bootstrap = _bootstrap_spec(
        issuer,
        args.cluster_uid,
        args.route_namespace,
        args.route_namespace_uid,
        agent_registration_token,
    )
    release_digest = _sha(release_raw)
    catalog = {
        "contract": "user-serving-transports-v1",
        "clusters": [
            {
                "cluster_uid": args.cluster_uid,
                "server": "https://kubernetes.default.svc",
                "ca_file": "/runtime/cluster-ca.pem",
                "ca_sha256": _sha(cluster_ca),
                "token_file": "/runtime/route.token",
            }
        ],
    }
    scope = {
        "contract": "serving-scope-provisioner-v1",
        "cluster_uid": args.cluster_uid,
        "server": "https://kubernetes.default.svc",
        "ca_file": "/runtime/cluster-ca.pem",
        "ca_sha256": _sha(cluster_ca),
        "token_file": "/runtime/route.token",
    }
    config = {
        "contract": "gpu-platform-pilot-deployment/v1",
        "profile": "pilot",
        "deployment_id": str(uuid4()),
        "schema_version": SCHEMA_VERSION,
        "auth_mode": "oidc-access-token",
        "oidc": {
            "issuer": issuer,
            "audience": "gpu-platform-api",
            "jwks_url": jwks_url,
            "ca_file": "/runtime/oidc-ca.pem",
            "ca_sha256": _sha(oidc_ca),
        },
        "release": {
            "manifest_file": "/runtime/release.json",
            "manifest_sha256": release_digest,
            "python_version": release["python_version"],
            "architecture": release["architecture"],
            "kubernetes_version": args.kubernetes_version,
            "volcano_version": args.volcano_version,
            "lws_version": args.lws_version,
        },
        "database": {
            "ca_file": "/runtime/db-ca.pem",
            "ca_sha256": _sha(db_ca),
            "dsn_files": {role: f"/runtime/{role}.dsn" for role in PROCESS_ROLES},
        },
        "cursor_secret_file": "/runtime/cursor.secret",
        "api_tls": {
            "listen_host": "0.0.0.0",
            "listen_port": 8443,
            "certificate_file": "/runtime/api.crt",
            "certificate_sha256": _sha(api_cert),
            "private_key_file": "/runtime/api.key",
        },
        "runtime_mode": "registered-agents-only",
        "bootstrap_authority": "database-owner-offline-v1",
        "serving_authority": "postgres-current-head-v1",
        "user_serving_catalog": "/runtime/serving-catalog.json",
        "serving_scope_provisioner": "/runtime/scope-provisioner.json",
    }
    private_inputs: dict[str, bytes | str] = {
        "config.json": json.dumps(config, sort_keys=True),
        "release.json": release_raw,
        "db-ca.pem": db_ca,
        "cluster-ca.pem": cluster_ca,
        "oidc-ca.pem": oidc_ca,
        "api-ca.pem": api_ca,
        "api.crt": api_cert,
        "api.key": api_key,
        "cursor.secret": cursor_secret,
        "serving-catalog.json": json.dumps(catalog, sort_keys=True),
        "scope-provisioner.json": json.dumps(scope, sort_keys=True),
        "bootstrap.json": json.dumps(bootstrap, sort_keys=True),
        **{f"{role}.dsn": value for role, value in dsn.items()},
    }
    if archive_pvc is not None:
        config["observation_archive"] = {"root": ARCHIVE_ROOT, "store_id": archive_store_id}
        private_inputs["config.json"] = json.dumps(config, sort_keys=True)
    init_script = """#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<EOSQL
CREATE ROLE gp_migration LOGIN PASSWORD '$MIGRATION_PASSWORD';
CREATE ROLE gp_api LOGIN PASSWORD '$API_PASSWORD';
CREATE ROLE gp_worker LOGIN PASSWORD '$WORKER_PASSWORD';
CREATE ROLE gp_user_serving_worker LOGIN PASSWORD '$USER_SERVING_PASSWORD';
CREATE ROLE gp_serving_scope_worker LOGIN PASSWORD '$SERVING_SCOPE_PASSWORD';
CREATE DATABASE gpu_platform_pilot OWNER gp_migration;
EOSQL
"""
    postgres_env = {
        "POSTGRES_PASSWORD": postgres_password,
        "MIGRATION_PASSWORD": passwords["migration"],
        "API_PASSWORD": passwords["api"],
        "WORKER_PASSWORD": passwords["worker"],
        "USER_SERVING_PASSWORD": passwords["user-serving-worker"],
        "SERVING_SCOPE_PASSWORD": passwords["serving-scope-worker"],
    }
    namespace_object = _object(
        "v1",
        "Namespace",
        {
            **_metadata(namespace),
            "labels": {
                **_metadata(namespace)["labels"],
                "pod-security.kubernetes.io/enforce": "baseline",
                "pod-security.kubernetes.io/audit": "restricted",
                "pod-security.kubernetes.io/warn": "restricted",
            },
        },
    )
    service_account = _object(
        "v1",
        "ServiceAccount",
        _metadata("gpu-platform-runtime", namespace, "runtime"),
        automountServiceAccountToken=False,
    )
    route_service_account = _object(
        "v1",
        "ServiceAccount",
        _metadata("gpu-platform-route", namespace, "route-identity"),
        automountServiceAccountToken=False,
    )
    scope_provisioner_service_account = _object(
        "v1",
        "ServiceAccount",
        _metadata("gpu-platform-scope-provisioner", namespace, "scope-provisioner-identity"),
        automountServiceAccountToken=False,
    )
    identity_labels = {
        "app.kubernetes.io/name": "gpu-platform",
        "app.kubernetes.io/instance": INSTANCE,
        "app.kubernetes.io/component": "identity",
        "gpu-platform.example/release": RELEASE,
    }
    identity_objects = [
        _secret(
            "pilot-oidc-material",
            namespace,
            {"tls.crt": oidc_cert, "tls.key": oidc_key, "jwks.json": jwks_raw},
            "identity",
        ),
        _object(
            "v1",
            "ConfigMap",
            _metadata("pilot-oidc-server", namespace, "identity"),
            data={"server.py": OIDC_SERVER},
        ),
        _object(
            "v1",
            "Service",
            _metadata("pilot-oidc", namespace, "identity"),
            spec={
                "selector": {"app.kubernetes.io/component": "identity"},
                "ports": [{"name": "https", "port": 9443, "targetPort": "https"}],
            },
        ),
        _object(
            "apps/v1",
            "Deployment",
            _metadata("pilot-oidc", namespace, "identity"),
            spec={
                "replicas": 1,
                "strategy": {"type": "Recreate"},
                "selector": {"matchLabels": {"app.kubernetes.io/component": "identity"}},
                "template": {
                    "metadata": {"labels": identity_labels},
                    "spec": {
                        "automountServiceAccountToken": False,
                        "nodeName": control_node,
                        "securityContext": {
                            "runAsNonRoot": True,
                            "runAsUser": 10001,
                            "runAsGroup": 10001,
                            "fsGroup": 10001,
                            "fsGroupChangePolicy": "OnRootMismatch",
                            "seccompProfile": {"type": "RuntimeDefault"},
                        },
                        "containers": [
                            {
                                "name": "issuer",
                                "image": args.product_image,
                                "imagePullPolicy": "Never",
                                "command": ["python", "/server/server.py"],
                                "env": [{"name": "PYTHONDONTWRITEBYTECODE", "value": "1"}],
                                "ports": [{"name": "https", "containerPort": 9443}],
                                "readinessProbe": {
                                    "tcpSocket": {"port": "https"},
                                    "initialDelaySeconds": 2,
                                    "periodSeconds": 3,
                                    "failureThreshold": 20,
                                },
                                "securityContext": {
                                    "runAsNonRoot": True,
                                    "runAsUser": 10001,
                                    "runAsGroup": 10001,
                                    "allowPrivilegeEscalation": False,
                                    "readOnlyRootFilesystem": True,
                                    "capabilities": {"drop": ["ALL"]},
                                },
                                "resources": {
                                    "requests": {"cpu": "10m", "memory": "32Mi"},
                                    "limits": {"cpu": "250m", "memory": "128Mi"},
                                },
                                "volumeMounts": [
                                    {"name": "server", "mountPath": "/server", "readOnly": True},
                                    {"name": "issuer", "mountPath": "/issuer", "readOnly": True},
                                ],
                            }
                        ],
                        "volumes": [
                            {
                                "name": "server",
                                "configMap": {"name": "pilot-oidc-server", "defaultMode": 0o444},
                            },
                            {
                                "name": "issuer",
                                "secret": {
                                    "secretName": "pilot-oidc-material",
                                    "defaultMode": 0o440,
                                },
                            },
                        ],
                    },
                },
            },
        ),
    ]
    postgres_labels = {
        "app.kubernetes.io/name": "gpu-platform-postgres",
        "app.kubernetes.io/instance": DATABASE_INSTANCE,
    }
    postgres_objects = [
        _secret("postgres-credentials", namespace, postgres_env, "database"),
        _secret(
            "postgres-tls", namespace, {"server.crt": db_cert, "server.key": db_key}, "database"
        ),
        _object(
            "v1",
            "ConfigMap",
            _metadata("postgres-init", namespace, "database"),
            data={"01-init.sh": init_script},
        ),
        _object(
            "v1",
            "Service",
            _metadata("postgres", namespace, "database"),
            spec={
                "selector": postgres_labels,
                "ports": [{"name": "postgres", "port": 5432, "targetPort": 5432}],
            },
        ),
        _object(
            "v1",
            "PersistentVolumeClaim",
            _metadata("postgres-data", namespace, "database"),
            spec={"accessModes": ["ReadWriteOnce"], "resources": {"requests": {"storage": "5Gi"}}},
        ),
    ]
    postgres_objects.append(
        _object(
            "apps/v1",
            "StatefulSet",
            _metadata("postgres", namespace, "database"),
            spec={
                "serviceName": "postgres",
                "replicas": 1,
                "selector": {"matchLabels": postgres_labels},
                "template": {
                    "metadata": {"labels": postgres_labels},
                    "spec": {
                        "nodeName": control_node,
                        "terminationGracePeriodSeconds": 30,
                        "initContainers": [
                            {
                                "name": "materialize-tls",
                                "image": args.postgres_image,
                                "imagePullPolicy": "Never",
                                "command": [
                                    "/bin/sh",
                                    "-ec",
                                    "cp /source/server.crt /tls/server.crt; cp /source/server.key /tls/server.key; "
                                    "chown 70:70 /tls/*; chmod 0600 /tls/server.key; chmod 0644 /tls/server.crt",
                                ],
                                "securityContext": {
                                    "runAsUser": 0,
                                    "runAsGroup": 0,
                                    "allowPrivilegeEscalation": False,
                                },
                                "volumeMounts": [
                                    {
                                        "name": "tls-source",
                                        "mountPath": "/source",
                                        "readOnly": True,
                                    },
                                    {"name": "tls", "mountPath": "/tls"},
                                ],
                            }
                        ],
                        "containers": [
                            {
                                "name": "postgres",
                                "image": args.postgres_image,
                                "imagePullPolicy": "Never",
                                "args": [
                                    "-c",
                                    "ssl=on",
                                    "-c",
                                    "ssl_cert_file=/tls/server.crt",
                                    "-c",
                                    "ssl_key_file=/tls/server.key",
                                    "-c",
                                    "password_encryption=scram-sha-256",
                                ],
                                "env": [
                                    {"name": "PGDATA", "value": "/var/lib/postgresql/data/pgdata"}
                                ]
                                + [
                                    {
                                        "name": key,
                                        "valueFrom": {
                                            "secretKeyRef": {
                                                "name": "postgres-credentials",
                                                "key": key,
                                            }
                                        },
                                    }
                                    for key in sorted(postgres_env)
                                ],
                                "ports": [{"name": "postgres", "containerPort": 5432}],
                                "readinessProbe": {
                                    "exec": {"command": ["pg_isready", "-U", "postgres"]},
                                    "initialDelaySeconds": 5,
                                    "periodSeconds": 5,
                                    "failureThreshold": 24,
                                },
                                "resources": {
                                    "requests": {"cpu": "100m", "memory": "256Mi"},
                                    "limits": {"cpu": "2", "memory": "2Gi"},
                                },
                                "volumeMounts": [
                                    {"name": "data", "mountPath": "/var/lib/postgresql/data"},
                                    {
                                        "name": "init",
                                        "mountPath": "/docker-entrypoint-initdb.d",
                                        "readOnly": True,
                                    },
                                    {"name": "tls", "mountPath": "/tls", "readOnly": True},
                                ],
                            }
                        ],
                        "volumes": [
                            {
                                "name": "data",
                                "persistentVolumeClaim": {"claimName": "postgres-data"},
                            },
                            {
                                "name": "init",
                                "configMap": {"name": "postgres-init", "defaultMode": 0o555},
                            },
                            {
                                "name": "tls-source",
                                "secret": {"secretName": "postgres-tls", "defaultMode": 0o400},
                            },
                            {"name": "tls", "emptyDir": {"medium": "Memory", "sizeLimit": "2Mi"}},
                        ],
                    },
                },
            },
        )
    )
    runtime_secret = _secret("gpu-platform-private-inputs", namespace, private_inputs, "runtime")
    migration = _job(
        namespace,
        "gpu-platform-migrate",
        "migration",
        _product_pod_spec(
            args.product_image,
            runtime_secret["metadata"]["name"],
            ["gpu-platform-server", "migrate", "--config", "/runtime/config.json"],
            control_node=control_node,
        ),
    )
    bootstrap_job = _job(
        namespace,
        "gpu-platform-bootstrap",
        "bootstrap",
        _product_pod_spec(
            args.product_image,
            runtime_secret["metadata"]["name"],
            [
                "gpu-platform-bootstrap",
                "apply",
                "--config",
                "/runtime/config.json",
                "--spec",
                "/runtime/bootstrap.json",
            ],
            control_node=control_node,
        ),
    )
    check = _job(
        namespace,
        "gpu-platform-check",
        "check",
        _product_pod_spec(
            args.product_image,
            runtime_secret["metadata"]["name"],
            ["gpu-platform-server", "check", "--config", "/runtime/config.json"],
            control_node=control_node,
        ),
    )
    runtime = [
        service_account,
        route_service_account,
        scope_provisioner_service_account,
        runtime_secret,
    ]
    for process in ("api", "worker", "user-serving-worker", "serving-scope-worker"):
        name = "gpu-platform-" + process
        spec = _product_pod_spec(
            args.product_image,
            runtime_secret["metadata"]["name"],
            ["gpu-platform-server", process, "--config", "/runtime/config.json"],
            restart="Always",
            database_role=process,
            route_identity=(
                "gpu-platform-scope-provisioner"
                if process == "serving-scope-worker"
                else "gpu-platform-route"
                if process in {"api", "user-serving-worker"}
                else None
            ),
            observation_archive=archive_pvc is not None and process == "api",
            control_node=control_node,
        )
        if "serviceAccountName" not in spec:
            spec["serviceAccountName"] = "gpu-platform-runtime"
        runtime.append(
            _deployment(namespace, name, process, spec, port=8443 if process == "api" else None)
        )
    runtime.append(
        _object(
            "v1",
            "Service",
            _metadata("gpu-platform-api", namespace, "api"),
            spec={
                "selector": {"app.kubernetes.io/component": "api"},
                "ports": [{"name": "https", "port": 8443, "targetPort": "https"}],
            },
        )
    )
    runtime.extend(
        [
            _object(
                "networking.k8s.io/v1",
                "NetworkPolicy",
                _metadata("default-deny", namespace, "network"),
                spec={"podSelector": {}, "policyTypes": ["Ingress", "Egress"]},
            ),
            _object(
                "networking.k8s.io/v1",
                "NetworkPolicy",
                _metadata("allow-postgres", namespace, "network"),
                spec={
                    "podSelector": {"matchLabels": postgres_labels},
                    "policyTypes": ["Ingress"],
                    "ingress": [
                        {
                            "from": [
                                {
                                    "namespaceSelector": {
                                        "matchLabels": {"kubernetes.io/metadata.name": namespace}
                                    },
                                    "podSelector": {
                                        "matchLabels": {"app.kubernetes.io/name": "gpu-platform"}
                                    },
                                }
                            ],
                            "ports": [{"protocol": "TCP", "port": 5432}],
                        }
                    ],
                },
            ),
            _object(
                "networking.k8s.io/v1",
                "NetworkPolicy",
                _metadata("allow-runtime-egress", namespace, "network"),
                spec={
                    "podSelector": {"matchLabels": {"app.kubernetes.io/name": "gpu-platform"}},
                    "policyTypes": ["Egress"],
                    "egress": [
                        {
                            "to": [{"podSelector": {"matchLabels": postgres_labels}}],
                            "ports": [{"protocol": "TCP", "port": 5432}],
                        },
                        {
                            "to": [
                                {
                                    "podSelector": {
                                        "matchLabels": {"app.kubernetes.io/component": "identity"}
                                    }
                                }
                            ],
                            "ports": [{"protocol": "TCP", "port": 9443}],
                        },
                        {
                            "to": [
                                {
                                    "namespaceSelector": {
                                        "matchLabels": {
                                            "kubernetes.io/metadata.name": "kube-system"
                                        }
                                    }
                                }
                            ],
                            "ports": [
                                {"protocol": "UDP", "port": 53},
                                {"protocol": "TCP", "port": 53},
                            ],
                        },
                    ],
                },
            ),
            _object(
                "networking.k8s.io/v1",
                "NetworkPolicy",
                _metadata("allow-route-kubernetes-api", namespace, "network"),
                spec={
                    "podSelector": {
                        "matchExpressions": [
                            {
                                "key": "app.kubernetes.io/component",
                                "operator": "In",
                                "values": [
                                    "api",
                                    "serving-scope-worker",
                                    "user-serving-worker",
                                ],
                            }
                        ]
                    },
                    "policyTypes": ["Egress"],
                    "egress": [
                        {
                            "to": [{"ipBlock": {"cidr": f"{kubernetes_service_ip}/32"}}],
                            "ports": [{"protocol": "TCP", "port": 443}],
                        },
                        {
                            "to": [{"ipBlock": {"cidr": f"{kubernetes_endpoint_ip}/32"}}],
                            "ports": [
                                {
                                    "protocol": "TCP",
                                    "port": args.kubernetes_endpoint_port,
                                }
                            ],
                        },
                    ],
                },
            ),
            _object(
                "networking.k8s.io/v1",
                "NetworkPolicy",
                _metadata("allow-identity-ingress", namespace, "network"),
                spec={
                    "podSelector": {"matchLabels": {"app.kubernetes.io/component": "identity"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [
                        {
                            "from": [
                                {
                                    "podSelector": {
                                        "matchLabels": {"app.kubernetes.io/name": "gpu-platform"}
                                    }
                                }
                            ],
                            "ports": [{"protocol": "TCP", "port": 9443}],
                        }
                    ],
                },
            ),
            _object(
                "networking.k8s.io/v1",
                "NetworkPolicy",
                _metadata("allow-api-ingress", namespace, "network"),
                spec={
                    "podSelector": {"matchLabels": {"app.kubernetes.io/component": "api"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"ports": [{"protocol": "TCP", "port": 8443}]}],
                },
            ),
        ]
    )
    phases = {
        "00-namespace.json": _list([namespace_object]),
        "10-database.json": _list(postgres_objects),
        "15-identity.json": _list(identity_objects),
        "20-migrate.json": _list([runtime_secret, migration]),
        "30-bootstrap.json": _list([bootstrap_job]),
        "40-check.json": _list([check]),
    }
    if archive_pvc is not None:
        phases["45-observation-archive.json"] = _list([archive_pvc])
    phases["50-runtime.json"] = _list([item for item in runtime if item is not runtime_secret])
    if release_version != RELEASE:
        _prepare_check_route_identity(phases, args.product_image)
    digests = {}
    inventory: list[dict[str, str]] = []
    for filename, document in phases.items():
        _bind_release_labels(document, release_version)
        raw = json.dumps(document, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        _write_new(output / filename, raw, 0o600)
        digests[filename] = _sha(raw)
        inventory.extend(
            {"phase": filename, "kind": item["kind"], "name": item["metadata"]["name"]}
            for item in document["items"]
        )
    receipt = {
        "contract": CONTRACT,
        "namespace": namespace,
        "schema_version": SCHEMA_VERSION,
        "release": release_version,
        "node_name": control_node,
        "cluster_uid": args.cluster_uid,
        "product_image": args.product_image,
        "postgres_image": args.postgres_image,
        "release_manifest_sha256": release_digest,
        "database_ca_sha256": _sha(db_ca),
        "kubernetes_ca_sha256": _sha(cluster_ca),
        "api_ca_sha256": _sha(api_ca),
        "api_certificate_sha256": _sha(api_cert),
        "oidc_issuer": issuer,
        "oidc_jwks_url": jwks_url,
        "oidc_ca_sha256": _sha(oidc_ca),
        "oidc_certificate_sha256": _sha(oidc_cert),
        "oidc_signing_kid": signing_kid,
        "operator_token_sha256": _sha(operator_token.encode()),
        "user_token_sha256": _sha(user_token.encode()),
        "phases": digests,
        "objects": inventory,
        "managed_database": False,
        "longhorn_pvc_requested": True,
        "observation_archive_requested": archive_pvc is not None,
        "observation_archive": (
            {
                "store_id": archive_store_id,
                "pvc": ARCHIVE_PVC_NAME,
                "root": ARCHIVE_ROOT,
                "storage": "1Gi",
                "storage_class": "longhorn",
                "api_owner_uid": 10001,
                "api_owner_gid": 10001,
                "api_only_mount": True,
                "actual_ownership_verified": False,
                "restart_readback_accepted": False,
                "backup_custody_accepted": False,
                "preserve_on_uninstall": True,
            }
            if archive_pvc is not None
            else None
        ),
        "backup_rpo_rto_accepted": False,
        "actual_apply_performed": False,
        "accounting_or_credit_authority": False,
        "route_token_source": "projected-service-account-token-with-atomic-refresh",
        "route_ca_source": "projected-kube-root-ca-with-hash-pin-and-atomic-refresh",
        "route_rbac_installed": False,
        "scope_provisioner_service_account": "gpu-platform-scope-provisioner",
        "scope_provisioner_rbac_installed": False,
        "kubernetes_api_network_pin": {
            "service_uid": args.kubernetes_service_uid,
            "service_ip": str(kubernetes_service_ip),
            "service_port": 443,
            "endpoint_slice_uid": args.kubernetes_endpoint_slice_uid,
            "endpoint_ip": str(kubernetes_endpoint_ip),
            "endpoint_port": args.kubernetes_endpoint_port,
        },
    }
    receipt_raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    _write_new(output / "oidc-signing.key", signing_key_raw, 0o600)
    _write_new(output / "operator.token", operator_token.encode(), 0o600)
    _write_new(output / "user.token", user_token.encode(), 0o600)
    _write_new(output / "receipt.json", receipt_raw, 0o600)
    parent = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return {**receipt, "receipt_sha256": _sha(receipt_raw)}


def main():
    parser = argparse.ArgumentParser(
        description="Render a private phased Kubernetes P2 pilot bundle."
    )
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--release-manifest", required=True)
    parser.add_argument("--kubernetes-ca-file", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument(
        "--control-node",
        default=DEFAULT_CONTROL_NODE,
        help="Node hosting the pilot API, workers, identity and PostgreSQL",
    )
    parser.add_argument("--release-version", default=RELEASE)
    parser.add_argument("--cluster-uid", required=True)
    parser.add_argument("--route-namespace", required=True)
    parser.add_argument("--route-namespace-uid", required=True)
    parser.add_argument("--kubernetes-service-uid", required=True)
    parser.add_argument("--kubernetes-service-ip", required=True)
    parser.add_argument("--kubernetes-endpoint-slice-uid", required=True)
    parser.add_argument("--kubernetes-endpoint-ip", required=True)
    parser.add_argument("--kubernetes-endpoint-port", type=int, required=True)
    parser.add_argument("--product-image", required=True)
    parser.add_argument("--postgres-image", required=True)
    parser.add_argument("--kubernetes-version", required=True)
    parser.add_argument("--volcano-version", required=True)
    parser.add_argument("--lws-version", required=True)
    parser.add_argument("--observation-archive-store-id", help="Reviewed persistent archive UUID")
    print(json.dumps(render(parser.parse_args()), sort_keys=True))


if __name__ == "__main__":
    main()
