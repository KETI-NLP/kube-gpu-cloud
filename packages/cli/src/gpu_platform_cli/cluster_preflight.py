"""Cluster-agnostic Kubernetes preflight inspector and Helm values synthesizer.

Inspects any Kubernetes cluster read-only via kubeconfig to verify platform
prerequisites (Kubernetes >= 1.34, GA DRA resource.k8s.io/v1,
ValidatingAdmissionPolicy, LeaderWorkerSet, Volcano, NVIDIA DRA/RuntimeClass,
StorageClass, DNS pods, CRI runtime socket, and multi-GPU ResourceSlices) and
synthesizes cluster-tailored Helm values for ``deploy/gpu-platform``.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

CONTRACT = "gpu-platform-cluster-preflight/v1"
MIN_K8S_VERSION = (1, 34)


def parse_k8s_version(version_info: dict[str, Any]) -> tuple[int, int]:
    """Extract ``(major, minor)`` integers from Kubernetes serverVersion JSON."""
    major_raw = str(version_info.get("major") or "")
    minor_raw = str(version_info.get("minor") or "")
    m_maj = re.match(r"^(\d+)", major_raw)
    m_min = re.match(r"^(\d+)", minor_raw)
    if m_maj and m_min:
        return int(m_maj.group(1)), int(m_min.group(1))
    git_ver = str(version_info.get("gitVersion") or "")
    m_git = re.search(r"v(\d+)\.(\d+)", git_ver)
    if m_git:
        return int(m_git.group(1)), int(m_git.group(2))
    return 0, 0


def infer_cri_socket(nodes: list[dict[str, Any]], git_version: str = "") -> tuple[str, str]:
    """Infer CRI Unix socket path and runtime flavor from node metadata."""
    git_lower = git_version.lower()
    runtimes = [
        str((n.get("status") or {}).get("nodeInfo", {}).get("containerRuntimeVersion") or "")
        for n in nodes
    ]
    labels_all = [dict((n.get("metadata") or {}).get("labels") or {}) for n in nodes]
    is_rke2_or_k3s = (
        "rke2" in git_lower
        or "k3s" in git_lower
        or any("k3s" in rt.lower() for rt in runtimes)
        or any(
            any(
                k.startswith(("node.kubernetes.io/instance-type",)) and "k3s" in str(v).lower()
                for k, v in lb.items()
            )
            or any("k3s.io/" in k or "rke2.io/" in k for k in lb)
            for lb in labels_all
        )
    )
    if is_rke2_or_k3s:
        return "/run/k3s/containerd/containerd.sock", "rke2-k3s-containerd"
    if any(rt.lower().startswith("cri-o://") for rt in runtimes):
        return "/run/crio/crio.sock", "cri-o"
    return "/run/containerd/containerd.sock", "containerd"


def detect_dns_selector(dns_pods: list[dict[str, Any]]) -> tuple[str, dict[str, str]]:
    """Detect DNS namespace and stable pod label selector from kube-system DNS pods."""
    preferred_keys = (
        ("k8s-app", "kube-dns"),
        ("k8s-app", "coredns"),
        ("app.kubernetes.io/name", "coredns"),
        ("app.kubernetes.io/name", "rke2-coredns"),
        ("app.kubernetes.io/name", "kube-dns"),
    )
    for key, val in preferred_keys:
        for pod in dns_pods:
            labels = (pod.get("metadata") or {}).get("labels") or {}
            if labels.get(key) == val:
                ns = str((pod.get("metadata") or {}).get("namespace") or "kube-system")
                return ns, {key: val}
    for pod in dns_pods:
        labels = (pod.get("metadata") or {}).get("labels") or {}
        for key in ("k8s-app", "app.kubernetes.io/name", "app"):
            if key in labels and "dns" in str(labels[key]).lower():
                ns = str((pod.get("metadata") or {}).get("namespace") or "kube-system")
                return ns, {key: str(labels[key])}
    return "kube-system", {"k8s-app": "kube-dns"}


def detect_storage_class(storage_classes: list[dict[str, Any]]) -> tuple[str | None, list[str]]:
    """Return ``(default_storage_class, all_storage_class_names)``."""
    names: list[str] = []
    default_name: str | None = None
    for sc in storage_classes:
        meta = sc.get("metadata") or {}
        name = str(meta.get("name") or "")
        if not name:
            continue
        names.append(name)
        ann = meta.get("annotations") or {}
        if (
            ann.get("storageclass.kubernetes.io/is-default-class") == "true"
            or ann.get("storageclass.beta.kubernetes.io/is-default-class") == "true"
        ):
            default_name = name
    if default_name is None and names:
        default_name = names[0]
    return default_name, sorted(names)


def detect_api_endpoints(endpoints_obj: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Extract ``[{ip, port}]`` HTTPS API server endpoints from ``default/kubernetes``."""
    targets: list[dict[str, Any]] = []
    if not isinstance(endpoints_obj, dict):
        return targets
    for subset in endpoints_obj.get("subsets") or []:
        addresses = subset.get("addresses") or []
        ports = [
            p
            for p in (subset.get("ports") or [])
            if p.get("name") == "https" and p.get("protocol", "TCP") == "TCP"
        ]
        if not ports:
            ports = [p for p in (subset.get("ports") or []) if p.get("protocol", "TCP") == "TCP"]
        for port_entry in ports:
            port = int(port_entry["port"])
            for addr in addresses:
                ip = str(addr.get("ip") or "")
                if ip:
                    targets.append({"ip": ip, "port": port})
    return targets


