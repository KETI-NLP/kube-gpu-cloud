"""End-to-end tests for v3.0.0 Autonomous AI Operating System Edition:
1) Real K8s Actuation & Live NVIDIA DCGM Exporter Prometheus Scraper (XID/ECC/CUSUM drift -> K8s Node Taint Patch),
2) Next-Gen AI Workloads: GRPO/RLHF Multi-Role Colocation Planner, Model Factory Promotion Gate (auto Canary rule),
   & Warm Isolated Agent Sandbox Pool (sub-second warm hit, egress blocked, release),
3) Optional /ui v3.0 Interactive Control Center (3D/GRPO, What-If Simulator, Heatmap, IAM Dry-Run, Approval Inbox)
   while preserving 100% Headless mode (`GPU_PLATFORM_UI_ENABLED=false`),
4) Bidirectional ChatOps (Slack/Discord slash commands + interactive 4-Eyes approve/reject buttons),
   Multi-Cluster Federation Global Job Router (dataset locality + tariff + carbon), & OCI packaging workflow,
5) GpuCloud SDK, MCP tools (`gpu_plan_grpo`, `gpu_federation_route`) & `gpuctl` CLI parity."""

from __future__ import annotations

import json
import socket
import threading
from pathlib import Path

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def test_k8s_live_dcgm_prometheus_actuation_and_node_taint_patch(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v30-act-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    sample_dcgm = """
# HELP DCGM_FI_DEV_GPU_TEMP GPU temperature (in C).
DCGM_FI_DEV_GPU_TEMP{gpu="0",Hostname="gpu-node-ok"} 61
DCGM_FI_DEV_GPU_UTIL{gpu="0",Hostname="gpu-node-ok"} 82
DCGM_FI_DEV_XID_ERRORS{gpu="0",Hostname="gpu-node-ok"} 0
DCGM_FI_DEV_GPU_TEMP{gpu="0",Hostname="gpu-node-bad"} 74
DCGM_FI_DEV_XID_ERRORS{gpu="0",Hostname="gpu-node-bad"} 79
DCGM_FI_DEV_ECC_DBE_VOL_TOTAL{gpu="0",Hostname="gpu-node-bad"} 2
"""
    res = client.post(
        "/api/v1/actuation/dcgm-ingest",
        headers=op_hdr,
        json={"metrics_text": sample_dcgm, "dry_run": True},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["nodes_scanned"] == 2
    assert body["quarantined_nodes"] == ["gpu-node-bad"]
    patch = body["actions"][0]["patch"]
    assert patch["kind"] == "Node" and patch["spec"]["unschedulable"] is True
    assert patch["spec"]["taints"][0]["key"] == "gpu-platform.io/quarantine"

    journal = client.get("/api/v1/actuation/journal", headers=op_hdr).json()["items"]
    assert len(journal) >= 1


def test_grpo_colocation_model_factory_promotion_gate_and_agent_sandboxes(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v30-ng-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) GRPO vs PPO-RLHF Colocation Planner
    grpo = client.post(
        "/api/v1/ai-workloads/grpo-plan",
        headers=op_hdr,
        json={
            "actor_params_b": 32.0,
            "algorithm": "grpo",
            "group_size": 8,
            "total_gpus": 8,
            "gpu_sku": "NVIDIA-H100-80GB",
        },
    ).json()
    ppo = client.post(
        "/api/v1/ai-workloads/grpo-plan",
        headers=op_hdr,
        json={
            "actor_params_b": 32.0,
            "algorithm": "ppo_rlhf",
            "group_size": 8,
            "total_gpus": 8,
            "gpu_sku": "NVIDIA-H100-80GB",
        },
    ).json()
    assert grpo["train_phase_vram_per_gpu_gib"] < ppo["train_phase_vram_per_gpu_gib"]
    assert grpo["primary_bottleneck"] == "RolloutGenerationBound"

    # 2) Model Factory Promotion Gate -> Rejected on regression, Auto-Promoted to Canary on pass!
    mf_fail = client.post(
        "/api/v1/ai-workloads/model-factory",
        headers=op_hdr,
        json={
            "base_model": "keti-llm-8b",
            "candidate_model": "keti-llm-8b-bad",
            "quantization": "fp8",
            "benchmark_gates": {"kmmlu": 70.0, "p95_tpot_ms": 30.0},
        },
    ).json()
    ev_fail = client.post(
        f"/api/v1/ai-workloads/model-factory/{mf_fail['id']}/evaluate-gate",
        headers=op_hdr,
        json={"scores": {"kmmlu": 62.5, "p95_tpot_ms": 22.0}},
    ).json()
    assert ev_fail["gate_passed"] is False and ev_fail["stage"] == "GateRejected"

    mf_ok = client.post(
        "/api/v1/ai-workloads/model-factory",
        headers=op_hdr,
        json={
            "base_model": "keti-llm-8b",
            "candidate_model": "keti-llm-8b-v3-fp8",
            "quantization": "fp8",
            "benchmark_gates": {"kmmlu": 70.0, "p95_tpot_ms": 30.0},
            "canary_weight_pct": 15,
        },
    ).json()
    ev_ok = client.post(
        f"/api/v1/ai-workloads/model-factory/{mf_ok['id']}/evaluate-gate",
        headers=op_hdr,
        json={"scores": {"kmmlu": 74.2, "p95_tpot_ms": 19.5}},
    ).json()
    assert ev_ok["gate_passed"] is True
    assert ev_ok["stage"] == "PromotedToCanary"
    assert ev_ok["canary_rule"]["canary_model"] == "keti-llm-8b-v3-fp8"
    assert ev_ok["canary_rule"]["canary_weight_pct"] == 15

    # 3) Warm Isolated Agent Sandbox Pool
    pool = client.post(
        "/api/v1/ai-workloads/sandboxes/pool",
        headers=op_hdr,
        json={"pool_size": 3, "ttl_seconds": 180},
    ).json()
    assert pool["warm_ready"] == 3 and pool["egress_blocked"] is True

    acq = client.post(
        "/api/v1/ai-workloads/sandboxes/acquire",
        headers=op_hdr,
        json={"agent_id": "swe-agent-1", "task_id": "issue-42"},
    ).json()
    assert acq["warm_pool_hit"] is True
    assert acq["sandbox"]["egress_blocked"] is True
    sbx_id = acq["sandbox"]["id"]
    rel = client.post(f"/api/v1/ai-workloads/sandboxes/{sbx_id}/release", headers=op_hdr).json()
    assert rel["state"] == "Recycled"

    metrics_text = client.get("/metrics").text
    assert "gpu_platform_model_promotions_total 1" in metrics_text
    assert "gpu_platform_sandbox_leases_total 1" in metrics_text


def test_chatops_interactive_bot_multicluster_federation_and_v3_ui_headless(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v30-fed-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Optional /ui v3.0 Control Center HTML & Headless toggle verification
    ui_html = client.get("/ui").text
    assert "v3ControlCenter" in ui_html and "plan3dBtn" in ui_html and "evalIamBtn" in ui_html
    assert "oidcLoginBtn" in ui_html and "loadAuditBtn" in ui_html

    app_headless = create_app(
        h.service,
        h.db.run,
        "v30-hd-cursor-secret-over-32-bytes-long",
        profile="local",
        ui_enabled=False,
    )
    assert TestClient(app_headless).get("/ui").status_code == 404

    # 2) Bidirectional ChatOps: slash command + 4-Eyes button approval!
    client.put(
        "/api/v1/scheduler/policy",
        headers=op_hdr,
        json={"require_four_eyes_approval": True, "approval_gpu_threshold": 8},
    )
    j_big = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "chatops-8gpu", "gpus": 8},
    ).json()
    assert j_big["state"] == "PendingApproval"

    r_slash = client.post(
        "/api/v1/chatops/interact",
        headers=op_hdr,
        json={"command": f"/gpu explain {j_big['id']}"},
    ).json()
    assert j_big["id"] in r_slash["text"]

    # Approval from a DIFFERENT actor via Slack button succeeds cleanly!
    r_btn = client.post(
        "/api/v1/chatops/interact",
        headers=op_hdr,
        json={"action_id": f"approve_job:{j_big['id']}", "actor_id": "lab-director-slack"},
    )
    assert r_btn.status_code == 200 and r_btn.json()["job"]["state"] == "Queued"

    # 3) Multi-Cluster Federation Global Router (Dataset Locality + Tariff + Carbon)
    client.post(
        "/api/v1/federation/clusters",
        headers=op_hdr,
        json={
            "cluster_id": "keti-seoul-h100",
            "region": "kr-seoul",
            "gpu_sku": "NVIDIA-H100-80GB",
            "total_gpus": 32,
            "free_gpus": 16,
            "cached_datasets": ["korean-web-1t"],
            "tariff_per_kwh": 0.12,
            "carbon_g_per_kwh": 380.0,
            "is_on_prem": True,
        },
    )
    client.post(
        "/api/v1/federation/clusters",
        headers=op_hdr,
        json={
            "cluster_id": "cloud-burst-us",
            "region": "us-east",
            "gpu_sku": "NVIDIA-H100-80GB",
            "total_gpus": 64,
            "free_gpus": 48,
            "cached_datasets": [],
            "tariff_per_kwh": 0.20,
            "carbon_g_per_kwh": 420.0,
            "is_on_prem": False,
        },
    )
    routed = client.post(
        "/api/v1/federation/route",
        headers=op_hdr,
        json={"gpus": 8, "gpu_sku": "NVIDIA-H100-80GB", "dataset_name": "korean-web-1t"},
    ).json()
    assert routed["routed"] is True
    assert routed["selected_cluster"]["cluster_id"] == "keti-seoul-h100"
    assert routed["selected_cluster"]["dataset_local_hit"] is True
    assert "gpu_platform_federation_routes_total 1" in client.get("/metrics").text
    assert (REPO / ".github/workflows/publish-packages.yml").is_file()


def test_v3_0_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v30-sdk-cursor-secret-over-32-bytes-long", profile="local"
    )
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        threading.Event().wait(0.05)

    try:
        base_url = f"http://127.0.0.1:{port}"
        with GpuCloud(url=base_url, api_key=h.operator) as sdk:
            ver = sdk.version()
            assert ver["version"].startswith(("3.", "4."))
            for feat in (
                "k8s_live_dcgm_actuation_taint_bridge",
                "grpo_rlhf_colocation_planner",
                "model_factory_promotion_gate",
                "warm_isolated_agent_sandbox_pool",
                "v3_interactive_control_center_ui",
                "bidirectional_chatops_and_multicluster_federation",
            ):
                assert feat in ver["features"]

            mcp = GpuCloudMcpServer(sdk)
            r_grpo = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_plan_grpo",
                        "arguments": {"actor_params_b": 32.0, "total_gpus": 8},
                    },
                }
            )
            assert r_grpo is not None and r_grpo["result"]["isError"] is False
            assert json.loads(r_grpo["result"]["content"][0]["text"])["algorithm"] == "grpo"

        runner = CliRunner()
        r_cli = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "training",
                "plan-grpo",
                "--params-b",
                "32",
            ],
        )
        assert r_cli.exit_code == 0 and "RolloutGenerationBound" in r_cli.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
