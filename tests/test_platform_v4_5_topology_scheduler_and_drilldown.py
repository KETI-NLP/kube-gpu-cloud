"""End-to-end & unit tests for v4.5.0 Topology-Aware Smart Scheduling, Real nvidia-smi topo -m & DRA PCIe/NUMA Discovery,
and Calm Prometheus/Grafana Per-Server / Per-GPU Click-to-Drill-Down Monitoring:
1) `parse_nvidia_smi_topo_matrix` parses real `nvidia-smi topo -m` pairwise GPU links & RDMA NIC affinity,
2) `_select_topology_optimal_gang` & `SmartGpuAllocatorManager.match` select NVLink/PIX pairs over cross-NUMA SYS pairs
   and accurately price/score real `NVIDIA-GB10` (121.7 GiB Unified Blackwell) & `NVIDIA-TITAN-RTX` (24 GiB Turing),
3) `GET /api/v1/cluster-monitor/nodes/{node}/history?window=1h` returns per-node CPU/RAM and per-GPU SM%/VRAM%/Temp/Power
   time-series curves for click-to-drill-down charts,
4) /ui contains calm Grafana default 30s cadence (`Refresh: 30s`), `15m/1h/6h/24h` windows, compact server cards
   (`serverCardsGrid`), and inline click-to-drill-down panel (`gpuDrilldownPanel`, `drillUtilSvg`, `drillThermSvg`)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application.cluster_monitor import parse_nvidia_smi_topo_matrix
from gpu_platform.application.smart_gpu_allocator import SmartGpuAllocatorManager
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app

SAMPLE_NVIDIA_SMI_TOPO = """
\tGPU0\tGPU1\tGPU2\tGPU3\tNIC0\tCPU Affinity\tNUMA Affinity
GPU0\t X \tNV4\tSYS\tSYS\tPIX\t0-15\t0
GPU1\tNV4\t X \tSYS\tSYS\tPIX\t0-15\t0
GPU2\tSYS\tSYS\t X \tNV4\tSYS\t16-31\t1
GPU3\tSYS\tSYS\tNV4\t X \tSYS\t16-31\t1

Legend:
  X    = Self
  SYS  = Connection traversing PCIe as well as the SMP interconnect between NUMA nodes
