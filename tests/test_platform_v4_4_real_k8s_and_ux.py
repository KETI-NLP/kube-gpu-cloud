"""End-to-end & unit tests for v4.4.0 Real Live K8s + DRA + DCGM Telemetry & Commercial UX/UI Overhaul:
1) Real K8s CPU quantity parser (`n`/`u`/`m`/cores) & real DCGM Prometheus per-GPU parser (NVIDIA GB10 + TITAN RTX),
2) Honest `is_simulated` & `data_source` telemetry transparency (`k8s_dra_dcgm_live` vs `simulated_demo`),
3) Ingesting real heterogeneous hardware (NVIDIA GB10 Blackwell RDMA + NVIDIA TITAN RTX 24GB + 0-GPU control-plane node)
   produces valid topology, fabric links, 0-GPU/1-GPU intra_topology, and real non-simulated status,
4) /ui contains all v4.4.0 commercial UX markers: Grafana hover tooltip (`chartTooltip`, `bindChartHover`),
   Overview onboarding checklist (`onboardingChecklist`), Smart Allocator preset chips & active allocations table
   (`v40PresetChips`, `v40CandidatesWrap`, `v40AllocsBody`, `data-release-alloc`), visual action tables
   (`alertsTableBody`, `idleRadarBody`, `calTableBody`, `v31VisualArea`, `schedVisualArea`, `finopsVisualArea`,
   `iamVisualArea`), honest Live/Simulated banner (`simModeBanner`), password eye toggles (`data-toggle-pw`),
   1-click API key copy (`copyKeyBtn`), persisted KO/EN i18n (`applyLanguage`), and arrow-key Command Palette."""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application.cluster_monitor import (
    _parse_dcgm_per_gpu_metrics,
    _parse_k8s_cpu_cores,
)
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app

SAMPLE_DCGM_PROMETHEUS_GB10 = """# HELP DCGM_FI_DEV_GPU_TEMP GPU temperature (in C).
# TYPE DCGM_FI_DEV_GPU_TEMP gauge
DCGM_FI_DEV_GPU_TEMP{gpu="0",UUID="GPU-gb10-1111",pci_bus_id="0000000F:01:00.0",device="nvidia0",modelName="NVIDIA GB10",Hostname="spark-6bd6"} 35
DCGM_FI_DEV_POWER_USAGE{gpu="0",UUID="GPU-gb10-1111",pci_bus_id="0000000F:01:00.0",device="nvidia0",modelName="NVIDIA GB10",Hostname="spark-6bd6"} 5.14
DCGM_FI_DEV_GPU_UTIL{gpu="0",UUID="GPU-gb10-1111",pci_bus_id="0000000F:01:00.0",device="nvidia0",modelName="NVIDIA GB10",Hostname="spark-6bd6"} 18
"""

SAMPLE_DCGM_PROMETHEUS_TITAN = """# HELP DCGM_FI_DEV_FB_USED Framebuffer memory used (in MiB).
DCGM_FI_DEV_GPU_TEMP{gpu="0",UUID="GPU-titan-2222",pci_bus_id="00000000:65:00.0",device="nvidia0",modelName="NVIDIA TITAN RTX",Hostname="workstation1"} 36
DCGM_FI_DEV_POWER_USAGE{gpu="0",UUID="GPU-titan-2222",pci_bus_id="00000000:65:00.0",device="nvidia0",modelName="NVIDIA TITAN RTX",Hostname="workstation1"} 12.2
DCGM_FI_DEV_GPU_UTIL{gpu="0",UUID="GPU-titan-2222",pci_bus_id="00000000:65:00.0",device="nvidia0",modelName="NVIDIA TITAN RTX",Hostname="workstation1"} 42
DCGM_FI_DEV_FB_USED{gpu="0",UUID="GPU-titan-2222",pci_bus_id="00000000:65:00.0",device="nvidia0",modelName="NVIDIA TITAN RTX",Hostname="workstation1"} 4096
DCGM_FI_DEV_FB_FREE{gpu="0",UUID="GPU-titan-2222",pci_bus_id="00000000:65:00.0",device="nvidia0",modelName="NVIDIA TITAN RTX",Hostname="workstation1"} 20480
DCGM_FI_DEV_ECC_SBE_VOL_TOTAL{gpu="0",UUID="GPU-titan-2222",modelName="NVIDIA TITAN RTX",Hostname="workstation1"} 0
"""


