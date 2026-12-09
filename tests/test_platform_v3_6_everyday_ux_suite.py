"""End-to-end tests for v3.6.0 Everyday UX & Zero-Friction Developer Suite:
1) Upgraded /ui with Role-Based 5-Tab Bar (`roleTabBar`), `Ctrl+K` Command Palette (`cmdPaletteOverlay`),
   KO/EN Language Toggle (`langToggleBtn`), and `#v36EverydayUx` panel (plus headless `404` preservation),
2) Air-Gapped Natural-Language Copilot (KO/EN intent routing: zombie GPUs, 3D parallelism, cost estimate, budgets, OOM, checkpoints),
3) Smart Submit Advisor (Fastest Now vs Off-Peak 30% vs Spot Backfill 40% + Live Team Budget Check),
4) Workspace 1-Click Zero-SSH IDE Connect Profile (VS Code Remote, Cursor, .devcontainer.json, kubectl port-forward),
5) Checkpoint Catalog, Retention Prune (`keep_last` + `keep_best`, `freed_gib`), 1-Click Resume & Model Promotion + Cross-Tenant Isolation,
6) 1-Click Team Onboarding Bootstrapper (Org/Team + IAM + Budget Cap + RWX Volume + Scoped API Key + Alerts + Welcome Kit),
7) Python SDK, 5 MCP Tools & CLI (`gpuctl ask`, `estimate`, `connect`, `init-team`, `checkpoints`) parity."""

from __future__ import annotations

import socket
import threading
from uuid import uuid4

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner


def test_copilot_smart_advisor_ide_connect_and_ui_v36(h, monkeypatch):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v36-ux-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Seed cluster telemetry & tight team budget cap
    client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=op_hdr,
        json={
            "nodes": [
                {
                    "node": "gpu-h100-01",
                    "ready": True,
                    "gpus": [
                        {
                            "gpu_index": 0,
                            "gpu_sku": "NVIDIA-H100-80GB",
                            "sm_util_pct": 0.5,
                            "allocated": True,
                            "pod_name": "zombie-nb",
                            "idle_minutes": 45.0,
                        }
                    ],
                }
            ]
        },
    )
    client.put(
        "/api/v1/budgets/team-caps",
        headers=op_hdr,
        json={
            "team_id": "tight-team",
            "monthly_limit_microcredits": 20_000,
            "action_on_exceed": "block",
        },
    )

    # 2) Smart Submit Advisor (normal vs tight team budget -> recommends spot_backfill!)
    plan_tight = client.post(
        "/api/v1/advisor/submit-plan",
        headers=op_hdr,
        json={
            "gpu_sku": "NVIDIA-H100-80GB",
            "gpus": 4,
            "duration_hours": 6.0,
            "team_id": "tight-team",
        },
    )
    assert plan_tight.status_code == 200
    pt = plan_tight.json()
    assert pt["recommended_option"] == "spot_backfill"
    assert len(pt["options"]) == 3
    assert pt["options"][1]["savings_pct"] == 30
    assert pt["options"][2]["savings_pct"] == 40

    # 3) Air-Gapped KO/EN Natural-Language Copilot across 5 intents
    c_zombie = client.post(
        "/api/v1/copilot/query", headers=op_hdr, json={"query": "좀비 GPU 찾아줘"}
    ).json()
    assert c_zombie["intent"] == "idle_gpu_radar"
    assert c_zombie["data"]["idle_gpu_count"] == 1

    c_3d = client.post(
        "/api/v1/copilot/query", headers=op_hdr, json={"query": "70B 모델 3D 병렬화 추천해줘"}
    ).json()
    assert c_3d["intent"] == "training_3d_parallelism"
    assert c_3d["data"]["tp"] >= 1

    c_cost = client.post(
        "/api/v1/copilot/query", headers=op_hdr, json={"query": "H100 4장 8시간 비용 얼마야?"}
    ).json()
    assert c_cost["intent"] == "smart_submit_advisor"
    assert c_cost["data"]["gpus"] == 4 and c_cost["data"]["duration_hours"] == 8.0

    c_oom = client.post(
        "/api/v1/copilot/query",
        headers=op_hdr,
        json={"query": "CUDA out of memory failure diagnose"},
    ).json()
    assert c_oom["intent"] == "diagnose_failure"

    c_bd = client.post(
        "/api/v1/copilot/query", headers=op_hdr, json={"query": "팀 예산 상태 보여줘"}
    ).json()
    assert c_bd["intent"] == "team_budgets"
    assert len(c_bd["data"]["items"]) >= 1

    # 4) Workspace 1-Click Zero-SSH IDE Connect Profile
    prof = client.post(
        "/api/v1/workspaces/ws-research-01/connect-profile",
        headers=op_hdr,
        json={"ide": "vscode", "local_port": 9999, "namespace": "ml-lab"},
    )
    assert prof.status_code == 200
    pb = prof.json()
    assert pb["zero_ssh_compliant"] is True
    assert "vscode://vscode-remote/" in pb["vscode_remote_uri"]
    assert "kubectl -n ml-lab port-forward" in pb["port_forward_command"]
    assert pb["devcontainer_json"]["workspaceFolder"] == "/workspace"

    # 5) Upgraded /ui has roleTabBar, cmdPaletteOverlay, langToggleBtn, v36EverydayUx; headless returns 404
    ui = client.get("/ui")
    assert ui.status_code == 200
    for marker in ("roleTabBar", "cmdPaletteOverlay", "langToggleBtn", "v36EverydayUx"):
        assert marker in ui.text

    monkeypatch.setenv("GPU_PLATFORM_UI_ENABLED", "false")
    headless_app = create_app(
        h.service, h.db.run, "v36-hl-cursor-secret-over-32-bytes-long", profile="local"
    )
    assert TestClient(headless_app).get("/ui").status_code == 404