"""


def test_v45_nvidia_smi_topo_parser_and_topology_aware_gang_selection():
    parsed = parse_nvidia_smi_topo_matrix(SAMPLE_NVIDIA_SMI_TOPO)
    assert parsed["observed"] is True
    assert parsed["topo_matrix"][0][1] == "NV4"
    assert parsed["topo_matrix"][0][2] == "SYS"
    assert parsed["topo_matrix"][2][3] == "NV4"
    assert parsed["nic_affinity"]["GPU0"]["NIC0"] == "PIX"

    # Verify SmartGpuAllocator chooses NV4 pair [2, 3] over cross-NUMA SYS pair [0, 2] when GPU 1 is busy!
    alloc_mgr = SmartGpuAllocatorManager()
    nodes = [
        {
            "node": "multi-gpu-01",
            "ready": True,
            "observed_topo_matrix": parsed["topo_matrix"],
            "interconnect": {
                "protocol": "InfiniBand NDR",
                "link_speed_gbps": 400,
                "rdma_enabled": True,
            },
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-A100-80GB",
                    "vram_total_gib": 80,
                    "temp_c": 32,
                    "allocated": False,
                },
                {
                    "gpu_index": 1,
                    "gpu_sku": "NVIDIA-A100-80GB",
                    "vram_total_gib": 80,
                    "temp_c": 60,
                    "allocated": True,
                    "pod_name": "busy-0",
                },
                {
                    "gpu_index": 2,
                    "gpu_sku": "NVIDIA-A100-80GB",
                    "vram_total_gib": 80,
                    "temp_c": 40,
                    "allocated": False,
                },
                {
                    "gpu_index": 3,
                    "gpu_sku": "NVIDIA-A100-80GB",
                    "vram_total_gib": 80,
                    "temp_c": 41,
                    "allocated": False,
                },
            ],
        }
    ]
    res = alloc_mgr.match(
        tenant_id="t1",
        workload_type="training",
        model_params_b=7,
        gpus=2,
        objective="max_performance",
        override_nodes=nodes,
    )
    best = res["best_match"]
    assert best is not None
    # GPU 0 is cooler (32C) than GPU 2/3 (40C/41C), yet scheduler MUST pick [2, 3] because 2<->3 is NV4 vs 0<->2 is SYS!
    assert sorted(best["gpu_indices"]) == [2, 3]
    assert best["topology_evidence"]["intra_link_code"] == "NV4"
    assert best["topology_evidence"]["discovery_source"] == "nvidia_smi_topo"


def test_v45_per_gpu_history_gb10_titan_scheduling_and_drilldown_ui(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v45-topo-drilldown-cursor-secret-32bytes", profile="local"
    )
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "topo_admin", "password": "StrongAdminPassword1!"},
    )
    assert boot.status_code == 201
    tok = boot.json()["access_token"]
    hdr = {"Authorization": f"Bearer {tok}"}

    # Ingest 2 real snapshots for spark-6bd6 (GB10 121.7GiB) & workstation1 (TITAN RTX 24GiB) & workstation2 (0 GPU)
    for sm_gb10, vram_gb10, sm_titan, vram_titan in [
        (12.0, 20.0, 45.0, 8.0),
        (28.0, 48.0, 62.0, 14.0),
    ]:
        ing = client.post(
            "/api/v1/cluster-monitor/ingest",
            headers=hdr,
            json={
                "source": "k8s_dra_dcgm_live",
                "nodes": [
                    {
                        "node": "spark-6bd6",
                        "zone": "gpu-compute",
                        "rack": "dgx-spark",
                        "ready": True,
                        "cpu_cores": 20,
                        "memory_gib": 121.7,
                        "cpu_util_pct": 4.2,
                        "ram_util_pct": 18.0,
                        "internal_ip": "10.1.92.13",
                        "interconnect": {
                            "protocol": "RDMA / RoCEv2",
                            "link_speed_gbps": 200,
                            "rdma_enabled": True,
                        },
                        "gpus": [
                            {
                                "gpu_index": 0,
                                "gpu_sku": "NVIDIA-GB10",
                                "architecture": "Blackwell",
                                "addressing_mode": "ATS",
                                "cuda_cc": "12.1.0",
                                "pcie_root": "pci000f:00",
                                "vram_total_gib": 121.7,
                                "vram_used_gib": vram_gb10,
                                "sm_util_pct": sm_gb10,
                                "temp_c": 42.0,
                                "power_w": 28.5,
                                "allocated": False,
                            }
                        ],
                    },
                    {
                        "node": "workstation1",
                        "zone": "gpu-compute",
                        "rack": "HP-Z4-G4-Workstation",
                        "ready": True,
                        "cpu_cores": 16,
                        "memory_gib": 62.5,
                        "cpu_util_pct": 8.0,
                        "ram_util_pct": 22.0,
                        "internal_ip": "10.1.92.11",
                        "interconnect": {
                            "protocol": "Ethernet LAN",
                            "link_speed_gbps": 10,
                            "rdma_enabled": False,
                        },
                        "gpus": [
                            {
                                "gpu_index": 0,
                                "gpu_sku": "NVIDIA-TITAN-RTX",
                                "architecture": "Turing",
                                "addressing_mode": "HMM",
                                "cuda_cc": "7.5.0",
                                "pcie_root": "pci0000:20",
                                "numa_node": 0,
                                "vram_total_gib": 24.0,
                                "vram_used_gib": vram_titan,
                                "sm_util_pct": sm_titan,
                                "temp_c": 52.0,
                                "power_w": 95.0,
                                "allocated": False,
                            }
                        ],
                    },
                    {
                        "node": "workstation2",
                        "zone": "control-plane",
                        "rack": "control-plane",
                        "ready": True,
                        "cpu_cores": 16,
                        "memory_gib": 62.5,
                        "cpu_util_pct": 11.5,
                        "ram_util_pct": 31.0,
                        "internal_ip": "10.1.92.12",
                        "gpus": [],
                    },
                ],
            },
        )
        assert ing.status_code == 201

    # 1) Per-Server & Per-GPU history API for click-to-drill-down charts
    h_spark = client.get("/api/v1/cluster-monitor/nodes/spark-6bd6/history?window=1h", headers=hdr)
    assert h_spark.status_code == 200
    hs = h_spark.json()
    assert hs["node"] == "spark-6bd6"
    assert hs["sample_count"] == 2
    assert len(hs["gpu_series"]["0"]) == 2
    assert hs["gpu_series"]["0"][0]["sm_util_pct"] == 12.0
    assert hs["gpu_series"]["0"][1]["vram_used_gib"] == 48.0

    # 2) SmartGpuAllocator picks NVIDIA-GB10 (121.7 GiB) for a 32B inference job (needs >64 GiB, won't fit TITAN 24 GiB!)
    m_big = client.post(
        "/api/v1/allocator/match",
        headers=hdr,
        json={"workload_type": "inference", "model_params_b": 32, "precision": "bf16"},
    )
    assert m_big.status_code == 200
    best_big = m_big.json()["best_match"]
    assert best_big is not None
    assert best_big["node"] == "spark-6bd6"
    assert best_big["gpu_sku"] == "NVIDIA-GB10"
    assert best_big["topology_evidence"]["rdma_enabled"] is True

    # 3) SmartGpuAllocator picks NVIDIA-TITAN-RTX (24 GiB, lower cost) for a small 7B int4 job (min_cost)
    m_small = client.post(
        "/api/v1/allocator/match",
        headers=hdr,
        json={
            "workload_type": "inference",
            "model_params_b": 7,
            "precision": "int4",
            "objective": "min_cost",
        },
    )
    assert m_small.status_code == 200
    best_small = m_small.json()["best_match"]
    assert best_small is not None
    assert best_small["node"] == "workstation1"
    assert best_small["gpu_sku"] == "NVIDIA-TITAN-RTX"

    # 4) Verify v4.5.0 calm Grafana cadence & Per-GPU Drill-Down UI markers
    ui = client.get("/ui").text
    for marker in (
        'id="v45ServerDrilldownSection"',
        'id="serverCardsGrid"',
        'id="gpuDrilldownPanel"',
        'id="drillUtilSvg"',
        'id="drillThermSvg"',
        'id="drillSpecs"',
        'id="closeDrilldownBtn"',
        'data-win="6h"',
        'data-win="24h"',
        'value="30" selected>Refresh: 30s',
        "openServerGpuDrilldown",
        "renderServerCardsGrid",
    ):
        assert marker in ui, f"Missing v4.5.0 UI marker: {marker}"