def test_v44_k8s_cpu_and_dcgm_parsers():
    assert abs(_parse_k8s_cpu_cores("125128678n") - 0.1251) < 1e-4
    assert abs(_parse_k8s_cpu_cores("500m") - 0.5) < 1e-6
    assert abs(_parse_k8s_cpu_cores("250000u") - 0.25) < 1e-6
    assert abs(_parse_k8s_cpu_cores("20") - 20.0) < 1e-6
    assert _parse_k8s_cpu_cores("") == 0.0

    gb10 = _parse_dcgm_per_gpu_metrics(SAMPLE_DCGM_PROMETHEUS_GB10)
    assert ("spark-6bd6", 0) in gb10
    g0 = gb10[("spark-6bd6", 0)]
    assert g0["model_name"] == "NVIDIA GB10"
    assert g0["temp_c"] == 35.0
    assert g0["power_w"] == 5.1
    assert g0["sm_util_pct"] == 18.0
    assert g0["pci_bus_id"] == "0000000F:01:00.0"

    titan = _parse_dcgm_per_gpu_metrics(SAMPLE_DCGM_PROMETHEUS_TITAN)
    assert ("workstation1", 0) in titan
    t0 = titan[("workstation1", 0)]
    assert t0["model_name"] == "NVIDIA TITAN RTX"
    assert t0["temp_c"] == 36.0
    assert t0["power_w"] == 12.2
    assert t0["sm_util_pct"] == 42.0
    assert t0["vram_used_mib"] == 4096.0
    assert t0["vram_free_mib"] == 20480.0


