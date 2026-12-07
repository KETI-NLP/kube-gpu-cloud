"""End-to-end tests for v1.3.0 SOTA milestones:
1) Fractional GPU & NVIDIA MIG profiles, DRA ResourceClaim spec, bin-packing, and proportional pricing,
2) Prefix-Cache Aware multi-replica OpenAI router + circuit breaker failover + multi-tenant LoRA billing,
3) NVLink/InfiniBand/Rack topology-aware Gang placement + shared model cache pre-warming,
4) Policy-driven multi-cluster placement broker & hybrid on-prem -> cloud bursting."""

from __future__ import annotations

import http.server
import json
import threading

from fastapi.testclient import TestClient
from gpu_platform.application.mig_fractional import pack_gpu_slices
from gpu_platform.transport.api import create_app
from gpu_platform.transport.openai_gateway import ModelBackend, ScaleToZeroTracker


def test_mig_and_fractional_gpu_profiles_bin_packing_and_proportional_pricing(h):
    r_prof = h.client.get("/api/v1/gpu/profiles", headers=h.headers)
    assert r_prof.status_code == 200
    body = r_prof.json()
    assert any(p["profile"] == "1g.10gb" for p in body["mig_profiles"])
    assert 0.25 in body["fractional_shares"]

    # Quote 1g.10gb MIG slice on H100 (1/7th proportional microcredits + CEL DRA ResourceClaim)
    r_mig = h.client.post(
        "/api/v1/gpu/quote-slice",
        json={"gpu_sku": "NVIDIA-H100-80GB", "mig_profile": "1g.10gb", "duration_seconds": 3600},
        headers=h.headers,
    )
    assert r_mig.status_code == 200
    mig = r_mig.json()
    assert mig["slice"]["mode"] == "mig"
    assert mig["estimated_microcredits"] < mig["full_gpu_microcredits"]
    selectors = [
        s["cel"]["expression"]
        for s in mig["dra_claim_spec"]["spec"]["devices"]["requests"][0]["selectors"]
    ]
    assert any('migProfile == "1g.10gb"' in expr for expr in selectors)

    # Quote 0.25 fractional MPS slice on TITAN RTX
    r_frac = h.client.post(
        "/api/v1/gpu/quote-slice",
        json={"gpu_sku": "NVIDIA-TITAN-RTX", "fractional_share": 0.25, "duration_seconds": 3600},
        headers=h.headers,
    )
    assert r_frac.status_code == 200
    assert r_frac.json()["slice"]["mode"] == "fractional_mps"

    # Unsupported MIG profile on TITAN RTX rejected 422
    r_bad = h.client.post(
        "/api/v1/gpu/quote-slice",
        json={"gpu_sku": "NVIDIA-TITAN-RTX", "mig_profile": "1g.10gb", "duration_seconds": 3600},
        headers=h.headers,
    )
    assert r_bad.status_code == 422

    # First-Fit Decreasing bin-packer achieves 100% density on 2 physical GPUs
    packed = pack_gpu_slices(2, [0.5, 0.5, 0.25, 0.25, 0.5])
    assert packed["fits"] is True
    assert packed["utilization_ratio"] == 1.0
    assert packed["unplaced_shares"] == []

    # Prometheus counter incremented for 2 valid quotes
    r_m = h.client.get("/metrics")
    assert "gpu_platform_mig_quotes_total 2" in r_m.text


