"""End-to-end tests for v3.1.0 Commercial DX & Developer Ergonomics Edition:
A) 1-Click Local Code Run/Clone (.gpignore + env cache), 1-Click HF Model Deploy (auto-quant/TP + live gateway),
   Multi-Context CLI (`gpuctl context`) & Live Terminal Overview (`gpuctl top`),
B) First-Class Shared Volumes (RWX + snapshots + K8s PVC), Encrypted Secrets Vault (+ automatic log redaction),
   and Failed Job Root-Cause Auto-Diagnoser (CUDA OOM / XID / NCCL / HF Auth / NaN),
C) LLM Gateway v3: Anthropic Messages API (/v1/messages), RAG Reranker (/v1/rerank), API Key Hard Budget Cap (402),
   and Air-Gapped Built-In Experiment Tracker (runs, metric curves, best checkpoints, run-vs-run diff),
D) Personal Notification Subscriptions, Self-Service Temporary Quota Requests (4-Eyes + auto-expiry),
   Executive FinOps Summary (MD/HTML), Extensions-Only OpenAPI/Swagger (/api/v1/extensions/docs),
   Optional /ui v3.1 LLM Playground (preserving 100% Headless mode), SDK & MCP tools."""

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


def test_volumes_encrypted_secrets_quick_run_hf_deploy_and_failure_diagnoser(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v31-dx-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Shared Persistent Volumes + Snapshot + K8s PVC Spec
    v = client.post(
        "/api/v1/volumes",
        headers=op_hdr,
        json={"name": "hf-shared-cache", "size_gib": 500, "access_mode": "RWX"},
    )
    assert v.status_code == 201, v.text
    vol = v.json()
    assert vol["k8s_pvc_manifest"]["spec"]["accessModes"] == ["ReadWriteMany"]
    snap = client.post(
        f"/api/v1/volumes/{vol['id']}/snapshot", headers=op_hdr, json={"label": "pre-sft"}
    )
    assert snap.status_code == 201 and snap.json()["label"] == "pre-sft"

    # 2) Encrypted Secrets Vault + Log Automatic Redaction (plaintext never returned in list!)
    sec_val = "hf_super_secret_token_987654321"
    s = client.post(
        "/api/v1/secrets",
        headers=op_hdr,
        json={"name": "HF_TOKEN", "value": sec_val, "description": "Gated model token"},
    )
    assert s.status_code == 201 and s.json()["encrypted"] is True
    assert sec_val not in json.dumps(client.get("/api/v1/secrets", headers=op_hdr).json())
    redacted = client.post(
        "/api/v1/secrets/redact",
        headers=op_hdr,
        json={"text": f"Downloading weights with token={sec_val} done"},
    ).json()
    assert sec_val not in redacted["redacted_text"]
    assert "[REDACTED:HF_TOKEN]" in redacted["redacted_text"]

    # 3) 1-Click Local Run + .gpignore + Secret Env Redaction + Clone
    run_res = client.post(
        "/api/v1/quick/run",
        headers=op_hdr,
        json={
            "name": "sft-quick",
            "command": ["python", "train.py", "--lr", "2e-5"],
            "gpus": 2,
            "files": {"train.py": "print('hi')", "tmp.pyc": "ignored", "model.ckpt": "ignored"},
            "env_packages": ["torch==2.5.0", "transformers"],
            "env_vars": {"LEAK_CHECK": f"Bearer {sec_val}"},
            "volume_ids": [vol["id"]],
            "secret_names": ["HF_TOKEN"],
        },
    )
    assert run_res.status_code == 201, run_res.text
    run_body = run_res.json()
    assert run_body["files_included"] == ["train.py"]
    assert "tmp.pyc" in run_body["files_ignored"]
    assert sec_val not in run_body["env_vars"]["LEAK_CHECK"]

    cloned = client.post(
        f"/api/v1/quick/runs/{run_body['id']}/clone",
        headers=op_hdr,
        json={"gpus": 4, "env_vars": {"LR": "1e-5"}},
    )
    assert cloned.status_code == 201 and cloned.json()["parent_run_id"] == run_body["id"]
    assert cloned.json()["gpus"] == 4

    # 4) 1-Click Hugging Face Model Deploy -> Auto-Sizes FP8 + TP & Registers in /v1/models!
    dep = client.post(
        "/api/v1/quick/deploy-model",
        headers=op_hdr,
        json={"model_ref": "hf://Qwen/Qwen2.5-72B-Instruct", "gpu_sku": "NVIDIA-H100-80GB"},
    )
    assert dep.status_code == 201, dep.text
    dep_body = dep.json()
    assert dep_body["plan"]["inferred_params_b"] == 72.0
    assert dep_body["plan"]["quantization"] == "fp8"
    assert dep_body["plan"]["tensor_parallel_size"] >= 2
    assert dep_body["gateway_registered"] is True
    models = client.get("/v1/models", headers=op_hdr).json()["data"]
    assert any(m["id"] == "qwen2.5-72b-instruct" for m in models)

    # 5) Failed Job Root-Cause Auto-Diagnoser
    diag_oom = client.post(
        "/api/v1/diagnostics/analyze-failure",
        headers=op_hdr,
        json={
            "job_id": run_body["id"],
            "exit_code": 137,
            "log_lines": ["RuntimeError: CUDA out of memory. Tried to allocate 4.00 GiB"],
        },
    ).json()
    assert diag_oom["primary_root_cause"] == "CUDAOutOfMemory"
    assert "gpuctl run --clone" in diag_oom["fix_command"]

    diag_xid = client.post(
        "/api/v1/diagnostics/analyze-failure",
        headers=op_hdr,
        json={"log_lines": ["NVRM: Xid (PCI:0000:10:00): 79, GPU has fallen off the bus."]},
    ).json()
    assert diag_xid["primary_root_cause"] == "NvidiaXidHardwareFault"


def test_anthropic_messages_rerank_key_hard_budget_and_airgapped_experiments(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v31-gw-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # Create a scoped API key with a tight Hard Budget Cap!
    k_res = client.post(
        "/api/v1/api-keys",
        headers=op_hdr,
        json={"name": "claude-code-dev", "scopes": ["inference:only"]},
    )
    assert k_res.status_code == 201, k_res.text
    key_id = k_res.json()["id"]
    raw_key = k_res.json()["api_key"]

    # Set budget cap to 25 uC -> 1st Anthropic call succeeds, later call gets 402 KeyBudgetExceeded!
    b_res = client.put(
        f"/api/v1/api-keys/{key_id}/budget",
        headers=op_hdr,
        json={"budget_limit_microcredits": 25},
    )
    assert b_res.status_code == 200 and b_res.json()["budget_limit_microcredits"] == 25

    # Anthropic /v1/messages using `x-api-key` header (Claude Code / Cursor style)
    m1 = client.post(
        "/v1/messages",
        headers={"x-api-key": raw_key},
        json={
            "model": "qwen2.5-72b-instruct",
            "max_tokens": 64,
            "system": "You are a helpful coding assistant.",
            "messages": [{"role": "user", "content": "Explain CUDA graphs briefly."}],
        },
    )
    assert m1.status_code == 200, m1.text
    assert m1.json()["type"] == "message" and m1.json()["content"][0]["type"] == "text"

    # Second call exceeds 25 uC cap -> HTTP 402!
    m2 = client.post(
        "/v1/messages",
        headers={"x-api-key": raw_key},
        json={
            "model": "qwen2.5-72b-instruct",
            "max_tokens": 64,
            "messages": [{"role": "user", "content": "Another request exceeding cap"}],
        },
    )
    assert m2.status_code == 402 and m2.json()["error"]["type"] == "KeyBudgetExceeded"

    # RAG /v1/rerank (bilingual Korean + English)
    rr = client.post(
        "/v1/rerank",
        headers=op_hdr,
        json={
            "model": "bge-reranker-v2-m3",
            "query": "H100 GPU 스케줄링 백필 알고리즘",
            "documents": [
                "오늘 점심 구내식당 메뉴는 김치찌개입니다.",
                "H100 GPU 클러스터에서 EASY Backfill 스케줄링 알고리즘으로 가동률을 높입니다.",
            ],
            "top_n": 2,
        },
    )
    assert rr.status_code == 200, rr.text
    assert rr.json()["results"][0]["index"] == 1
    assert rr.json()["results"][0]["relevance_score"] > rr.json()["results"][1]["relevance_score"]

    # Air-Gapped Experiment Tracker + Best Checkpoint + Run-vs-Run Diff
    ra = client.post(
        "/api/v1/experiments/runs",
        headers=op_hdr,
        json={
            "experiment_name": "ko-sft",
            "run_name": "lr-2e-5",
            "hyperparams": {"lr": 2e-5, "lora_r": 16},
        },
    ).json()
    rb = client.post(
        "/api/v1/experiments/runs",
        headers=op_hdr,
        json={
            "experiment_name": "ko-sft",
            "run_name": "lr-1e-5",
            "hyperparams": {"lr": 1e-5, "lora_r": 32},
        },
    ).json()
    client.post(
        f"/api/v1/experiments/runs/{ra['id']}/metrics",
        headers=op_hdr,
        json={"step": 100, "values": {"eval_loss": 1.85}, "checkpoint_uri": "s3://ckpt/a-100"},
    )
    client.post(
        f"/api/v1/experiments/runs/{rb['id']}/metrics",
        headers=op_hdr,
        json={"step": 100, "values": {"eval_loss": 1.42}, "checkpoint_uri": "s3://ckpt/b-100"},
    )
    diff = client.post(
        "/api/v1/experiments/diff",
        headers=op_hdr,
        json={"run_a_id": ra["id"], "run_b_id": rb["id"], "primary_metric": "eval_loss"},
    ).json()
    assert diff["winner_run_id"] == rb["id"]
    assert "lr" in diff["changed_hyperparams"]
    assert diff["metric_deltas"]["eval_loss"]["delta_b_minus_a"] < 0

    metrics = client.get("/metrics").text
    assert "gpu_platform_anthropic_messages_total 1" in metrics
    assert "gpu_platform_rerank_requests_total 1" in metrics
    assert "gpu_platform_key_budget_blocks_total 1" in metrics


def test_self_service_notifications_quota_requests_ext_docs_and_headless_ui(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v31-ss-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Personal Notification Subscription & Dispatch
    sub = client.post(
        "/api/v1/notifications/subscriptions",
        headers=op_hdr,
        json={
            "user_id": "researcher-kim",
            "channel": "slack_dm",
            "target": "@kim",
            "events": ["job.oom", "quota_request.resolved"],
        },
    )
    assert sub.status_code == 201

    # 2) Self-Service Temporary Quota Request + 4-Eyes Self-Approval Block + Approval + Auto-Expiry
    qr = client.post(
        "/api/v1/quota-requests",
        headers=op_hdr,
        json={
            "requester": "researcher-kim",
            "team_id": "nlp-lab",
            "extra_gpus": 8,
            "duration_hours": 48,
            "justification": "ACL camera-ready experiments",
        },
    ).json()
    assert qr["status"] == "Pending"

    self_approve = client.post(
        f"/api/v1/quota-requests/{qr['id']}/decide",
        headers=op_hdr,
        json={"approver": "researcher-kim", "decision": "approve"},
    )
    assert self_approve.status_code == 403

    approved = client.post(
        f"/api/v1/quota-requests/{qr['id']}/decide",
        headers=op_hdr,
        json={"approver": "director-lee", "decision": "approve", "note": "Good luck!"},
    )
    assert approved.status_code == 200 and approved.json()["status"] == "Approved"

    # Notification was automatically dispatched to researcher-kim!
    subs_after = client.get(
        "/api/v1/notifications/subscriptions", headers=op_hdr, params={"user_id": "researcher-kim"}
    ).json()["items"]
    assert subs_after[0]["delivered_count"] == 1

    # Auto-expire after 48h
    future_iso = (datetime.now(UTC) + timedelta(hours=72)).isoformat()
    exp = client.post(
        "/api/v1/quota-requests/expire", headers=op_hdr, json={"now_iso": future_iso}
    ).json()
    assert exp["expired_count"] == 1 and qr["id"] in exp["expired_ids"]

    # 3) Executive Summary Report (Markdown + HTML)
    exec_rep = client.post(
        "/api/v1/billing/executive-summary",
        headers=op_hdr,
        json={
            "period": "2026-12",
            "total_carbon_saved_kg": 142.5,
            "teams": [
                {
                    "team": "nlp-lab",
                    "gpu_hours": 1200,
                    "spend_microcredits": 450000,
                    "avg_utilization_pct": 88.0,
                },
                {
                    "team": "vision",
                    "gpu_hours": 400,
                    "spend_microcredits": 150000,
                    "avg_utilization_pct": 72.0,
                },
            ],
        },
    ).json()
    assert exec_rep["total_gpu_hours"] == 1600.0
    assert "# Kube GPU Cloud Executive Summary (2026-12)" in exec_rep["markdown"]
    assert "<table>" in exec_rep["html"]

    # 4) Extensions-Only OpenAPI JSON & Interactive Explorer + Optional /ui v3.1 Playground + Headless Preservation
    ext_spec = client.get("/api/v1/extensions/openapi.json").json()
    assert ext_spec["info"]["version"].startswith(("3.", "4."))
    assert "/v1/messages" in ext_spec["paths"] and "/api/v1/volumes" in ext_spec["paths"]
    ext_html = client.get("/api/v1/extensions/docs")
    assert ext_html.status_code == 200 and "Extensions API Explorer" in ext_html.text

    ui_html = client.get("/ui").text
    assert "v31Playground" in ui_html and "hfDeployBtn" in ui_html and "pgAnthropicBtn" in ui_html
    app_headless = create_app(
        h.service,
        h.db.run,
        "v31-hd-cursor-secret-over-32-bytes-long",
        profile="local",
        ui_enabled=False,
    )
    assert TestClient(app_headless).get("/ui").status_code == 404


def test_v3_1_sdk_mcp_and_cli_ergonomics(h, tmp_path, monkeypatch):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v31-cli-cursor-secret-over-32-bytes-long", profile="local"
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
                "shared_volumes_and_encrypted_secrets_vault",
                "one_click_quick_run_clone_and_hf_deploy",
                "failure_root_cause_auto_diagnoser",
                "anthropic_messages_rerank_and_key_hard_budget",
                "air_gapped_experiment_tracker_and_diff",
                "self_service_notifications_quota_requests_and_ext_docs",
            ):
                assert feat in ver["features"]

            mcp = GpuCloudMcpServer(sdk)
            r_dep = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_deploy_hf_model",
                        "arguments": {"model_ref": "hf://meta-llama/Llama-3.3-70B-Instruct"},
                    },
                }
            )
            assert r_dep is not None and r_dep["result"]["isError"] is False
            assert (
                json.loads(r_dep["result"]["content"][0]["text"])["served_model_id"]
                == "llama-3.3-70b-instruct"
            )

        # CLI Multi-Context, `gpuctl top`, `gpuctl deploy`, and `gpuctl diagnose`
        monkeypatch.setenv("GPU_PLATFORM_CONTEXT_FILE", str(tmp_path / "contexts.json"))
        runner = CliRunner()
        r_ctx = runner.invoke(
            cli_app, ["context", "add", "lab", "--url", base_url, "--api-key", h.operator]
        )
        assert r_ctx.exit_code == 0 and '"current": "lab"' in r_ctx.output

        r_top = runner.invoke(cli_app, ["--url", base_url, "--api-key", h.operator, "top"])
        assert r_top.exit_code == 0 and (
            '"version": "3.' in r_top.output or '"version": "4.' in r_top.output
        )

        r_diag = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "diagnose",
                "--log-text",
                "NCCL WARN Watchdog caught collective timeout",
            ],
        )
        assert r_diag.exit_code == 0 and "NCCLTimeoutOrFabricError" in r_diag.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
