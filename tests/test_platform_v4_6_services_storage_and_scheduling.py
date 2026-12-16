"""End-to-end & unit tests for v4.6.0 Cluster Services Placement Map, Real Storage/Longhorn DiskPressure Monitoring,
and Storage + CPU + RAM Aware GPU Scheduling:
1) `classify_cluster_service` & `build_services_inventory` accurately categorize Registry, Monitoring, Storage/DB,
   GPU/Scheduler, Network/Control, and AI Workloads and map each to its exact physical node(s),
2) `build_storage_inventory` computes real per-node Longhorn physical disk capacity, DiskPressure flags,
   namespace PVC aggregation, and Released/Orphan PV waste,
3) `SmartGpuAllocatorManager` enforces `required_storage_gib` (explicit or physics-estimated), `required_cpu_cores`,
   and `required_ram_gib`, rejecting nodes with insufficient schedulable disk space (DiskPressure),
4) `ClusterMonitorManager` emits `NodeDiskPressure` alert when a node reports DiskPressure,
5) `/api/v1/cluster-monitor/services`, `/api/v1/cluster-monitor/storage`, and `/ui` v4.6.0 markers all work cleanly."""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application.cluster_services_storage import (
    build_services_inventory,
    build_storage_inventory,
    classify_cluster_service,
)
from gpu_platform.application.smart_gpu_allocator import SmartGpuAllocatorManager
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v46_services_classification_placement_and_longhorn_storage_inventory():
    assert (
        classify_cluster_service("gp-controller-registry", "gpu-platform-pilot-system")
        == "registry"
    )
    assert classify_cluster_service("nvidia-dcgm-exporter", "gpu-operator") == "monitoring"
    assert classify_cluster_service("prometheus-k8s", "monitoring") == "monitoring"
    assert classify_cluster_service("longhorn-manager", "longhorn-system") == "storage_db"
    assert classify_cluster_service("postgres", "gpu-platform-pilot") == "storage_db"
    assert classify_cluster_service("volcano-scheduler", "volcano-system") == "gpu_scheduler"
    assert classify_cluster_service("rke2-canal", "kube-system") == "network_control"
    assert classify_cluster_service("vllm-qwen-72b", "team-nlp") == "workloads"

    svc_inv = build_services_inventory(
        pods=[
            {
                "metadata": {
                    "name": "reg-0",
                    "namespace": "sys",
                    "labels": {"app": "gp-controller-registry"},
                },
                "spec": {"nodeName": "workstation2", "containers": [{"image": "registry:2"}]},
                "status": {
                    "phase": "Running",
                    "podIP": "10.42.0.10",
                    "containerStatuses": [{"ready": True, "restartCount": 0}],
                },
            },
            {
                "metadata": {
                    "name": "dcgm-spark",
                    "namespace": "gpu-operator",
                    "labels": {"app": "nvidia-dcgm-exporter"},
                },
                "spec": {
                    "nodeName": "spark-6bd6",
                    "containers": [{"image": "nvcr.io/nvidia/k8s/dcgm-exporter:4.5"}],
                },
                "status": {
                    "phase": "Running",
                    "podIP": "10.42.1.5",
                    "containerStatuses": [{"ready": True, "restartCount": 0}],
                },
            },
        ],
        services=[
            {
                "metadata": {"name": "gp-controller-registry", "namespace": "sys"},
                "spec": {
                    "type": "NodePort",
                    "clusterIP": "10.43.0.50",
                    "selector": {"app": "gp-controller-registry"},
                    "ports": [{"port": 5001, "nodePort": 31547, "protocol": "TCP"}],
                },
            }
        ],
        deployments=[
            {
                "metadata": {"name": "gp-controller-registry", "namespace": "sys"},
                "spec": {
                    "replicas": 1,
                    "selector": {"matchLabels": {"app": "gp-controller-registry"}},
                    "template": {
                        "metadata": {"labels": {"app": "gp-controller-registry"}},
                        "spec": {"containers": [{"image": "registry:2"}]},
                    },
                },
                "status": {"readyReplicas": 1},
            }
        ],
        daemonsets=[
            {
                "metadata": {"name": "nvidia-dcgm-exporter", "namespace": "gpu-operator"},
                "spec": {
                    "selector": {"matchLabels": {"app": "nvidia-dcgm-exporter"}},
                    "template": {
                        "metadata": {"labels": {"app": "nvidia-dcgm-exporter"}},
                        "spec": {"containers": [{"image": "nvcr.io/nvidia/k8s/dcgm-exporter:4.5"}]},
                    },
                },
                "status": {"desiredNumberScheduled": 1, "numberReady": 1},
            }
        ],
        statefulsets=[],
    )
    assert svc_inv["summary"]["active_workloads"] == 2
    assert "workstation2" in svc_inv["by_node"]
    assert "spark-6bd6" in svc_inv["by_node"]
    reg_item = next(i for i in svc_inv["items"] if i["name"] == "gp-controller-registry")
    assert reg_item["category"] == "registry"
    assert "5001:31547/TCP" in reg_item["node_ports"]

    stor_inv = build_storage_inventory(
        k8s_nodes=[
            {
                "metadata": {"name": "spark-6bd6"},
                "status": {"allocatable": {"ephemeral-storage": "3700Gi"}},
            },
            {
                "metadata": {"name": "workstation1"},
                "status": {"allocatable": {"ephemeral-storage": "140Gi"}},
            },
        ],
        longhorn_nodes=[
            {
                "metadata": {"name": "spark-6bd6"},
                "status": {
                    "diskStatus": {
                        "default-disk": {
                            "diskName": "default-disk",
                            "diskPath": "/var/lib/longhorn/",
                            "storageMaximum": int(3755 * 1024**3),
                            "storageAvailable": int(3453 * 1024**3),
                            "storageScheduled": int(126 * 1024**3),
                            "conditions": [{"type": "Schedulable", "status": "True", "reason": ""}],
                            "scheduledReplica": {"r1": 100},
                        }
                    }
                },
            },
            {
                "metadata": {"name": "workstation1"},
                "status": {
                    "diskStatus": {
                        "default-disk": {
                            "diskName": "default-disk",
                            "diskPath": "/var/lib/longhorn/",
                            "storageMaximum": int(149 * 1024**3),
                            "storageAvailable": int(35 * 1024**3),
                            "storageScheduled": int(20 * 1024**3),
                            "conditions": [
                                {"type": "Schedulable", "status": "False", "reason": "DiskPressure"}
                            ],
                            "scheduledReplica": {},
                        },
                        "hdd-256g": {
                            "diskName": "hdd-256g",
                            "diskPath": "/mnt/longhorn/replica-store",
                            "storageMaximum": int(250 * 1024**3),
                            "storageAvailable": int(99 * 1024**3),
                            "storageScheduled": int(246 * 1024**3),
                            "conditions": [{"type": "Schedulable", "status": "True", "reason": ""}],
                            "scheduledReplica": {},
                        },
                    }
                },
            },
        ],
        storage_classes=[
            {
                "metadata": {
                    "name": "longhorn",
                    "annotations": {"storageclass.kubernetes.io/is-default-class": "true"},
                },
                "provisioner": "driver.longhorn.io",
                "reclaimPolicy": "Delete",
                "volumeBindingMode": "Immediate",
                "allowVolumeExpansion": True,
            }
        ],
        pvs=[
            {
                "metadata": {"name": "pvc-orphan-01"},
                "spec": {
                    "capacity": {"storage": "10Gi"},
                    "storageClassName": "gpu-platform-ws1-hdd-dev",
                    "persistentVolumeReclaimPolicy": "Retain",
                    "claimRef": {"namespace": "sys", "name": "old-archive"},
                },
                "status": {"phase": "Released"},
            }
        ],
        pvcs=[
            {
                "metadata": {"name": "postgres-data", "namespace": "gpu-platform"},
                "spec": {
                    "storageClassName": "longhorn",
                    "accessModes": ["ReadWriteOnce"],
                    "volumeName": "pv-pg",
                },
                "status": {"phase": "Bound", "capacity": {"storage": "5Gi"}},
            }
        ],
    )
    assert stor_inv["summary"]["disk_pressure_disks"] == 1
    assert stor_inv["summary"]["orphan_pv_count"] == 1
    assert stor_inv["summary"]["orphan_pv_gib"] == 10.0
    assert stor_inv["summary"]["bound_pvcs"] == 1
    ws1 = next(n for n in stor_inv["nodes"] if n["node"] == "workstation1")
    assert ws1["disk_pressure"] is True
    assert ws1["schedulable_available_gib"] == 99.0