def _node_ready(node: dict[str, Any]) -> bool:
    for cond in (node.get("status") or {}).get("conditions") or []:
        if cond.get("type") == "Ready":
            return cond.get("status") == "True"
    return False


def _is_control_plane(node: dict[str, Any]) -> bool:
    labels = (node.get("metadata") or {}).get("labels") or {}
    return (
        "node-role.kubernetes.io/control-plane" in labels
        or "node-role.kubernetes.io/master" in labels
    )


def analyze_cluster(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Pure preflight analyzer over a collected cluster snapshot."""
    server_version = snapshot.get("server_version") or {}
    major, minor = parse_k8s_version(server_version)
    git_version = str(server_version.get("gitVersion") or f"v{major}.{minor}.0")
    api_groups = set(snapshot.get("api_groups") or [])
    crds = set(snapshot.get("crds") or [])
    nodes = list(snapshot.get("nodes") or [])
    slices = list(snapshot.get("resource_slices") or [])
    device_classes = {
        str((dc.get("metadata") or {}).get("name") or "")
        for dc in (snapshot.get("device_classes") or [])
    }
    runtime_classes = {
        str((rc.get("metadata") or {}).get("name") or "")
        for rc in (snapshot.get("runtime_classes") or [])
    }
    dns_ns, dns_labels = detect_dns_selector(list(snapshot.get("dns_pods") or []))
    default_sc, all_scs = detect_storage_class(list(snapshot.get("storage_classes") or []))
    api_endpoints = detect_api_endpoints(snapshot.get("kubernetes_endpoints"))
    cri_socket, cri_flavor = infer_cri_socket(nodes, git_version=git_version)

    # Index DRA devices per node from ResourceSlices (supports 1..N GPUs per node)
    dra_devices_by_node: dict[str, list[dict[str, str]]] = {}
    for sl in slices:
        spec = sl.get("spec") or {}
        if spec.get("driver") != "gpu.nvidia.com":
            continue
        node_name = str(spec.get("nodeName") or (spec.get("pool") or {}).get("name") or "")
        if not node_name:
            continue
        for dev in spec.get("devices") or []:
            attrs = dev.get("attributes") or {}
            dev_type = (attrs.get("type") or {}).get("string")
            if dev_type is not None and dev_type != "gpu":
                continue
            dra_devices_by_node.setdefault(node_name, []).append(
                {
                    "name": str(dev.get("name") or ""),
                    "uuid": str((attrs.get("uuid") or {}).get("string") or ""),
                    "product": str((attrs.get("productName") or {}).get("string") or ""),
                }
            )

    control_nodes: list[dict[str, Any]] = []
    gpu_nodes: list[dict[str, Any]] = []
    for node in nodes:
        meta = node.get("metadata") or {}
        name = str(meta.get("name") or "")
        labels = meta.get("labels") or {}
        arch = str(
            labels.get("kubernetes.io/arch")
            or (node.get("status") or {}).get("nodeInfo", {}).get("architecture")
            or "amd64"
        )
        alloc = (node.get("status") or {}).get("allocatable") or {}
        device_plugin_gpus = int(str(alloc.get("nvidia.com/gpu") or "0") or 0)
        dra_devs = dra_devices_by_node.get(name, [])
        gpu_count = max(device_plugin_gpus, len(dra_devs))
        entry = {
            "name": name,
            "uid": str(meta.get("uid") or ""),
            "arch": arch,
            "ready": _node_ready(node),
            "control_plane": _is_control_plane(node),
            "control_plane_label_value": (
                str(labels["node-role.kubernetes.io/control-plane"])
                if "node-role.kubernetes.io/control-plane" in labels
                else None
            ),
            "gpu_count": gpu_count,
            "dra_devices": dra_devs,
        }
        if entry["control_plane"]:
            control_nodes.append(entry)
        if gpu_count > 0:
            gpu_nodes.append(entry)

    has_dra_v1 = "resource.k8s.io/v1" in api_groups
    has_vap_v1 = "admissionregistration.k8s.io/v1" in api_groups
    has_lws = (
        "leaderworkersets.leaderworkerset.x-k8s.io" in crds
        or "leaderworkerset.x-k8s.io/v1" in api_groups
    )
    has_volcano = "jobs.batch.volcano.sh" in crds or "batch.volcano.sh/v1alpha1" in api_groups
    has_nvidia_dc = "gpu.nvidia.com" in device_classes
    has_nvidia_rc = "nvidia" in runtime_classes
    total_gpus = sum(n["gpu_count"] for n in gpu_nodes)
    max_gpus_per_node = max((n["gpu_count"] for n in gpu_nodes), default=0)

    checks: list[dict[str, Any]] = [
        {
            "id": "kubernetes-version",
            "status": "pass" if (major, minor) >= MIN_K8S_VERSION else "fail",
            "detail": f"{git_version} (minimum v{MIN_K8S_VERSION[0]}.{MIN_K8S_VERSION[1]})",
            "remediation": (
                None
                if (major, minor) >= MIN_K8S_VERSION
                else f"Upgrade cluster control plane and kubelets to Kubernetes >= v{MIN_K8S_VERSION[0]}.{MIN_K8S_VERSION[1]} for GA DRA resource.k8s.io/v1."
            ),
        },
        {
            "id": "dra-v1-api",
            "status": "pass" if has_dra_v1 else "fail",
            "detail": "resource.k8s.io/v1 available"
            if has_dra_v1
            else "resource.k8s.io/v1 missing",
            "remediation": (
                None
                if has_dra_v1
                else "Enable DynamicResourceAllocation feature gate / resource.k8s.io/v1 API on kube-apiserver."
            ),
        },
        {
            "id": "validating-admission-policy",
            "status": "pass" if has_vap_v1 else "fail",
            "detail": (
                "admissionregistration.k8s.io/v1 available"
                if has_vap_v1
                else "admissionregistration.k8s.io/v1 missing"
            ),
            "remediation": (
                None
                if has_vap_v1
                else "Ensure ValidatingAdmissionPolicy (admissionregistration.k8s.io/v1) is enabled."
            ),
        },
        {
            "id": "leaderworkerset-crd",
            "status": "pass" if has_lws else "fail",
            "detail": (
                "leaderworkerset.x-k8s.io/v1 installed"
                if has_lws
                else "LeaderWorkerSet CRD missing"
            ),
            "remediation": (
                None
                if has_lws
                else "Install LeaderWorkerSet controller: kubectl apply --server-side -f https://github.com/kubernetes-sigs/lws/releases/latest/download/manifests.yaml"
            ),
        },
        {
            "id": "volcano-scheduler-crd",
            "status": "pass" if has_volcano else "fail",
            "detail": (
                "batch.volcano.sh installed" if has_volcano else "Volcano Job/Queue CRDs missing"
            ),
            "remediation": (
                None
                if has_volcano
                else "Install Volcano scheduler via Helm: helm repo add volcano-sh https://volcano-sh.github.io/helm-charts && helm install volcano volcano-sh/volcano -n volcano-system --create-namespace"
            ),
        },
        {
            "id": "nvidia-dra-deviceclass",
            "status": "pass" if has_nvidia_dc else "fail",
            "detail": (
                "DeviceClass gpu.nvidia.com present"
                if has_nvidia_dc
                else "DeviceClass gpu.nvidia.com missing"
            ),
            "remediation": (
                None
                if has_nvidia_dc
                else "Install the patched NVIDIA DRA driver (deploy/nvidia-dra-allocator/build-plugin.sh + driver-v0.5.1.patch) so gpu.nvidia.com DeviceClass and signed lifecycle checkpoints are published."
            ),
        },
        {
            "id": "nvidia-runtimeclass",
            "status": "pass" if has_nvidia_rc else "warn",
            "detail": (
                "RuntimeClass nvidia present"
                if has_nvidia_rc
                else "RuntimeClass nvidia not found (GPU containers may need default NVIDIA runtime)"
            ),
            "remediation": (
                None
                if has_nvidia_rc
                else "Install NVIDIA GPU Operator / nvidia-container-toolkit and register RuntimeClass 'nvidia'."
            ),
        },
        {
            "id": "gpu-nodes",
            "status": "pass" if total_gpus > 0 else "fail",
            "detail": f"{len(gpu_nodes)} GPU node(s), {total_gpus} GPU(s) total (max {max_gpus_per_node}/node)",
            "remediation": (
                None
                if total_gpus > 0
                else "Label/provision at least one Ready GPU worker node advertising nvidia.com/gpu or gpu.nvidia.com ResourceSlices."
            ),
        },
        {
            "id": "storage-class",
            "status": "pass" if default_sc is not None else "fail",
            "detail": (
                f"default={default_sc} (available: {', '.join(all_scs)})"
                if default_sc
                else "No StorageClass found"
            ),
            "remediation": (
                None
                if default_sc
                else "Install a CSI StorageClass (e.g. Longhorn, EBS CSI, local-path-provisioner) for PostgreSQL persistence."
            ),
        },
    ]

    failed = [c for c in checks if c["status"] == "fail"]
    warnings = [c for c in checks if c["status"] == "warn"]
    return {
        "contract": CONTRACT,
        "ready": len(failed) == 0,
        "cluster_uid": snapshot.get("cluster_uid"),
        "kubernetes_version": git_version,
        "detected": {
            "cri_socket": cri_socket,
            "cri_flavor": cri_flavor,
            "dns_namespace": dns_ns,
            "dns_pod_labels": dns_labels,
            "default_storage_class": default_sc,
            "storage_classes": all_scs,
            "api_endpoints": api_endpoints,
            "control_plane_nodes": control_nodes,
            "gpu_nodes": gpu_nodes,
            "total_gpus": total_gpus,
            "max_gpus_per_node": max_gpus_per_node,
            "architectures": sorted(
                {
                    str(
                        ((n.get("metadata") or {}).get("labels") or {}).get("kubernetes.io/arch")
                        or (n.get("status") or {}).get("nodeInfo", {}).get("architecture")
                        or "amd64"
                    )
                    for n in nodes
                }
            ),
            "runtime_classes": sorted(runtime_classes),
            "device_classes": sorted(device_classes),
        },
        "checks": checks,
        "missing_prerequisites": [
            {"id": c["id"], "detail": c["detail"], "remediation": c["remediation"]} for c in failed
        ],
        "warnings": [
            {"id": c["id"], "detail": c["detail"], "remediation": c["remediation"]}
            for c in warnings
        ],
    }


def render_bootstrap_values(
    analysis: dict[str, Any],
    *,
    image_repository: str = "ghcr.io/gpu-platform/gpu-platform-runtime",
    image_tag: str = "v1.0.0-rc1",
    image_digest: str = "",
    image_pull_policy: str = "IfNotPresent",
    image_pull_secrets: list[str] | None = None,
    storage_class: str | None = None,
    oidc_issuer_url: str = "",
    external_dsn_secret: str = "",
) -> dict[str, Any]:
    """Synthesize cluster-tailored values for the universal ``deploy/gpu-platform`` Helm chart."""
    detected = analysis["detected"]
    chosen_sc = storage_class or detected.get("default_storage_class") or ""
    non_gpu_control_nodes = [
        n for n in (detected.get("control_plane_nodes") or []) if n.get("gpu_count", 0) == 0
    ]
    control_arches = sorted({n["arch"] for n in non_gpu_control_nodes})
    control_node_selector: dict[str, str] = {}
    control_tolerations: list[dict[str, str]] = []
    if non_gpu_control_nodes:
        cp_vals = {
            n["control_plane_label_value"]
            for n in non_gpu_control_nodes
            if n.get("control_plane_label_value") is not None
        }
        if len(cp_vals) == 1:
            control_node_selector["node-role.kubernetes.io/control-plane"] = next(iter(cp_vals))
        if len(control_arches) == 1:
            control_node_selector["kubernetes.io/arch"] = control_arches[0]
        control_tolerations.append(
            {
                "key": "node-role.kubernetes.io/control-plane",
                "operator": "Exists",
                "effect": "NoSchedule",
            }
        )
    values: dict[str, Any] = {
        "global": {
            "criSocket": detected["cri_socket"],
            "dnsNamespace": detected["dns_namespace"],
            "dnsPodLabels": detected["dns_pod_labels"],
            "apiEndpoints": detected.get("api_endpoints") or [],
            "runtimeClassName": "nvidia"
            if "nvidia" in (detected.get("runtime_classes") or [])
            else "",
            "storageClassName": chosen_sc,
        },
        "image": {
            "repository": image_repository,
            "tag": image_tag,
            "digest": image_digest,
            "pullPolicy": image_pull_policy,
            "pullSecrets": list(image_pull_secrets or []),
        },
        "controlPlane": {
            "nodeSelector": control_node_selector,
            "tolerations": control_tolerations,
            "api": {"replicas": 1},
            "worker": {"replicas": 1},
            "servingScopeWorker": {"replicas": 1},
            "userServingWorker": {"replicas": 0},
        },
        "database": {
            "bundled": not bool(external_dsn_secret),
            "externalDsnSecret": external_dsn_secret,
            "storageClassName": chosen_sc,
            "storageSize": "10Gi",
        },
        "oidc": {
            "bundled": not bool(oidc_issuer_url),
            "issuerUrl": oidc_issuer_url,
        },
        "gpuPool": {
            "nodes": [
                {
                    "name": n["name"],
                    "arch": n["arch"],
                    "gpuCount": n["gpu_count"],
                    "devices": [d["name"] for d in n["dra_devices"]]
                    or [f"gpu-{i}" for i in range(n["gpu_count"])],
                }
                for n in detected.get("gpu_nodes") or []
            ],
        },
    }
    return values


def _kubectl_json(
    kubeconfig: Path,
    args: list[str],
    *,
    context: str | None = None,
    optional: bool = False,
) -> Any:
    cmd = ["kubectl", "--kubeconfig", str(kubeconfig)]
    if context:
        cmd.extend(["--context", context])
    cmd.extend([*args, "-o", "json"])
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        if optional:
            return None
        raise RuntimeError(f"kubectl {' '.join(args)} failed: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def collect_cluster_snapshot(kubeconfig: Path, *, context: str | None = None) -> dict[str, Any]:
    """Collect a strictly read-only snapshot of any Kubernetes cluster via kubeconfig."""
    ver_obj = _kubectl_json(kubeconfig, ["version"], context=context) or {}
    kube_system = (
        _kubectl_json(
            kubeconfig, ["get", "namespace", "kube-system"], context=context, optional=True
        )
        or {}
    )
    # Discover enabled API group-versions cleanly via `kubectl api-versions`
    av_cmd = ["kubectl", "--kubeconfig", str(kubeconfig)]
    if context:
        av_cmd.extend(["--context", context])
    av_cmd.append("api-versions")
    av_proc = subprocess.run(av_cmd, capture_output=True, text=True)
    api_groups: set[str] = (
        {ln.strip() for ln in av_proc.stdout.splitlines() if ln.strip()}
        if av_proc.returncode == 0
        else set()
    )
    crd_list = _kubectl_json(kubeconfig, ["get", "crd"], context=context, optional=True) or {}
    crds = [
        str((item.get("metadata") or {}).get("name") or "")
        for item in (crd_list.get("items") or [])
    ]
    nodes = (_kubectl_json(kubeconfig, ["get", "nodes"], context=context) or {}).get("items") or []
    storage_classes = (
        _kubectl_json(kubeconfig, ["get", "storageclasses"], context=context, optional=True) or {}
    ).get("items") or []
    runtime_classes = (
        _kubectl_json(kubeconfig, ["get", "runtimeclasses"], context=context, optional=True) or {}
    ).get("items") or []
    device_classes = (
        _kubectl_json(
            kubeconfig, ["get", "deviceclasses.resource.k8s.io"], context=context, optional=True
        )
        or {}
    ).get("items") or []
    resource_slices = (
        _kubectl_json(
            kubeconfig, ["get", "resourceslices.resource.k8s.io"], context=context, optional=True
        )
        or {}
    ).get("items") or []
    dns_pods = (
        _kubectl_json(
            kubeconfig, ["-n", "kube-system", "get", "pods"], context=context, optional=True
        )
        or {}
    ).get("items") or []
    endpoints = _kubectl_json(
        kubeconfig,
        ["-n", "default", "get", "endpoints", "kubernetes"],
        context=context,
        optional=True,
    )
    return {
        "cluster_uid": (kube_system.get("metadata") or {}).get("uid"),
        "server_version": ver_obj.get("serverVersion") or {},
        "api_groups": sorted(api_groups),
        "crds": sorted(c for c in crds if c),
        "nodes": nodes,
        "storage_classes": storage_classes,
        "runtime_classes": runtime_classes,
        "device_classes": device_classes,
        "resource_slices": resource_slices,
        "dns_pods": dns_pods,
        "kubernetes_endpoints": endpoints,
    }


def run_preflight(kubeconfig: Path, *, context: str | None = None) -> dict[str, Any]:
    """Collect a live read-only snapshot from ``kubeconfig`` and analyze readiness."""
    snapshot = collect_cluster_snapshot(kubeconfig, context=context)
    return analyze_cluster(snapshot)
