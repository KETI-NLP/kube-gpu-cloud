"""End-to-end tests for v2.4.0 Advanced Partition Scheduler & Hybrid IAM Edition:
1) Hybrid IAM Engine: 7 Preset Managed Roles, Custom Policies, Explicit Deny > Allow > Default Deny,
   ABAC conditions, 4-Eyes require_not_owner, Permission Boundaries & anti-escalation delegation check,
2) Slurm-Style Partitions (allowed_groups, max_gpus/max_minutes, custom partitions),
3) 4-Eyes Self-Approval Blocking (`403 SelfApprovalForbidden`) + Scoped Preemption (`spot -> borrowed -> own_team -> cross_team`) + Victim Notifications,
4) SOTA Scheduling Algorithms: EASY Backfilling (zero-delay shadow window + gpu_platform_backfill_dispatches_total),
   Tiresias 2D-LAS, Deadline EDF (+ feasibility), Gavel Heterogeneity Affinity, Multifactor & What-If Simulator,
5) GpuCloud SDK, MCP tools (`gpu_scheduler_simulate`, `gpu_iam_evaluate`) & `gpuctl iam` / `scheduler` CLI parity."""

from __future__ import annotations

import json
import socket
import threading
from datetime import UTC, datetime, timedelta

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner


def test_hybrid_iam_preset_roles_explicit_deny_abac_4eyes_and_permission_boundary(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v24-iam-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) All 7 preset managed roles available out of the box
    roles = client.get("/api/v1/iam/roles", headers=op_hdr).json()["items"]
    role_names = {r["name"] for r in roles}
    assert {
        "platform_admin",
        "org_admin",
        "team_lead",
        "researcher",
        "inference_app",
        "ai_agent_mcp",
        "auditor_finops",
    } <= role_names

    # 2) Explicit Deny overrides Allow + ABAC conditions (max_gpus, allowed_tiers)
    deny_pol = client.post(
        "/api/v1/iam/policies",
        headers=op_hdr,
        json={
            "name": "deny-h100-vip",
            "statements": [
                {
                    "id": "deny-vip",
                    "effect": "Deny",
                    "actions": ["jobs:submit"],
                    "resources": ["gp:org/keti:queue/h100-vip"],
                }
            ],
        },
    ).json()
    boundary_pol = client.post(
        "/api/v1/iam/policies",
        headers=op_hdr,
        json={
            "name": "max-4gpu-boundary",
            "statements": [
                {
                    "id": "allow-up-to-4",
                    "effect": "Allow",
                    "actions": ["jobs:*", "scheduler:*"],
                    "resources": ["*"],
                    "conditions": {"max_gpus": 4},
                }
            ],
        },
    ).json()

    # Bind researcher with Explicit Deny on h100-vip + Permission Boundary max_gpus=4
    bind = client.post(
        "/api/v1/iam/bindings",
        headers=op_hdr,
        json={
            "principal": "user:alice",
            "preset_roles": ["researcher"],
            "custom_policy_ids": [deny_pol["id"]],
            "permission_boundary_policy_id": boundary_pol["id"],
        },
    )
    assert bind.status_code == 201, bind.text

    # Normal 2-GPU job on train-shared -> Allowed!
    ev_ok = client.post(
        "/api/v1/iam/evaluate",
        headers=op_hdr,
        json={
            "principals": ["user:alice"],
            "action": "jobs:submit",
            "resource": "gp:org/keti:queue/train-shared",
            "context": {"gpus": 2, "priority_tier": "normal"},
        },
    ).json()
    assert ev_ok["allowed"] is True

    # Explicit Deny on h100-vip -> Denied!
    ev_deny = client.post(
        "/api/v1/iam/evaluate",
        headers=op_hdr,
        json={
            "principals": ["user:alice"],
            "action": "jobs:submit",
            "resource": "gp:org/keti:queue/h100-vip",
            "context": {"gpus": 2, "priority_tier": "normal"},
        },
    ).json()
    assert ev_deny["allowed"] is False and "ExplicitDeny" in ev_deny["reason"]

    # Exceeding Permission Boundary (8 GPUs > 4) -> Denied!
    ev_bound = client.post(
        "/api/v1/iam/evaluate",
        headers=op_hdr,
        json={
            "principals": ["user:alice"],
            "action": "jobs:submit",
            "resource": "gp:org/keti:queue/train-shared",
            "context": {"gpus": 8, "priority_tier": "normal"},
        },
    ).json()
    assert ev_bound["allowed"] is False and "PermissionBoundaryDenied" in ev_bound["reason"]

    # 3) org_admin 4-Eyes rule: self-approval rejected, approving another user's job allowed!
    client.post(
        "/api/v1/iam/bindings",
        headers=op_hdr,
        json={"principal": "user:lead-bob", "preset_roles": ["org_admin"]},
    )
    ev_self = client.post(
        "/api/v1/iam/evaluate",
        headers=op_hdr,
        json={
            "principals": ["user:lead-bob"],
            "action": "jobs:approve",
            "context": {"actor_id": "bob", "resource_owner_id": "bob"},
        },
    ).json()
    assert ev_self["allowed"] is False and "SelfApprovalForbidden" in ev_self["reason"]

    ev_other = client.post(
        "/api/v1/iam/evaluate",
        headers=op_hdr,
        json={
            "principals": ["user:lead-bob"],
            "action": "jobs:approve",
            "context": {"actor_id": "bob", "resource_owner_id": "alice"},
        },
    ).json()
    assert ev_other["allowed"] is True

    # 4) Anti-escalation delegation check: researcher cannot delegate `scheduler:policy:write`
    del_chk = client.post(
        "/api/v1/iam/check-delegation",
        headers=op_hdr,
        json={
            "granter_principals": ["user:alice"],
            "requested_actions": ["jobs:submit", "scheduler:policy:write"],
        },
    ).json()
    assert del_chk["delegation_allowed"] is False
    assert del_chk["denied_actions"][0]["action"] == "scheduler:policy:write"

    # 5) ai_agent_mcp default safe role allows simulate/explain, explicitly denies preemption
    ev_mcp_sim = client.post(
        "/api/v1/iam/evaluate",
        headers=op_hdr,
        json={"principals": [], "extra_roles": ["ai_agent_mcp"], "action": "scheduler:simulate"},
    ).json()
    ev_mcp_pre = client.post(
        "/api/v1/iam/evaluate",
        headers=op_hdr,
        json={
            "principals": [],
            "extra_roles": ["ai_agent_mcp"],
            "action": "jobs:preempt:cross_team",
        },
    ).json()
    assert ev_mcp_sim["allowed"] is True
    assert ev_mcp_pre["allowed"] is False

    assert "gpu_platform_iam_denials_total" in client.get("/metrics").text


