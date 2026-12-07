"""Tests for cluster-agnostic preflight, multi-GPU DRA selection, and universal Helm chart."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
import yaml
from gpu_platform_agent import dra_claim_writer as writer
from gpu_platform_cli.cluster_preflight import (
    analyze_cluster,
    render_bootstrap_values,
)
from gpu_platform_cli.main import app
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def _find_helm() -> str | None:
    found = shutil.which("helm")
    if found:
        return found
    local_helm = REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
    return str(local_helm) if local_helm.exists() else None


def _eks_8gpu_snapshot() -> dict:
    slices = []
    for node_name in ("gpu-h100-01", "gpu-h100-02"):
        slices.append(
            {
                "metadata": {"name": f"{node_name}-gpus", "uid": str(uuid4())},
                "spec": {
                    "driver": "gpu.nvidia.com",
                    "nodeName": node_name,
                    "pool": {"name": node_name},
                    "devices": [
                        {
                            "name": f"gpu-{g}",
                            "attributes": {
                                "type": {"string": "gpu"},
                                "uuid": {"string": f"GPU-{uuid4()}"},
                                "productName": {"string": "NVIDIA H100 80GB HBM3"},
                            },
                        }
                        for g in range(8)
                    ],
                },
            }
        )
    return {
        "cluster_uid": str(uuid4()),
        "server_version": {"major": "1", "minor": "35", "gitVersion": "v1.35.1-eks-abc123"},
        "api_groups": [
            "resource.k8s.io/v1",
            "admissionregistration.k8s.io/v1",
            "leaderworkerset.x-k8s.io/v1",
            "batch.volcano.sh/v1alpha1",
        ],
        "crds": [
            "leaderworkersets.leaderworkerset.x-k8s.io",
            "jobs.batch.volcano.sh",
            "queues.scheduling.volcano.sh",
        ],
        "nodes": [
            {
                "metadata": {
                    "name": "ctrl-01",
                    "uid": str(uuid4()),
                    "labels": {
                        "kubernetes.io/arch": "amd64",
                        "node-role.kubernetes.io/control-plane": "",
                    },
                },
                "status": {
                    "nodeInfo": {"containerRuntimeVersion": "containerd://2.0.2"},
                    "allocatable": {"cpu": "8"},
                    "conditions": [{"type": "Ready", "status": "True"}],
                },
            },
            *[
                {
                    "metadata": {
                        "name": name,
                        "uid": str(uuid4()),
                        "labels": {"kubernetes.io/arch": "amd64"},
                    },
                    "status": {
                        "nodeInfo": {"containerRuntimeVersion": "containerd://2.0.2"},
                        "allocatable": {"nvidia.com/gpu": "8"},
                        "conditions": [{"type": "Ready", "status": "True"}],
                    },
                }
                for name in ("gpu-h100-01", "gpu-h100-02")
            ],
        ],
        "storage_classes": [
            {
                "metadata": {
                    "name": "gp3",
                    "annotations": {"storageclass.kubernetes.io/is-default-class": "true"},
                }
            }
        ],
        "runtime_classes": [{"metadata": {"name": "nvidia"}}],
        "device_classes": [{"metadata": {"name": "gpu.nvidia.com"}}],
        "resource_slices": slices,
        "dns_pods": [
            {
                "metadata": {
                    "name": "coredns-abc",
                    "namespace": "kube-system",
                    "labels": {"app.kubernetes.io/name": "coredns"},
                }
            }
        ],
        "kubernetes_endpoints": {
            "subsets": [
                {
                    "addresses": [{"ip": "10.0.10.5"}, {"ip": "10.0.11.5"}],
                    "ports": [{"name": "https", "port": 443, "protocol": "TCP"}],
                }
            ]
        },
    }


def test_preflight_auto_discovers_eks_8gpu_containerd_and_coredns():
    report = analyze_cluster(_eks_8gpu_snapshot())
    assert report["ready"] is True
    assert report["missing_prerequisites"] == []
    det = report["detected"]
    assert det["cri_socket"] == "/run/containerd/containerd.sock"
    assert det["cri_flavor"] == "containerd"
    assert det["dns_namespace"] == "kube-system"
    assert det["dns_pod_labels"] == {"app.kubernetes.io/name": "coredns"}
    assert det["default_storage_class"] == "gp3"
    assert det["total_gpus"] == 16
    assert det["max_gpus_per_node"] == 8
    assert len(det["api_endpoints"]) == 2

    values = render_bootstrap_values(
        report,
        image_repository="ghcr.io/acme/gpu-platform",
        image_digest="sha256:" + "a" * 64,
        image_pull_secrets=["regcred"],
    )
    assert values["global"]["criSocket"] == "/run/containerd/containerd.sock"
    assert values["global"]["dnsPodLabels"] == {"app.kubernetes.io/name": "coredns"}
    assert values["global"]["storageClassName"] == "gp3"
    assert values["image"]["pullSecrets"] == ["regcred"]
    assert values["gpuPool"]["nodes"][0]["devices"] == [f"gpu-{i}" for i in range(8)]


def test_preflight_flags_missing_prerequisites_on_bare_old_cluster():
    bare = {
        "cluster_uid": str(uuid4()),
        "server_version": {"major": "1", "minor": "31", "gitVersion": "v1.31.4"},
        "api_groups": ["apps/v1"],
        "crds": [],
        "nodes": [
            {
                "metadata": {
                    "name": "cpu-1",
                    "uid": str(uuid4()),
                    "labels": {"kubernetes.io/arch": "amd64"},
                },
                "status": {
                    "nodeInfo": {"containerRuntimeVersion": "cri-o://1.31.0"},
                    "allocatable": {"cpu": "4"},
                    "conditions": [{"type": "Ready", "status": "True"}],
                },
            }
        ],
        "storage_classes": [],
        "runtime_classes": [],
        "device_classes": [],
        "resource_slices": [],
        "dns_pods": [],
        "kubernetes_endpoints": None,
    }
    report = analyze_cluster(bare)
    assert report["ready"] is False
    assert report["detected"]["cri_socket"] == "/run/crio/crio.sock"
    missing_ids = {item["id"] for item in report["missing_prerequisites"]}
    assert {
        "kubernetes-version",
        "dra-v1-api",
        "validating-admission-policy",
        "leaderworkerset-crd",
        "volcano-scheduler-crd",
        "nvidia-dra-deviceclass",
        "gpu-nodes",
        "storage-class",
    } <= missing_ids
    assert all(item["remediation"] for item in report["missing_prerequisites"])


def test_dra_claim_writer_supports_arbitrary_multi_gpu_device_index():
    plan = {"identity": {"pool": "gpu-h100-01", "device": "gpu-5"}}
    alloc = writer.allocation(plan)
    assert alloc["devices"]["results"] == [
        {"request": "gpu", "driver": "gpu.nvidia.com", "pool": "gpu-h100-01", "device": "gpu-5"}
    ]
    # Backwards-compatible default remains gpu-0 when device is omitted.
    assert (
        writer.allocation({"identity": {"pool": "single-gpu"}})["devices"]["results"][0]["device"]
        == "gpu-0"
    )


def test_universal_helm_chart_lint_and_template_multi_cluster_modes(tmp_path):
    helm = _find_helm()
    if helm is None:
        pytest.skip("helm binary unavailable")
    chart = REPO / "deploy/gpu-platform"
    subprocess.run([helm, "lint", str(chart)], check=True, capture_output=True, text=True)

    # 1. Bundled Postgres + custom OCI registry + pullSecrets + EKS/containerd/coredns profile
    report = analyze_cluster(_eks_8gpu_snapshot())
    values = render_bootstrap_values(
        report,
        image_repository="ghcr.io/acme/gpu-platform",
        image_digest="sha256:" + "b" * 64,
        image_pull_secrets=["acme-regcred"],
    )
    val_path = tmp_path / "eks-values.json"
    val_path.write_text(json.dumps(values))
    rendered = subprocess.check_output(
        [helm, "template", "gp-eks", str(chart), "-f", str(val_path)],
        text=True,
    )
    docs = [d for d in yaml.safe_load_all(rendered) if d]
    kinds = [d["kind"] for d in docs]
    assert "StatefulSet" in kinds
    assert "NetworkPolicy" in kinds
    api_dep = next(
        d for d in docs if d["kind"] == "Deployment" and d["metadata"]["name"] == "gp-eks-api"
    )
    assert api_dep["spec"]["template"]["spec"]["imagePullSecrets"] == [{"name": "acme-regcred"}]
    assert (
        api_dep["spec"]["template"]["spec"]["containers"][0]["image"]
        == "ghcr.io/acme/gpu-platform@sha256:" + "b" * 64
    )
    netpol = next(d for d in docs if d["kind"] == "NetworkPolicy")
    assert netpol["spec"]["egress"][0]["to"][0]["podSelector"]["matchLabels"] == {
        "app.kubernetes.io/name": "coredns"
    }
    profile_cm = next(d for d in docs if d["kind"] == "ConfigMap")
    profile = json.loads(profile_cm["data"]["cluster-profile.json"])
    assert profile["criSocket"] == "/run/containerd/containerd.sock"
    assert len(profile["gpuPoolNodes"]) == 2
    assert profile["gpuPoolNodes"][0]["gpuCount"] == 8

    # 2. External managed DB + external OIDC IdP -> no bundled Postgres StatefulSet
    ext_values = render_bootstrap_values(
        report,
        oidc_issuer_url="https://idp.corp.example",
        external_dsn_secret="rds-credentials",
    )
    ext_path = tmp_path / "ext-values.json"
    ext_path.write_text(json.dumps(ext_values))
    ext_rendered = subprocess.check_output(
        [helm, "template", "gp-ext", str(chart), "-f", str(ext_path)],
        text=True,
    )
    ext_docs = [d for d in yaml.safe_load_all(ext_rendered) if d]
    assert not any(d["kind"] == "StatefulSet" for d in ext_docs)


def test_runtime_host_socket_metadata_renders_custom_cri_socket(tmp_path):
    helm = _find_helm()
    if helm is None:
        pytest.skip("helm binary unavailable")
    vals = tmp_path / "cri.yaml"
    vals.write_text(
        yaml.safe_dump(
            {
                "installEnabled": False,
                "criSocket": "/run/containerd/containerd.sock",
                "criObservation": {
                    "gpu-h100-01": {
                        "image": "ghcr.io/acme/python@sha256:" + "c" * 64,
                        "uid": str(uuid4()),
                        "boot": str(uuid4()),
                        "attempt": str(uuid4()),
                    }
                },
            }
        )
    )
    rendered = subprocess.check_output(
        [
            helm,
            "template",
            "gp-host",
            str(REPO / "deploy/runtime-host"),
            "-s",
            "templates/socket-metadata.yaml",
            "-f",
            str(vals),
        ],
        text=True,
    )
    docs = [d for d in yaml.safe_load_all(rendered) if d]
    assert len(docs) == 1
    assert docs[0]["spec"]["template"]["spec"]["volumes"][0]["hostPath"]["path"] == (
        "/run/containerd/containerd.sock"
    )


def test_cli_cluster_preflight_writes_values_and_blocks_unready_bootstrap(tmp_path, monkeypatch):
    kc = tmp_path / "kubeconfig"
    kc.write_text("apiVersion: v1\nkind: Config\n")
    out_values = tmp_path / "generated-values.json"

    monkeypatch.setattr(
        "gpu_platform_cli.cluster_bootstrap.run_preflight",
        lambda _kc, context=None: analyze_cluster(_eks_8gpu_snapshot()),
    )
    runner = CliRunner()
    res = runner.invoke(
        app,
        ["cluster", "preflight", "--kubeconfig", str(kc), "--write-values", str(out_values)],
    )
    assert res.exit_code == 0, res.output
    payload = json.loads(res.output)
    assert payload["ready"] is True
    assert out_values.is_file()
    written = json.loads(out_values.read_text())
    assert written["global"]["criSocket"] == "/run/containerd/containerd.sock"

    # Unready cluster must block bootstrap with exit code 2
    bare_report = analyze_cluster({"server_version": {"gitVersion": "v1.30.0"}})
    monkeypatch.setattr(
        "gpu_platform_cli.cluster_bootstrap.run_preflight",
        lambda _kc, context=None: bare_report,
    )
    res_block = runner.invoke(
        app,
        ["cluster", "bootstrap", "--kubeconfig", str(kc), "--helm", "helm"],
    )
    assert res_block.exit_code == 2
    assert json.loads(res_block.output)["blocked_by_preflight"] is True
