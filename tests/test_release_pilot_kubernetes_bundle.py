import base64
import hashlib
import json
import stat
from argparse import Namespace
from pathlib import Path

import jwt
import pytest

from scripts.release_pilot_kubernetes_bundle import (
    PROCESS_ROLES,
    _signed_server_certificate,
    render,
)


def arguments(tmp_path, manifest):
    return Namespace(
        output_directory=str(tmp_path / "bundle"),
        release_manifest=str(manifest),
        kubernetes_ca_file=str(manifest.with_name("cluster-ca.pem")),
        namespace="gpu-platform-pilot-release-v0235",
        cluster_uid="6ed4093c-ef08-4bab-947c-d60283ac91d1",
        route_namespace="gpu-platform-pilot-trial-v0201",
        route_namespace_uid="486d981e-c04b-4fc2-b7f7-6dfc127aa2c0",
        kubernetes_service_uid="6ca9fa67-24d5-4e36-b470-fa3dccf935c5",
        kubernetes_service_ip="10.43.0.1",
        kubernetes_endpoint_slice_uid="fb6c9bbc-d265-4695-a0c2-4aa321a28b47",
        kubernetes_endpoint_ip="10.1.92.12",
        kubernetes_endpoint_port=6443,
        product_image="gpu-platform-pilot-runtime:local-v0235",
        postgres_image="postgres:16-alpine",
        kubernetes_version="v1.35.5+rke2r2",
        volcano_version="v1.15.2",
        lws_version="v0.10.0",
    )


