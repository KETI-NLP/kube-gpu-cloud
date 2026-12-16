"""v4.32.0 Tests: OpenRouter-Style Fancy UI, Interactive SVG Charts & Self-Service User Usage / Unified Log Center."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v432_user_usage_analytics_activity_log_pod_logs_mcp_and_ui(h) -> None:
    """E2E verification of /api/v1/my/usage-summary, /api/v1/my/activity-log (JSON+CSV), /pod-logs RBAC, MCP & UI."""
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "test-secret-v432-openrouter-ui-32chars!", profile="local"
    )
    client = TestClient(app)

    assert client.get("/version").json()["version"] == "4.36.0"
    ui_html = client.get("/ui").text
    for marker in (
        "page-activity",
        "actMainChartSvg",
        "actDonutSvg",
        "actTermBody",
        "notifBellBtn",
        "--grad-accent",
    ):
        assert marker in ui_html, f"Missing v4.32.0 UI marker: {marker}"

    # Bootstrap admin & create 2 researchers (alice & bob)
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
            "name": "Researcher Usage Cap",
            "max_gpus_per_job": 4,
            "max_concurrent_gpus": 4,
            "max_persistent_storage_gib": 200,
            "max_team_persistent_storage_gib": 500,
            "max_ephemeral_storage_gib": 100,
            "monthly_budget_microcredits": 250000,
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
                "team_id": "nlp-core",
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

    # Alice creates a 50 GiB PVC, submits a 2-GPU job and a CPU-only job
    r_v = client.post(
        "/api/v1/volumes",
        headers=alice_hdr,
        json={"name": "alice-ds", "tier": "pvc_managed", "team_id": "nlp-core", "size_gib": 50},
    )
    assert r_v.status_code == 201, r_v.text

    r_j1 = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "alice-llm-train",
            "team_id": "nlp-core",
            "gpus": 2,
            "cpus": 8,
            "memory_gib": 32,
            "storage_gib": 40,
            "estimated_minutes": 120,
        },
    )
    assert r_j1.status_code in (200, 201), r_j1.text
    alice_job_id = r_j1.json()["id"]
    # Complete job so GPU/CPU/RAM hours accumulate cleanly
    r_c = client.post(
        f"/api/v1/scheduler/jobs/{alice_job_id}/complete",
        headers=admin_hdr,
        json={"actual_minutes": 60},
    )
    assert r_c.status_code == 200, r_c.text

    r_j2 = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "alice-cpu-etl",
            "team_id": "nlp-core",
            "gpus": 0,
            "cpus": 4,
            "memory_gib": 16,
            "estimated_minutes": 30,
        },
    )
    assert r_j2.status_code in (200, 201), r_j2.text

    # Bob submits his own job
    r_bj = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={"name": "bob-eval", "team_id": "nlp-core", "gpus": 1, "cpus": 4, "memory_gib": 16},
    )
    assert r_bj.status_code in (200, 201), r_bj.text

    # 1) Alice calls /api/v1/my/usage-summary (even if requesting scope=all, non-admin is clamped to scope=me!)
    r_sum = client.get("/api/v1/my/usage-summary?days=14&scope=all", headers=alice_hdr)
    assert r_sum.status_code == 200, r_sum.text
    sdata = r_sum.json()
    assert sdata["scope"] == "me"
    assert sdata["kpis"]["total_jobs"] == 2
    assert sdata["kpis"]["cpu_only_jobs"] == 1
    assert sdata["kpis"]["persistent_storage_gib"] == 50
    assert sdata["kpis"]["ephemeral_storage_gib_requested"] == 40.0
    assert sdata["kpis"]["gpu_hours"] > 0
    assert sdata["kpis"]["cpu_core_hours"] > 0
    assert sdata["kpis"]["ram_gib_hours"] > 0
    assert len(sdata["daily_series"]) == 14
    assert sdata["guardrail"]["max_persistent_storage_gib"] == 200

    # Admin CAN query scope=all and sees all 3 jobs across alice & bob!
    r_adm_sum = client.get("/api/v1/my/usage-summary?days=7&scope=all", headers=admin_hdr)
    assert r_adm_sum.status_code == 200
    assert r_adm_sum.json()["scope"] == "all"
    assert r_adm_sum.json()["kpis"]["total_jobs"] == 3

    # 2) Activity log JSON + search + CSV export
    r_act = client.get("/api/v1/my/activity-log?scope=me&q=alice-llm", headers=alice_hdr)
    assert r_act.status_code == 200
    assert r_act.json()["count"] == 1
    assert r_act.json()["items"][0]["title"] == "alice-llm-train"

    r_csv = client.get("/api/v1/my/activity-log?scope=me&fmt=csv", headers=alice_hdr)
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers.get("content-type", "")
    assert "alice-llm-train" in r_csv.text

    # 3) 1-Click Job Pod Logs RBAC: Alice succeeds on her job, Bob gets 403 Forbidden!
    r_log_ok = client.get(f"/api/v1/my/jobs/{alice_job_id}/pod-logs", headers=alice_hdr)
    assert r_log_ok.status_code == 200
    assert alice_job_id in r_log_ok.json()["logs"]

    r_log_deny = client.get(f"/api/v1/my/jobs/{alice_job_id}/pod-logs", headers=bob_hdr)
    assert r_log_deny.status_code == 403

    # 4) MCP tool gpu_my_usage_summary
    r_mcp = client.post(
        "/mcp",
        headers=alice_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "gpu_my_usage_summary", "arguments": {"days": 7, "scope": "me"}},
        },
    )
    assert r_mcp.status_code == 200
    mcp_res = json.loads(r_mcp.json()["result"]["content"][0]["text"])
    assert mcp_res["kpis"]["total_jobs"] == 2
    assert mcp_res["kpis"]["persistent_storage_gib"] == 50
