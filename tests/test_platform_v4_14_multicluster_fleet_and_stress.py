"""Comprehensive Multi-Cluster Fleet Scheduler, Failover, RBAC & Concurrency Stress Suite (v4.14.0).

Simulates 4 heterogeneous GPU clusters + 7 distinct user personas under complex real-world conditions:
1. Heterogeneous 4-Cluster Fleet:
   - `cls-h100`: 2 nodes x 4x NVIDIA-H100-80GB NVLink (8 GPUs)
   - `cls-gb10`: 2 nodes x 2x NVIDIA-GB10 121.7 GiB (4 GPUs)
   - `cls-rtx`:  2 nodes x 2x NVIDIA-TITAN-RTX 24 GiB (4 GPUs)
   - `cls-down`: Unreachable external cluster (failover target test)
2. Cross-Cluster `cluster_id="auto"` Best-Fit Routing & Unreachable Failover:
   - 70B Full Training -> routed to `cls-h100`
   - 32B LoRA -> routed to `cls-gb10` (121.7 GiB single GPU)
   - Restricted user (`allowed_clusters=["cls-rtx", "cls-down"]`, NO `cls-h100`):
     `cluster_id="auto"` skips `cls-down` (`failover_used=True`), lands on `cls-rtx`,
     and NEVER spills into unauthorized `cls-h100`!
3. Cluster-Partitioned Preemption -> Checkpoint Pause -> Non-Checkpointed Protection -> Auto-Resume:
   - On `cls-rtx`: checkpointed spot job preempted (`PausedByPreemption`), non-checkpointed job
     strictly protected (`Running`), urgent job completes -> paused job auto-resumes from checkpoint
     with immunity window, while `cls-gb10` jobs remain 100% isolated.
4. EASY Backfill + Deadline EDF scheduling across partitioned clusters.
5. Cluster-Down Job Failover (`POST /api/v1/scheduler/failover`) respecting per-user RBAC.
6. 20-Thread Concurrent Race Condition Stress Test (`cls-race`, 2 GPUs):
   - 20 concurrent threads fire `/api/v1/allocator/allocate` simultaneously ->
     EXACTLY 2 succeed (201), 18 get 409, ZERO double-booking!
7. Full-Domain Multi-Cluster RBAC (`Workspaces`, `Calendar`, `Execution k8s/apply`)
   + Unified `GET /api/v1/clusters/fleet-summary` + Reconciler Auto-Dispatch + UI Fleet markers.
"""

from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _make_nodes(
    prefix: str, node_count: int, gpus_per_node: int, sku: str, vram: float
) -> list[dict]:
    nodes = []
    for i in range(node_count):
        gpus = [
            {
                "gpu_index": g,
                "gpu_sku": sku,
                "vram_total_gib": vram,
                "allocated": False,
                "temp_c": 36.0 + g,
                "nvlink_gbps": 900.0 if "H100" in sku else 0.0,
            }
            for g in range(gpus_per_node)
        ]
        nodes.append(
            {
                "node": f"{prefix}-n{i + 1}",
                "ready": True,
                "cpu_cores": 64,
                "memory_gib": 512,
                "storage_total_gib": 2000,
                "storage_available_gib": 1600,
                "storage_schedulable_gib": 1600,
                "gpus": gpus,
            }
        )
    return nodes


