"""End-to-end tests for v3.7.0 Freedom, Versatility & Everyday Power Edition:
1) No-Code IF-THEN Event Automation Rule Engine + Custom Blueprint Studio + In-House AI Demo App Hosting (Scale-to-Zero)
   + Distributed GPU Batch Map-Reduce Pipeline Engine,
2) Multi-Model VRAM Bin-Packing (FFD) + Dynamic LoRA Hot-Swap Pool + Shareable Snapshots & 1-Click Fork (with TTL)
   + Calendar Smart Free-Slot Finder (with auto_book) + Cost-Center Official Invoices (HTML + SHA-256)
   + 4-Eyes Credit Top-Up Requests (403 SelfApprovalForbidden -> Approve increases Team Budget Cap),
3) Cross-Tenant Isolation, Prometheus 4 new counters, `/ui` `#v37FreedomSuite`, Python SDK, 5 MCP tools & CLI parity."""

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


def test_freedom_automations_custom_blueprints_apps_and_batch_pipeline(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v37-free-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    tenant_a = str(uuid4())
    tenant_b = str(uuid4())
    _, key_a = app.state.api_key_store.create(
        tenant_id=tenant_a, owner_id="alice", name="v37-a", scopes=["*"]
    )
    _, key_b = app.state.api_key_store.create(
        tenant_id=tenant_b, owner_id="mallory", name="v37-b", scopes=["*"]
    )
    hdr_a = {"Authorization": f"Bearer {key_a}"}
    hdr_b = {"Authorization": f"Bearer {key_b}"}

    # 1) No-Code IF-THEN Event Automation Rule Engine
    r_rule = client.post(
        "/api/v1/automations/rules",
        headers=hdr_a,
        json={
            "name": "overheat-alert",
            "trigger_event": "gpu.telemetry",
            "condition_field": "gpu_temp_c",
            "operator": ">=",
            "threshold": 82,
            "action_type": "dispatch_webhook",
        },
    )
    assert r_rule.status_code == 201
    rule_id = r_rule.json()["id"]

    ev_hit = client.post(
        "/api/v1/automations/evaluate",
        headers=hdr_a,
        json={"event_type": "gpu.telemetry", "metrics": {"gpu_temp_c": 87}, "dry_run": False},
    ).json()
    assert ev_hit["matched_count"] == 1
    assert ev_hit["actions"][0]["executed"] is True

    ev_miss = client.post(
        "/api/v1/automations/evaluate",
        headers=hdr_a,
        json={"event_type": "gpu.telemetry", "metrics": {"gpu_temp_c": 65}, "dry_run": False},
    ).json()
    assert ev_miss["matched_count"] == 0

    # Cross-tenant isolation on rules
    assert client.get("/api/v1/automations/rules", headers=hdr_b).json()["items"] == []
    assert client.delete(f"/api/v1/automations/rules/{rule_id}", headers=hdr_b).status_code == 404

    # 2) Custom Blueprint Studio (Org/Team App Store) + Parameterized Launch
    bp = client.post(
        "/api/v1/blueprints/custom",
        headers=hdr_a,
        json={
            "slug": "keti-ko-ocr",
            "title": "KETI Korean OCR Training Kit",
            "image": "nvcr.io/nvidia/pytorch:25.01-py3",
            "command": ["python", "train_ocr.py", "--dataset", "{dataset}"],
            "default_gpus": 2,
            "parameters_schema": {"dataset": {"type": "string", "default": "ko-docs-v2"}},
        },
    )
    assert bp.status_code == 201
    bp_id = bp.json()["id"]

    launched = client.post(
        f"/api/v1/blueprints/custom/{bp_id}/launch",
        headers=hdr_a,
        json={"parameters": {"dataset": "ko-invoices-2026"}, "gpus": 2, "hours": 3},
    )
    assert launched.status_code == 200
    assert "ko-invoices-2026" in launched.json()["rendered_command"]
    assert "submitted_run" in launched.json()
    assert client.get("/api/v1/blueprints/custom", headers=hdr_b).json()["items"] == []

    # 3) In-House AI Demo App Hosting (Gradio + Scale-to-Zero sleep/wake)
    dep = client.post(
        "/api/v1/apps",
        headers=hdr_a,
        json={
            "name": "Korean Rag Demo",
            "framework": "gradio",
            "gpu_count": 1,
            "scale_to_zero_idle_min": 15,
        },
    )
    assert dep.status_code == 201
    app_id = dep.json()["id"]
    assert dep.json()["port"] == 7860
    assert f"/apps/{app_id}/" in dep.json()["share_url"]

    slept = client.post(f"/api/v1/apps/{app_id}/sleep", headers=hdr_a).json()
    assert slept["state"] == "Sleeping"
    assert slept["k8s_deployment_manifest"]["spec"]["replicas"] == 0
    woke = client.post(f"/api/v1/apps/{app_id}/wake", headers=hdr_a).json()
    assert woke["state"] == "Running"
    assert client.get("/api/v1/apps", headers=hdr_b).json()["items"] == []

    # 4) Distributed GPU Batch Map-Reduce Pipeline Engine
    bj = client.post(
        "/api/v1/batch-jobs",
        headers=hdr_a,
        json={
            "name": "pdf-ocr-50k",
            "task_type": "pdf_ocr",
            "total_items": 500,
            "chunk_size": 100,
            "worker_gpus": 4,
        },
    )
    assert bj.status_code == 201
    bj_id = bj.json()["id"]
    assert bj.json()["total_chunks"] == 5

    adv1 = client.post(
        f"/api/v1/batch-jobs/{bj_id}/advance",
        headers=hdr_a,
        json={"completed_delta": 3, "failed_delta": 1, "elapsed_seconds": 15.0},
    ).json()
    assert adv1["progress_pct"] == 60.0 and adv1["retried_chunks"] == 1
    adv2 = client.post(
        f"/api/v1/batch-jobs/{bj_id}/advance",
        headers=hdr_a,
        json={"completed_delta": 2, "elapsed_seconds": 25.0},
    ).json()
    assert adv2["status"] == "Completed" and adv2["progress_pct"] == 100.0

    # Prometheus counters
    metrics = client.get("/metrics").text
    assert "gpu_platform_automation_triggers_total 1" in metrics
    assert "gpu_platform_hosted_apps_total 1" in metrics
    assert "gpu_platform_batch_chunks_completed_total 5" in metrics


def test_vram_packing_lora_pool_shares_smart_slots_and_invoices_topup(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v37-pack-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Multi-Model VRAM Bin-Packing: 4 models (28+6+5+8 = 47 GiB) pack onto 1 H100 (75% GPU savings!)
    packed = client.post(
        "/api/v1/serving-fleet/pack",
        headers=op_hdr,
        json={
            "gpu_sku": "NVIDIA-H100-80GB",
            "safety_headroom_pct": 10.0,
            "models": [
                {"name": "llama3-8b", "kind": "llm", "vram_gib": 16, "kv_cache_gib": 12},
                {"name": "bge-m3", "kind": "embedding", "vram_gib": 4, "kv_cache_gib": 2},
                {"name": "bge-reranker", "kind": "reranker", "vram_gib": 4, "kv_cache_gib": 1},
                {"name": "whisper-v3-turbo", "kind": "audio", "vram_gib": 6, "kv_cache_gib": 2},
            ],
        },
    )
    assert packed.status_code == 200
    pb = packed.json()
    assert pb["gpus_before_packing"] == 4
    assert pb["gpus_after_packing"] == 1
    assert pb["gpu_savings_pct"] == 75.0

    # 2) Dynamic LoRA Hot-Swap LRU Pool
    pool = client.post(
        "/api/v1/serving-fleet/lora-pool",
        headers=op_hdr,
        json={
            "max_vram_gib": 2.0,
            "adapters": [
                {"adapter_id": "finance-lora", "size_gib": 1.2, "requests_1h": 500},
                {"adapter_id": "legal-lora", "size_gib": 0.7, "requests_1h": 300},
                {"adapter_id": "rare-lora", "size_gib": 0.8, "requests_1h": 5},
            ],
        },
    ).json()
    assert len(pool["hot_adapters"]) == 2
    assert pool["evicted_adapters"][0]["adapter_id"] == "rare-lora"

    # 3) Shareable Experiment Snapshot + 1-Click Fork
    sh = client.post(
        "/api/v1/shares",
        headers=op_hdr,
        json={
            "title": "qwen-sft-best-run",
            "kind": "experiment",
            "payload": {"command": ["python", "train.py", "--lr", "1e-5"], "gpus": 2},
            "ttl_hours": 48,
        },
    )
    assert sh.status_code == 201
    sh_id = sh.json()["id"]
    assert client.get(f"/api/v1/shares/{sh_id}", headers=op_hdr).status_code == 200
    forked = client.post(f"/api/v1/shares/{sh_id}/fork", headers=op_hdr, json={})
    assert forked.status_code == 201
    assert forked.json()["fork_count"] == 1
    assert "submitted_run" in forked.json()

    # 4) Calendar Smart Free-Slot Finder (+ auto_book!)
    slots = client.post(
        "/api/v1/reservations/calendar/find-slots",
        headers=op_hdr,
        json={
            "gpu_sku": "NVIDIA-H100-80GB",
            "gpu_count": 4,
            "duration_hours": 4,
            "lookahead_days": 2,
            "auto_book": True,
            "title": "Auto-Booked Slot",
        },
    )
    assert slots.status_code == 200
    sb = slots.json()
    assert sb["slots_found"] >= 1
    assert sb["booked_reservation_id"]

    # 5) Official Cost-Center Invoice (HTML + SHA-256) + 4-Eyes Credit Top-Up Request
    inv = client.post(
        "/api/v1/billing/invoices/generate",
        headers=op_hdr,
        json={
            "team_id": "vision-core",
            "cost_center": "CC-2026-KETI",
            "grant_code": "NRF-2026-001",
            "discount_pct": 10.0,
            "vat_pct": 10.0,
            "line_items": [
                {
                    "description": "H100 Training",
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "gpu_hours": 10,
                    "unit_microcredits": 3100,
                }
            ],
        },
    )
    assert inv.status_code == 201
    ib = inv.json()
    assert ib["subtotal_microcredits"] == 31000
    assert ib["discount_microcredits"] == 3100
    assert ib["vat_microcredits"] == 2790
    assert ib["total_microcredits"] == 30690
    assert len(ib["invoice_sha256"]) == 64
    assert "Kube GPU Cloud Official Invoice" in ib["printable_html"]

    # Seed team cap then test 4-Eyes Credit Top-Up
    client.put(
        "/api/v1/budgets/team-caps",
        headers=op_hdr,
        json={"team_id": "vision-core", "monthly_limit_microcredits": 100_000},
    )
    tu = client.post(
        "/api/v1/billing/topup-requests",
        headers=op_hdr,
        json={
            "requester": "alice",
            "team_id": "vision-core",
            "amount_microcredits": 50_000,
            "reason": "Q4 training burst",
        },
    ).json()
    # Self-approval MUST be blocked (403 SelfApprovalForbidden)
    self_app = client.post(
        f"/api/v1/billing/topup-requests/{tu['id']}/decide",
        headers=op_hdr,
        json={"approver": "alice", "decision": "approve"},
    )
    assert self_app.status_code == 403

    # Distinct approver succeeds and automatically increases team cap to 150,000!
    ok_app = client.post(
        f"/api/v1/billing/topup-requests/{tu['id']}/decide",
        headers=op_hdr,
        json={"approver": "finance-director", "decision": "approve"},
    )
    assert ok_app.status_code == 200 and ok_app.json()["status"] == "Approved"
    caps = client.get("/api/v1/budgets/team-caps", headers=op_hdr).json()["items"]
    vc = next(c for c in caps if c["team_id"] == "vision-core")
    assert vc["monthly_limit_microcredits"] == 150_000

    assert "gpu_platform_invoices_issued_total 1" in client.get("/metrics").text


def test_v3_7_ui_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v37-sdk-cursor-secret-over-32-bytes-long", profile="local"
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
            assert ver["version"].startswith(("3.7.", "4."))
            for feat in (
                "no_code_if_then_automation_rules_and_custom_blueprints",
                "in_house_ai_demo_app_hosting_with_scale_to_zero",
                "distributed_gpu_batch_map_reduce_pipeline",
                "multi_model_vram_bin_packing_and_lora_hotswap",
                "shareable_snapshots_smart_slots_and_cost_center_invoices",
            ):
                assert feat in ver["features"]

            mcp = GpuCloudMcpServer(sdk)
            for tn, ta in (
                (
                    "gpu_eval_automation_rules",
                    {"event_type": "gpu.telemetry", "metrics": {"gpu_temp_c": 85}},
                ),
                ("gpu_deploy_app", {"name": "mcp-gradio", "framework": "gradio"}),
                (
                    "gpu_pack_serving_models",
                    {"models": [{"name": "m1", "vram_gib": 16}, {"name": "m2", "vram_gib": 8}]},
                ),
                ("gpu_find_calendar_slots", {"gpu_count": 2, "duration_hours": 2}),
                (
                    "gpu_generate_invoice",
                    {"team_id": "mcp-team", "cost_center": "CC-01", "line_items": []},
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

        runner = CliRunner()
        r_apps = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "apps", "list"]
        )
        assert r_apps.exit_code == 0 and '"mcp-gradio"' in r_apps.output
        r_slots = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "calendar", "find-slots"]
        )
        assert r_slots.exit_code == 0 and '"recommended_slots"' in r_slots.output
        r_inv = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "invoices", "list"]
        )
        assert r_inv.exit_code == 0 and '"mcp-team"' in r_inv.output

        assert "v37FreedomSuite" in TestClient(app).get("/ui").text
    finally:
        server.should_exit = True
        thread.join(timeout=5)
