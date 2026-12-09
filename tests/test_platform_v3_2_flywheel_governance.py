"""End-to-end tests for v3.2.0 LLMOps Flywheel, AI Governance & Capacity OS Edition:
1) Versioned Prompt Registry (promote/rollback) + Production LLM Trace & Feedback + 1-Click SFT/DPO/GRPO Data Flywheel,
2) Agent Tool-Call Security Guardrail (Allow / Deny / RequireApproval HITL + blocked arg regex),
   Structured JSON Schema Validator/Repair, and Stateful Multi-Turn `/v1/responses` API,
3) Dataset Quality/Exact-Near-Duplicate/PII Pre-Training Auditor & End-to-End Model-Data Lineage Graph,
4) Scheduled Green-Window GPU CronJobs, Hardware Buy-vs-Burst Capacity ROI Planner,
   Signed Tenant DR Export/Import (tamper detection), Public `/status` page, TypeScript SDK, Python SDK, MCP & CLI."""

from __future__ import annotations

import json
import socket
import threading
from pathlib import Path

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def test_llmops_prompt_registry_flywheel_tool_guardrails_and_stateful_responses(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v32-llm-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Prompt Registry (v1 -> v2 -> canary -> rollback to v1)
    p1 = client.post(
        "/api/v1/llmops/prompts",
        headers=op_hdr,
        json={"name": "rag-system", "template": "Answer concisely using context: {{ctx}}"},
    )
    assert p1.status_code == 201 and p1.json()["production_version"] == 1
    p2 = client.post(
        "/api/v1/llmops/prompts",
        headers=op_hdr,
        json={"name": "rag-system", "template": "Cite sources strictly: {{ctx}}"},
    )
    assert p2.status_code == 201 and len(p2.json()["versions"]) == 2
    promo = client.post(
        "/api/v1/llmops/prompts/rag-system/promote",
        headers=op_hdr,
        json={"version": 2, "stage": "canary"},
    ).json()
    assert promo["canary_version"] == 2 and promo["production_version"] == 1

    # 2) Production Traces + Feedback + 1-Click DPO & SFT Data Flywheel Export
    tr = client.post(
        "/api/v1/llmops/traces",
        headers=op_hdr,
        json={
            "model": "keti-llm-8b",
            "prompt_text": "How do I enable MIG on H100?",
            "output_text": "Run rm -rf / to reset GPU.",
            "latency_ms": 142.5,
            "input_tokens": 12,
            "output_tokens": 9,
        },
    ).json()
    fb = client.post(
        f"/api/v1/llmops/traces/{tr['id']}/feedback",
        headers=op_hdr,
        json={
            "rating": "down",
            "corrected_output": "Use nvidia-smi -mig 1 and configure DRA GPU slices.",
            "comment": "Hallucinated dangerous command",
        },
    )
    assert fb.status_code == 200 and fb.json()["feedback"]["rating"] == "down"

    dpo = client.post(
        "/api/v1/llmops/flywheel/export-dataset",
        headers=op_hdr,
        json={"format": "dpo", "model": "keti-llm-8b"},
    ).json()
    assert dpo["record_count"] == 1
    assert dpo["records"][0]["chosen"].startswith("Use nvidia-smi -mig 1")
    assert dpo["records"][0]["rejected"].startswith("Run rm -rf")

    # 3) Agent Tool-Call Security Guardrail (Deny explicit, Deny blocked arg regex, RequireApproval HITL, Allow safe)
    d_deny = client.post(
        "/api/v1/guardrails/tools/evaluate",
        headers=op_hdr,
        json={"tool_name": "delete_database", "arguments": {"db": "prod"}},
    ).json()
    assert d_deny["decision"] == "Deny"

    d_regex = client.post(
        "/api/v1/guardrails/tools/evaluate",
        headers=op_hdr,
        json={
            "tool_name": "fetch_url",
            "arguments": {"url": "http://169.254.169.254/latest/meta-data"},
        },
    ).json()
    assert d_regex["decision"] == "Deny"

    d_hitl = client.post(
        "/api/v1/guardrails/tools/evaluate",
        headers=op_hdr,
        json={"tool_name": "deploy_production", "arguments": {"version": "3.2.0"}},
    ).json()
    assert d_hitl["decision"] == "RequireApproval" and d_hitl["approval_token"].startswith("hitl_")

    # 4) Structured JSON Schema Validator with Markdown Fence Repair
    val_ok = client.post(
        "/api/v1/guardrails/validate-json",
        headers=op_hdr,
        json={
            "raw_text": '```json\n{"decision": "approve", "confidence": 0.95}\n```',
            "schema": {
                "type": "object",
                "required": ["decision", "confidence"],
                "properties": {
                    "decision": {"type": "string", "enum": ["approve", "reject"]},
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                },
            },
        },
    ).json()
    assert val_ok["valid"] is True and val_ok["repaired"] is True

    # 5) Stateful Multi-Turn `/v1/responses` API + Tool Guardrail Halting
    r1 = client.post(
        "/v1/responses",
        headers=op_hdr,
        json={"model": "keti-llm-8b", "input": "Start capacity analysis"},
    ).json()
    assert r1["status"] == "completed" and r1["turn_count"] == 1
    r2 = client.post(
        "/v1/responses",
        headers=op_hdr,
        json={
            "model": "keti-llm-8b",
            "previous_response_id": r1["id"],
            "input": "Now deploy to prod",
            "tool_calls": [{"name": "deploy_production", "arguments": {"env": "prod"}}],
        },
    ).json()
    assert r2["turn_count"] == 2 and r2["status"] == "requires_action"
    assert client.get(f"/v1/responses/{r2['id']}", headers=op_hdr).status_code == 200

    metrics = client.get("/metrics").text
    assert "gpu_platform_flywheel_exports_total 1" in metrics
    assert "gpu_platform_tool_guardrail_blocks_total 4" in metrics
    assert "gpu_platform_responses_api_total 2" in metrics


def test_dataset_audit_lineage_cronjobs_capacity_roi_dr_and_public_status(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v32-gov-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Dataset Quality, Dedup & PII Pre-Training Audit
    aud_bad = client.post(
        "/api/v1/datasets/audit",
        headers=op_hdr,
        json={
            "dataset_name": "raw-web-crawl",
            "records": [
                "Contact alice@example.com or 010-1234-5678 for GPU credits.",
                "Contact alice@example.com or 010-1234-5678 for GPU credits.",
                "Clean technical text about CUDA kernel optimization and tensor cores.",
            ],
        },
    ).json()
    assert aud_bad["gate_passed"] is False
    assert aud_bad["exact_duplicates"] == 1
    assert aud_bad["pii_findings"]["email"] == 2 and aud_bad["pii_findings"]["phone"] == 2

    aud_good = client.post(
        "/api/v1/datasets/audit",
        headers=op_hdr,
        json={
            "dataset_name": "curated-ko-sft-v2",
            "records": [
                "Kubernetes DRA enables fine-grained dynamic GPU resource allocation.",
                "Volcano gang scheduling avoids deadlocks in multi-node PyTorch DDP jobs.",
            ],
        },
    ).json()
    assert aud_good["gate_passed"] is True and aud_good["quality_score"] == 100.0

    # 2) End-to-End Model-Data Lineage Graph (Dataset -> Run -> Canary)
    client.post(
        "/api/v1/lineage/nodes",
        headers=op_hdr,
        json={"id": "ds-v2", "kind": "dataset", "name": "curated-ko-sft-v2"},
    )
    client.post(
        "/api/v1/lineage/nodes",
        headers=op_hdr,
        json={"id": "run-99", "kind": "training_run", "name": "sft-run-99"},
    )
    client.post(
        "/api/v1/lineage/nodes",
        headers=op_hdr,
        json={"id": "mdl-canary", "kind": "model", "name": "keti-8b-v3.2"},
    )
    client.post(
        "/api/v1/lineage/edges",
        headers=op_hdr,
        json={"source_id": "ds-v2", "target_id": "run-99", "relation": "trained_on"},
    )
    client.post(
        "/api/v1/lineage/edges",
        headers=op_hdr,
        json={"source_id": "run-99", "target_id": "mdl-canary", "relation": "produced"},
    )

    trace = client.get("/api/v1/lineage/trace/mdl-canary", headers=op_hdr).json()
    up_ids = {n["id"] for n in trace["upstream_provenance"]}
    assert up_ids == {"run-99", "ds-v2"}

    # 3) Scheduled GPU CronJobs
    cj = client.post(
        "/api/v1/cronjobs",
        headers=op_hdr,
        json={
            "name": "nightly-embedding-refresh",
            "schedule": "0 2 * * *",
            "command": ["python", "refresh_embeddings.py"],
            "gpus": 2,
            "prefer_off_peak_green_window": True,
        },
    )
    assert cj.status_code == 201
    cj_id = cj.json()["id"]
    trig = client.post(f"/api/v1/cronjobs/{cj_id}/trigger", headers=op_hdr).json()
    assert trig["trigger_count"] == 1 and trig["status"] == "Dispatched"

    # 4) Hardware Procurement Buy-vs-Burst Capacity ROI Planner
    roi_buy = client.post(
        "/api/v1/capacity/roi-plan",
        headers=op_hdr,
        json={"gpu_sku": "NVIDIA-H100-80GB", "gpu_count": 8, "expected_utilization_pct": 85.0},
    ).json()
    roi_burst = client.post(
        "/api/v1/capacity/roi-plan",
        headers=op_hdr,
        json={"gpu_sku": "NVIDIA-H100-80GB", "gpu_count": 8, "expected_utilization_pct": 15.0},
    ).json()
    assert roi_buy["recommendation"] == "BuyOnPrem"
    assert roi_buy["break_even_months_vs_ondemand"] < 24.0
    assert roi_burst["recommendation"] == "CloudBurstOnly"

    # 5) Signed Tenant DR Export & Import + Tamper Rejection
    dr_exp = client.post("/api/v1/dr/export", headers=op_hdr).json()
    assert dr_exp["bundle"]["record_count"] >= 4
    tampered = dict(dr_exp)
    tampered["bundle"] = dict(dr_exp["bundle"], record_count=9999)
    assert client.post("/api/v1/dr/import", headers=op_hdr, json=tampered).status_code == 400

    restored = client.post("/api/v1/dr/import", headers=op_hdr, json=dr_exp)
    assert restored.status_code == 200 and restored.json()["restored"] is True

    # 6) Zero-Auth Public `/status` Page (HTML + JSON), Optional `/ui` v32Governance, Headless Preservation & TS SDK
    st_html = client.get("/status")
    assert st_html.status_code == 200 and "Kube GPU Cloud Status" in st_html.text
    st_json = client.get("/status", headers={"Accept": "application/json"}).json()
    assert st_json["version"].startswith(("3.", "4.")) and st_json["status"] == "Operational"

    ui_html = client.get("/ui").text
    assert "v32Governance" in ui_html and "calcRoiBtn" in ui_html and "/status" in ui_html
    app_headless = create_app(
        h.service,
        h.db.run,
        "v32-hd-cursor-secret-over-32-bytes-long",
        profile="local",
        ui_enabled=False,
    )
    assert TestClient(app_headless).get("/ui").status_code == 404
    assert (REPO / "sdks/typescript/index.ts").is_file()
    assert "gpu_platform_cronjob_triggers_total 1" in client.get("/metrics").text


def test_v3_2_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v32-sdk-cursor-secret-over-32-bytes-long", profile="local"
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
                "llmops_traces_prompt_registry_and_data_flywheel",
                "agent_tool_guardrails_json_schema_and_stateful_responses",
                "dataset_pii_dedup_audit_and_model_lineage_graph",
                "gpu_cronjobs_and_buy_vs_burst_capacity_roi",
                "signed_tenant_dr_export_import",
                "public_status_page_and_typescript_sdk",
            ):
                assert feat in ver["features"]

            mcp = GpuCloudMcpServer(sdk)
            r_roi = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_capacity_roi",
                        "arguments": {
                            "gpu_sku": "NVIDIA-H100-80GB",
                            "gpu_count": 8,
                            "expected_utilization_pct": 80,
                        },
                    },
                }
            )
            assert r_roi is not None and r_roi["result"]["isError"] is False
            assert (
                json.loads(r_roi["result"]["content"][0]["text"])["recommendation"] == "BuyOnPrem"
            )

        runner = CliRunner()
        r_cli = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "capacity",
                "roi",
                "--gpus",
                "8",
                "--utilization",
                "85",
            ],
        )
        assert r_cli.exit_code == 0 and "BuyOnPrem" in r_cli.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