def test_prefix_aware_multi_replica_openai_router_failover_and_lora_multitenancy(h):
    def _make_replica(tag: str) -> tuple[http.server.HTTPServer, str]:
        class _Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                n = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(n).decode())
                out = {
                    "id": f"cmpl-{tag}",
                    "object": "chat.completion",
                    "model": req["model"],
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": tag}}],
                    "usage": {
                        "prompt_tokens": 1000,
                        "completion_tokens": 500,
                        "total_tokens": 1500,
                    },
                }
                raw = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, _fmt, *_args):
                return

        srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv, f"http://127.0.0.1:{srv.server_address[1]}"

    srv_a, url_a = _make_replica("replica-A")
    srv_b, url_b = _make_replica("replica-B")
    tracker = ScaleToZeroTracker(
        {
            "llama-3": ModelBackend(
                model_id="llama-3",
                upstream_url=url_a,
                upstream_urls=[url_a, url_b],
                microcredits_per_1k_prompt=10,
                microcredits_per_1k_completion=20,
                replicas=2,
                lora_adapters={"team-a-lora": {"project_id": "team-a", "surcharge_pct": 25}},
            )
        }
    )
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        openai_tracker=tracker,
    )
    try:
        with TestClient(app) as client:
            # 1) /v1/models lists both base model and registered LoRA adapter
            models = [m["id"] for m in client.get("/v1/models", headers=h.headers).json()["data"]]
            assert "llama-3" in models and "llama-3:team-a-lora" in models

            # 2) Identical system+user prompt prefix hits the exact same replica consistently
            payload = {
                "model": "llama-3:team-a-lora",
                "messages": [
                    {"role": "system", "content": "You are a GPU cluster kernel optimizer."},
                    {"role": "user", "content": "Explain FlashAttention-3"},
                ],
            }
            r1 = client.post("/v1/chat/completions", json=payload, headers=h.headers)
            r2 = client.post("/v1/chat/completions", json=payload, headers=h.headers)
            assert r1.status_code == 200 and r2.status_code == 200
            assert (
                r1.headers["x-gpu-platform-replica-url"] == r2.headers["x-gpu-platform-replica-url"]
            )
            assert (
                r1.headers["x-gpu-platform-prefix-hash"] == r2.headers["x-gpu-platform-prefix-hash"]
            )
            assert r1.headers["x-gpu-platform-lora-adapter"] == "team-a-lora"
            # Base cost: 1k*10 + 0.5k*20 = 20 uC; +25% LoRA surcharge = 25 uC
            assert r1.headers["x-gpu-platform-estimated-microcredits"] == "25"
            assert tracker.adapter_usage()["llama-3:team-a-lora"]["requests"] == 2

            # 3) Kill the preferred replica -> transparent failover to surviving replica with 200 OK!
            primary_url = r1.headers["x-gpu-platform-replica-url"]
            if primary_url == url_a:
                srv_a.shutdown()
                srv_a.server_close()
                surviving = url_b
            else:
                srv_b.shutdown()
                srv_b.server_close()
                surviving = url_a

            r3 = client.post("/v1/chat/completions", json=payload, headers=h.headers)
            assert r3.status_code == 200
            assert r3.headers["x-gpu-platform-replica-url"] == surviving
    finally:
        for srv in (srv_a, srv_b):
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass


def test_topology_aware_gang_placement_and_model_cache_prewarming(h):
    # Pre-warm Llama-3-70B onto nodes n3 & n4 (which also share nvlink-2, ib-1, rack-2)
    r_warm = h.client.post(
        "/api/v1/cache/warm",
        json={
            "model_uri": "hf://meta-llama/Llama-3-70B",
            "nodes": ["n3", "n4"],
            "size_gib": 140.0,
        },
        headers=h.headers,
    )
    assert r_warm.status_code == 201
    assert r_warm.json()["status"]["warm_model_count"] == 1

    # Verify /metrics reflects warm cached model gauge
    assert "gpu_platform_cache_warm_models 1" in h.client.get("/metrics").text

    # Request a 16-GPU (2 nodes x 8 GPUs) Gang placement with preferred_model_cache
    nodes = [
        {
            "name": "n1",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "free_gpus": 8,
            "nvlink_domain": "nv1",
            "ib_fabric": "ib1",
            "rack": "r1",
        },
        {
            "name": "n2",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "free_gpus": 8,
            "nvlink_domain": "nv1",
            "ib_fabric": "ib1",
            "rack": "r1",
        },
        {
            "name": "n3",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "free_gpus": 8,
            "nvlink_domain": "nv2",
            "ib_fabric": "ib1",
            "rack": "r2",
        },
        {
            "name": "n4",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "free_gpus": 8,
            "nvlink_domain": "nv2",
            "ib_fabric": "ib1",
            "rack": "r2",
        },
        {
            "name": "arm1",
            "arch": "arm64",
            "gpu_sku": "NVIDIA-GB10",
            "free_gpus": 8,
            "nvlink_domain": "nv3",
            "ib_fabric": "ib2",
            "rack": "r3",
        },
    ]
    r_plan = h.client.post(
        "/api/v1/placement/plan",
        json={
            "needed_gpus": 16,
            "gpus_per_node": 8,
            "required_arch": "amd64",
            "preferred_model_cache": "hf://meta-llama/Llama-3-70B",
            "nodes": nodes,
        },
        headers=h.headers,
    )
    assert r_plan.status_code == 200
    plan = r_plan.json()
    assert plan["schedulable"] is True
    assert set(plan["selected_nodes"]) == {"n3", "n4"}
    assert plan["score_breakdown"]["nvlink_locality"] == 100
    assert plan["score_breakdown"]["infiniband_locality"] == 60
    assert plan["score_breakdown"]["cache_warm_nodes"] == 2
    assert plan["score_breakdown"]["total_score"] == 270
    assert "nodeAffinity" in plan["kubernetes_affinity"]


