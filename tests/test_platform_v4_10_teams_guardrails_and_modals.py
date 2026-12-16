"""End-to-end tests for v4.10.0 3-Layer Governance (Teams + OpenRouter-Style Guardrails + Modal User Hub).

Verifies:
1) Built-in 3 OpenRouter-style Guardrail presets auto-seed and custom Guardrail CRUD works.
2) Team Governance CRUD (`/api/v1/teams/governance`) links monthly budget caps & default guardrails.
3) Real-time enforcement for a Researcher user (and their personal MCP API key):
   - Scheduler blocks > max_gpus_per_job, disallowed GPU SKU, and urgent priority with `403 GuardrailViolation`
   - Smart GPU Allocator blocks > max_gpus_per_job with `403 GuardrailViolation`
   - Remote HTTP `POST /mcp` blocks `blocked_mcp_tools` (`gpu_k8s_apply_manifest`) with `isError: true` + `GuardrailViolation`
   - Allowed requests within guardrail succeed cleanly!
4) `/ui` serves all v4.10.0 modal & 3-tab hub markers (`utgTabs`, `createUserModal`, `editUserModal`,
   `teamModal`, `guardrailModal`, `teamsGovBody`, `guardrailsCardsGrid`, `openCreateUserModalBtn`).
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v410_teams_guardrails_live_enforcement_and_modal_ui(h):
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v410-guardrail-hub-secret-32byte", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    # 1) Admin bootstrap
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v410", "password": "AdminPassword123!"},
    )
    assert boot.status_code == 201
    admin_hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    # 2) Built-in 3 Guardrail presets auto-seeded + create custom strict guardrail
    presets = client.get("/api/v1/guardrails/profiles", headers=admin_hdr).json()["items"]
    assert len(presets) >= 3
    assert any(p["id"] == "gr-standard-researcher" for p in presets)

    custom_gr = client.post(
        "/api/v1/guardrails/profiles",
        headers=admin_hdr,
        json={
            "name": "Intern TITAN Only",
            "badge": "🟡 Strict",
            "max_gpus_per_job": 1,
            "max_concurrent_gpus": 1,
            "max_duration_hours": 4,
            "monthly_budget_microcredits": 25000,
            "allowed_skus": ["NVIDIA-TITAN-RTX"],
            "blocked_mcp_tools": ["gpu_k8s_apply_manifest", "gpu_reap_idle_gpus"],
            "allow_urgent_expedite": False,
        },
    )
    assert custom_gr.status_code == 201
    gr_id = custom_gr.json()["id"]

    # 3) Create Team with monthly budget & default guardrail
    team_r = client.post(
        "/api/v1/teams/governance",
        headers=admin_hdr,
        json={
            "team_id": "intern-lab",
            "display_name": "Intern Evaluation Lab",
            "monthly_budget_microcredits": 50000,
            "exceed_action": "block",
            "default_guardrail_id": gr_id,
        },
    )
    assert team_r.status_code == 201

    # 4) Admin creates Researcher inheriting team's guardrail
    u = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "intern_kim",
            "display_name": "Intern Kim",
            "password": "InternPassword123!",
            "role": "Researcher",
            "team_id": "intern-lab",
        },
    )
    assert u.status_code == 201

    # 5) Researcher logs in, inspects effective guardrail, and mints personal MCP key
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "intern_kim", "password": "InternPassword123!"},
    )
    assert login.status_code == 200
    kim_hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}

    eff = client.get("/api/v1/guardrails/effective", headers=kim_hdr).json()
    assert eff["guardrail_id"] == gr_id
    assert eff["team_id"] == "intern-lab"
    assert eff["team_budget_microcredits"] == 50000

    mcp_key_r = client.post(
        "/api/v1/api-keys",
        headers=kim_hdr,
        json={"name": "kim-cursor-mcp"},
    )
    assert mcp_key_r.status_code == 201
    kim_mcp_hdr = {"Authorization": f"Bearer {mcp_key_r.json()['api_key']}"}

    # 6) Live Guardrail Enforcement on Scheduler, Allocator & Remote HTTP MCP!
    # 6a) Too many GPUs (2 > max_gpus_per_job=1) -> 403 GuardrailViolation
    too_many = client.post(
        "/api/v1/scheduler/jobs",
        headers=kim_mcp_hdr,
        json={"name": "big-job", "gpus": 2, "gpu_sku": "NVIDIA-TITAN-RTX"},
    )
    assert too_many.status_code == 403
    assert too_many.json()["error"]["code"] == "GuardrailViolation"

    # 6b) Disallowed SKU (NVIDIA-H100-80GB not in allowed_skus) -> 403 GuardrailViolation
    bad_sku = client.post(
        "/api/v1/scheduler/jobs",
        headers=kim_mcp_hdr,
        json={"name": "h100-job", "gpus": 1, "gpu_sku": "NVIDIA-H100-80GB"},
    )
    assert bad_sku.status_code == 403
    assert bad_sku.json()["error"]["rule"] == "allowed_skus"

    # 6c) Urgent priority blocked -> 403 GuardrailViolation
    bad_urg = client.post(
        "/api/v1/scheduler/jobs",
        headers=kim_mcp_hdr,
        json={
            "name": "urg-job",
            "gpus": 1,
            "gpu_sku": "NVIDIA-TITAN-RTX",
            "priority_tier": "urgent",
        },
    )
    assert bad_urg.status_code == 403
    assert bad_urg.json()["error"]["rule"] == "allow_urgent_expedite"

    # 6d) Smart Allocator blocks >1 GPU -> 403 GuardrailViolation
    bad_alloc = client.post(
        "/api/v1/allocator/allocate",
        headers=kim_mcp_hdr,
        json={"workload_name": "big-alloc", "required_gpus": 2},
    )
    assert bad_alloc.status_code == 403
    assert bad_alloc.json()["error"]["code"] == "GuardrailViolation"

    # 6e) Remote HTTP POST /mcp blocks blocked_mcp_tools (gpu_k8s_apply_manifest)
    bad_mcp = client.post(
        "/mcp",
        headers=kim_mcp_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {
                "name": "gpu_k8s_apply_manifest",
                "arguments": {"manifest": {"kind": "Pod"}},
            },
        },
    )
    assert bad_mcp.status_code == 200
    assert bad_mcp.json()["result"]["isError"] is True
    assert "GuardrailViolation" in bad_mcp.json()["result"]["content"][0]["text"]

    # 6f) Compliant job (1 GPU, NVIDIA-TITAN-RTX, normal) SUCCEEDS (201) & allowed MCP tool SUCCEEDS!
    ok_job = client.post(
        "/api/v1/scheduler/jobs",
        headers=kim_mcp_hdr,
        json={
            "name": "good-job",
            "gpus": 1,
            "gpu_sku": "NVIDIA-TITAN-RTX",
            "priority_tier": "normal",
        },
    )
    assert ok_job.status_code == 201

    ok_mcp = client.post(
        "/mcp",
        headers=kim_mcp_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {"name": "gpu_list_clusters", "arguments": {}},
        },
    )
    assert ok_mcp.status_code == 200
    assert ok_mcp.json()["result"]["isError"] is False

    # 7) Verify /ui v4.10.0 modal hub markers
    ui = client.get("/ui").text
    for marker in [
        "utgTabs",
        "openCreateUserModalBtn",
        "createUserModal",
        "editUserModal",
        "teamModal",
        "guardrailModal",
        "teamsGovBody",
        "guardrailsCardsGrid",
        "createUserRolePreview",
        "newUserGuardrail",
        "newUserBudget",
    ]:
        assert marker in ui, f"Missing v4.10.0 UI marker: {marker}"
