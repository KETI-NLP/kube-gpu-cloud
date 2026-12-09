"""End-to-end tests for v2.1.0 Complete Edition across all 6 axes:
1) OpenAI Response Cache (0 microcredits HIT), Model Fallback Chain & Per-Key RPM/TPM Quotas,
2) Hyperparameter Sweeps (median early-stopping), Idle GPU Backfill Packing & Elastic Scaling Planner,
3) Dynamic Per-Workload NetworkPolicy + Confidential GPU Overlay & 1-Click SOC2/ISO27001 Compliance Bundle,
4) Non-Destructive Chaos Resilience Drill & Carbon-Aware FinOps Energy/CO2e Report,
5) Ergonomic `GpuCloud` Python SDK, `gpuctl doctor` & GitOps CRDs validation."""

from __future__ import annotations

import http.server
import json
import threading
from pathlib import Path

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import TENANT
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform.transport.openai_gateway import ModelBackend, ScaleToZeroTracker
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client.sdk import GpuCloud
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def test_openai_response_cache_model_fallback_and_per_key_tpm_rpm(h):
    calls = {"fallback": 0}

    class FallbackServer(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            req_body = json.loads(self.rfile.read(length))
            calls["fallback"] += 1
            resp = {
                "id": "chatcmpl-fb",
                "object": "chat.completion",
                "model": req_body.get("model"),
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": "served-by-fallback"}}
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
            }
            raw = json.dumps(resp).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, format, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FallbackServer)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    try:
        tracker = ScaleToZeroTracker(
            {
                "primary-70b": ModelBackend(
                    model_id="primary-70b",
                    upstream_url="http://127.0.0.1:9",  # intentionally unreachable!
                    fallback_models=["backup-8b"],
                    replicas=1,
                ),
                "backup-8b": ModelBackend(
                    model_id="backup-8b",
                    upstream_url=f"http://127.0.0.1:{port}",
                    replicas=1,
                ),
            }
        )
        app = create_app(
            h.service,
            h.db.run,
            "test-cursor-secret-that-is-over-32-bytes",
            openai_tracker=tracker,
        )
        with TestClient(app) as client:
            # 1) Create scoped API key with strict rpm_limit=2
            k = client.post(
                "/api/v1/api-keys",
                json={"name": "limited-app", "scopes": ["inference:only"], "rpm_limit": 2},
                headers=h.headers,
            ).json()["api_key"]
            kh = {"Authorization": f"Bearer {k}"}
            payload = {
                "model": "primary-70b",
                "temperature": 0.0,
                "messages": [{"role": "user", "content": "What is Kubernetes DRA?"}],
            }

            # 2) First call fails over from primary-70b -> backup-8b (cache MISS)
            r1 = client.post("/v1/chat/completions", json=payload, headers=kh)
            assert r1.status_code == 200
            assert r1.headers["x-gpu-platform-cache"] == "MISS"
            assert r1.headers["x-gpu-platform-fallback-model"] == "backup-8b"
            assert calls["fallback"] == 1

            # 3) Identical second call returns Cache HIT with 0 microcredits & 0 upstream calls!
            r2 = client.post("/v1/chat/completions", json=payload, headers=kh)
            assert r2.status_code == 200
            assert r2.headers["x-gpu-platform-cache"] == "HIT"
            assert r2.headers["x-gpu-platform-estimated-microcredits"] == "0"
            assert calls["fallback"] == 1
            assert "gpu_platform_openai_cache_hits_total 1" in client.get("/metrics").text

            # 4) Third call within same minute exceeds rpm_limit=2 -> 429 KeyQuotaExceeded!
            r3 = client.post("/v1/chat/completions", json=payload, headers=kh)
            assert r3.status_code == 429
            assert r3.json()["error"]["code"] == "KeyQuotaExceeded"
    finally:
        srv.shutdown()
        srv.server_close()


def test_sweeps_early_stopping_backfill_and_elastic_scaling(h):
    app = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app) as client:
        sw = client.post(
            "/api/v1/sweeps",
            json={
                "name": "lr-sweep-v1",
                "metric_name": "val_loss",
                "goal": "minimize",
                "gpus_per_trial": 2,
                "trials": [{"lr": 1e-4}, {"lr": 3e-4}, {"lr": 1e-2}, {"lr": 5e-5}],
            },
            headers=h.headers,
        )
        assert sw.status_code == 201
        sid = sw.json()["id"]

        # Report two strong trials at step 100 (median = 1.05)
        assert (
            client.post(
                f"/api/v1/sweeps/{sid}/report-trial",
                json={"trial_id": "trial-001", "step": 100, "metric_value": 1.0},
                headers=h.headers,
            ).json()["early_stopped"]
            is False
        )
        assert (
            client.post(
                f"/api/v1/sweeps/{sid}/report-trial",
                json={"trial_id": "trial-002", "step": 100, "metric_value": 1.1},
                headers=h.headers,
            ).json()["early_stopped"]
            is False
        )

        # Diverging 3rd trial (loss=2.8 >> 1.05 * 1.15) is automatically EarlyStopped freeing 2 GPUs!
        rep3 = client.post(
            f"/api/v1/sweeps/{sid}/report-trial",
            json={"trial_id": "trial-003", "step": 100, "metric_value": 2.8},
            headers=h.headers,
        ).json()
        assert rep3["early_stopped"] is True and rep3["gpus_freed"] == 2

        # Idle backfill packs remaining Pending trial-004 (2 GPUs) into 3 idle cluster GPUs!
        bf = client.post(
            "/api/v1/sweeps/backfill-plan", json={"idle_cluster_gpus": 3}, headers=h.headers
        ).json()
        assert bf["allocated_backfill_gpus"] == 2
        assert bf["scheduled_trials"][0]["trial_id"] == "trial-004"

        # Elastic scaling planner scales up 2 -> 4 GPUs when checkpoint is ready & 4 free GPUs exist
        el = client.post(
            "/api/v1/elastic/plan",
            json={
                "running_gpus": 2,
                "min_gpus": 2,
                "max_gpus": 8,
                "free_cluster_gpus": 4,
                "checkpoint_ready": True,
                "step_gpus": 2,
            },
            headers=h.headers,
        ).json()
        assert el["action"] == "scale_up" and el["target_gpus"] == 6