def test_policy_driven_hybrid_multi_cluster_bursting_broker(h):
    fleet = [
        {
            "cluster_id": "onprem-seoul",
            "tier": "onprem",
            "region": "kr",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "available_gpus": 4,
            "microcredits_per_gpu_hour": 12_000,
            "residency_tags": ["kr", "sovereign"],
        },
        {
            "cluster_id": "eks-seoul-burst",
            "tier": "cloud",
            "region": "kr",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "available_gpus": 16,
            "microcredits_per_gpu_hour": 19_000,
            "residency_tags": ["kr"],
        },
        {
            "cluster_id": "eks-us-east-cheap",
            "tier": "cloud",
            "region": "us-east",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "available_gpus": 32,
            "microcredits_per_gpu_hour": 15_000,
            "residency_tags": ["us"],
        },
        {
            "cluster_id": "gke-seoul-expensive",
            "tier": "cloud",
            "region": "kr",
            "arch": "amd64",
            "gpu_sku": "NVIDIA-H100-80GB",
            "available_gpus": 16,
            "microcredits_per_gpu_hour": 30_000,
            "residency_tags": ["kr"],
        },
    ]

    # 1) Small 2-GPU job stays on-prem (no cloud burst!)
    r_onprem = h.client.post(
        "/api/v1/fleet/route",
        json={"needed_gpus": 2, "required_residency": "kr", "clusters": fleet},
        headers=h.headers,
    )
    assert r_onprem.status_code == 200
    assert r_onprem.json()["selected_cluster"] == "onprem-seoul"
    assert r_onprem.json()["burst_triggered"] is False

    # 2) 8-GPU job exceeds on-prem (4) -> bursts to KR-compliant EKS within 25,000 uC/hr cap
    #    rejecting US cluster (residency) and expensive GKE cluster (cost ceiling)!
    r_burst = h.client.post(
        "/api/v1/fleet/route",
        json={
            "needed_gpus": 8,
            "required_residency": "kr",
            "max_microcredits_per_gpu_hour": 25_000,
            "clusters": fleet,
        },
        headers=h.headers,
    )
    assert r_burst.status_code == 200
    d_burst = r_burst.json()
    assert d_burst["routed"] is True
    assert d_burst["selected_cluster"] == "eks-seoul-burst"
    assert d_burst["burst_triggered"] is True
    assert "DataResidencyViolation(kr)" in d_burst["rejections"]["eks-us-east-cheap"]
    assert any("CostCeilingExceeded" in r for r in d_burst["rejections"]["gke-seoul-expensive"])

    # 3) Strict onprem_only blocks cloud bursting cleanly
    r_strict = h.client.post(
        "/api/v1/fleet/route",
        json={"needed_gpus": 8, "onprem_only": True, "clusters": fleet},
        headers=h.headers,
    )
    assert r_strict.status_code == 200
    assert r_strict.json()["routed"] is False
    assert "CloudBurstDisallowed" in r_strict.json()["rejections"]["eks-seoul-burst"]

    # 4) Prometheus counter tracked exact 1 cloud burst decision
    assert "gpu_platform_fleet_bursts_total 1" in h.client.get("/metrics").text
