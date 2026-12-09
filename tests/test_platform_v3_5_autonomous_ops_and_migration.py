"""End-to-end tests for v3.5.0 Autonomous Telemetry Ops, Researcher Migration & Eval Harness Edition:
1) Live Telemetry Collector (`collect_and_push_once`), Live NOC SSE Stream (`/api/v1/cluster-monitor/stream`),
   Idle-GPU Auto-Reaper (`reaper-policy`, `reap-idle`, `BackgroundReconcilerDaemon` integration, `reap-history`),
2) Team/Project Monthly Hard Budget Caps (`block` 402 vs `downgrade_to_spot` 200) & Daily Cluster Ops Digest,
3) Slurm `sbatch` 1-Click Migration (`#SBATCH` parser, Volcano multi-node manifest, `auto_submit=true`)
   & Custom Environment Recipe Manager (SHA-256 `env_hash` cache hit, Dockerfile, Rootless Kaniko Job),
4) Model & Prompt A/B Eval Harness (Quality/JSON/Latency/Cost leaderboard + Canary Promotion Gate),
   Cross-Tenant Isolation, `/ui` v3.5 controls, Python SDK, MCP (4 tools) & CLI parity."""

from __future__ import annotations

import json
import socket
import threading
from pathlib import Path
from uuid import uuid4

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.entrypoints import telemetry_collector as tc_mod
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def _ingest_zombie_snapshot(client: TestClient, headers: dict[str, str]) -> None:
    res = client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=headers,
        json={
            "nodes": [
                {
                    "node": "gpu-h100-01",
                    "ready": True,
                    "gpus": [
                        {
                            "gpu_index": 0,
                            "gpu_sku": "NVIDIA-H100-80GB",
                            "temp_c": 65.0,
                            "power_w": 520.0,
                            "sm_util_pct": 92.0,
                            "allocated": True,
                            "pod_name": "active-train-0",
                            "team": "nlp",
                            "owner": "alice",
                            "idle_minutes": 0.0,
                        },
                        {
                            "gpu_index": 1,
                            "gpu_sku": "NVIDIA-H100-80GB",
                            "temp_c": 39.0,
                            "power_w": 80.0,
                            "sm_util_pct": 1.0,
                            "allocated": True,
                            "pod_name": "zombie-warn-pod",
                            "team": "vision",
                            "owner": "bob",
                            "idle_minutes": 40.0,
                        },
                        {
                            "gpu_index": 2,
                            "gpu_sku": "NVIDIA-H100-80GB",
                            "temp_c": 37.0,
                            "power_w": 75.0,
                            "sm_util_pct": 0.5,
                            "allocated": True,
                            "pod_name": "zombie-reap-pod",
                            "team": "vision",
                            "owner": "carol",
                            "idle_minutes": 75.0,
                        },
                    ],
                }
            ]
        },
    )
    assert res.status_code == 201, res.text