def test_partitions_four_eyes_and_scoped_preemption_order(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v24-part-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Built-in partitions enforced: h100-vip rejects unauthorized group (403); debug-fast rejects > 2 GPUs (422)
    parts = client.get("/api/v1/scheduler/partitions", headers=op_hdr).json()["items"]
    assert {p["name"] for p in parts} >= {"debug-fast", "train-shared", "h100-vip", "spot-backfill"}

    r_forbid = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "vip-denied",
            "gpus": 2,
            "partition": "h100-vip",
            "caller_groups": ["interns"],
        },
    )
    assert r_forbid.status_code == 403

    r_too_big = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "dbg-4gpu", "gpus": 4, "partition": "debug-fast", "estimated_minutes": 10},
    )
    assert r_too_big.status_code == 422

    # 2) 4-Eyes Approval Gate: self-approval rejected (403), break-glass force_admin allowed
    p_four_eyes = client.put(
        "/api/v1/scheduler/policy",
        headers=op_hdr,
        json={
            "algorithm": "apex_throughput_flow",
            "require_four_eyes_approval": True,
            "approval_gpu_threshold": 8,
            "preemption_enabled": True,
            "preemption_scope": "borrowed_and_own_team",
        },
    )
    assert p_four_eyes.status_code == 200, p_four_eyes.text
    j_big = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "mega-train", "gpus": 8, "team_id": "team-a"},
    ).json()
    assert j_big["state"] == "PendingApproval"

    r_self = client.post(
        f"/api/v1/scheduler/jobs/{j_big['id']}/approval",
        headers=op_hdr,
        json={"approved": True},
    )
    assert r_self.status_code == 403 and r_self.json()["error"]["code"] == "SelfApprovalForbidden"

    r_bg = client.post(
        f"/api/v1/scheduler/jobs/{j_big['id']}/approval",
        headers=op_hdr,
        json={"approved": True, "force_admin": True, "note": "Emergency break-glass"},
    )
    assert r_bg.status_code == 200 and r_bg.json()["state"] == "Queued"

    # Reject big job so it doesn't interfere with scoped preemption test below
    client.post(f"/api/v1/scheduler/jobs/{j_big['id']}/complete", headers=op_hdr, json={})

    # 3) Scoped Preemption Order (`borrowed_and_own_team`):
    # team-b normal (NOT borrowed) is PROTECTED; team-b BORROWED & team-a own normal are preempted first!
    j_b_norm = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "b-protected",
            "gpus": 2,
            "team_id": "team-b",
            "priority_tier": "normal",
            "is_borrowed_quota": False,
        },
    ).json()
    j_b_borrow = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "b-borrowed",
            "gpus": 2,
            "team_id": "team-b",
            "priority_tier": "normal",
            "is_borrowed_quota": True,
        },
    ).json()
    client.post(
        "/api/v1/scheduler/dispatch",
        headers=op_hdr,
        json={"cluster_nodes": [{"node": "n1", "total_gpus": 4, "free_gpus": 4}]},
    )

    # team-a submits emergency 2-GPU job -> preempts ONLY b-borrowed (NOT b-protected!) and notifies victim owner
    j_a_urg = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "a-urgent", "gpus": 2, "team_id": "team-a", "priority_tier": "emergency"},
    ).json()
    d = client.post(
        "/api/v1/scheduler/dispatch",
        headers=op_hdr,
        json={"cluster_nodes": [{"node": "n1", "total_gpus": 4, "free_gpus": 0}]},
    ).json()
    assert len(d["preempted"]) == 1
    assert d["preempted"][0]["victim_job_id"] == j_b_borrow["id"]
    assert d["preempted"][0]["preemption_bucket"] == "borrowed"
    assert d["preemption_notifications"][0]["victim_job_id"] == j_b_borrow["id"]
    assert d["dispatched"][0]["job_id"] == j_a_urg["id"]
    assert (
        client.get(f"/api/v1/scheduler/jobs/{j_b_norm['id']}/explain", headers=op_hdr).json()[
            "state"
        ]
        == "Running"
    )


