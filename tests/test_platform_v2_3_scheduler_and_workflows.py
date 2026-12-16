"""End-to-end tests for v2.3.0 Intelligent Scheduler & Workflow Engine Edition:
1) Pluggable scheduling policies (fifo, priority, drf, fair_share_decay, sjf_fast_lane) & bin_pack vs spread,
2) Emergency Expedite queue jump (with monthly quota enforcement), Approval Gate & Reproducible Replay,
3) Priority Preempt -> PausedByPreemption -> Auto-Resume from checkpoint, Immunity, Aging & Queue Explainer,
4) DAG dependency pipelines (cycle guard, after_ok/after_fail/after_any), OOM Auto-Mitigation & Job Arrays,
5) GPU Fragmentation & Defrag Planner, Time-Bounded Team Quota Lending & Node Burn-In / Straggler Validator,
6) GpuCloud SDK, GpuCloudMcpServer v2.3 tools, gpuctl CLI parity & Prometheus v2.3 counters."""

from __future__ import annotations

import json
import socket
import threading

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner


def test_pluggable_algorithms_expedite_approval_gate_and_replay(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v23-sched-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # Configure policy: apex_throughput_flow (Core 4 default), monthly_expedite_quota=1, approval >= 8 GPUs
    p = client.put(
        "/api/v1/scheduler/policy",
        headers=op_hdr,
        json={
            "algorithm": "apex_throughput_flow",
            "placement_strategy": "bin_pack",
            "monthly_expedite_quota": 1,
            "approval_gpu_threshold": 8,
            "fast_lane_max_gpus": 2,
            "fast_lane_max_minutes": 30,
        },
    )
    assert p.status_code == 200, p.text
    assert p.json()["algorithm"] == "apex_throughput_flow"

    # Submit a long 4-GPU training job and a 15-minute 1-GPU debug job -> debug job jumps ahead via APEX SRPT!
    j_long = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "long-train",
            "gpus": 4,
            "estimated_minutes": 600,
            "priority_tier": "normal",
            "team_id": "nlp",
            "replay_manifest": {"git_sha": "abc123", "image": "pytorch@sha256:111"},
        },
    ).json()
    j_debug = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "fast-debug",
            "gpus": 1,
            "estimated_minutes": 15,
            "priority_tier": "normal",
            "team_id": "nlp",
        },
    ).json()

    q = client.get("/api/v1/scheduler/queue", headers=op_hdr).json()["queue"]
    assert q[0]["job_id"] == j_debug["id"]
    assert q[0]["score"] > q[1]["score"]

    # Expedite j_long -> jumps to #1! Second expedite for same team hits 429 ExpediteQuotaExceeded
    exp = client.post(
        f"/api/v1/scheduler/jobs/{j_long['id']}/expedite",
        headers=op_hdr,
        json={"reason": "Paper camera-ready deadline"},
    )
    assert exp.status_code == 200, exp.text
    assert exp.json()["monthly_expedites_used"] == 1
    q2 = client.get("/api/v1/scheduler/queue", headers=op_hdr).json()["queue"]
    assert q2[0]["job_id"] == j_long["id"]
    assert q2[0]["expedited"] is True

    exp2 = client.post(
        f"/api/v1/scheduler/jobs/{j_debug['id']}/expedite",
        headers=op_hdr,
        json={"reason": "Second urgent request"},
    )
    assert exp2.status_code == 429
    assert exp2.json()["error"]["code"] == "ExpediteQuotaExceeded"

    # Approval Gate for >= 8 GPUs
    j_big = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "mega-16gpu", "gpus": 16, "team_id": "vision"},
    ).json()
    assert j_big["state"] == "PendingApproval"
    expl_big = client.get(f"/api/v1/scheduler/jobs/{j_big['id']}/explain", headers=op_hdr).json()
    assert "approval" in expl_big["blocking_reasons"][0].lower()

    appr = client.post(
        f"/api/v1/scheduler/jobs/{j_big['id']}/approval",
        headers=op_hdr,
        json={"approved": True, "note": "Approved by lab lead"},
    )
    assert appr.status_code == 200 and appr.json()["state"] == "Queued"

    # Reproducible Replay clones immutable manifest
    rep = client.post(f"/api/v1/scheduler/jobs/{j_long['id']}/replay", headers=op_hdr, json={})
    assert rep.status_code == 201
    assert rep.json()["replay_manifest"]["git_sha"] == "abc123"
    assert rep.json()["replay_manifest"]["replayed_from_job_id"] == j_long["id"]

    # Switch to Fair-Share Decay & DRF policies cleanly
    eng = app.state.scheduler_engine
    eng.record_team_usage(tenant_id=j_long["tenant_id"], team_id="heavy-team", gpu_hours=500.0)
    client.put("/api/v1/scheduler/policy", headers=op_hdr, json={"algorithm": "fair_share_decay"})
    j_heavy = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "heavy-job", "gpus": 2, "team_id": "heavy-team"},
    ).json()
    j_light = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={"name": "light-job", "gpus": 2, "team_id": "light-team"},
    ).json()
    q_fs = client.get("/api/v1/scheduler/queue", headers=op_hdr).json()["queue"]
    pos_map = {item["job_id"]: item["position"] for item in q_fs}
    assert pos_map[j_light["id"]] < pos_map[j_heavy["id"]]


