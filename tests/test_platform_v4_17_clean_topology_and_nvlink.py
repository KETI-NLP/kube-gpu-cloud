"""v4.17.0 Clean Architectural Multi-GPU Topology, DGX-1 V100 NVLink Cube-Mesh, DRA PCIe/NUMA & Auto-Allocator Guard tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application.cluster_monitor import (
    _build_intra_node_topology,
    _infer_nvlink_fabric,
    lookup_gpu_perf,
)
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _setup_app(h, secret: str) -> tuple[TestClient, dict[str, str]]:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, secret, profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v417", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    return client, {"Authorization": f"Bearer {boot.json()['access_token']}"}


def test_v100_sxm2_cube_mesh_and_blackwell_dra_pcie_topology():
    # 1) DGX-1 8x Tesla-V100-SXM2-32GB -> NVLink 2.0 Hybrid Cube-Mesh (300 GB/s)
    perf_v100 = lookup_gpu_perf("Tesla-V100-SXM2-32GB")
    assert perf_v100["nvlink_gbps"] == 300.0
    fab = _infer_nvlink_fabric("Tesla-V100-SXM2-32GB", 8)
    assert "Cube-Mesh" in fab and "300GB/s" in fab

    v100_gpus = [
        {"gpu_index": i, "gpu_sku": "Tesla-V100-SXM2-32GB", "vram_total_gib": 32.0}
        for i in range(8)
    ]
    intra_v100 = _build_intra_node_topology(gpus=v100_gpus, nvlink_fabric=fab)
    assert intra_v100["mode"] == "nvlink_cube_mesh"
    assert intra_v100["topo_matrix"][0][3] == "NV2"
    assert intra_v100["topo_matrix"][0][1] == "NV1"
    assert intra_v100["topo_matrix"][0][4] == "NV1"
    assert intra_v100["topo_matrix"][0][5] == "SYS"
    assert len(intra_v100["links"]) == 28

    # 2) Blackwell 6x RTX PRO 6000 with DRA pcie_root + numa_node -> k8s_dra_pcie_numa
    perf_bw = lookup_gpu_perf("NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition")
    assert perf_bw["fp8_tflops"] >= 1000.0
    bw_gpus = [
        {
            "gpu_index": i,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
            "pcie_root": "pci0000:00" if i < 3 else "pci0000:80",
            "numa_node": 0 if i < 3 else 1,
            "vram_total_gib": 95.6,
        }
        for i in range(6)
    ]
    intra_bw = _build_intra_node_topology(gpus=bw_gpus, nvlink_fabric="PCIe Gen5 x16")
    assert intra_bw["discovery_source"] == "k8s_dra_pcie_numa"
    assert intra_bw["topo_matrix"][0][1] == "PIX"
    assert intra_bw["topo_matrix"][0][3] == "SYS"


def test_v417_clean_topology_ui_markers_and_version(h):
    client, _ = _setup_app(h, "v417-topo-ui-secret-32bytes-00001")
    assert client.get("/version").json()["version"] == "4.29.0"
    html = client.get("/ui").text
    assert 'mode === "nvlink_cube_mesh"' in html
    assert "NV2 100G (Quad) · NV1 50G (Cross)" in html
    assert "GPU-to-GPU Links:" in html
    assert "Click any GPU for live SM/VRAM/Temp/Links" in html