def test_checkpoints_lifecycle_team_bootstrap_and_cross_tenant_isolation(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v36-ckpt-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    tenant_a = str(uuid4())
    tenant_b = str(uuid4())
    _, key_a = app.state.api_key_store.create(
        tenant_id=tenant_a, owner_id="alice", name="v36-a", scopes=["*"]
    )
    _, key_b = app.state.api_key_store.create(
        tenant_id=tenant_b, owner_id="mallory", name="v36-b", scopes=["*"]
    )
    hdr_a = {"Authorization": f"Bearer {key_a}"}
    hdr_b = {"Authorization": f"Bearer {key_b}"}

    # 1) Register 4 checkpoints: step 2000 has BEST val_loss=0.82, steps 3000 & 4000 are latest
    ids = []
    for step, loss, gib in (
        (1000, 1.45, 25.0),
        (2000, 0.82, 25.0),
        (3000, 0.95, 25.0),
        (4000, 0.91, 25.0),
    ):
        r = client.post(
            "/api/v1/checkpoints/catalog",
            headers=hdr_a,
            json={
                "workload_name": "qwen-sft",
                "step": step,
                "val_loss": loss,
                "size_gib": gib,
                "storage_uri": f"s3://ckpts/qwen-sft/step-{step}",
            },
        )
        assert r.status_code == 201
        ids.append(r.json()["id"])

    listed = client.get("/api/v1/checkpoints/catalog?workload_name=qwen-sft", headers=hdr_a).json()[
        "items"
    ]
    assert len(listed) == 4
    best_items = [c for c in listed if c["is_best"]]
    assert len(best_items) == 1 and best_items[0]["step"] == 2000
    best_id = best_items[0]["id"]

    # Prune: keep_last=2 (4000, 3000) + keep_best=1 (2000) -> prunes step 1000 (frees 25.0 GiB)!
    pruned = client.post(
        "/api/v1/checkpoints/catalog/prune",
        headers=hdr_a,
        json={"workload_name": "qwen-sft", "keep_last": 2, "keep_best": 1, "dry_run": False},
    ).json()
    assert pruned["pruned_count"] == 1
    assert pruned["kept_count"] == 3
    assert pruned["freed_gib"] == 25.0

    # 1-Click Resume + 1-Click Model Promotion
    resumed = client.post(
        f"/api/v1/checkpoints/catalog/{best_id}/resume",
        headers=hdr_a,
        json={"gpus": 4, "auto_submit": True},
    )
    assert resumed.status_code == 200
    assert "--resume_from_checkpoint" in resumed.json()["resume_command"]
    assert "submitted_run" in resumed.json()

    promoted = client.post(
        f"/api/v1/checkpoints/catalog/{best_id}/promote-model",
        headers=hdr_a,
        json={"model_name": "qwen-sft-best", "version": "v1.0"},
    )
    assert promoted.status_code == 201
    assert promoted.json()["promoted"] is True
    assert promoted.json()["artifact"]["artifact_id"]

    # Cross-Tenant Isolation on Checkpoints
    assert client.get("/api/v1/checkpoints/catalog", headers=hdr_b).json()["items"] == []
    assert (
        client.post(
            f"/api/v1/checkpoints/catalog/{best_id}/resume", headers=hdr_b, json={}
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/checkpoints/catalog/{best_id}/promote-model", headers=hdr_b, json={}
        ).status_code
        == 404
    )

    # 2) 1-Click Team Onboarding Bootstrapper (6 resources in 1 call!)
    boot = client.post(
        "/api/v1/onboarding/bootstrap-team",
        headers=hdr_a,
        json={
            "team_name": "vision-lab",
            "preset_role": "researcher",
            "monthly_budget_microcredits": 400_000,
            "volume_size_gib": 300,
            "gpu_quota": 8,
            "notification_channel": "slack",
            "notification_target": "https://hooks.slack.test/vision",
        },
    )
    assert boot.status_code == 201, boot.text
    bb = boot.json()
    assert bb["bootstrapped"] is True
    for k in ("org", "team", "iam_binding", "budget_cap", "volume", "api_key", "notification"):
        assert k in bb["provisioned"], f"Missing provisioned resource: {k}"
    assert bb["provisioned"]["api_key"]["api_key"].startswith("gp_sk_")
    assert "Welcome to Kube GPU Cloud" in bb["welcome_kit_md"]

    # Issued team starter API key works immediately!
    team_hdr = {"Authorization": f"Bearer {bb['provisioned']['api_key']['api_key']}"}
    assert (
        client.post(
            "/api/v1/copilot/query", headers=team_hdr, json={"query": "클러스터 상태"}
        ).status_code
        == 200
    )

    # 3) Prometheus v3.6 counters
    metrics = client.get("/metrics").text
    assert "gpu_platform_copilot_queries_total 1" in metrics
    assert "gpu_platform_teams_bootstrapped_total 1" in metrics
    assert "gpu_platform_checkpoints_pruned_total 1" in metrics


def test_v3_6_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v36-sdk-cursor-secret-over-32-bytes-long", profile="local"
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
                "ui_v36_role_tabs_ctrlk_palette_and_ko_en_i18n",
                "air_gapped_natural_language_copilot_ko_en",
                "smart_submit_cost_carbon_advisor",
                "workspace_zero_ssh_ide_connect_profiles",
                "checkpoint_catalog_retention_resume_and_team_bootstrap",
            ):
                assert feat in ver["features"]

            # 5 new MCP tools
            mcp = GpuCloudMcpServer(sdk)
            for tn, ta in (
                ("gpu_ask_copilot", {"query": "H100 4장 6시간 비용"}),
                ("gpu_smart_submit_advisor", {"gpus": 4, "duration_hours": 6.0}),
                ("gpu_workspace_connect_profile", {"workspace_id": "ws-mcp-1", "ide": "cursor"}),
                ("gpu_checkpoint_catalog", {}),
                (
                    "gpu_bootstrap_team",
                    {"team_name": "mcp-lab", "monthly_budget_microcredits": 100_000},
                ),
            ):
                resp = mcp.handle_request(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": tn, "arguments": ta},
                    }
                )
                assert resp is not None and resp["result"]["isError"] is False, (tn, resp)

        # CLI parity: ask, estimate, connect, init-team, checkpoints
        runner = CliRunner()
        r_ask = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "ask", "클러스터 상태"]
        )
        assert r_ask.exit_code == 0 and '"intent": "cluster_overview"' in r_ask.output

        r_est = runner.invoke(
            cli_app,
            ["--url", base_url, "--api-key", h.operator, "estimate", "--gpus", "2", "--hours", "4"],
        )
        assert r_est.exit_code == 0 and '"recommended_option"' in r_est.output

        r_con = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "connect", "ws-cli-1"]
        )
        assert r_con.exit_code == 0 and "vscode://vscode-remote/" in r_con.output

        r_init = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "init-team",
                "--name",
                "cli-team-lab",
                "--budget",
                "150000",
            ],
        )
        assert r_init.exit_code == 0 and '"bootstrapped": true' in r_init.output

        r_ck = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "checkpoints", "list"]
        )
        assert r_ck.exit_code == 0 and '"items":' in r_ck.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