def test_v46_storage_aware_scheduling_disk_pressure_alert_and_ui(h):
    # 1) Storage-aware SmartGpuAllocator rejects workstation1 (99 GiB free) when job requires 250 GiB -> picks spark-6bd6 (3453 GiB free)!
    alloc = SmartGpuAllocatorManager()
    nodes = [
        {
            "node": "workstation1",
            "ready": True,
            "cpu_cores": 16,
            "memory_gib": 62.5,
            "storage_total_gib": 400.0,
            "storage_available_gib": 134.8,
            "storage_schedulable_gib": 99.4,
            "disk_pressure": True,
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-TITAN-RTX",
                    "vram_total_gib": 24.0,
                    "allocated": False,
                }
            ],
        },
        {
            "node": "spark-6bd6",
            "ready": True,
            "cpu_cores": 20,
            "memory_gib": 121.7,
            "storage_total_gib": 3755.0,
            "storage_available_gib": 3453.4,
            "storage_schedulable_gib": 3453.4,
            "disk_pressure": False,
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-GB10",
                    "vram_total_gib": 121.7,
                    "allocated": False,
                }
            ],
        },
    ]
    res = alloc.match(
        tenant_id="t1",
        workload_type="inference",
        model_params_b=7,
        precision="int4",
        required_storage_gib=250.0,
        objective="min_cost",
        override_nodes=nodes,
    )
    assert res["best_match"] is not None
    assert res["best_match"]["node"] == "spark-6bd6"
    assert any("insufficient_storage" in r["reason"] for r in res["rejected_candidates"])
    assert res["best_match"]["topology_evidence"]["required_storage_gib"] == 250.0

    # 2) Live HTTP routes + NodeDiskPressure alert + v4.6.0 UI markers
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v46-services-storage-secret-32bytes", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"].startswith("4.")

    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "storage_admin", "password": "StrongAdminPassword1!"},
    )
    assert boot.status_code == 201
    hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    # Ingest a node with disk_pressure=True -> emits NodeDiskPressure alert
    ing = client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=hdr,
        json={"nodes": nodes},
    )
    assert ing.status_code == 201
    alerts = client.get("/api/v1/cluster-monitor/alerts", headers=hdr).json()["items"]
    assert any(a["rule"] == "NodeDiskPressure" and a["target"] == "workstation1" for a in alerts)

    # Services & Storage endpoints respond 200 cleanly
    svc_r = client.get("/api/v1/cluster-monitor/services", headers=hdr)
    assert svc_r.status_code == 200
    assert "by_node" in svc_r.json() and "summary" in svc_r.json()

    stor_r = client.get("/api/v1/cluster-monitor/storage", headers=hdr)
    assert stor_r.status_code == 200
    assert "nodes" in stor_r.json() and "storage_classes" in stor_r.json()

    ui = client.get("/ui").text
    for marker in (
        'data-page="services"',
        'id="page-services"',
        'id="svcPlacementBoard"',
        'id="svcCategoryChips"',
        'id="storageDisksGrid"',
        'id="pvcNsBody"',
        'id="orphanPvBody"',
        'id="v40StorageGib"',
        "loadClusterServicesAndStorage",
    ):
        assert marker in ui, f"Missing v4.6.0 UI marker: {marker}"
