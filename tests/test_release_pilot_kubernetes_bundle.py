import base64
import json
import stat
from argparse import Namespace
from pathlib import Path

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
        "20-migrate.json",
        "30-bootstrap.json",
        "40-check.json",
        "50-runtime.json",
        "receipt.json",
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
    receipt = (tmp_path / "bundle" / "receipt.json").read_text()
    assert all(value.split("password=", 1)[1].split()[0] not in receipt for value in dsns)
    assert result["database_ca_sha256"] in receipt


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