def test_priority_preempt_and_auto_resume_with_binpack_vs_spread(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v23-preempt-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    client.put(
        "/api/v1/scheduler/policy",
        headers=op_hdr,
        json={
            "algorithm": "priority",
            "placement_strategy": "bin_pack",
            "preemption_enabled": True,
        },
    )

    # 1) Submit a 4-GPU spot job and dispatch onto a 4-GPU node -> Running
    j_spot = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "spot-pretrain",
            "gpus": 4,
            "priority_tier": "spot",
            "preemptible": True,
            "checkpoint_ready": True,
            "estimated_minutes": 120,
        },
    ).json()
    d1 = client.post(
        "/api/v1/scheduler/dispatch",
        headers=op_hdr,
        json={"cluster_nodes": [{"node": "gpu-node-1", "total_gpus": 4, "free_gpus": 4}]},
    ).json()
    assert d1["dispatched"][0]["job_id"] == j_spot["id"]

    # 2) Emergency 4-GPU job arrives while node is full (free_gpus=0) -> preempts spot job!
    j_emerg = client.post(
        "/api/v1/scheduler/jobs",
        headers=op_hdr,
        json={
            "name": "urgent-hotfix",
            "gpus": 4,
            "priority_tier": "emergency",
            "estimated_minutes": 15,
        },
    ).json()
    d2 = client.post(
        "/api/v1/scheduler/dispatch",
        headers=op_hdr,
        json={"cluster_nodes": [{"node": "gpu-node-1", "total_gpus": 4, "free_gpus": 0}]},
    ).json()
    assert len(d2["preempted"]) == 1
    assert d2["preempted"][0]["victim_job_id"] == j_spot["id"]
    assert d2["dispatched"][0]["job_id"] == j_emerg["id"]

    # Explain paused spot job -> shows PausedByPreemption & saved checkpoint
    expl = client.get(f"/api/v1/scheduler/jobs/{j_spot['id']}/explain", headers=op_hdr).json()
    assert expl["state"] == "PausedByPreemption"
    assert any("auto-resume" in r for r in expl["blocking_reasons"])

    # 3) Emergency job completes -> automatically resumes j_spot from its saved checkpoint!
    done = client.post(
        f"/api/v1/scheduler/jobs/{j_emerg['id']}/complete", headers=op_hdr, json={}
    ).json()
    resumed = done["auto_resume_dispatch"]["dispatched"]
    assert len(resumed) == 1
    assert resumed[0]["job_id"] == j_spot["id"]
    assert resumed[0]["resumed_from_checkpoint"].startswith(f"ckpt-{j_spot['id']}-preempt-")

    # Verify Prometheus counter recorded preemption
    metrics_text = client.get("/metrics").text
    assert "gpu_platform_preemptions_total 1" in metrics_text


