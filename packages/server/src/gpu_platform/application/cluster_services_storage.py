"""v4.6.0 Live Cluster Services Placement Map & Real Storage / Longhorn DiskPressure Discovery.

100% read-only Kubernetes discovery (Zero-SSH, Zero-Guesswork):
- Discovers Deployments, DaemonSets, StatefulSets, Services, and Pods across all namespaces,
  mapping every service to exact Node placement, Ready/Desired replicas, ClusterIP/NodePort,
  container images, and 6 infrastructure categories (Monitoring, Registry, Storage & DB,
  GPU & Scheduler, Network & Control, AI Workloads).
- Discovers real per-node physical disks via Longhorn (`longhorn.io/v1beta2` / `v1beta1`)
  and K8s Node `ephemeral-storage`, plus StorageClasses, Bound PVCs by namespace, and
  Released/Orphan PersistentVolumes wasting capacity.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from datetime import UTC, datetime
from typing import Any

from gpu_platform.application.cluster_monitor import (
    _k8s_get_text,
    _parse_k8s_memory_gib,
    _resolve_k8s_credentials,
)

SERVICE_CATEGORIES: dict[str, dict[str, str]] = {
    "monitoring": {
        "label": "Monitoring & Telemetry",
        "label_ko": "모니터링 · 텔레메트리",
        "icon": "📊",
    },
    "registry": {
        "label": "Container Registries",
        "label_ko": "컨테이너 이미지 레지스트리",
        "icon": "📦",
    },
    "storage_db": {
        "label": "Storage & Databases",
        "label_ko": "스토리지 · 데이터베이스",
        "icon": "💾",
    },
    "gpu_scheduler": {
        "label": "GPU Runtime & Schedulers",
        "label_ko": "GPU 런타임 · 스케줄러",
        "icon": "⚡",
    },
    "network_control": {
        "label": "Networking, Ingress & Control",
        "label_ko": "네트워크 · 인그레스 · 제어",
        "icon": "🌐",
    },
    "workloads": {"label": "AI Workloads & Apps", "label_ko": "AI 워크로드 · 앱", "icon": "🚀"},
}


def classify_cluster_service(name: str, namespace: str, images: list[str] | None = None) -> str:
    """Deterministically categorize a cluster workload/service by name, namespace, and image."""
    blob = f"{namespace} {name} {' '.join(images or [])}".lower()
    if any(
        k in blob
        for k in (
            "registry",
            "harbor",
            "gp-node-prep-reg",
            "gp-controller-registry",
            "distribution",
            "zot",
        )
    ):
        return "registry"
    if any(
        k in blob
        for k in (
            "prometheus",
            "grafana",
            "dcgm",
            "alertmanager",
            "metrics-server",
            "node-probe",
            "node-exporter",
            "otel",
            "jaeger",
            "loki",
            "thanos",
            "victoriametrics",
            "feature-discovery",
            "nfd",
        )
    ):
        return "monitoring"
    if any(
        k in blob
        for k in (
            "longhorn",
            "postgres",
            "postgresql",
            "mysql",
            "mariadb",
            "redis",
            "minio",
            "ceph",
            "rook",
            "nfs",
            "csi",
            "etcd",
            "cnpg",
            "velero",
        )
    ):
        return "storage_db"
    if any(
        k in blob
        for k in (
            "gpu-operator",
            "gpu-platform",
            "volcano",
            "kueue",
            "gp-meter",
            "nvidia",
            "dra",
            "lws",
            "leaderworkerset",
            "pilot-oidc",
        )
    ):
        return "gpu_scheduler"
    if any(
        k in blob
        for k in (
            "canal",
            "calico",
            "flannel",
            "cilium",
            "coredns",
            "ingress",
            "nginx",
            "traefik",
            "cert-manager",
            "rancher",
            "cattle",
            "fleet",
            "capi",
            "turtles",
            "kube-proxy",
            "metallb",
        )
    ):
        return "network_control"
    return "workloads"


def _labels_match(selector: dict[str, Any] | None, labels: dict[str, Any] | None) -> bool:
    if not selector or not labels:
        return False
    return all(labels.get(k) == v for k, v in selector.items())


def _format_svc_ports(svc: dict[str, Any]) -> list[str]:
    spec = svc.get("spec") or {}
    out: list[str] = []
    for p in list(spec.get("ports") or []):
        port = p.get("port")
        proto = p.get("protocol", "TCP")
        np = p.get("nodePort")
        if np:
            out.append(f"{port}:{np}/{proto}")
        elif port is not None:
            out.append(f"{port}/{proto}")
    return out


def build_services_inventory(
    *,
    pods: list[dict[str, Any]],
    services: list[dict[str, Any]],
    deployments: list[dict[str, Any]],
    daemonsets: list[dict[str, Any]],
    statefulsets: list[dict[str, Any]],
    source: str = "k8s_live",
) -> dict[str, Any]:
    """Assemble live Service/Workload -> Node placement inventory from raw K8s lists."""
    # Index pods by namespace for fast selector matching
    pods_by_ns: dict[str, list[dict[str, Any]]] = {}
    for p in pods:
        meta = p.get("metadata") or {}
        spec = p.get("spec") or {}
        status = p.get("status") or {}
        ns = str(meta.get("namespace") or "default")
        c_statuses = list(status.get("containerStatuses") or [])
        restarts = sum(int(cs.get("restartCount", 0) or 0) for cs in c_statuses)
        ready_flag = bool(c_statuses) and all(bool(cs.get("ready")) for cs in c_statuses)
        images = [
            str(c.get("image") or "") for c in list(spec.get("containers") or []) if c.get("image")
        ]
        pods_by_ns.setdefault(ns, []).append(
            {
                "name": str(meta.get("name") or ""),
                "namespace": ns,
                "node": str(spec.get("nodeName") or ""),
                "phase": str(status.get("phase") or "Unknown"),
                "pod_ip": str(status.get("podIP") or ""),
                "ready": ready_flag,
                "restarts": restarts,
                "labels": dict(meta.get("labels") or {}),
                "images": images,
            }
        )

    # Index Services by namespace for endpoint/port enrichment
    svcs_by_ns: dict[str, list[dict[str, Any]]] = {}
    for s in services:
        meta = s.get("metadata") or {}
        spec = s.get("spec") or {}
        ns = str(meta.get("namespace") or "default")
        svcs_by_ns.setdefault(ns, []).append(
            {
                "name": str(meta.get("name") or ""),
                "namespace": ns,
                "type": str(spec.get("type") or "ClusterIP"),
                "cluster_ip": str(spec.get("clusterIP") or ""),
                "ports": _format_svc_ports(s),
                "selector": dict(spec.get("selector") or {}),
            }
        )

    items: list[dict[str, Any]] = []
    matched_svc_keys: set[tuple[str, str]] = set()

    def _add_controller(kind: str, obj: dict[str, Any]) -> None:
        meta = obj.get("metadata") or {}
        spec = obj.get("spec") or {}
        status = obj.get("status") or {}
        ns = str(meta.get("namespace") or "default")
        name = str(meta.get("name") or "")
        sel = dict(((spec.get("selector") or {}).get("matchLabels")) or {})
        tpl_labels = dict(
            (((spec.get("template") or {}).get("metadata") or {}).get("labels")) or {}
        )
        tpl_containers = list(
            (((spec.get("template") or {}).get("spec") or {}).get("containers")) or []
        )
        tpl_images = [str(c.get("image") or "") for c in tpl_containers if c.get("image")]

        matched_pods = [p for p in pods_by_ns.get(ns, []) if _labels_match(sel, p["labels"])]
        # Attach matching K8s Services (matching pod template labels)
        attached_svcs: list[dict[str, Any]] = []
        for sv in svcs_by_ns.get(ns, []):
            if _labels_match(sv["selector"], tpl_labels) or sv["name"] == name:
                attached_svcs.append(sv)
                matched_svc_keys.add((ns, sv["name"]))

        if kind == "DaemonSet":
            desired = int(status.get("desiredNumberScheduled", 0) or 0)
            ready = int(status.get("numberReady", 0) or 0)
        else:
            desired = int(spec.get("replicas", 0) if spec.get("replicas") is not None else 1)
            ready = int(status.get("readyReplicas", 0) or 0)

        if desired == 0:
            health = "Scaled0"
        elif ready >= desired:
            health = "Healthy"
        elif ready > 0:
            health = "Degraded"
        else:
            health = "Unavailable"

        nodes = sorted({p["node"] for p in matched_pods if p["node"]})
        all_images = sorted(set(tpl_images + [img for p in matched_pods for img in p["images"]]))
        cat = classify_cluster_service(name, ns, all_images)

        ports: list[str] = []
        svc_type = "None"
        cluster_ip = ""
        node_ports: list[str] = []
        for sv in attached_svcs:
            if not cluster_ip and sv["cluster_ip"] and sv["cluster_ip"] != "None":
                cluster_ip = sv["cluster_ip"]
            if sv["type"] == "NodePort" or svc_type == "None":
                svc_type = sv["type"]
            for pr in sv["ports"]:
                if pr not in ports:
                    ports.append(pr)
                if ":" in pr and pr not in node_ports:
                    node_ports.append(pr)

        items.append(
            {
                "id": f"{ns}/{kind.lower()}/{name}",
                "name": name,
                "namespace": ns,
                "kind": kind,
                "category": cat,
                "category_label": SERVICE_CATEGORIES[cat]["label"],
                "desired_replicas": desired,
                "ready_replicas": ready,
                "status": health,
                "nodes": nodes,
                "service_type": svc_type,
                "cluster_ip": cluster_ip,
                "ports": ports,
                "node_ports": node_ports,
                "services": [sv["name"] for sv in attached_svcs],
                "images": all_images[:4],
                "restarts": sum(int(p["restarts"]) for p in matched_pods),
                "pods": [
                    {
                        "name": p["name"],
                        "node": p["node"],
                        "phase": p["phase"],
                        "pod_ip": p["pod_ip"],
                        "ready": p["ready"],
                        "restarts": p["restarts"],
                    }
                    for p in matched_pods[:20]
                ],
            }
        )

    for dep in deployments:
        _add_controller("Deployment", dep)
    for ds in daemonsets:
        _add_controller("DaemonSet", ds)
    for sts in statefulsets:
        _add_controller("StatefulSet", sts)

    # Also include standalone Services (e.g. `default/kubernetes`, external/headless services without a matching controller)
    for ns, sv_list in svcs_by_ns.items():
        for sv in sv_list:
            if (ns, sv["name"]) in matched_svc_keys:
                continue
            matched_pods = [
                p for p in pods_by_ns.get(ns, []) if _labels_match(sv["selector"], p["labels"])
            ]
            nodes = sorted({p["node"] for p in matched_pods if p["node"]})
            imgs = sorted({img for p in matched_pods for img in p["images"]})
            cat = classify_cluster_service(sv["name"], ns, imgs)
            items.append(
                {
                    "id": f"{ns}/service/{sv['name']}",
                    "name": sv["name"],
                    "namespace": ns,
                    "kind": "Service",
                    "category": cat,
                    "category_label": SERVICE_CATEGORIES[cat]["label"],
                    "desired_replicas": len(matched_pods) if matched_pods else 1,
                    "ready_replicas": sum(1 for p in matched_pods if p["ready"])
                    if matched_pods
                    else 1,
                    "status": "Healthy"
                    if (not matched_pods or any(p["ready"] for p in matched_pods))
                    else "Degraded",
                    "nodes": nodes,
                    "service_type": sv["type"],
                    "cluster_ip": sv["cluster_ip"],
                    "ports": sv["ports"],
                    "node_ports": [pr for pr in sv["ports"] if ":" in pr],
                    "services": [sv["name"]],
                    "images": imgs[:4],
                    "restarts": sum(int(p["restarts"]) for p in matched_pods),
                    "pods": [
                        {
                            "name": p["name"],
                            "node": p["node"],
                            "phase": p["phase"],
                            "pod_ip": p["pod_ip"],
                            "ready": p["ready"],
                            "restarts": p["restarts"],
                        }
                        for p in matched_pods[:10]
                    ],
                }
            )

    items.sort(key=lambda x: (x["category"], x["namespace"], x["name"]))

    # Group by physical node for instant Node Placement Board!
    by_node: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        if it["status"] == "Scaled0":
            continue
        for n in it["nodes"]:
            by_node.setdefault(n, []).append(
                {
                    "id": it["id"],
                    "name": it["name"],
                    "namespace": it["namespace"],
                    "kind": it["kind"],
                    "category": it["category"],
                    "status": it["status"],
                    "ports": it["ports"],
                    "node_ports": it["node_ports"],
                    "ready_replicas": it["ready_replicas"],
                    "desired_replicas": it["desired_replicas"],
                }
            )

    cat_counts: dict[str, int] = {k: 0 for k in SERVICE_CATEGORIES}
    for it in items:
        if it["status"] != "Scaled0":
            cat_counts[it["category"]] = cat_counts.get(it["category"], 0) + 1

    active_items = [i for i in items if i["status"] != "Scaled0"]
    healthy_cnt = sum(1 for i in active_items if i["status"] == "Healthy")

    return {
        "source": source,
        "synced_at": datetime.now(UTC).isoformat(),
        "summary": {
            "total_workloads": len(items),
            "active_workloads": len(active_items),
            "healthy_workloads": healthy_cnt,
            "degraded_workloads": sum(
                1 for i in active_items if i["status"] in {"Degraded", "Unavailable"}
            ),
            "scaled_zero_workloads": len(items) - len(active_items),
            "nodes_with_services": len(by_node),
            "by_category": cat_counts,
        },
        "categories": SERVICE_CATEGORIES,
        "by_node": {k: by_node[k] for k in sorted(by_node.keys())},
        "items": items,
    }


def build_storage_inventory(
    *,
    k8s_nodes: list[dict[str, Any]],
    longhorn_nodes: list[dict[str, Any]],
    storage_classes: list[dict[str, Any]],
    pvs: list[dict[str, Any]],
    pvcs: list[dict[str, Any]],
    source: str = "k8s_live",
) -> dict[str, Any]:
    """Assemble real per-node physical disks (Longhorn + ephemeral fallback), StorageClasses, PVCs & Released PVs."""
    lh_by_node: dict[str, list[dict[str, Any]]] = {}
    for ln in longhorn_nodes:
        n_name = str((ln.get("metadata") or {}).get("name") or "").strip()
        if not n_name:
            continue
        disk_status = (ln.get("status") or {}).get("diskStatus") or {}
        disks: list[dict[str, Any]] = []
        for d_name, ds in sorted(disk_status.items()):
            max_b = float(ds.get("storageMaximum", 0) or 0)
            avail_b = float(ds.get("storageAvailable", 0) or 0)
            sched_b = float(ds.get("storageScheduled", 0) or 0)
            max_gib = round(max_b / (1024**3), 1)
            avail_gib = round(avail_b / (1024**3), 1)
            used_gib = round(max(0.0, max_gib - avail_gib), 1)
            sched_gib = round(sched_b / (1024**3), 1)
            used_pct = round((used_gib / max_gib) * 100.0, 1) if max_gib > 0 else 0.0
            conds = {
                c.get("type"): c for c in list(ds.get("conditions") or []) if isinstance(c, dict)
            }
            sched_cond = conds.get("Schedulable") or {}
            is_sched = str(sched_cond.get("status", "True")) == "True"
            reason = str(sched_cond.get("reason") or "")
            msg = str(sched_cond.get("message") or "")
            is_pressure = (not is_sched) and (
                "pressure" in reason.lower() or "pressure" in msg.lower()
            )
            disks.append(
                {
                    "name": str(ds.get("diskName") or d_name),
                    "path": str(ds.get("diskPath") or ""),
                    "provider": "longhorn",
                    "max_gib": max_gib,
                    "available_gib": avail_gib,
                    "used_gib": used_gib,
                    "scheduled_gib": sched_gib,
                    "used_pct": used_pct,
                    "schedulable": is_sched,
                    "disk_pressure": is_pressure,
                    "reason": reason,
                    "message": msg,
                    "replica_count": len(ds.get("scheduledReplica") or {}),
                }
            )
        lh_by_node[n_name] = disks

    # Per-node storage summary (Longhorn disks if present, else K8s Node ephemeral-storage)
    node_storage: list[dict[str, Any]] = []
    node_names = sorted(
        set(lh_by_node.keys())
        | {
            str((n.get("metadata") or {}).get("name") or "")
            for n in k8s_nodes
            if (n.get("metadata") or {}).get("name")
        }
    )
    k8s_node_map = {str((n.get("metadata") or {}).get("name") or ""): n for n in k8s_nodes}

    total_max_gib = 0.0
    total_avail_gib = 0.0
    total_sched_avail_gib = 0.0
    pressure_disks = 0

    for n_name in node_names:
        kn = k8s_node_map.get(n_name) or {}
        alloc = (kn.get("status") or {}).get("allocatable") or {}
        ephem_gib = round(_parse_k8s_memory_gib(alloc.get("ephemeral-storage")), 1)
        kn_conds = {
            c.get("type"): str(c.get("status", ""))
            for c in list((kn.get("status") or {}).get("conditions") or [])
            if isinstance(c, dict)
        }
        node_k8s_pressure = kn_conds.get("DiskPressure") == "True"

        disks = list(lh_by_node.get(n_name) or [])
        if not disks and ephem_gib > 0:
            disks = [
                {
                    "name": "ephemeral-storage",
                    "path": "/",
                    "provider": "kubelet",
                    "max_gib": ephem_gib,
                    "available_gib": ephem_gib,
                    "used_gib": 0.0,
                    "scheduled_gib": 0.0,
                    "used_pct": 0.0,
                    "schedulable": not node_k8s_pressure,
                    "disk_pressure": node_k8s_pressure,
                    "reason": "DiskPressure" if node_k8s_pressure else "",
                    "message": "",
                    "replica_count": 0,
                }
            ]

        n_max = round(sum(d["max_gib"] for d in disks), 1)
        n_avail = round(sum(d["available_gib"] for d in disks), 1)
        n_sched_avail = round(sum(d["available_gib"] for d in disks if d["schedulable"]), 1)
        n_pressure_cnt = sum(1 for d in disks if d["disk_pressure"])
        any_pressure = node_k8s_pressure or (n_pressure_cnt > 0)

        total_max_gib += n_max
        total_avail_gib += n_avail
        total_sched_avail_gib += n_sched_avail
        pressure_disks += n_pressure_cnt

        node_storage.append(
            {
                "node": n_name,
                "total_gib": n_max,
                "available_gib": n_avail,
                "schedulable_available_gib": n_sched_avail,
                "ephemeral_allocatable_gib": ephem_gib,
                "used_pct": round(((n_max - n_avail) / n_max) * 100.0, 1) if n_max > 0 else 0.0,
                "disk_pressure": any_pressure,
                "pressure_disk_count": n_pressure_cnt,
                "disks": disks,
            }
        )

    sc_out: list[dict[str, Any]] = []
    for sc in storage_classes:
        meta = sc.get("metadata") or {}
        anns = meta.get("annotations") or {}
        is_def = anns.get("storageclass.kubernetes.io/is-default-class") == "true"
        sc_out.append(
            {
                "name": str(meta.get("name") or ""),
                "provisioner": str(sc.get("provisioner") or ""),
                "reclaim_policy": str(sc.get("reclaimPolicy") or ""),
                "binding_mode": str(sc.get("volumeBindingMode") or ""),
                "allow_expansion": bool(sc.get("allowVolumeExpansion", False)),
                "is_default": is_def,
            }
        )

    pvc_by_ns: dict[str, dict[str, Any]] = {}
    pvc_items: list[dict[str, Any]] = []
    total_pvc_gib = 0.0
    bound_pvcs = 0
    pending_pvcs = 0
    for pvc in pvcs:
        meta = pvc.get("metadata") or {}
        spec = pvc.get("spec") or {}
        status = pvc.get("status") or {}
        ns = str(meta.get("namespace") or "default")
        name = str(meta.get("name") or "")
        phase = str(status.get("phase") or "Unknown")
        cap_raw = (status.get("capacity") or {}).get("storage") or (
            (spec.get("resources") or {}).get("requests") or {}
        ).get("storage")
        gib = round(_parse_k8s_memory_gib(cap_raw), 3)
        sc_name = str(spec.get("storageClassName") or "default")
        total_pvc_gib += gib
        if phase == "Bound":
            bound_pvcs += 1
        elif phase == "Pending":
            pending_pvcs += 1
        ns_agg = pvc_by_ns.setdefault(
            ns, {"namespace": ns, "pvc_count": 0, "total_gib": 0.0, "storage_classes": set()}
        )
        ns_agg["pvc_count"] += 1
        ns_agg["total_gib"] = round(ns_agg["total_gib"] + gib, 2)
        ns_agg["storage_classes"].add(sc_name)
        pvc_items.append(
            {
                "namespace": ns,
                "name": name,
                "phase": phase,
                "capacity_gib": gib,
                "storage_class": sc_name,
                "access_modes": list(spec.get("accessModes") or []),
                "volume_name": str(spec.get("volumeName") or ""),
            }
        )

    ns_summary = [
        {
            "namespace": v["namespace"],
            "pvc_count": v["pvc_count"],
            "total_gib": v["total_gib"],
            "storage_classes": sorted(v["storage_classes"]),
        }
        for v in sorted(pvc_by_ns.values(), key=lambda x: -float(x["total_gib"]))
    ]

    orphan_pvs: list[dict[str, Any]] = []
    orphan_gib = 0.0
    for pv in pvs:
        meta = pv.get("metadata") or {}
        spec = pv.get("spec") or {}
        status = pv.get("status") or {}
        phase = str(status.get("phase") or "")
        if phase in {"Released", "Failed"}:
            gib = round(_parse_k8s_memory_gib((spec.get("capacity") or {}).get("storage")), 2)
            claim = spec.get("claimRef") or {}
            orphan_gib += gib
            orphan_pvs.append(
                {
                    "name": str(meta.get("name") or ""),
                    "phase": phase,
                    "capacity_gib": gib,
                    "storage_class": str(spec.get("storageClassName") or ""),
                    "reclaim_policy": str(spec.get("persistentVolumeReclaimPolicy") or ""),
                    "former_claim": f"{claim.get('namespace', '')}/{claim.get('name', '')}".strip(
                        "/"
                    ),
                }
            )

    return {
        "source": source,
        "synced_at": datetime.now(UTC).isoformat(),
        "summary": {
            "total_storage_gib": round(total_max_gib, 1),
            "available_storage_gib": round(total_avail_gib, 1),
            "schedulable_available_gib": round(total_sched_avail_gib, 1),
            "used_pct": round(((total_max_gib - total_avail_gib) / total_max_gib) * 100.0, 1)
            if total_max_gib > 0
            else 0.0,
            "disk_pressure_disks": pressure_disks,
            "storage_classes_count": len(sc_out),
            "bound_pvcs": bound_pvcs,
            "pending_pvcs": pending_pvcs,
            "total_pvc_gib": round(total_pvc_gib, 2),
            "orphan_pv_count": len(orphan_pvs),
            "orphan_pv_gib": round(orphan_gib, 2),
        },
        "nodes": node_storage,
        "storage_classes": sc_out,
        "pvc_by_namespace": ns_summary,
        "orphan_pvs": orphan_pvs,
        "pvcs": pvc_items[:100],
    }


def poll_in_cluster_services(*, timeout_s: float = 3.5) -> dict[str, Any]:
    """Poll live K8s Services, Pods, Deployments, DaemonSets, and StatefulSets (Zero-SSH, read-only)."""
    creds = _resolve_k8s_credentials()
    if creds is None:
        return build_services_inventory(
            pods=[],
            services=[],
            deployments=[],
            daemonsets=[],
            statefulsets=[],
            source="local_empty",
        )
    host, port, token, ctx = creds

    def _get_items(path: str) -> list[dict[str, Any]]:
        try:
            return list(
                json.loads(_k8s_get_text(host, port, token, ctx, path, timeout_s=timeout_s)).get(
                    "items"
                )
                or []
            )
        except Exception:
            return []

    return build_services_inventory(
        pods=_get_items("/api/v1/pods"),
        services=_get_items("/api/v1/services"),
        deployments=_get_items("/apis/apps/v1/deployments"),
        daemonsets=_get_items("/apis/apps/v1/daemonsets"),
        statefulsets=_get_items("/apis/apps/v1/statefulsets"),
        source="k8s_live",
    )


def poll_in_cluster_storage(*, timeout_s: float = 3.5) -> dict[str, Any]:
    """Poll live K8s Nodes, Longhorn Node disks, StorageClasses, PVs & PVCs (Zero-SSH, read-only)."""
    creds = _resolve_k8s_credentials()
    if creds is None:
        return build_storage_inventory(
            k8s_nodes=[],
            longhorn_nodes=[],
            storage_classes=[],
            pvs=[],
            pvcs=[],
            source="local_empty",
        )
    host, port, token, ctx = creds

    def _get_items(path: str) -> list[dict[str, Any]]:
        try:
            return list(
                json.loads(_k8s_get_text(host, port, token, ctx, path, timeout_s=timeout_s)).get(
                    "items"
                )
                or []
            )
        except Exception:
            return []

    lh_nodes = _get_items("/apis/longhorn.io/v1beta2/nodes")
    if not lh_nodes:
        lh_nodes = _get_items("/apis/longhorn.io/v1beta1/nodes")

    return build_storage_inventory(
        k8s_nodes=_get_items("/api/v1/nodes"),
        longhorn_nodes=lh_nodes,
        storage_classes=_get_items("/apis/storage.k8s.io/v1/storageclasses"),
        pvs=_get_items("/api/v1/persistentvolumes"),
        pvcs=_get_items("/api/v1/persistentvolumeclaims"),
        source="k8s_longhorn_live" if lh_nodes else "k8s_live",
    )


_K8S_NAME_RE = re.compile(r"^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$")


def validate_k8s_resource_name(val: str, field: str) -> str:
    clean = str(val or "").strip()
    if not clean or len(clean) > 253 or not _K8S_NAME_RE.match(clean):
        raise ValueError(f"Invalid Kubernetes {field}: '{clean}'")
    return clean


def poll_in_cluster_pod_logs(
    *,
    namespace: str,
    pod_name: str,
    container: str | None = None,
    tail_lines: int = 120,
    timeout_s: float = 4.0,
) -> dict[str, Any]:
    """Read recent container logs from a Kubernetes Pod via in-cluster API (Zero-SSH, strictly read-only)."""
    ns = validate_k8s_resource_name(namespace, "namespace")
    pod = validate_k8s_resource_name(pod_name, "pod_name")
    tail = max(1, min(500, int(tail_lines)))
    cont = (
        validate_k8s_resource_name(container, "container")
        if (container and container.strip())
        else ""
    )

    creds = _resolve_k8s_credentials()
    if creds is None:
        return {
            "ok": False,
            "in_cluster": False,
            "namespace": ns,
            "pod": pod,
            "container": cont,
            "tail_lines": tail,
            "logs": "",
            "reason": "Not running inside a Kubernetes cluster.",
            "fetched_at": datetime.now(UTC).isoformat(),
        }
    host, port, token, ctx = creds
    # If container not specified, check pod spec for first container name to handle multi-container pods cleanly
    if not cont:
        try:
            pod_obj = json.loads(
                _k8s_get_text(
                    host,
                    port,
                    token,
                    ctx,
                    f"/api/v1/namespaces/{ns}/pods/{pod}",
                    timeout_s=timeout_s,
                )
            )
            c_list = list(((pod_obj.get("spec") or {}).get("containers")) or [])
            if c_list and c_list[0].get("name"):
                cont = str(c_list[0]["name"])
        except Exception:
            pass

    q_params: dict[str, Any] = {"tailLines": tail, "timestamps": "true"}
    if cont:
        q_params["container"] = cont
    qs = urllib.parse.urlencode(q_params)
    path = f"/api/v1/namespaces/{ns}/pods/{pod}/log?{qs}"
    try:
        raw_logs = _k8s_get_text(host, port, token, ctx, path, timeout_s=timeout_s)
        lines = raw_logs.splitlines()
        return {
            "ok": True,
            "in_cluster": True,
            "namespace": ns,
            "pod": pod,
            "container": cont,
            "tail_lines": tail,
            "line_count": len(lines),
            "logs": raw_logs[-65536:],
            "fetched_at": datetime.now(UTC).isoformat(),
        }
    except Exception as exc:
        return {
            "ok": False,
            "in_cluster": True,
            "namespace": ns,
            "pod": pod,
            "container": cont,
            "tail_lines": tail,
            "line_count": 0,
            "logs": "",
            "reason": str(exc),
            "fetched_at": datetime.now(UTC).isoformat(),
        }