def test_v44_real_heterogeneous_cluster_and_ux_markers(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v44-real-k8s-ux-cursor-secret-32bytes", profile="local"
    )
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "ops_admin", "password": "StrongAdminPassword1!"},
    )
    assert boot.status_code == 201
    tok = boot.json()["access_token"]
    hdr = {"Authorization": f"Bearer {tok}"}

    # 1) Demo bootstrap marks cluster honestly as simulated_demo
    demo_topo = client.get(
        "/api/v1/cluster-monitor/topology?include_k8s=false&auto_bootstrap=true",
        headers=hdr,
    )
    assert demo_topo.status_code == 200
    assert demo_topo.json()["cluster"]["is_simulated"] is True

    # 2) Ingesting real heterogeneous hardware (spark-6bd6 GB10 + workstation1 TITAN RTX + workstation2 CPU control-plane)
    ing = client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=hdr,
        json={
            "source": "k8s_dra_dcgm_live",
            "pending_queue_depth": 0,
            "nodes": [
                {
                    "node": "spark-6bd6",
                    "zone": "on-prem",
                    "rack": "dgx-spark",
                    "ready": True,
                    "cpu_cores": 20,
                    "memory_gib": 122,
                    "cpu_util_pct": 0.6,
                    "ram_util_pct": 5.2,
                    "internal_ip": "10.1.92.13",
                    "kubelet_version": "v1.35.5+rke2r2",
                    "arch": "arm64",
                    "rdma_capable": True,
                    "interconnect_protocol": "InfiniBand / RoCE RDMA",
                    "link_speed_gbps": 200,
                    "nvlink_fabric": "NVIDIA GB10 Unified NVLink-C2C (Blackwell)",
                    "data_source": "k8s_dra_dcgm_live",
                    "gpus": [
                        {
                            "gpu_index": 0,
                            "gpu_sku": "NVIDIA-GB10",
                            "vram_total_gib": 122.0,
                            "vram_used_gib": 0.0,
                            "temp_c": 35.0,
                            "power_w": 5.1,
                            "sm_util_pct": 0.0,
                            "allocated": False,
                            "architecture": "Blackwell",
                            "driver_version": "580.126.09",
                            "pci_bus_id": "0000000F:01:00.0",
                            "telemetry_live": True,
                        }
                    ],
                },
                {
                    "node": "workstation1",
                    "zone": "on-prem",
                    "rack": "workstation",
                    "ready": True,
                    "cpu_cores": 16,
                    "memory_gib": 63,
                    "cpu_util_pct": 5.1,
                    "ram_util_pct": 10.7,
                    "internal_ip": "10.1.92.11",
                    "kubelet_version": "v1.35.5+rke2r2",
                    "arch": "amd64",
                    "rdma_capable": False,
                    "interconnect_protocol": "Ethernet",
                    "link_speed_gbps": 10,
                    "nvlink_fabric": "Single GPU · PCIe Gen3 x16",
                    "data_source": "k8s_dra_dcgm_live",
                    "gpus": [
                        {
                            "gpu_index": 0,
                            "gpu_sku": "NVIDIA-TITAN-RTX",
                            "vram_total_gib": 24.0,
                            "vram_used_gib": 0.0,
                            "temp_c": 36.0,
                            "power_w": 12.2,
                            "sm_util_pct": 0.0,
                            "allocated": False,
                            "architecture": "Turing",
                            "driver_version": "580.126.16",
                            "pci_bus_id": "00000000:65:00.0",
                            "telemetry_live": True,
                        }
                    ],
                },
                {
                    "node": "workstation2",
                    "zone": "on-prem",
                    "rack": "control-plane",
                    "ready": True,
                    "cpu_cores": 16,
                    "memory_gib": 63,
                    "cpu_util_pct": 11.2,
                    "ram_util_pct": 30.4,
                    "internal_ip": "10.1.92.12",
                    "kubelet_version": "v1.35.5+rke2r2",
                    "arch": "amd64",
                    "rdma_capable": False,
                    "interconnect_protocol": "Ethernet",
                    "link_speed_gbps": 10,
                    "nvlink_fabric": "Control Plane / CPU Only",
                    "data_source": "k8s_dra_dcgm_live",
                    "gpus": [],
                },
            ],
        },
    )
    assert ing.status_code == 201

    live_topo = client.get(
        "/api/v1/cluster-monitor/topology?include_k8s=false&auto_bootstrap=false",
        headers=hdr,
    )
    assert live_topo.status_code == 200
    body = live_topo.json()
    assert body["cluster"]["is_simulated"] is False
    assert body["cluster"]["total_nodes"] == 3
    assert body["cluster"]["total_gpus"] == 2
    nodes_by_name = {n["node"]: n for z in body["zones"] for n in z["nodes"]}
    assert set(nodes_by_name.keys()) == {"spark-6bd6", "workstation1", "workstation2"}
    assert nodes_by_name["spark-6bd6"]["gpus"][0]["gpu_sku"] == "NVIDIA-GB10"
    assert nodes_by_name["workstation1"]["gpus"][0]["gpu_sku"] == "NVIDIA-TITAN-RTX"
    assert nodes_by_name["workstation2"]["gpu_count"] == 0

    # 3) Verify all v4.4.0 commercial UX/UI markers in /ui
    ui = client.get("/ui").text
    for marker in (
        'id="chartTooltip"',
        'id="onboardingChecklist"',
        'id="v40PresetChips"',
        'id="v40CandidatesWrap"',
        'id="v40AllocsBody"',
        'id="alertsTableBody"',
        'id="idleRadarBody"',
        'id="calTableBody"',
        'id="v31VisualArea"',
        'id="schedVisualArea"',
        'id="finopsVisualArea"',
        'id="iamVisualArea"',
        'id="simModeBanner"',
        'id="switchRealClusterBtn"',
        'id="copyKeyBtn"',
        'data-toggle-pw="loginPassword"',
        "bindChartHover",
        "loadSmartAllocations",
        "loadAlertsTable",
        "loadIdleRadarTable",
        "loadCalendarTable",
        "applyLanguage",
        "getPaletteQuickActions",
        "data-release-alloc",
        "data-ack-alert",
        "data-resolve-alert",
        "data-cancel-cal",
    ):
        assert marker in ui, f"Missing v4.4.0 UI marker: {marker}"