@pytest.fixture
def manifest(tmp_path):
    path = tmp_path / "release.json"
    path.write_text(
        json.dumps(
            {
                "contract": "gpu-platform-wheel-set/v1",
                "python_version": "3.12.14",
                "architecture": "x86_64",
                "packages": {
                    name: "a" * 64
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
    ca, _, _ = _signed_server_certificate("kubernetes.default.svc", ["kubernetes.default.svc"])
    path.with_name("cluster-ca.pem").write_bytes(ca)
    return path


def load(path: Path):
    return json.loads(path.read_text())


def test_renders_private_phased_bundle_without_host_or_gpu_authority(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    root = tmp_path / "bundle"
    assert stat.S_IMODE(root.stat().st_mode) == 0o700
    assert result["actual_apply_performed"] is False
    assert result["managed_database"] is False
    assert result["accounting_or_credit_authority"] is False
    assert set(path.name for path in root.iterdir()) == {
        "00-namespace.json",
        "10-database.json",
        "15-identity.json",
        "20-migrate.json",
        "30-bootstrap.json",
        "40-check.json",
        "50-runtime.json",
        "oidc-signing.key",
        "operator.token",
        "receipt.json",
        "user.token",
    }
    assert all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in root.iterdir())
    documents = [load(path) for path in root.glob("[0-9][0-9]-*.json")]
    raw = json.dumps(documents)
    assert "hostPath" not in raw
    assert "nvidia.com/gpu" not in raw
    assert 'imagePullPolicy": "Never' in raw
    assert "workstation1" in raw
    assert "PersistentVolumeClaim" in raw
    migrate = load(root / "20-migrate.json")["items"][1]["spec"]["template"]["spec"]
    assert migrate["initContainers"][0]["securityContext"]["runAsNonRoot"] is True
    assert migrate["containers"][0]["securityContext"]["runAsNonRoot"] is True
    assert migrate["securityContext"]["fsGroup"] == 10001


def test_private_test_issuer_exposes_only_public_jwks_and_pinned_ca(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    root = tmp_path / "bundle"
    identity = load(root / "15-identity.json")["items"]
    material = next(item for item in identity if item["kind"] == "Secret")
    secret_values = {key: base64.b64decode(value) for key, value in material["data"].items()}
    assert set(secret_values) == {"jwks.json", "tls.crt", "tls.key"}
    jwk = json.loads(secret_values["jwks.json"])["keys"][0]
    assert jwk["kid"] == result["oidc_signing_kid"]
    assert jwk["key_ops"] == ["verify"]
    assert not ({"d", "p", "q", "dp", "dq", "qi", "oth"} & set(jwk))

    migration_secret = load(root / "20-migrate.json")["items"][0]
    inputs = {key: base64.b64decode(value) for key, value in migration_secret["data"].items()}
    config = json.loads(inputs["config.json"])
    assert config["oidc"] == {
        "issuer": result["oidc_issuer"],
        "audience": "gpu-platform-api",
        "jwks_url": result["oidc_jwks_url"],
        "ca_file": "/runtime/oidc-ca.pem",
        "ca_sha256": result["oidc_ca_sha256"],
    }
    assert hashlib.sha256(inputs["oidc-ca.pem"]).hexdigest() == result["oidc_ca_sha256"]
    assert "oidc-signing.key" not in inputs
    assert "operator.token" not in inputs and "user.token" not in inputs

    for filename, subject, digest_key in (
        ("operator.token", "pilot-operator-subject", "operator_token_sha256"),
        ("user.token", "pilot-user-subject", "user_token_sha256"),
    ):
        raw = (root / filename).read_text()
        claims = jwt.decode(raw, options={"verify_signature": False})
        assert claims["iss"] == result["oidc_issuer"]
        assert claims["sub"] == subject
        assert hashlib.sha256(raw.encode()).hexdigest() == result[digest_key]

    rendered = "".join(path.read_text() for path in root.glob("*.json"))
    assert (root / "oidc-signing.key").read_text() not in rendered
    assert (root / "operator.token").read_text() not in rendered
    assert (root / "user.token").read_text() not in rendered
    assert result["release"] == "v0.243"
    assert result["oidc_signing_kid"] == "pilot-v0243-key-1"


def test_secret_has_distinct_scram_roles_and_no_plaintext_in_receipt(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    phase = load(tmp_path / "bundle" / "20-migrate.json")
    secret = phase["items"][0]
    values = {key: base64.b64decode(value).decode() for key, value in secret["data"].items()}
    dsns = [values[f"{role}.dsn"] for role in PROCESS_ROLES]
    assert len(set(dsns)) == len(PROCESS_ROLES)
    assert all("sslmode=verify-full" in value for value in dsns)
    catalog = json.loads(values["serving-catalog.json"])
    assert catalog["clusters"][0]["ca_file"] == "/runtime/cluster-ca.pem"
    assert "route.token" not in values
    receipt = (tmp_path / "bundle" / "receipt.json").read_text()
    assert all(value.split("password=", 1)[1].split()[0] not in receipt for value in dsns)
    assert result["database_ca_sha256"] in receipt


def test_route_identity_uses_rotating_projected_token_without_static_secret(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    runtime = load(tmp_path / "bundle" / "50-runtime.json")["items"]
    accounts = {item["metadata"]["name"] for item in runtime if item["kind"] == "ServiceAccount"}
    assert accounts == {
        "gpu-platform-route",
        "gpu-platform-runtime",
        "gpu-platform-scope-provisioner",
    }
    deployments = {
        item["metadata"]["name"]: item for item in runtime if item["kind"] == "Deployment"
    }
    for process in ("api", "user-serving-worker", "serving-scope-worker"):
        pod = deployments["gpu-platform-" + process]["spec"]["template"]["spec"]
        assert pod["serviceAccountName"] == (
            "gpu-platform-scope-provisioner"
            if process == "serving-scope-worker"
            else "gpu-platform-route"
        )
        projection = next(
            volume["projected"]
            for volume in pod["volumes"]
            if volume["name"] == "projected-route-token"
        )
        assert projection == {
            "defaultMode": 0o440,
            "sources": [
                {"serviceAccountToken": {"path": "token", "expirationSeconds": 3600}},
                {
                    "configMap": {
                        "name": "kube-root-ca.crt",
                        "items": [{"key": "ca.crt", "path": "ca.crt"}],
                    }
                },
            ],
        }
        assert pod["initContainers"][-1]["name"] == "materialize-route-token"
        assert pod["containers"][-1]["name"] == "refresh-route-token"
        assert (
            "mv /runtime/.route.token.next /runtime/route.token"
            in pod["containers"][-1]["command"][-1]
        )
        assert (
            "mv /runtime/.cluster-ca.pem.next /runtime/cluster-ca.pem"
            in pod["containers"][-1]["command"][-1]
        )
    worker = deployments["gpu-platform-worker"]["spec"]["template"]["spec"]
    assert worker["serviceAccountName"] == "gpu-platform-runtime"
    assert not any(volume["name"] == "projected-route-token" for volume in worker["volumes"])
    assert result["route_rbac_installed"] is False
    assert result["scope_provisioner_rbac_installed"] is False
    assert result["route_ca_source"] == ("projected-kube-root-ca-with-hash-pin-and-atomic-refresh")


def test_runtime_network_policy_keeps_existing_database_identity_selector(tmp_path, manifest):
    render(arguments(tmp_path, manifest))
    root = tmp_path / "bundle"
    database = load(root / "10-database.json")["items"]
    stateful = next(item for item in database if item["kind"] == "StatefulSet")
    labels = stateful["spec"]["template"]["metadata"]["labels"]
    runtime = load(root / "50-runtime.json")["items"]
    allow = next(
        item
        for item in runtime
        if item["kind"] == "NetworkPolicy" and item["metadata"]["name"] == "allow-postgres"
    )
    egress = next(
        item
        for item in runtime
        if item["kind"] == "NetworkPolicy" and item["metadata"]["name"] == "allow-runtime-egress"
    )
    assert allow["spec"]["podSelector"]["matchLabels"] == labels
    assert egress["spec"]["egress"][0]["to"][0]["podSelector"]["matchLabels"] == labels


def test_route_api_egress_is_pinned_to_service_and_current_endpoint(tmp_path, manifest):
    result = render(arguments(tmp_path, manifest))
    runtime = load(tmp_path / "bundle" / "50-runtime.json")["items"]
    policy = next(
        item
        for item in runtime
        if item["kind"] == "NetworkPolicy"
        and item["metadata"]["name"] == "allow-route-kubernetes-api"
    )
    assert policy["spec"]["podSelector"] == {
        "matchExpressions": [
            {
                "key": "app.kubernetes.io/component",
                "operator": "In",
                "values": ["api", "serving-scope-worker", "user-serving-worker"],
            }
        ]
    }
    assert policy["spec"]["egress"] == [
        {
            "to": [{"ipBlock": {"cidr": "10.43.0.1/32"}}],
            "ports": [{"protocol": "TCP", "port": 443}],
        },
        {
            "to": [{"ipBlock": {"cidr": "10.1.92.12/32"}}],
            "ports": [{"protocol": "TCP", "port": 6443}],
        },
    ]
    assert result["kubernetes_api_network_pin"] == {
        "service_uid": "6ca9fa67-24d5-4e36-b470-fa3dccf935c5",
        "service_ip": "10.43.0.1",
        "service_port": 443,
        "endpoint_slice_uid": "fb6c9bbc-d265-4695-a0c2-4aa321a28b47",
        "endpoint_ip": "10.1.92.12",
        "endpoint_port": 6443,
    }


def test_rejects_reuse_and_bad_route_identity(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    render(args)
    with pytest.raises(FileExistsError):
        render(args)
    bad = arguments(tmp_path, manifest)
    bad.output_directory = str(tmp_path / "other")
    bad.route_namespace_uid = "not-a-uuid"
    with pytest.raises(ValueError):
        render(bad)