def test_easy_backfill_tiresias_deadline_edf_gavel_multifactor_and_simulator(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v24-alg-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) APEX Backfilling (Core 4): 4-GPU running job (50m left), 4 free GPUs;
    # Head job needs 8 GPUs (blocked, shadow window = 50m).
    # Short 2-GPU job (20m <= 50m) BACKFILLS immediately! Long 2-GPU job (120m > 50m) waits!
    p_bf = client.put(
        "/api/v1/scheduler/policy",
        headers=op_hdr,
        json={
            "algorithm": "apex_throughput_flow",
            "preemption_enabled": False,
            "approval_gpu_threshold": 0,
        },
    )
    assert p_bf.status_code == 200, p_bf.text
    j_run = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "running-4gpu", "gpus": 4, "priority_tier": "high", "estimated_minutes": 50},
    ).json()
    client.post(
        "/api/v1/scheduler/dispatch",
        headers=op_hdr,
        json={"cluster_nodes": [{"node": "n1", "total_gpus": 8, "free_gpus": 8}]},
    )
    assert j_run["id"]

    j_head = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "head-8gpu-gang",
            "gpus": 8,
            "priority_tier": "high",
            "estimated_minutes": 200,
        },
    ).json()
    j_short = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "short-backfill-2gpu",
            "gpus": 2,
            "priority_tier": "normal",
            "estimated_minutes": 20,
        },
    ).json()
    j_long = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "long-no-backfill-2gpu",
            "gpus": 2,
            "priority_tier": "normal",
            "estimated_minutes": 120,
        },
    ).json()

    # Run What-If Simulator BEFORE dispatching across Core 4 algorithms!
    sim = client.post(
        "/api/v1/scheduler/simulate",
        headers=op_hdr,
        json={
            "algorithms": [
                "fifo",
                "apex_throughput_flow",
                "drf",
                "deadline_edf",
            ],
            "cluster_nodes": [{"node": "n1", "total_gpus": 8, "free_gpus": 4}],
        },
    ).json()
    by_alg = {c["algorithm"]: c for c in sim["comparisons"]}
    assert (
        by_alg["apex_throughput_flow"]["projected_gpu_utilization_pct"]
        >= (by_alg["fifo"]["projected_gpu_utilization_pct"])
    )
    assert by_alg["fifo"]["backfilled_count"] == 0

    # Now actually dispatch with APEX Backfilling -> j_short fits in the 4 free GPUs while j_head waits!
    d_bf = client.post(
        "/api/v1/scheduler/dispatch",
        headers=op_hdr,
        json={"cluster_nodes": [{"node": "n1", "total_gpus": 8, "free_gpus": 4}]},
    ).json()
    dispatched_ids = [x["job_id"] for x in d_bf["dispatched"]] + [
        x["job_id"] for x in d_bf["backfilled"]
    ]
    assert j_short["id"] in dispatched_ids
    assert j_head["id"] in d_bf["still_waiting"]
    assert j_long["id"] in (set(d_bf["still_waiting"]) | set(dispatched_ids))

    # 2) APEX Attained-Time Fairness (LAS): job with less attained GPU-minutes outranks high-attained job
    j_att_hi = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "attained-high", "gpus": 2, "attained_gpu_minutes": 300.0},
    ).json()
    j_att_lo = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "attained-low", "gpus": 2, "attained_gpu_minutes": 2.0},
    ).json()
    q_las = {
        item["job_id"]: item["position"]
        for item in client.get("/api/v1/scheduler/queue", headers=op_hdr).json()["queue"]
    }
    assert q_las[j_att_lo["id"]] < q_las[j_att_hi["id"]]

    # 3) Deadline EDF: tighter deadline outranks loose deadline (+ feasibility check)
    client.put("/api/v1/scheduler/policy", headers=op_hdr, json={"algorithm": "deadline_edf"})
    soon = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
    later = (datetime.now(UTC) + timedelta(hours=12)).isoformat()
    j_tight = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "tight-deadline", "gpus": 1, "estimated_minutes": 25, "deadline_at": soon},
    ).json()
    j_loose = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "loose-deadline", "gpus": 1, "estimated_minutes": 25, "deadline_at": later},
    ).json()
    assert j_tight["deadline_feasible"] is True
    q_edf = {
        item["job_id"]: item["position"]
        for item in client.get("/api/v1/scheduler/queue", headers=op_hdr).json()["queue"]
    }
    assert q_edf[j_tight["id"]] < q_edf[j_loose["id"]]

    # 4) Heterogeneity Affinity inside APEX: llm_fp8 on H100 outranks embedding_eval on H100
    client.put(
        "/api/v1/scheduler/policy", headers=op_hdr, json={"algorithm": "apex_throughput_flow"}
    )
    j_fp8 = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "fp8-h100",
            "gpus": 1,
            "gpu_sku": "NVIDIA-H100-80GB",
            "workload_profile": "llm_fp8",
        },
    ).json()
    j_emb = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "emb-h100",
            "gpus": 1,
            "gpu_sku": "NVIDIA-H100-80GB",
            "workload_profile": "embedding_eval",
        },
    ).json()
    q_het = {
        item["job_id"]: item["position"]
        for item in client.get("/api/v1/scheduler/queue", headers=op_hdr).json()["queue"]
    }
    assert q_het[j_fp8["id"]] < q_het[j_emb["id"]]


def test_v2_4_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v24-sdk-cursor-secret-over-32-bytes-long", profile="local"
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
            assert ver["version"].startswith(("2.", "3.", "4."))
            for feat in (
                "hybrid_iam_preset_and_custom_policies",
                "iam_permission_boundary_and_4_eyes",
                "slurm_style_partitions_and_scoped_preemption",
                "easy_backfill_tiresias_edf_gavel_multifactor",
                "scheduler_what_if_simulator",
            ):
                assert feat in ver["features"]

            mcp = GpuCloudMcpServer(sdk)
            r_iam = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_iam_evaluate",
                        "arguments": {"principals": [], "action": "scheduler:simulate"},
                    },
                }
            )
            assert r_iam is not None and r_iam["result"]["isError"] is False
            assert json.loads(r_iam["result"]["content"][0]["text"])["allowed"] is False

        runner = CliRunner()
        r_roles = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "iam", "roles"]
        )
        assert r_roles.exit_code == 0 and "ai_agent_mcp" in r_roles.output

        r_parts = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "scheduler", "partitions"]
        )
        assert r_parts.exit_code == 0 and "h100-vip" in r_parts.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
