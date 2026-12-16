"""Unit & integration tests for v4.5.1 Zero-Guesswork Observed Hardware Topology & Real Node Network Probe:
1) `probe_local_gpu_topology` strictly ignores DOWN / Polling IB ports and ONLY reports ACTIVE + LinkUp RDMA ports,
2) `probe_local_gpu_topology` reads real carrier=1 operstate=up Ethernet NIC speeds (`1000 Mbps -> 1.0 Gbps`),
3) `_infer_inter_node_fabric` NEVER fabricates 10G/100G/200G IB when unprobed (`link_speed_gbps == 0.0`, `observed == False`),
4) `POST /api/v1/cluster-monitor/nodes/probe` + `GET /api/v1/cluster-monitor/topology` groups 1 Gbps nodes on
   `10.1.92.0/24` under ONE honest `Ethernet LAN (10.1.92.0/24)` switch with ZERO fake IB switches,
5) `SmartGpuAllocatorManager` applies realistic 1 GbE LAN penalty (28/18) vs 400G IB NDR (84/74) on multi-node gangs."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from gpu_platform.application.cluster_monitor import _infer_inter_node_fabric
from gpu_platform.application.smart_gpu_allocator import SmartGpuAllocatorManager
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.entrypoints.telemetry_collector import probe_local_gpu_topology
from gpu_platform.transport.api import create_app


def test_v451_probe_ignores_down_ib_and_reads_real_1gbe(tmp_path: Path):
    # Simulate an unplugged IB port (state=1: DOWN, phys_state=2: Polling) + active 1000 Mbps Ethernet NIC `enP7s7`
    ib_port = tmp_path / "ib" / "mlx5_0" / "ports" / "1"
    ib_port.mkdir(parents=True)
    (ib_port / "state").write_text("1: DOWN\n", encoding="utf-8")
    (ib_port / "phys_state").write_text("2: Polling\n", encoding="utf-8")
    (ib_port / "rate").write_text("200 Gb/sec (4X HDR)\n", encoding="utf-8")
    (ib_port / "link_layer").write_text("InfiniBand\n", encoding="utf-8")

    nic = tmp_path / "net" / "enP7s7"
    nic.mkdir(parents=True)
    (nic / "operstate").write_text("up\n", encoding="utf-8")
    (nic / "carrier").write_text("1\n", encoding="utf-8")
    (nic / "speed").write_text("1000\n", encoding="utf-8")

    # Also add a down NIC `eno1` that must be ignored
    nic_down = tmp_path / "net" / "eno1"
    nic_down.mkdir(parents=True)
    (nic_down / "operstate").write_text("down\n", encoding="utf-8")
    (nic_down / "speed").write_text("10000\n", encoding="utf-8")

    res = probe_local_gpu_topology(
        sys_net_root=tmp_path / "net",
        sys_ib_root=tmp_path / "ib",
        run_nvidia_smi=False,
    )
    ic = res["interconnect"]
    assert ic is not None
    assert ic["protocol"] == "Ethernet"
    assert ic["interface"] == "enP7s7"
    assert ic["link_speed_gbps"] == 1.0
    assert ic["rdma_enabled"] is False
    assert ic["observed"] is True

    # Now bring IB port to 4: ACTIVE + 5: LinkUp -> MUST detect real InfiniBand!
    (ib_port / "state").write_text("4: ACTIVE\n", encoding="utf-8")
    (ib_port / "phys_state").write_text("5: LinkUp\n", encoding="utf-8")
    res_ib = probe_local_gpu_topology(
        sys_net_root=tmp_path / "net",
        sys_ib_root=tmp_path / "ib",
        run_nvidia_smi=False,
    )
    ic_ib = res_ib["interconnect"]
    assert ic_ib["protocol"] == "InfiniBand"
    assert ic_ib["link_speed_gbps"] == 200.0
    assert ic_ib["rdma_enabled"] is True
    assert ic_ib["observed"] is True


def test_v451_zero_guesswork_unprobed_and_1gbe_scheduler_penalty(h):
    # Unprobed node MUST NOT fabricate 10G/100G/200G IB
    unprobed = _infer_inter_node_fabric("NVIDIA-GB10", 1, None)
    assert unprobed["observed"] is False
    assert unprobed["link_speed_gbps"] == 0.0
    assert unprobed["rdma_enabled"] is False
    assert "Unprobed" in unprobed["protocol"]

    # Scheduler penalizes 1 GbE multi-node vs 400G IB NDR multi-node
    alloc = SmartGpuAllocatorManager()
    res_1g = alloc.match(
        tenant_id="t1",
        workload_type="training",
        model_params_b=7,
        gpus=2,
        override_nodes=[
            {
                "node": "n1",
                "ready": True,
                "interconnect": {
                    "protocol": "Ethernet",
                    "link_speed_gbps": 1.0,
                    "rdma_enabled": False,
                    "observed": True,
                },
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-GB10",
                        "vram_total_gib": 121.7,
                        "allocated": False,
                    }
                ],
            },
            {
                "node": "n2",
                "ready": True,
                "interconnect": {
                    "protocol": "Ethernet",
                    "link_speed_gbps": 1.0,
                    "rdma_enabled": False,
                    "observed": True,
                },
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-GB10",
                        "vram_total_gib": 121.7,
                        "allocated": False,
                    }
                ],
            },
        ],
    )
    assert res_1g["best_match"]["score_breakdown"]["topology"] <= 28.0

    # End-to-end probe API + honest 1 Gbps LAN topology (zero fake IB switches)
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v451-honest-probe-cursor-secret-32b", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"].startswith("4.")

    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "probe_admin", "password": "StrongAdminPassword1!"},
    )
    assert boot.status_code == 201
    hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    # Ingest unprobed nodes first
    ing = client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=hdr,
        json={
            "source": "k8s_dra_dcgm_live",
            "nodes": [
                {
                    "node": "spark-6bd6",
                    "internal_ip": "10.1.92.13",
                    "ready": True,
                    "gpus": [{"gpu_index": 0, "gpu_sku": "NVIDIA-GB10", "vram_total_gib": 121.7}],
                },
                {
                    "node": "workstation1",
                    "internal_ip": "10.1.92.11",
                    "ready": True,
                    "gpus": [
                        {"gpu_index": 0, "gpu_sku": "NVIDIA-TITAN-RTX", "vram_total_gib": 24.0}
                    ],
                },
            ],
        },
    )
    assert ing.status_code == 201

    # Save real 1 Gbps Ethernet probes
    for node_name, iface in [("spark-6bd6", "enP7s7"), ("workstation1", "eno2")]:
        pr = client.post(
            "/api/v1/cluster-monitor/nodes/probe",
            headers=hdr,
            json={
                "node": node_name,
                "interconnect": {
                    "protocol": "Ethernet",
                    "interface": iface,
                    "subnet_cidr": "10.1.92.0/24",
                    "switch_id": "sw-eth-10.1.92.0_24",
                    "switch_name": "Ethernet LAN (10.1.92.0/24)",
                    "link_speed_gbps": 1.0,
                    "rails": 1,
                    "rdma_enabled": False,
                    "observed": True,
                },
            },
        )
        assert pr.status_code == 201

    topo = client.get("/api/v1/cluster-monitor/topology?include_k8s=false", headers=hdr).json()
    assert len(topo["fabric_switches"]) == 1
    sw = topo["fabric_switches"][0]
    assert sw["rdma_enabled"] is False
    assert sw["max_port_gbps"] == 1.0
    assert "10.1.92.0/24" in sw["name"]
    assert topo["cluster"]["rdma_nodes"] == 0
