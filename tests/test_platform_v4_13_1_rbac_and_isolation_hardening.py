"""Regression tests for v4.13.1 Multi-Persona RBAC, Guardrail & Isolation Hardening.

Verifies all 6 security and governance fixes discovered during the live multi-persona gauntlet:
1. TeamLead & ClusterOpsAdmin privilege escalation guard (`403 PrivilegeEscalationDenied`)
   and TeamLead peer-approval (`approvals:manage`) + 4-Eyes `SelfApprovalForbidden`.
2. Cross-user ownership isolation (`403 OwnershipViolation`) on GPU allocations,
   scheduler job cancellation, and workspace stop.
3. Defense-in-depth auth BEFORE body validation on `POST /api/v1/workspaces` (`403`, not `422`).
4. `SmartGpuAllocator` guardrail `allowed_skus` candidate filtering & `403 GuardrailViolation`
   even when `preferred_sku` is omitted.
5. Scheduler automatic cost estimation preventing Team Monthly Hard Budget Cap bypass (`402`).
6. Runtime AWS-style Custom IAM `Explicit Deny` enforcement across live APIs (`403`)
   and `403 Forbidden` (not `401`) on OpenAI Gateway when valid key lacks `inference:only`.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_v4_13_1_rbac_guardrail_ownership_and_iam_hardening(h) -> None:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v4131-rbac-hardening-secret-32bytes", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "root_sec", "password": "AdminPassword123!"},
    )
    assert boot.status_code == 201
    admin_hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    # Ingest a 2-node cluster (GB10 + TITAN-RTX) for allocator SKU & contention tests
    ing = client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=admin_hdr,
        json={
            "nodes": [
                {
                    "node": "node-gb10",
                    "ready": True,
                    "gpus": [
                        {
                            "gpu_index": 0,
                            "gpu_sku": "NVIDIA-GB10",
                            "vram_total_gib": 121.7,
                            "allocated": False,
                            "temp_c": 35.0,
                        }
                    ],
                },
                {
                    "node": "node-titan",
                    "ready": True,
                    "gpus": [
                        {
                            "gpu_index": 0,
                            "gpu_sku": "NVIDIA-TITAN-RTX",
                            "vram_total_gib": 24.0,
                            "allocated": False,
                            "temp_c": 36.0,
                        }
                    ],
                },
            ]
        },
    )
    assert ing.status_code in (200, 201), ing.text

    # Create users across roles
    for uname, role in [
        ("u_viewer", "Viewer"),
        ("u_lead", "TeamLead"),
        ("u_ops", "ClusterOpsAdmin"),
        ("u_res_a", "Researcher"),
        ("u_res_b", "Researcher"),
    ]:
        r = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": uname,
                "password": "UserPassword123!",
                "role": role,
                "team_id": "nlp",
            },
        )
        assert r.status_code == 201, r.text

    hdr_viewer = _login(client, "u_viewer", "UserPassword123!")
    hdr_lead = _login(client, "u_lead", "UserPassword123!")
    hdr_ops = _login(client, "u_ops", "UserPassword123!")
    hdr_res_a = _login(client, "u_res_a", "UserPassword123!")
    hdr_res_b = _login(client, "u_res_b", "UserPassword123!")

    # 1) Privilege escalation defenses on TeamLead & ClusterOpsAdmin
    assert (
        client.post(
            "/api/v1/users",
            headers=hdr_lead,
            json={"username": "esc1", "password": "Password123!", "role": "PlatformSuperAdmin"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/clusters",
            headers=hdr_lead,
            json={"name": "bad-cls", "kubeconfig": "apiVersion: v1"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/users",
            headers=hdr_ops,
            json={"username": "esc2", "password": "Password123!", "role": "PlatformSuperAdmin"},
        ).status_code
        == 403
    )

    # TeamLead 4-Eyes: self-approval blocked, peer approval allowed
    j_lead = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr_lead,
        json={"name": "lead-8gpu", "gpus": 8, "team_id": "nlp"},
    )
    assert j_lead.status_code == 201
    assert (
        client.post(
            f"/api/v1/scheduler/jobs/{j_lead.json()['id']}/approval",
            headers=hdr_lead,
            json={"approved": True},
        ).status_code
        == 403
    )
    j_res = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr_res_a,
        json={"name": "res-8gpu", "gpus": 8, "team_id": "nlp"},
    )
    assert j_res.status_code == 201
    assert (
        client.post(
            f"/api/v1/scheduler/jobs/{j_res.json()['id']}/approval",
            headers=hdr_lead,
            json={"approved": True},
        ).status_code
        == 200
    )

    # 2) Defense-in-depth auth BEFORE body validation + OpenAI 403 Forbidden (not 401)
    assert (
        client.post(
            "/api/v1/workspaces", headers=hdr_viewer, json={"ide": "jupyterlab"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/v1/chat/completions",
            headers=hdr_viewer,
            json={"model": "llama-3-70b-instruct", "messages": [{"role": "user", "content": "hi"}]},
        ).status_code
        == 403
    )

    # 3) Cross-user ownership isolation (GPU allocation, scheduler cancel, workspace stop)
    a1 = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_res_a,
        json={"workload_type": "inference", "model_params_b": 3},
    )
    assert a1.status_code == 201
    alloc_id = a1.json()["allocation"]["id"]
    assert (
        client.delete(f"/api/v1/allocator/allocations/{alloc_id}", headers=hdr_res_b).status_code
        == 403
    )
    assert (
        client.post(f"/api/v1/allocator/release/{alloc_id}", headers=hdr_res_b).status_code == 403
    )
    assert (
        client.delete(f"/api/v1/allocator/allocations/{alloc_id}", headers=hdr_res_a).status_code
        == 200
    )

    assert (
        client.post(
            f"/api/v1/scheduler/jobs/{j_res.json()['id']}/cancel", headers=hdr_res_b
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/scheduler/jobs/{j_res.json()['id']}/cancel", headers=hdr_res_a
        ).status_code
        == 200
    )

    ws_a = client.post(
        "/api/v1/workspaces",
        headers=hdr_res_a,
        json={"project_id": str(uuid4()), "ide": "jupyterlab", "gpus": 1},
    )
    assert ws_a.status_code == 201
    ws_id = ws_a.json()["id"]
    assert client.post(f"/api/v1/workspaces/{ws_id}/stop", headers=hdr_res_b).status_code == 403
    assert client.post(f"/api/v1/workspaces/{ws_id}/stop", headers=hdr_res_a).status_code == 200

    # 4) Guardrail allowed_skus enforced even when preferred_sku is omitted
    gr = client.post(
        "/api/v1/guardrails/profiles",
        headers=admin_hdr,
        json={
            "name": "titan-only",
            "max_gpus_per_job": 1,
            "max_concurrent_gpus": 1,
            "allowed_gpu_skus": ["NVIDIA-TITAN-RTX"],
            "allow_expedite": False,
        },
    )
    assert gr.status_code == 201
    u_str = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "u_titan",
            "password": "UserPassword123!",
            "role": "Researcher",
            "guardrail_id": gr.json()["id"],
        },
    )
    assert u_str.status_code == 201
    hdr_titan = _login(client, "u_titan", "UserPassword123!")
    # 32B LoRA only fits GB10 -> MUST be rejected with 403 GuardrailViolation!
    r_sku = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_titan,
        json={"workload_type": "finetuning_lora", "model_params_b": 32},
    )
    assert r_sku.status_code == 403
    assert r_sku.json()["error"]["rule"] == "allowed_skus"

    # 5) Scheduler auto-cost estimation blocks team budget cap bypass
    t_cap = client.post(
        "/api/v1/teams/governance",
        headers=admin_hdr,
        json={
            "team_id": "tiny-cap",
            "monthly_budget_microcredits": 100,
            "overage_policy": "block",
        },
    )
    assert t_cap.status_code in (200, 201)
    assert (
        client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": "u_capped",
                "password": "UserPassword123!",
                "role": "Researcher",
                "team_id": "tiny-cap",
            },
        ).status_code
        == 201
    )
    hdr_cap = _login(client, "u_capped", "UserPassword123!")
    r_bud = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr_cap,
        json={"name": "no-cost-field", "gpus": 1, "team_id": "tiny-cap", "estimated_hours": 1.0},
    )
    assert r_bud.status_code == 402

    # 6) Live AWS-style Custom IAM Explicit Deny enforced on real compute endpoints
    pol = client.post(
        "/api/v1/iam/policies",
        headers=admin_hdr,
        json={
            "name": "deny-submit-live",
            "statements": [{"effect": "Deny", "actions": ["workloads:submit"], "resources": ["*"]}],
        },
    )
    assert pol.status_code == 201
    bnd = client.post(
        "/api/v1/iam/bindings",
        headers=admin_hdr,
        json={"principal": "u_res_b", "custom_policy_ids": [pol.json()["id"]]},
    )
    assert bnd.status_code == 201
    r_deny = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_res_b,
        json={"workload_type": "inference", "model_params_b": 3},
    )
    assert r_deny.status_code == 403
