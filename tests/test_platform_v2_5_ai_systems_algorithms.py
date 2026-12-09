"""End-to-end tests for v2.5.0 AI Systems Algorithms Edition:
1) LLM Serving Intelligence: KV-Cache Pressure + Prefix-Affinity + P/D Disaggregated Routing,
   Multilingual Semantic Prompt Similarity Cache (0-cost hits + Prometheus counter), & Holt SLO Predictive Autoscaler,
2) Distributed Training Algorithms: Auto 3D Parallelism (TPxPPxDP+ZeRO) VRAM/MFU Planner,
   Pollux Goodput-Optimal Elastic Scaler & Young-Daly Optimal Checkpoint Interval Calculator,
3) FinOps & Pre-Failure Statistical Algorithms: Carbon/Tariff Temporal Shifting,
   SkyPilot Expected-Cost Spot Arbitrage & CUSUM/MAD Z-Score Pre-Failure Drift / Loss-Spike Detector,
4) GpuCloud SDK, MCP tools (`gpu_plan_3d_parallel`, `gpu_young_daly_checkpoint`, `gpu_temporal_shift`, `gpu_detect_drift`) & CLI parity."""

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


def test_serving_pd_disagg_routing_semantic_cache_and_slo_autoscaler(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v25-srv-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) P/D Disaggregated + KV-Cache Pressure + Prefix-Affinity Routing
    # prefill-hot has 95% KV usage (overloaded!) so router avoids it and picks prefill-cool with warm prefix!
    pd = client.post(
        "/api/v1/serving/route-pd",
        headers=op_hdr,
        json={
            "prompt_tokens": 2048,
            "expected_output_tokens": 128,
            "prefix_hash": "sys-rag-v1",
            "replicas": [
                {
                    "replica_id": "prefill-hot",
                    "role": "prefill",
                    "kv_cache_usage": 0.95,
                    "in_flight_tokens": 12000,
                    "warm_prefixes": ["sys-rag-v1"],
                },
                {
                    "replica_id": "prefill-cool",
                    "role": "prefill",
                    "kv_cache_usage": 0.25,
                    "in_flight_tokens": 1000,
                    "warm_prefixes": ["sys-rag-v1"],
                },
                {
                    "replica_id": "decode-busy",
                    "role": "decode",
                    "kv_cache_usage": 0.85,
                    "in_flight_tokens": 8000,
                },
                {
                    "replica_id": "decode-free",
                    "role": "decode",
                    "kv_cache_usage": 0.20,
                    "in_flight_tokens": 500,
                },
            ],
        },
    ).json()
    assert pd["disaggregated_pd_active"] is True
    assert pd["selected_prefill_replica"]["replica_id"] == "prefill-cool"
    assert pd["selected_decode_replica"]["replica_id"] == "decode-free"

    # 2) Multilingual Semantic Prompt Similarity Cache (KO & EN paraphrase hit!)
    put = client.post(
        "/api/v1/serving/semantic-cache/put",
        headers=op_hdr,
        json={
            "model": "llama3-70b",
            "prompt": "GPU 클러스터 사용량 요약해줘",
            "response_text": "현재 클러스터 GPU 사용률은 84%입니다.",
            "estimated_microcredits": 120,
        },
    )
    assert put.status_code == 201
    hit = client.post(
        "/api/v1/serving/semantic-cache/lookup",
        headers=op_hdr,
        json={
            "model": "llama3-70b",
            "prompt": "GPU 클러스터 사용량 요약 부탁해",
            "threshold": 0.65,
        },
    ).json()
    assert hit["hit"] is True
    assert hit["saved_microcredits"] == 120
    assert hit["similarity"] >= 0.65

    miss = client.post(
        "/api/v1/serving/semantic-cache/lookup",
        headers=op_hdr,
        json={
            "model": "llama3-70b",
            "prompt": "오늘 서울 날씨 어때?",
            "threshold": 0.65,
        },
    ).json()
    assert miss["hit"] is False

    # 3) Holt Linear Trend + TTFT/TPOT SLO Predictive Autoscaler
    prewarm = client.post(
        "/api/v1/serving/autoscale-slo",
        headers=op_hdr,
        json={
            "current_replicas": 2,
            "min_replicas": 1,
            "max_replicas": 16,
            "recent_rps": [15.0, 22.0, 31.0, 42.0],
            "capacity_rps_per_replica": 20.0,
            "observed_p95_ttft_ms": 320.0,
            "target_ttft_ms": 500.0,
        },
    ).json()
    assert prewarm["action"] == "scale_up_prewarm"
    assert prewarm["prewarm_triggered"] is True
    assert prewarm["desired_replicas"] >= 3

    breach = client.post(
        "/api/v1/serving/autoscale-slo",
        headers=op_hdr,
        json={
            "current_replicas": 2,
            "recent_rps": [20.0, 20.0, 20.0],
            "capacity_rps_per_replica": 20.0,
            "observed_p95_ttft_ms": 900.0,
            "target_ttft_ms": 500.0,
        },
    ).json()
    assert breach["action"] == "scale_up_slo_breach" and breach["slo_breached"] is True
    assert "gpu_platform_semantic_cache_hits_total 1" in client.get("/metrics").text