def test_sse_stream_idle_reaper_reconciler_team_budgets_and_daily_digest(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v35-ops-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    _ingest_zombie_snapshot(client, op_hdr)

    # 1) Live NOC SSE Stream (/api/v1/cluster-monitor/stream)
    sse = client.get(
        "/api/v1/cluster-monitor/stream?interval_s=0.1&max_events=2",
        headers=op_hdr,
    )
    assert sse.status_code == 200
    assert "text/event-stream" in sse.headers["content-type"]
    assert "event: cluster_snapshot" in sse.text
    assert '"total_gpus": 3' in sse.text

    # 2) Idle-GPU Auto-Reaper policy + dry-run + live execution + BackgroundReconciler integration
    pol = client.put(
        "/api/v1/cluster-monitor/reaper-policy",
        headers=op_hdr,
        json={
            "enabled": True,
            "warn_idle_minutes": 30.0,
            "reap_idle_minutes": 60.0,
            "max_sm_util_pct": 5.0,
            "dry_run": False,
        },
    )
    assert pol.status_code == 200 and pol.json()["enabled"] is True

    reap_dry = client.post(
        "/api/v1/cluster-monitor/reap-idle",
        headers=op_hdr,
        json={"dry_run": True},
    ).json()
    assert reap_dry["executed"] is True
    assert reap_dry["warned_count"] == 1
    assert reap_dry["reaped_count"] == 1
    assert reap_dry["reaped"][0]["pod_name"] == "zombie-reap-pod"
    assert reap_dry["reaped"][0]["action"] == "dry_run_reap"

    # BackgroundReconcilerDaemon automatically triggers Idle-GPU Auto-Reaper!
    rec_run = client.post("/api/v1/reconciler/run-once", headers=op_hdr)
    assert rec_run.status_code == 200
    assert rec_run.json()["last_actions"]["idle_gpus_reaped"] == 1

    hist = client.get("/api/v1/cluster-monitor/reap-history", headers=op_hdr).json()["items"]
    assert len(hist) >= 2

    # 3) Team Monthly Hard Budget Caps (block 402 vs downgrade_to_spot 200)
    assert (
        client.put(
            "/api/v1/budgets/team-caps",
            headers=op_hdr,
            json={
                "team_id": "team-block",
                "monthly_limit_microcredits": 10_000,
                "warn_pct": 80,
                "action_on_exceed": "block",
            },
        ).status_code
        == 200
    )
    assert (
        client.put(
            "/api/v1/budgets/team-caps",
            headers=op_hdr,
            json={
                "team_id": "team-spot",
                "monthly_limit_microcredits": 10_000,
                "warn_pct": 80,
                "action_on_exceed": "downgrade_to_spot",
            },
        ).status_code
        == 200
    )
    sp = client.post(
        "/api/v1/budgets/team-caps/team-block/spend",
        headers=op_hdr,
        json={"amount_microcredits": 9_000},
    )
    assert sp.status_code == 200 and sp.json()["status"] == "Warning"

    blocked = client.post(
        "/api/v1/budgets/team-caps/evaluate",
        headers=op_hdr,
        json={"team_id": "team-block", "estimated_cost_microcredits": 2_000},
    )
    assert blocked.status_code == 402
    assert blocked.json()["allowed"] is False

    downgraded = client.post(
        "/api/v1/budgets/team-caps/evaluate",
        headers=op_hdr,
        json={"team_id": "team-spot", "estimated_cost_microcredits": 12_000},
    )
    assert downgraded.status_code == 200
    assert downgraded.json()["allowed"] is True
    assert downgraded.json()["effective_tier"] == "spot-backfill"

    # 4) Daily Cluster Ops Digest
    client.post(
        "/api/v1/notifications/subscriptions",
        headers=op_hdr,
        json={
            "channel": "slack",
            "target": "https://hooks.slack.test/ops",
            "events": ["job.completed"],
        },
    )
    digest = client.post(
        "/api/v1/cluster-monitor/daily-digest",
        headers=op_hdr,
        json={"dispatch": True},
    )
    assert digest.status_code == 200
    d_body = digest.json()
    assert d_body["dispatched"] is True
    assert d_body["idle_waste_summary"]["idle_gpu_count"] == 2
    assert "Daily GPU Cluster Ops Digest" in d_body["markdown"]
    assert "team-block" in d_body["markdown"]

    # 5) Prometheus v3.5 counters
    metrics = client.get("/metrics").text
    assert "gpu_platform_idle_gpus_reaped_total 1" in metrics
    assert "gpu_platform_team_budget_blocks_total 1" in metrics


def test_slurm_migration_env_recipes_eval_harness_and_cross_tenant_isolation(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v35-mig-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    tenant_a = str(uuid4())
    tenant_b = str(uuid4())
    _, key_a = app.state.api_key_store.create(
        tenant_id=tenant_a, owner_id="alice", name="v35-a", scopes=["*"]
    )
    _, key_b = app.state.api_key_store.create(
        tenant_id=tenant_b, owner_id="mallory", name="v35-b", scopes=["*"]
    )
    hdr_a = {"Authorization": f"Bearer {key_a}"}
    hdr_b = {"Authorization": f"Bearer {key_b}"}

    # 1) Slurm sbatch 1-Click Migration (+ Volcano manifest + auto_submit)
    slurm_script = """#!/bin/bash
#SBATCH --job-name=qwen72b-pretrain
#SBATCH --partition=gpu
#SBATCH --nodes=2
#SBATCH --gres=gpu:h100:4
#SBATCH --cpus-per-task=16
#SBATCH --mem=128G
#SBATCH --time=1-02:00:00
#SBATCH --array=0-3%2
srun torchrun --nproc_per_node=4 train.py --lr 2e-5
"""
    mig = client.post(
        "/api/v1/migrate/slurm",
        headers=hdr_a,
        json={"script_text": slurm_script, "auto_submit": True},
    )
    assert mig.status_code == 200, mig.text
    m_body = mig.json()
    assert m_body["job_name"] == "qwen72b-pretrain"
    assert m_body["partition"] == "train-shared"
    assert m_body["gpu_sku"] == "NVIDIA-H100-80GB"
    assert m_body["nodes"] == 2 and m_body["gpus_per_node"] == 4 and m_body["total_gpus"] == 8
    assert m_body["estimated_hours"] == 26.0
    assert m_body["job_array"] == "0-3%2"
    assert m_body["volcano_job_manifest"]["kind"] == "Job"
    assert "submitted_run" in m_body

    # 2) Custom Environment Recipe Manager + SHA-256 env_hash cache hit + Kaniko manifest
    env1 = client.post(
        "/api/v1/environments",
        headers=hdr_a,
        json={
            "name": "llm-finetune-env",
            "base_image": "nvcr.io/nvidia/pytorch@sha256:" + "a" * 64,
            "pip_packages": ["vllm==0.7.0", "trl==0.14.0"],
            "apt_packages": ["git", "ninja-build"],
            "env_vars": {"NCCL_DEBUG": "INFO"},
        },
    )
    assert env1.status_code == 201
    e1 = env1.json()
    assert e1["cache_hit"] is False
    assert e1["base_image_digest_pinned"] is True
    assert "pip install --no-cache-dir" in e1["dockerfile_text"]
    assert e1["kaniko_job_manifest"]["kind"] == "Job"

    # Identical recipe hits deterministic cache!
    env2 = client.post(
        "/api/v1/environments",
        headers=hdr_a,
        json={
            "name": "llm-finetune-env-dup",
            "base_image": "nvcr.io/nvidia/pytorch@sha256:" + "a" * 64,
            "pip_packages": ["trl==0.14.0", "vllm==0.7.0"],
            "apt_packages": ["ninja-build", "git"],
            "env_vars": {"NCCL_DEBUG": "INFO"},
        },
    )
    assert env2.status_code == 200
    assert env2.json()["cache_hit"] is True
    assert env2.json()["env_hash"] == e1["env_hash"]

    # 3) Model & Prompt A/B Eval Harness + Canary Promotion Gate
    ev = client.post(
        "/api/v1/evals/runs",
        headers=hdr_a,
        json={
            "name": "qwen-lora-vs-base",
            "min_quality_for_promotion": 0.85,
            "candidates": [
                {
                    "name": "base-model",
                    "model": "qwen2.5-72b",
                    "cost_per_1k_microcredits": 180,
                    "outputs": {
                        "c1": "not-json",
                        "c2": "generic answer without keywords",
                    },
                },
                {
                    "name": "keti-lora-v2",
                    "model": "qwen2.5-72b:keti-lora-v2",
                    "cost_per_1k_microcredits": 140,
                    "outputs": {
                        "c1": '{"status": "ready", "gpus": 8}',
                        "c2": "NVIDIA DRA and Volcano gang scheduling optimize GPU placement",
                    },
                },
            ],
            "cases": [
                {"id": "c1", "prompt": "Return cluster status JSON", "expect_json": True},
                {
                    "id": "c2",
                    "prompt": "How does Kube GPU Cloud schedule multi-node jobs?",
                    "expected": "DRA Volcano gang scheduling",
                    "required_keywords": ["dra", "volcano"],
                },
            ],
        },
    )
    assert ev.status_code == 201, ev.text
    ev_body = ev.json()
    assert ev_body["winner"] == "keti-lora-v2"
    assert ev_body["promotion_eligible"] is True
    assert ev_body["leaderboard"][0]["json_compliance_pct"] == 100.0

    # 4) Cross-Tenant Isolation across Environments & Evals
    assert client.get("/api/v1/environments", headers=hdr_b).json()["items"] == []
    assert client.get(f"/api/v1/environments/{e1['id']}", headers=hdr_b).status_code == 404
    assert client.delete(f"/api/v1/environments/{e1['id']}", headers=hdr_b).status_code == 404
    assert client.get("/api/v1/evals/runs", headers=hdr_b).json()["items"] == []
    assert client.get(f"/api/v1/evals/runs/{ev_body['id']}", headers=hdr_b).status_code == 404

    # 5) Prometheus counters + Helm values.schema.json sanity
    metrics = client.get("/metrics").text
    assert "gpu_platform_slurm_migrations_total 1" in metrics
    assert "gpu_platform_eval_runs_total 1" in metrics

    schema = json.loads((REPO / "deploy/gpu-platform/values.schema.json").read_text())
    assert "observability" in schema["properties"]
    assert "telemetryCollector" in schema["properties"]["observability"]["properties"]
    assert (REPO / "deploy/gpu-platform/templates/telemetry-collector.yaml").is_file()


def test_v3_5_collector_ui_sdk_mcp_and_cli_parity(h, tmp_path, monkeypatch):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v35-sdk-cursor-secret-over-32-bytes-long", profile="local"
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

        # 1) Test standalone telemetry_collector pushing live to the server
        monkeypatch.setattr(
            tc_mod,
            "poll_in_cluster_k8s_nodes",
            lambda **kw: {
                "in_cluster": True,
                "ok": True,
                "nodes": [
                    {
                        "node": "collector-node-01",
                        "ready": True,
                        "gpus": [
                            {
                                "gpu_index": 0,
                                "gpu_sku": "NVIDIA-H100-80GB",
                                "temp_c": 44.0,
                                "power_w": 90.0,
                                "sm_util_pct": 0.5,
                                "allocated": True,
                                "pod_name": "collector-zombie",
                                "idle_minutes": 80.0,
                            }
                        ],
                    }
                ],
            },
        )
        pushed = tc_mod.collect_and_push_once(
            api_url=base_url, api_key=h.operator, verify_tls=False
        )
        assert pushed["pushed"] is True
        assert pushed["overview"]["total_gpus"] == 1

        # 2) Python SDK + /version + /ui v3.5 controls + MCP (4 new tools)
        with GpuCloud(url=base_url, api_key=h.operator) as sdk:
            ver = sdk.version()
            assert ver["version"].startswith(("3.", "4."))
            for feat in (
                "live_telemetry_collector_sse_and_idle_gpu_auto_reaper",
                "team_monthly_hard_budget_caps_and_daily_ops_digest",
                "slurm_sbatch_one_click_migration_and_env_recipes",
                "model_and_prompt_ab_eval_harness_canary_gate",
            ):
                assert feat in ver["features"]

            reap = sdk.reap_idle_gpus(dry_run=True, force=True)
            assert reap["reaped_count"] == 1
            dig = sdk.daily_cluster_digest()
            assert dig["idle_waste_summary"]["idle_gpu_count"] == 1

            mcp = GpuCloudMcpServer(sdk)
            for tool_name, tool_args in (
                ("gpu_reap_idle_gpus", {"dry_run": True, "force": True}),
                (
                    "gpu_migrate_slurm",
                    {"script_text": "#!/bin/bash\n#SBATCH --gres=gpu:2\npython train.py"},
                ),
                (
                    "gpu_create_environment",
                    {
                        "name": "mcp-env",
                        "base_image": "pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime",
                    },
                ),
                (
                    "gpu_run_model_eval",
                    {
                        "name": "mcp-eval",
                        "candidates": [{"name": "a", "model": "llama-3-8b"}],
                        "cases": [{"id": "1", "prompt": "hi", "expected": "hi"}],
                    },
                ),
            ):
                resp = mcp.handle_request(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": tool_name, "arguments": tool_args},
                    }
                )
                assert resp is not None and resp["result"]["isError"] is False, (tool_name, resp)

        # 3) CLI gpuctl import-slurm, env, evals, budgets, monitor reap-idle/digest
        slurm_file = tmp_path / "train.sbatch"
        slurm_file.write_text("#!/bin/bash\n#SBATCH --gres=gpu:h100:2\npython run.py\n")
        runner = CliRunner()
        r_sl = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "import-slurm", str(slurm_file)]
        )
        assert r_sl.exit_code == 0 and '"total_gpus": 2' in r_sl.output
        r_env = runner.invoke(cli_app, ["--url", base_url, "--api-key", h.operator, "env", "list"])
        assert r_env.exit_code == 0 and '"mcp-env"' in r_env.output
        r_ev = runner.invoke(cli_app, ["--url", base_url, "--api-key", h.operator, "evals", "list"])
        assert r_ev.exit_code == 0 and '"mcp-eval"' in r_ev.output
        r_bd = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "budgets",
                "set-cap",
                "--team-id",
                "cli-team",
                "--monthly-limit",
                "50000",
            ],
        )
        assert r_bd.exit_code == 0 and '"cli-team"' in r_bd.output
        r_dg = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "monitor", "digest"]
        )
        assert r_dg.exit_code == 0 and "Daily GPU Cluster Ops Digest" in r_dg.output

        # Verify /ui v3.5 controls
        ui = TestClient(app).get("/ui")
        assert ui.status_code == 200
        assert "v35OpsMigration" in ui.text and "nocLiveToggleBtn" in ui.text
    finally:
        server.should_exit = True
        thread.join(timeout=5)