def test_dag_pipelines_cycle_guard_oom_auto_mitigation_and_job_arrays(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v23-dag-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Cyclic DAG rejected with 422
    bad = client.post(
        "/api/v1/workflows/dags",
        headers=op_hdr,
        json={
            "name": "bad-cycle",
            "nodes": [
                {"id": "a", "depends_on": ["b"]},
                {"id": "b", "depends_on": ["a"]},
            ],
        },
    )
    assert bad.status_code == 422 and "CyclicDependency" in bad.text

    # 2) Valid DAG: prep -> train (with OOM retry) -> eval (after_ok) + alert (after_fail)
    dag = client.post(
        "/api/v1/workflows/dags",
        headers=op_hdr,
        json={
            "name": "llm-pipeline",
            "nodes": [
                {"id": "prep", "gpus": 0},
                {
                    "id": "train",
                    "depends_on": ["prep"],
                    "condition": "after_ok",
                    "gpus": 4,
                    "gpu_sku": "NVIDIA-A100-80GB",
                    "env": {"BATCH_SIZE": "32", "GRAD_ACCUM_STEPS": "1"},
                    "oom_retry_policy": {
                        "max_retries": 1,
                        "scale_batch_factor": 0.5,
                        "escalate_vram_sku": True,
                    },
                },
                {"id": "eval", "depends_on": ["train"], "condition": "after_ok", "gpus": 1},
                {"id": "cleanup", "depends_on": ["train"], "condition": "after_any", "gpus": 0},
            ],
        },
    )
    assert dag.status_code == 201, dag.text
    dag_id = dag.json()["id"]
    assert dag.json()["nodes"]["prep"]["state"] == "Ready"
    assert dag.json()["nodes"]["train"]["state"] == "Waiting"

    # prep succeeds -> train becomes Ready
    s1 = client.post(
        f"/api/v1/workflows/dags/{dag_id}/nodes/prep/status",
        headers=op_hdr,
        json={"status": "Succeeded"},
    ).json()
    assert "train" in s1["ready_nodes"]

    # train hits OomKilled -> auto-mitigated (BATCH_SIZE 32->16, GRAD_ACCUM 1->2, SKU A100->H100)
    s2 = client.post(
        f"/api/v1/workflows/dags/{dag_id}/nodes/train/status",
        headers=op_hdr,
        json={"status": "OomKilled", "error": "CUDA out of memory"},
    ).json()
    assert s2["oom_mitigation"] is not None
    t_node = s2["dag"]["nodes"]["train"]
    assert t_node["state"] == "RetryingOomMitigated"
    assert t_node["env"]["BATCH_SIZE"] == "16"
    assert t_node["env"]["GRAD_ACCUM_STEPS"] == "2"
    assert t_node["gpu_sku"] == "NVIDIA-H100-80GB"

    # train succeeds on retry -> eval & cleanup become Ready
    s3 = client.post(
        f"/api/v1/workflows/dags/{dag_id}/nodes/train/status",
        headers=op_hdr,
        json={"status": "Succeeded"},
    ).json()
    assert set(s3["ready_nodes"]) == {"eval", "cleanup"}

    # 3) Slurm-style Job Array ("0-5%2"): 2 running, 4 pending -> completing 0 promotes 2!
    arr = client.post(
        "/api/v1/workflows/arrays",
        headers=op_hdr,
        json={
            "name": "shard-eval",
            "array_spec": "0-5%2",
            "gpus_per_task": 1,
            "command_template": "python eval.py --shard {TASK_ID}",
        },
    )
    assert arr.status_code == 201, arr.text
    arr_id = arr.json()["id"]
    assert arr.json()["summary"] == {
        "total": 6,
        "running": 2,
        "pending": 4,
        "succeeded": 0,
        "failed": 0,
    }
    adv = client.post(
        f"/api/v1/workflows/arrays/{arr_id}/tasks/0/complete",
        headers=op_hdr,
        json={"succeeded": True},
    ).json()
    assert adv["promoted_task_indices"] == [2]
    assert adv["array"]["summary"]["running"] == 2
    assert adv["array"]["summary"]["succeeded"] == 1

    metrics_text = client.get("/metrics").text
    assert "gpu_platform_oom_retries_total 1" in metrics_text
    assert "gpu_platform_dag_nodes_completed_total 2" in metrics_text


def test_defrag_planner_team_quota_lending_and_node_burnin_straggler(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v23-opt-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) GPU Defrag Planner: 2 nodes of 4 GPUs each; each has 2 free GPUs -> total 4 free, 0 contiguous 4-GPU blocks!
    defrag = client.post(
        "/api/v1/optimizer/defrag-plan",
        headers=op_hdr,
        json={
            "target_gang_gpus": 4,
            "nodes": [
                {
                    "node": "n1",
                    "total_gpus": 4,
                    "running_jobs": [
                        {"job_id": "j1", "gpus": 1, "checkpoint_ready": True},
                        {"job_id": "j2", "gpus": 1, "checkpoint_ready": True},
                    ],
                },
                {
                    "node": "n2",
                    "total_gpus": 4,
                    "running_jobs": [{"job_id": "j3", "gpus": 2, "checkpoint_ready": False}],
                },
            ],
        },
    ).json()
    assert defrag["fragmentation_score"] == 1.0
    assert defrag["contiguous_blocks_before"] == 0
    assert defrag["contiguous_blocks_after"] == 1
    assert defrag["defrag_recommended"] is True
    assert len(defrag["migrations"]) == 2

    # 2) Time-Bounded Team Quota Lending + Over-lending Guard + Expiration Reversion
    loan = client.post(
        "/api/v1/quotas/lend",
        headers=op_hdr,
        json={
            "from_team": "team-a",
            "to_team": "team-b",
            "gpu_count": 4,
            "lender_base_quota": 6,
            "start_at": "2027-03-01T00:00:00+00:00",
            "end_at": "2027-03-03T00:00:00+00:00",
            "reason": "Weekend deadline boost",
        },
    )
    assert loan.status_code == 201, loan.text

    # Over-lending rejected (already lent 4 of 6, asking 3 more)
    over = client.post(
        "/api/v1/quotas/lend",
        headers=op_hdr,
        json={
            "from_team": "team-a",
            "to_team": "team-c",
            "gpu_count": 3,
            "lender_base_quota": 6,
            "start_at": "2027-03-02T00:00:00+00:00",
            "end_at": "2027-03-04T00:00:00+00:00",
        },
    )
    assert over.status_code == 422

    # Active window shifts quota; after end_at reverts cleanly!
    eff_during = client.post(
        "/api/v1/quotas/effective",
        headers=op_hdr,
        json={"base_quotas": {"team-a": 6, "team-b": 2}, "at": "2027-03-02T12:00:00+00:00"},
    ).json()
    assert eff_during["effective_quotas"] == {"team-a": 2, "team-b": 6}

    eff_after = client.post(
        "/api/v1/quotas/effective",
        headers=op_hdr,
        json={"base_quotas": {"team-a": 6, "team-b": 2}, "at": "2027-03-05T00:00:00+00:00"},
    ).json()
    assert eff_after["effective_quotas"] == {"team-a": 6, "team-b": 2}

    # 3) Node Burn-In & Straggler Validation
    ok_node = client.post(
        "/api/v1/nodes/burn-in/evaluate",
        headers=op_hdr,
        json={
            "node": "h100-node-01",
            "gpu_sku": "NVIDIA-H100-80GB",
            "fp16_tflops": 920.0,
            "nccl_busbw_gbps": 340.0,
            "hbm_bw_gbps": 2900.0,
            "max_temp_c": 68.0,
            "peer_fp16_tflops": [910.0, 930.0, 925.0],
        },
    ).json()
    assert ok_node["admitted_to_pool"] is True and ok_node["straggler_detected"] is False

    straggler = client.post(
        "/api/v1/nodes/burn-in/evaluate",
        headers=op_hdr,
        json={
            "node": "h100-node-02",
            "gpu_sku": "NVIDIA-H100-80GB",
            "fp16_tflops": 760.0,  # passes SKU baseline, but >15% slower than peer median 925!
            "nccl_busbw_gbps": 310.0,
            "hbm_bw_gbps": 2700.0,
            "max_temp_c": 72.0,
            "peer_fp16_tflops": [920.0, 925.0, 930.0],
        },
    ).json()
    assert straggler["admitted_to_pool"] is False and straggler["straggler_detected"] is True


def test_v2_3_sdk_mcp_tools_and_gpuctl_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v23-sdk-cursor-secret-over-32-bytes-long", profile="local"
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
                "pluggable_scheduling_policies",
                "priority_expedite_preempt_resume",
                "queue_aging_and_eta_explainer",
                "approval_gate_and_job_replay",
                "dag_pipelines_and_job_arrays",
                "oom_auto_mitigation",
                "gpu_defrag_planner",
                "team_quota_lending",
                "node_burnin_straggler_validator",
            ):
                assert feat in ver["features"]

            job = sdk.submit_scheduled_job(name="sdk-job", gpus=2, priority_tier="high")
            mcp = GpuCloudMcpServer(sdk)
            resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 10,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_queue_explain",
                        "arguments": {"job_id": job["id"], "cluster_free_gpus": 0},
                    },
                }
            )
            assert resp is not None and resp["result"]["isError"] is False
            expl = json.loads(resp["result"]["content"][0]["text"])
            assert expl["queue_position"] == 1

        runner = CliRunner()
        r_pol = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "scheduler",
                "policy",
                "--algorithm",
                "drf",
            ],
        )
        assert r_pol.exit_code == 0, r_pol.output
        assert '"algorithm": "drf"' in r_pol.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