def test_training_3d_parallel_pollux_goodput_and_young_daly_checkpoint(h):
    app = create_app(
        h.service, h.db.run, "v25-trn-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Auto 3D Parallelism Planner: Llama-3 70B Full FT on 2x8 H100-80GB -> feasible OOM-safe plan!
    plan = client.post(
        "/api/v1/training/plan-3d-parallel",
        headers=op_hdr,
        json={
            "model_params_b": 70.0,
            "precision": "bf16",
            "seq_len": 8192,
            "global_batch_size": 64,
            "nodes": 2,
            "gpus_per_node": 8,
            "gpu_sku": "NVIDIA-H100-80GB",
            "training_mode": "full_ft",
        },
    ).json()
    assert plan["feasible"] is True
    assert plan["tp"] * plan["pp"] * plan["dp"] == 16
    assert plan["tp"] <= 8  # kept within NVLink domain
    assert plan["estimated_vram_per_gpu_gib"] < 80.0
    assert plan["estimated_mfu_pct"] >= 20.0

    # Impossible fit: 405B full FT on 1x L4-24GB -> infeasible with clear recommendation
    infeas = client.post(
        "/api/v1/training/plan-3d-parallel",
        headers=op_hdr,
        json={
            "model_params_b": 405.0,
            "nodes": 1,
            "gpus_per_node": 1,
            "gpu_sku": "NVIDIA-L4-24GB",
            "training_mode": "full_ft",
        },
    ).json()
    assert infeas["feasible"] is False

    # 2) Pollux Goodput-Optimal Elastic Scaler
    gp = client.post(
        "/api/v1/training/goodput-scale",
        headers=op_hdr,
        json={
            "current_gpus": 2,
            "min_gpus": 1,
            "max_gpus": 16,
            "base_batch_size": 32,
            "gradient_noise_scale": 256.0,
        },
    ).json()
    assert 2 < gp["optimal_gpus"] <= 16
    assert gp["recommendation"] == "scale_up"
    assert gp["goodput_gain_pct"] > 0.0

    # 3) Young-Daly Optimal Checkpoint Interval: C=2 min, MTBF=24h -> sqrt(2*2*1440) = ~75.9 min
    yd = client.post(
        "/api/v1/training/checkpoint-interval",
        headers=op_hdr,
        json={
            "checkpoint_write_minutes": 2.0,
            "mtbf_hours": 24.0,
            "current_interval_minutes": 180.0,
        },
    ).json()
    assert 70.0 <= yd["optimal_interval_minutes"] <= 82.0
    assert yd["optimal_overhead_and_rework_pct"] < yd["current_overhead_and_rework_pct"]


def test_temporal_carbon_shift_spot_arbitrage_and_cusum_mad_drift(h):
    app = create_app(
        h.service, h.db.run, "v25-fin-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Carbon & TOU Tariff Temporal Shifting (with expensive/dirty baseline morning hours vs cheap clean hours)
    forecast = [
        {"hour": 0, "tariff_per_kwh": 0.25, "carbon_g_per_kwh": 520.0},
        {"hour": 1, "tariff_per_kwh": 0.25, "carbon_g_per_kwh": 520.0},
        {"hour": 2, "tariff_per_kwh": 0.08, "carbon_g_per_kwh": 180.0},
        {"hour": 3, "tariff_per_kwh": 0.08, "carbon_g_per_kwh": 180.0},
        {"hour": 4, "tariff_per_kwh": 0.20, "carbon_g_per_kwh": 450.0},
        {"hour": 5, "tariff_per_kwh": 0.20, "carbon_g_per_kwh": 450.0},
    ]
    shift = client.post(
        "/api/v1/finops/temporal-shift",
        headers=op_hdr,
        json={
            "duration_hours": 2,
            "deadline_hours": 6,
            "gpus": 4,
            "carbon_weight": 0.5,
            "hourly_forecast": forecast,
        },
    ).json()
    assert shift["selected_hours"] == [2, 3]
    assert shift["cost_savings_pct"] > 60.0
    assert shift["carbon_savings_pct"] > 60.0

    # 2) SkyPilot Expected-Cost Spot Arbitrage:
    # Pool A looks slightly cheaper ($2.00) but has 60%/hr interruption -> Pool B ($2.10, 2%/hr) wins!
    arb = client.post(
        "/api/v1/finops/spot-arbitrage",
        headers=op_hdr,
        json={
            "gpus": 8,
            "duration_hours": 10.0,
            "checkpoint_interval_minutes": 40.0,
            "pools": [
                {
                    "provider": "cloud-a",
                    "region": "us-east",
                    "spot_price_per_gpu_hr": 2.00,
                    "hourly_interruption_prob": 0.60,
                    "checkpoint_recovery_minutes": 10.0,
                },
                {
                    "provider": "cloud-b",
                    "region": "eu-north",
                    "spot_price_per_gpu_hr": 2.10,
                    "hourly_interruption_prob": 0.02,
                    "checkpoint_recovery_minutes": 5.0,
                },
            ],
        },
    ).json()
    assert arb["recommended_pool"]["provider"] == "cloud-b"
    assert (
        arb["recommended_pool"]["expected_total_cost_usd"]
        < arb["ranked_pools"][1]["expected_total_cost_usd"]
    )

    # 3) CUSUM & Robust MAD Z-Score Pre-Failure Drift + Loss Spike Detector
    drift = client.post(
        "/api/v1/telemetry/detect-drift",
        headers=op_hdr,
        json={
            "metric_name": "gpu_temp_c",
            "baseline_window": 5,
            "values": [60.0, 61.0, 59.5, 60.5, 60.0, 63.0, 66.0, 70.0, 75.0, 81.0],
        },
    ).json()
    assert drift["drift_detected"] is True
    assert drift["spike_detected"] is True
    assert drift["preemptive_action"] == "TriggerCheckpointAndEvacuate"

    healthy = client.post(
        "/api/v1/telemetry/detect-drift",
        headers=op_hdr,
        json={
            "metric_name": "gpu_temp_c",
            "baseline_window": 5,
            "values": [60.0, 61.0, 59.5, 60.5, 60.0, 60.2, 59.8, 60.4, 60.1],
        },
    ).json()
    assert healthy["drift_detected"] is False and healthy["preemptive_action"] == "Healthy"
    assert "gpu_platform_drift_alerts_total 1" in client.get("/metrics").text


def test_v2_5_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v25-sdk-cursor-secret-over-32-bytes-long", profile="local"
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
                "kv_prefix_pd_disaggregated_routing",
                "semantic_prompt_similarity_cache",
                "slo_predictive_holt_autoscaler",
                "auto_3d_parallelism_vram_mfu_planner",
                "pollux_goodput_and_young_daly_checkpoint",
                "temporal_carbon_shift_and_spot_arbitrage",
                "cusum_mad_prefailure_drift_detector",
            ):
                assert feat in ver["features"]

            mcp = GpuCloudMcpServer(sdk)
            r_3d = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_plan_3d_parallel",
                        "arguments": {"model_params_b": 70.0, "nodes": 2, "gpus_per_node": 8},
                    },
                }
            )
            assert r_3d is not None and r_3d["result"]["isError"] is False
            assert json.loads(r_3d["result"]["content"][0]["text"])["feasible"] is True

        runner = CliRunner()
        r_yd = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "training",
                "checkpoint-interval",
                "--write-minutes",
                "2",
                "--mtbf-hours",
                "24",
            ],
        )
        assert r_yd.exit_code == 0 and "optimal_interval_minutes" in r_yd.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
