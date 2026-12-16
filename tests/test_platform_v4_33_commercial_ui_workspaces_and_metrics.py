"""v4.33.0 Tests: Commercial Linear/Vercel/OpenRouter UI Overhaul, Live GPU Workspaces, Loss Curve Tracker & Cost Preview."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v433_live_workspaces_training_metrics_cost_preview_mcp_and_ui(h) -> None:
    """E2E verification of v4.33.0 Live Workspaces (DRA v1 + PVC + RBAC), Training Loss Tracker, Cost Preview & UI."""
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "test-secret-v433-commercial-ui-32chars!", profile="local"
    )
    client = TestClient(app)

    assert client.get("/version").json()["version"] == "4.36.0"
    ui_html = client.get("/ui").text
    for marker in (
        "--btn-primary-bg",
        "liveWorkspacesPanel",
        "wsPresetCards",
        "actLossChartSvg",
        "schedCostPreview",
        "status-pill",
        'class="ico"',
    ):
        assert marker in ui_html, f"Missing v4.33.0 commercial UI marker: {marker}"

    # Verify left sidebar uses crisp SVG icons (no old colorful OS emojis in #leftNav)
    nav_start = ui_html.index('<nav id="leftNav">')
    nav_end = ui_html.index("</nav>", nav_start)
    nav_block = ui_html[nav_start:nav_end]
    for emoji in (
        "📊",
        "✨",
        "🔌",
        "📈",
        "🕸️",
        "🧩",
        "🚨",
        "⚡",
        "🚀",
        "💻",
        "🤖",
        "🗓️",
        "💳",
        "☸️",
        "👥",
        "🛡️",
    ):
        assert emoji not in nav_block, f"Legacy emoji {emoji} still in #leftNav"

    # Bootstrap admin & create 2 researchers (alice & bob) with a tight guardrail
    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

    r_gr = client.post(
        "/api/v1/guardrails/profiles",
        headers=admin_hdr,
        json={
            "name": "Tight Workspace Cap",
            "max_gpus_per_job": 2,
            "max_concurrent_gpus": 2,
            "monthly_budget_microcredits": 10000,
        },
    )
    assert r_gr.status_code in (200, 201), r_gr.text
    gr_id = r_gr.json()["id"]

    def _mk_user(uname: str) -> dict[str, str]:
        ru = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": uname,
                "password": "UserPassword123!",
                "display_name": uname.title(),
                "role": "Researcher",
                "team_id": "ml-lab",
                "guardrail_id": gr_id,
            },
        )
        assert ru.status_code in (200, 201), ru.text
        rl = client.post(
            "/api/v1/auth/login", json={"username": uname, "password": "UserPassword123!"}
        )
        assert rl.status_code == 200, rl.text
        return {"Authorization": f"Bearer {rl.json()['access_token']}"}

    alice_hdr = _mk_user("alice")
    bob_hdr = _mk_user("bob")

    # 1. Create a managed PVC volume for Alice and launch a DRA v1 JupyterLab workspace (dry_run=True)
    r_vol = client.post(
        "/api/v1/volumes",
        headers=alice_hdr,
        json={
            "name": "alice-nb-data",
            "size_gib": 50,
            "tier": "pvc_managed",
            "storage_class": "longhorn",
        },
    )
    assert r_vol.status_code in (200, 201), r_vol.text

    # Guardrail blocks >2 GPUs
    r_ws_deny = client.post(
        "/api/v1/workspaces/live",
        headers=alice_hdr,
        json={"name": "too-big-nb", "ide": "jupyterlab", "gpus": 4, "dry_run": True},
    )
    assert r_ws_deny.status_code == 403, r_ws_deny.text

    # Valid DRA v1 workspace with PVC mount
    r_ws = client.post(
        "/api/v1/workspaces/live",
        headers=alice_hdr,
        json={
            "name": "alice-jupyter-dra",
            "ide": "jupyterlab",
            "gpus": 1,
            "cpus": 4,
            "memory_gib": 16,
            "volume_name": "alice-nb-data",
            "gpu_allocation_mode": "dra",
            "dry_run": True,
        },
    )
    assert r_ws.status_code == 201, r_ws.text
    ws = r_ws.json()
    assert ws["status"] == "ManifestReady"
    assert ws["gpu_allocation_mode"] == "dra"
    assert ws["pvc_name"] == "gp-vol-alice-nb-data"
    assert ws["manifests"]["dra_claim_template"]["kind"] == "ResourceClaimTemplate"
    assert (
        ws["manifests"]["deployment"]["spec"]["template"]["spec"]["resourceClaims"][0]["name"]
        == "gpu"
    )
    assert (
        ws["manifests"]["deployment"]["spec"]["template"]["spec"]["volumes"][0][
            "persistentVolumeClaim"
        ]["claimName"]
        == "gp-vol-alice-nb-data"
    )
    assert "kubectl -n default port-forward" in ws["kubectl_port_forward"]

    # List workspaces
    r_ws_list = client.get("/api/v1/workspaces/live", headers=alice_hdr)
    assert r_ws_list.status_code == 200
    assert any(x["id"] == ws["id"] for x in r_ws_list.json()["items"])

    # RBAC: Bob cannot delete Alice's workspace (403); Alice can (200)
    r_del_bob = client.delete(f"/api/v1/workspaces/live/{ws['id']}", headers=bob_hdr)
    assert r_del_bob.status_code == 403, r_del_bob.text
    r_del_alice = client.delete(f"/api/v1/workspaces/live/{ws['id']}", headers=alice_hdr)
    assert r_del_alice.status_code == 200 and r_del_alice.json()["deleted"] is True

    # 2. Built-In Air-Gapped Training Metrics & Loss Curve Tracker (structured + regex + JSONL + NaN/Spike alerts)
    r_job = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "qwen-sft-loss",
            "gpus": 1,
            "gpu_sku": "NVIDIA-H100-80GB",
            "estimated_minutes": 30,
        },
    )
    assert r_job.status_code in (200, 201), r_job.text
    job_id = r_job.json()["id"]

    log_blob = "\n".join(
        [
            "2026-12-16 INFO step=10 loss=2.50 eval_loss=2.62 lr=2e-4",
            '{"step": 20, "train_loss": 1.80, "val_loss": 1.95, "learning_rate": 0.00018}',
            "step=30 loss=1.10 eval_loss=1.25",
            "step=40 loss=4.90",  # >3x spike!
            "step=50 loss=nan",  # NaN divergence!
        ]
    )
    r_m_post = client.post(
        f"/api/v1/scheduler/jobs/{job_id}/metrics",
        headers=alice_hdr,
        json={"log_text": log_blob},
    )
    assert r_m_post.status_code == 201, r_m_post.text
    m_res = r_m_post.json()
    assert m_res["summary"]["points_count"] == 5
    assert m_res["summary"]["min_loss"] == 1.1
    assert m_res["summary"]["diverged"] is True
    codes = {a["code"] for a in m_res["summary"]["alerts"]}
    assert "LossSpike" in codes and "LossNaNOrInf" in codes

    r_m_get = client.get(f"/api/v1/scheduler/jobs/{job_id}/metrics", headers=alice_hdr)
    assert r_m_get.status_code == 200
    assert len(r_m_get.json()["points"]) == 5

    # 3. Pre-Submit Job Cost & Wait-Time Estimator (normal vs preemptible vs emergency + budget overflow)
    r_est_norm = client.get(
        "/api/v1/scheduler/estimate-cost?gpus=2&gpu_sku=NVIDIA-H100-80GB&estimated_minutes=60&priority_tier=normal",
        headers=alice_hdr,
    )
    assert r_est_norm.status_code == 200
    est_norm = r_est_norm.json()
    assert est_norm["estimated_microcredits"] > 0
    assert est_norm["monthly_budget_microcredits"] == 10000
    assert est_norm["would_exceed_budget"] is False

    r_est_spot = client.get(
        "/api/v1/scheduler/estimate-cost?gpus=2&gpu_sku=NVIDIA-H100-80GB&estimated_minutes=60&priority_tier=preemptible",
        headers=alice_hdr,
    )
    assert r_est_spot.json()["gpu_microcredits"] < est_norm["gpu_microcredits"]

    r_est_over = client.get(
        "/api/v1/scheduler/estimate-cost?gpus=4&gpu_sku=NVIDIA-H100-80GB&estimated_minutes=120&priority_tier=emergency",
        headers=alice_hdr,
    )
    assert r_est_over.json()["would_exceed_budget"] is True

    # 4. MCP Streamable HTTP tools (`gpu_launch_workspace`, `gpu_job_training_metrics`, `gpu_estimate_job_cost`)
    r_mcp_est = client.post(
        "/mcp",
        headers=alice_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "gpu_estimate_job_cost",
                "arguments": {
                    "gpus": 1,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "estimated_minutes": 60,
                    "priority_tier": "normal",
                },
            },
        },
    )
    assert r_mcp_est.status_code == 200
    mcp_est = json.loads(r_mcp_est.json()["result"]["content"][0]["text"])
    assert mcp_est["estimated_microcredits"] >= 3100

    r_mcp_ws = client.post(
        "/mcp",
        headers=alice_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "gpu_launch_workspace",
                "arguments": {"name": "mcp-vscode", "preset": "vscode", "gpus": 1, "dry_run": True},
            },
        },
    )
    assert r_mcp_ws.status_code == 200
    mcp_ws = json.loads(r_mcp_ws.json()["result"]["content"][0]["text"])
    assert mcp_ws["ide"] == "vscode" and mcp_ws["status"] == "ManifestReady"

    r_mcp_m = client.post(
        "/mcp",
        headers=alice_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "gpu_job_training_metrics",
                "arguments": {"job_id": job_id},
            },
        },
    )
    assert r_mcp_m.status_code == 200
    mcp_m = json.loads(r_mcp_m.json()["result"]["content"][0]["text"])
    assert mcp_m["summary"]["diverged"] is True

    # 5. Team Concurrent GPU Quota enforcement across multiple team members (alice + bob in ml-lab)
    # Also verify Admin-only UI markers & current-language indicator (EN -> EN, KO -> 한국어)
    assert (
        'ADMIN_ONLY_PAGES = new Set(["clusters", "users", "iam", "noc", "services", "finops"])'
        in ui_html
    )
    assert "teamMaxConcurrentGpusInput" in ui_html
    assert 'langBtn: "EN"' in ui_html and 'langBtn: "한국어"' in ui_html

    r_team = client.post(
        "/api/v1/teams/governance",
        headers=admin_hdr,
        json={
            "team_id": "ml-lab",
            "display_name": "ML Research Lab",
            "monthly_budget_microcredits": 500000,
            "max_concurrent_gpus": 2,
            "exceed_action": "block",
            "default_guardrail_id": gr_id,
        },
    )
    assert r_team.status_code == 201, r_team.text
    assert r_team.json()["max_concurrent_gpus"] == 2

    # Alice already has 1 active queued/running job (`qwen-sft-loss`, 1 GPU) -> team has 1/2 active GPUs.
    # Bob requesting 2 GPUs must be blocked with 403 TeamQuotaExceeded (1 + 2 > 2)!
    r_bob_deny = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={
            "name": "bob-2gpu-over-team-cap",
            "gpus": 2,
            "gpu_sku": "NVIDIA-H100-80GB",
            "estimated_minutes": 30,
        },
    )
    assert r_bob_deny.status_code == 403, r_bob_deny.text
    err_body = r_bob_deny.json()["error"]
    assert err_body["code"] == "TeamQuotaExceeded"
    assert err_body["rule"] == "team_max_concurrent_gpus"
    assert err_body["active_gpus"] == 1 and err_body["limit_gpus"] == 2

    # Bob requesting 1 GPU fits within the team quota (1 + 1 <= 2) -> allowed!
    r_bob_ok = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={
            "name": "bob-1gpu-within-cap",
            "gpus": 1,
            "gpu_sku": "NVIDIA-H100-80GB",
            "estimated_minutes": 30,
        },
    )
    assert r_bob_ok.status_code in (200, 201), r_bob_ok.text

    # Verify team governance list and /api/v1/my/usage-summary both reflect live team_active_gpus == 2 / 2
    r_teams = client.get("/api/v1/teams/governance", headers=admin_hdr)
    assert r_teams.status_code == 200
    ml_team = next(t for t in r_teams.json()["items"] if t["team_id"] == "ml-lab")
    assert ml_team["max_concurrent_gpus"] == 2 and ml_team["active_gpus"] == 2

    r_sum = client.get("/api/v1/my/usage-summary?days=7&scope=me", headers=alice_hdr)
    assert r_sum.status_code == 200
    tq = r_sum.json()["team_quota"]
    assert tq["team_id"] == "ml-lab"
    assert tq["team_max_concurrent_gpus"] == 2
    assert tq["team_active_gpus"] == 2