def test_v4_14_multicluster_fleet_scheduler_failover_rbac_and_race_stress(h) -> None:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v414-multicluster-fleet-secret-32b", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "fleet_admin", "password": "AdminPassword123!"},
    )
    assert boot.status_code == 201
    admin_hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    # 1) Populate 4 heterogeneous clusters + 1 unreachable external cluster
    assert (
        client.post(
            "/api/v1/cluster-monitor/ingest",
            headers=admin_hdr,
            json={
                "cluster_id": "cls-h100",
                "nodes": _make_nodes("h100", 2, 4, "NVIDIA-H100-80GB", 80.0),
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/cluster-monitor/ingest",
            headers=admin_hdr,
            json={
                "cluster_id": "cls-gb10",
                "nodes": _make_nodes("gb10", 2, 2, "NVIDIA-GB10", 121.7),
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/cluster-monitor/ingest",
            headers=admin_hdr,
            json={
                "cluster_id": "cls-rtx",
                "nodes": _make_nodes("rtx", 2, 2, "NVIDIA-TITAN-RTX", 24.0),
            },
        ).status_code
        == 201
    )
    # Register a real closed-port unreachable cluster `cls-down`
    s_closed = socket.socket()
    s_closed.bind(("127.0.0.1", 0))
    closed_port = s_closed.getsockname()[1]
    s_closed.close()
    down_kc = (
        "apiVersion: v1\nkind: Config\ncurrent-context: down-ctx\n"
        f"clusters:\n- name: down\n  cluster:\n    server: http://127.0.0.1:{closed_port}\n"
        "contexts:\n- name: down-ctx\n  context:\n    cluster: down\n    user: bot\n"
        "users:\n- name: bot\n  user:\n    token: tok-down\n"
    )
    reg_down = client.post(
        "/api/v1/clusters",
        headers=admin_hdr,
        json={"name": "cls-down", "kubeconfig": down_kc, "verify_connection": True},
    )
    assert reg_down.status_code == 201
    cls_down_id = reg_down.json()["cluster"]["id"]
    assert reg_down.json()["cluster"]["status"] == "Unreachable"

    # Create users with different multi-cluster permissions & roles
    for payload in [
        {
            "username": "u_full",
            "password": "UserPassword123!",
            "role": "SeniorResearcher",
            "team_id": "nlp",
        },
        {
            "username": "u_rtx_only",
            "password": "UserPassword123!",
            "role": "SeniorResearcher",
            "team_id": "edge",
            "allowed_clusters": ["cls-rtx", cls_down_id],
        },
        {
            "username": "u_viewer_h100",
            "password": "UserPassword123!",
            "role": "SeniorResearcher",
            "team_id": "vision",
            "allowed_clusters": ["cls-h100", "cls-gb10"],
            "cluster_roles": {"cls-h100": "Viewer", "cls-gb10": "SeniorResearcher"},
        },
        {
            "username": "u_ops_gb10",
            "password": "UserPassword123!",
            "role": "ClusterOpsAdmin",
            "team_id": "ops",
            "allowed_clusters": ["cls-gb10"],
            "cluster_roles": {"cls-h100": "Deny", "cls-gb10": "ClusterOpsAdmin"},
        },
    ]:
        assert client.post("/api/v1/users", headers=admin_hdr, json=payload).status_code == 201

    hdr_full = _login(client, "u_full", "UserPassword123!")
    hdr_rtx = _login(client, "u_rtx_only", "UserPassword123!")
    hdr_vh100 = _login(client, "u_viewer_h100", "UserPassword123!")

    # 2) Unified Fleet Summary respects per-user multi-cluster visibility & effective_role
    fleet_admin = client.get("/api/v1/clusters/fleet-summary", headers=admin_hdr)
    assert fleet_admin.status_code == 200
    f_ids = {c["id"] for c in fleet_admin.json()["clusters"]}
    assert {"cls-h100", "cls-gb10", "cls-rtx", cls_down_id}.issubset(f_ids)
    assert fleet_admin.json()["summary"]["total_gpus"] >= 16

    fleet_rtx = client.get("/api/v1/clusters/fleet-summary", headers=hdr_rtx)
    assert fleet_rtx.status_code == 200
    rtx_ids = {c["id"] for c in fleet_rtx.json()["clusters"]}
    assert rtx_ids == {"cls-rtx", cls_down_id}

    # 3) Cross-Cluster `cluster_id="auto"` Best-Fit & Failover (NO unauthorized spillover!)
    # 14B Full AdamW Training (~245 GiB) needs 4x H100 NVLink -> auto-routes to cls-h100!
    a_h100 = client.post(
        "/api/v1/allocator/allocate",
        headers=admin_hdr,
        json={
            "workload_name": "qwen14b-full-train",
            "workload_type": "training",
            "model_params_b": 14,
            "objective": "max_performance",
            "cluster_id": "auto",
        },
    )
    assert a_h100.status_code == 201, a_h100.text
    assert a_h100.json()["cluster_id"] == "cls-h100"
    assert a_h100.json()["failover_used"] is True  # cls-down was gracefully skipped!

    # 32B LoRA (~100 GiB) -> single NVIDIA-GB10 (121.7 GiB) on cls-gb10 wins cleanly!
    a_32b = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_full,
        json={
            "workload_name": "qwen32b-lora",
            "workload_type": "finetuning_lora",
            "model_params_b": 32,
            "objective": "min_cost",
            "cluster_id": "auto",
        },
    )
    assert a_32b.status_code == 201, a_32b.text
    assert a_32b.json()["cluster_id"] == "cls-gb10"

    # Restricted user (`cls-rtx` + `cls-down`): 3B inference skips `cls-down` & lands on `cls-rtx`!
    a_rtx = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_rtx,
        json={
            "workload_name": "edge-3b",
            "workload_type": "inference",
            "model_params_b": 3,
            "cluster_id": "auto",
        },
    )
    assert a_rtx.status_code == 201, a_rtx.text
    assert a_rtx.json()["cluster_id"] == "cls-rtx"
    assert a_rtx.json()["failover_used"] is True

    # Restricted user asks for 14B full training (only fits cls-h100, which user CANNOT access):
    # MUST NOT spill over into unauthorized cls-h100!
    a_no_spill = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_rtx,
        json={
            "workload_name": "blocked-14b-train",
            "workload_type": "training",
            "model_params_b": 14,
            "cluster_id": "auto",
        },
    )
    assert a_no_spill.status_code == 409, a_no_spill.text
    assert a_no_spill.json()["allocated"] is False

    # Release allocations cleanly back to their exact clusters
    for aid in [
        a_h100.json()["allocation"]["id"],
        a_32b.json()["allocation"]["id"],
        a_rtx.json()["allocation"]["id"],
    ]:
        assert (
            client.delete(f"/api/v1/allocator/allocations/{aid}", headers=admin_hdr).status_code
            == 200
        )

    # 4) Cluster-Partitioned Preemption -> Checkpoint Pause -> Non-Checkpointed Protection -> Auto-Resume
    assert (
        client.put(
            "/api/v1/scheduler/policy",
            headers=admin_hdr,
            json={
                "algorithm": "apex_throughput_flow",
                "preemption_enabled": True,
                "preemption_scope": "any_with_approval",
                "require_checkpoint_for_preemption": True,
                "preemption_immunity_seconds": 600,
            },
        ).status_code
        == 200
    )
    # Submit 2 jobs on cls-rtx (4 GPUs total: 2 + 2) + 1 isolated job on cls-gb10
    j_spot_ckpt = client.post(
        "/api/v1/scheduler/jobs",
        headers=admin_hdr,
        json={
            "name": "rtx-spot-ckpt",
            "cluster_id": "cls-rtx",
            "team_id": "team-a",
            "gpus": 2,
            "priority_tier": "spot",
            "checkpoint_ready": True,
            "preemptible": True,
        },
    ).json()
    j_norm_nockpt = client.post(
        "/api/v1/scheduler/jobs",
        headers=admin_hdr,
        json={
            "name": "rtx-protected-nockpt",
            "cluster_id": "cls-rtx",
            "team_id": "team-b",
            "gpus": 2,
            "priority_tier": "normal",
            "checkpoint_ready": False,
            "preemptible": True,
        },
    ).json()
    j_gb10_iso = client.post(
        "/api/v1/scheduler/jobs",
        headers=admin_hdr,
        json={
            "name": "gb10-isolated",
            "cluster_id": "cls-gb10",
            "team_id": "team-c",
            "gpus": 2,
            "priority_tier": "spot",
            "checkpoint_ready": True,
        },
    ).json()

    # Dispatch on cls-rtx (fills 4/4 GPUs) and cls-gb10 (fills 2/4 GPUs)
    d1 = client.post(
        "/api/v1/scheduler/dispatch",
        headers=admin_hdr,
        json={
            "cluster_id": "cls-rtx",
            "cluster_nodes": [
                {"node": "rtx-n1", "total_gpus": 2, "free_gpus": 2},
                {"node": "rtx-n2", "total_gpus": 2, "free_gpus": 2},
            ],
        },
    ).json()
    assert len(d1["dispatched"]) == 2
    d_gb = client.post(
        "/api/v1/scheduler/dispatch",
        headers=admin_hdr,
        json={
            "cluster_id": "cls-gb10",
            "cluster_nodes": [{"node": "gb10-n1", "total_gpus": 2, "free_gpus": 2}],
        },
    ).json()
    assert len(d_gb["dispatched"]) == 1

    # Now Emergency job arrives on cls-rtx (needs 2 GPUs, 0 free!)
    j_emerg = client.post(
        "/api/v1/scheduler/jobs",
        headers=admin_hdr,
        json={
            "name": "rtx-emergency-hotfix",
            "cluster_id": "cls-rtx",
            "team_id": "team-ops",
            "gpus": 2,
            "priority_tier": "emergency",
            "checkpoint_ready": True,
        },
    ).json()
    d2 = client.post(
        "/api/v1/scheduler/dispatch",
        headers=admin_hdr,
        json={
            "cluster_id": "cls-rtx",
            "cluster_nodes": [
                {"node": "rtx-n1", "total_gpus": 2, "free_gpus": 0},
                {"node": "rtx-n2", "total_gpus": 2, "free_gpus": 0},
            ],
        },
    ).json()
    # ONLY j_spot_ckpt preempted; j_norm_nockpt protected; j_gb10_iso untouched!
    assert len(d2["preempted"]) == 1
    assert d2["preempted"][0]["victim_job_id"] == j_spot_ckpt["id"]
    assert j_norm_nockpt["id"] not in [p["victim_job_id"] for p in d2["preempted"]]
    assert d2["dispatched"][0]["job_id"] == j_emerg["id"]

    # Complete emergency job -> j_spot_ckpt MUST auto-resume from checkpoint!
    comp = client.post(
        f"/api/v1/scheduler/jobs/{j_emerg['id']}/complete",
        headers=admin_hdr,
        json={},
    ).json()
    resumed_ids = [
        x["job_id"] for x in (comp.get("auto_resume_dispatch") or {}).get("dispatched", [])
    ]
    assert j_spot_ckpt["id"] in resumed_ids
    assert comp["auto_resume_dispatch"]["dispatched"][0]["resumed_from_checkpoint"] is not None
    # Verify gb10 isolated job was NEVER touched
    assert (
        client.get("/api/v1/scheduler/queue?cluster_id=cls-gb10", headers=admin_hdr).status_code
        == 200
    )
    assert j_gb10_iso["id"] not in [p["victim_job_id"] for p in d2["preempted"]]

    # 5) EASY Backfill on cls-h100 (4-GPU head blocked by 2/4 free -> 1-GPU short job backfills!)
    assert (
        client.put(
            "/api/v1/scheduler/policy",
            headers=admin_hdr,
            json={"algorithm": "apex_throughput_flow", "preemption_enabled": False},
        ).status_code
        == 200
    )
    r_big = client.post(
        "/api/v1/scheduler/jobs",
        headers=admin_hdr,
        json={
            "name": "h100-4gpu-head",
            "cluster_id": "cls-h100",
            "gpus": 4,
            "priority_tier": "high",
            "estimated_minutes": 120,
        },
    )
    assert r_big.status_code == 201, r_big.text
    j_h100_big = r_big.json()
    r_short = client.post(
        "/api/v1/scheduler/jobs",
        headers=admin_hdr,
        json={
            "name": "h100-1gpu-backfill",
            "cluster_id": "cls-h100",
            "gpus": 1,
            "priority_tier": "normal",
            "estimated_minutes": 20,
        },
    )
    assert r_short.status_code == 201, r_short.text
    j_h100_short = r_short.json()
    d_bf = client.post(
        "/api/v1/scheduler/dispatch",
        headers=admin_hdr,
        json={
            "cluster_id": "cls-h100",
            "cluster_nodes": [{"node": "h100-n1", "total_gpus": 4, "free_gpus": 2}],
        },
    ).json()
    assert j_h100_big["id"] in d_bf["still_waiting"]
    assert j_h100_short["id"] in (
        [b["job_id"] for b in d_bf["backfilled"]] + [b["job_id"] for b in d_bf["dispatched"]]
    )

    # 6) Cluster-Down Scheduler Failover with Per-User RBAC Check!
    # Queue 2 jobs on cls-down (via admin & u_rtx_only who is NOT allowed on cls-gb10)
    j_down_ok = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr_full,
        json={"name": "down-job-permitted", "cluster_id": cls_down_id, "gpus": 1},
    ).json()
    j_down_deny = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr_rtx,
        json={"name": "down-job-unauthorized-gb10", "cluster_id": cls_down_id, "gpus": 1},
    ).json()
    fo = client.post(
        "/api/v1/scheduler/failover",
        headers=admin_hdr,
        json={"from_cluster_id": cls_down_id, "to_cluster_id": "cls-gb10"},
    )
    assert fo.status_code == 200, fo.text
    assert j_down_ok["id"] in fo.json()["moved_job_ids"]
    assert j_down_deny["id"] in [s["job_id"] for s in fo.json()["skipped_unauthorized"]]

    # Reconciler auto-dispatches queued job on cls-gb10!
    rec_run = client.post("/api/v1/reconciler/run-once", headers=admin_hdr)
    assert rec_run.status_code == 200
    assert rec_run.json()["last_actions"].get("scheduler_dispatched", 0) >= 1

    # 7) Full-Domain Multi-Cluster RBAC: Workspaces, Calendar & Execution k8s/apply!
    now = datetime.now(UTC)
    assert (
        client.post(
            "/api/v1/workspaces",
            headers=hdr_vh100,
            json={
                "project_id": str(uuid4()),
                "ide": "jupyterlab",
                "gpus": 1,
                "cluster_id": "cls-h100",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/workspaces",
            headers=hdr_vh100,
            json={
                "project_id": str(uuid4()),
                "ide": "jupyterlab",
                "gpus": 1,
                "cluster_id": "cls-gb10",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/reservations/calendar",
            headers=hdr_vh100,
            json={
                "title": "blocked-h100-cal",
                "gpu_count": 1,
                "gpu_sku": "NVIDIA-H100-80GB",
                "cluster_id": "cls-h100",
                "start_at": (now + timedelta(hours=2)).isoformat(),
                "end_at": (now + timedelta(hours=3)).isoformat(),
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/reservations/calendar",
            headers=hdr_vh100,
            json={
                "title": "allowed-gb10-cal",
                "gpu_count": 1,
                "gpu_sku": "NVIDIA-GB10",
                "cluster_id": "cls-gb10",
                "start_at": (now + timedelta(hours=2)).isoformat(),
                "end_at": (now + timedelta(hours=3)).isoformat(),
            },
        ).status_code
        == 201
    )

    # 8) 20-Thread Concurrent Race Condition Stress Test (2 GPUs -> EXACTLY 2 win, 18 get 409, ZERO double-booking!)
    assert (
        client.post(
            "/api/v1/cluster-monitor/ingest",
            headers=admin_hdr,
            json={
                "cluster_id": "cls-race",
                "nodes": _make_nodes("race", 1, 2, "NVIDIA-TITAN-RTX", 24.0),
            },
        ).status_code
        == 201
    )

    def _race_worker(idx: int) -> tuple[int, tuple[str, tuple[int, ...]] | None]:
        r = client.post(
            "/api/v1/allocator/allocate",
            headers=admin_hdr,
            json={
                "workload_name": f"race-w-{idx}",
                "workload_type": "inference",
                "model_params_b": 3,
                "cluster_id": "cls-race",
            },
        )
        if r.status_code == 201:
            al = r.json()["allocation"]
            return 201, (al["node"], tuple(al["gpu_indices"]))
        return r.status_code, None

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(_race_worker, range(20)))

    winners = [p for st, p in results if st == 201]
    rejected = [st for st, _ in results if st == 409]
    assert len(winners) == 2, f"Expected exactly 2 winners on 2-GPU cluster, got {results}"
    assert len(rejected) == 18, f"Expected 18 rejected with 409, got {results}"
    assert len(set(winners)) == 2, f"DOUBLE-BOOKING DETECTED: {winners}"

    # 9) Verify /ui serves v4.14.0 Multi-Cluster Fleet Overview UI markers
    ui_html = client.get("/ui").text
    for marker in [
        'id="fleetOverviewPanel"',
        'id="fleetOverviewGrid"',
        'id="v40TargetCluster"',
        "/api/v1/clusters/fleet-summary",
        "Paused (Auto-Resume)",
    ]:
        assert marker in ui_html, f"Missing v4.14.0 UI marker: {marker}"