def test_dynamic_netpol_confidential_gpu_compliance_bundle_chaos_and_carbon(h):
    init_platform_extensions(h.dsn)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}
    app = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app) as client:
        # 1) Dynamic NetworkPolicy + Confidential GPU overlay
        np_res = client.post(
            "/api/v1/security/network-policy/render",
            json={
                "namespace": "team-ml",
                "workload_id": "wl-secret-train",
                "allowed_egress_cidrs": ["10.20.0.0/16"],
                "confidential_gpu": True,
            },
            headers=h.headers,
        )
        assert np_res.status_code == 200
        np_body = np_res.json()
        assert np_body["internet_egress_blocked"] is True
        assert np_body["confidential_gpu_enforced"] is True
        assert np_body["pod_security_overlay"]["runtimeClassName"] == "nvidia-cc"

        # 2) 1-Click Signed Compliance Bundle (SOC2-Type2)
        cb = client.post(
            "/api/v1/compliance/bundle",
            json={"framework": "SOC2-Type2", "hmac_secret": "auditor-secret"},
            headers=h.headers,
        ).json()
        assert cb["bundle"]["framework"] == "SOC2-Type2"
        assert cb["bundle"]["database_and_ledger"]["schema_migrations"] == 68
        assert len(cb["bundle_sha256"]) == 64 and len(cb["bundle_hmac_sha256"]) == 64

        # 3) Non-Destructive Chaos Resilience Drill (Admin)
        drill = client.post("/api/v1/ops/chaos/drill", headers=op_hdr).json()
        assert drill["passed"] is True and drill["probes_passed"] == drill["probes_total"] == 4

        # 4) Carbon-Aware FinOps Report
        carbon = client.post(
            "/api/v1/finops/carbon-report",
            json={
                "region": "kr-seoul",
                "workloads": [
                    {
                        "workload_id": "train-1",
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "gpus": 4,
                        "duration_hours": 10.0,
                    }
                ],
            },
            headers=h.headers,
        ).json()
        assert carbon["total_energy_kwh"] > 30.0
        assert carbon["total_carbon_kg_co2e"] > 10.0
        assert carbon["green_region_comparison"]["potential_reduction_pct"] > 80.0


def test_gpucloud_python_sdk_gpuctl_doctor_and_gitops_crds(h):
    # Verify GitOps CRD YAML exists and defines all 3 CRDs
    crd_text = (REPO / "deploy/gpu-platform/crds/gpu-platform-crds.yaml").read_text()
    assert "gpuworkspaces.platform.keti-nlp.io" in crd_text
    assert "gpureservations.platform.keti-nlp.io" in crd_text
    assert "modelartifacts.platform.keti-nlp.io" in crd_text

    app = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    _, key = app.state.api_key_store.create(
        tenant_id=str(TENANT),
        owner_id="00000000-0000-0000-0000-000000000001",
        name="sdk-doctor-key",
        scopes=["monitoring:read", "billing:read", "compliance:read", "sweeps:manage", "ops:admin"],
    )
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        pass
    port = server.servers[0].sockets[0].getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    runner = CliRunner()
    try:
        # 1) Ergonomic Python `GpuCloud` SDK
        with GpuCloud(url=base_url, api_key=key) as sdk:
            assert sdk.version()["version"].startswith(("2.", "3.", "4."))
            assert sdk.slo()["slo_healthy"] is True
            assert (
                sdk.export_compliance_bundle()["bundle"]["database_and_ledger"]["schema_migrations"]
                == 68
            )
            assert sdk.run_chaos_drill()["passed"] is True
            assert (
                sdk.carbon_report([{"workload_id": "w1", "gpus": 2, "duration_hours": 2}])[
                    "total_energy_kwh"
                ]
                > 0
            )

        # 2) `gpuctl doctor`, `compliance bundle`, `billing carbon`, `chaos-drill`
        r_doc = runner.invoke(cli_app, ["--url", base_url, "--api-key", key, "doctor"])
        assert r_doc.exit_code == 0, r_doc.stdout + r_doc.stderr
        assert json.loads(r_doc.stdout)["healthy"] is True

        r_carb = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                key,
                "billing",
                "carbon",
                "--gpus",
                "2",
                "--hours",
                "4",
            ],
        )
        assert r_carb.exit_code == 0 and json.loads(r_carb.stdout)["total_carbon_kg_co2e"] > 0
    finally:
        server.should_exit = True
        thread.join(timeout=5)
