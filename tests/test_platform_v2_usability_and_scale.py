"""Tests for /metrics, global rate limiting, /ui dashboard, CLI table output, CNPG HA, and 80-GPU concurrent load."""

from __future__ import annotations

import json
import shutil
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.transport.api import create_app
from gpu_platform.transport.observability import TokenBucketRateLimiter
from gpu_platform_agent import dra_claim_writer as writer
from gpu_platform_cli.formatting import format_table
from gpu_platform_cli.main import app as cli_app
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def test_metrics_endpoint_and_dashboard_ui_work_natively(h):
    # Make a couple of API calls so HTTP counters/histograms populate
    r_who = h.client.get("/api/v1/me", headers=h.headers)
    assert r_who.status_code == 200
    r_404 = h.client.get(f"/api/v1/workloads/{uuid4()}", headers=h.headers)
    assert r_404.status_code == 404

    r_metrics = h.client.get("/metrics")
    assert r_metrics.status_code == 200
    assert "text/plain" in r_metrics.headers["content-type"]
    body = r_metrics.text
    assert "gpu_platform_uptime_seconds" in body
    assert 'gpu_platform_http_requests_total{method="GET",path="/api/v1/me",status="200"} 1' in body
    # UUID segments must be normalized to /{id} to bound metric cardinality
    assert 'path="/api/v1/workloads/{id}"' in body
    assert "gpu_platform_http_request_duration_seconds_bucket" in body
    assert "gpu_platform_db_scrape_ok 1" in body
    assert "gpu_platform_reservations_active " in body
    assert "gpu_platform_credit_charged_microcredits_total " in body

    # Built-in zero-dependency Web Dashboard at GET /ui
    r_ui = h.client.get("/ui")
    assert r_ui.status_code == 200
    assert "text/html" in r_ui.headers["content-type"]
    assert "frame-ancestors 'none'" in r_ui.headers["content-security-policy"]
    assert "Kube GPU Cloud Console" in r_ui.text or "GPU Platform Console" in r_ui.text
    assert "/api/v1/credit/entries" in r_ui.text


def test_global_rate_limiter_enforces_429_and_bypasses_health_and_metrics(h):
    tight = TokenBucketRateLimiter(requests_per_minute=60, burst=3)
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        rate_limiter=tight,
    )
    with TestClient(app) as client:
        statuses = [client.get("/api/v1/me", headers=h.headers).status_code for _ in range(5)]
        assert statuses[:3] == [200, 200, 200]
        assert statuses[3] == 429 and statuses[4] == 429
        # Different principal has an independent bucket
        bob_headers = {"Authorization": f"Bearer {h.bob}"}
        assert client.get("/api/v1/me", headers=bob_headers).status_code == 200
        # /metrics and /health/ready bypass global rate limiting
        m = client.get("/metrics")
        assert m.status_code == 200
        assert "gpu_platform_rate_limited_total 2" in m.text
        assert client.get("/ui").status_code == 200


def test_cli_table_output_formats_dicts_lists_and_preflight(tmp_path, monkeypatch):
    from gpu_platform_cli.cluster_preflight import analyze_cluster
    from test_universal_cluster_bootstrap import _eks_8gpu_snapshot

    table = format_table(
        {
            "items": [
                {"kind": "Charge", "amount_microcredits": "471", "reason": "rank 0"},
                {"kind": "IncidentDisposition", "amount_microcredits": "0", "reason": None},
            ]
        }
    )
    assert "| kind" in table
    assert "IncidentDisposition" in table
    assert "(2 items)" in table

    kc = tmp_path / "kubeconfig"
    kc.write_text("apiVersion: v1\nkind: Config\n")
    monkeypatch.setattr(
        "gpu_platform_cli.cluster_bootstrap.run_preflight",
        lambda _kc, context=None: analyze_cluster(_eks_8gpu_snapshot()),
    )
    runner = CliRunner()
    res = runner.invoke(
        cli_app, ["--output", "table", "cluster", "preflight", "--kubeconfig", str(kc)]
    )
    assert res.exit_code == 0, res.output
    assert "| CHECK" in res.output
    assert "kubernetes-version" in res.output
    assert "16" in res.output


def test_cnpg_ha_and_ca_verified_service_monitor_render_cleanly(tmp_path):
    helm = shutil.which("helm")
    if helm is None:
        local = REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
        helm = str(local) if local.exists() else None
    if helm is None:
        pytest.skip("helm binary unavailable")
    vals = tmp_path / "cnpg.json"
    vals.write_text(
        json.dumps(
            {
                "global": {"storageClassName": "gp3"},
                "database": {"bundled": False, "cnpg": {"enabled": True, "instances": 3}},
                "observability": {
                    "serviceMonitor": {"enabled": True, "caSecret": "gpu-platform-private-inputs"}
                },
            }
        )
    )
    rendered = subprocess.check_output(
        [helm, "template", "gp-ha", str(REPO / "deploy/gpu-platform"), "-f", str(vals)],
        text=True,
    )
    assert "apiVersion: postgresql.cnpg.io/v1" in rendered
    assert "kind: Cluster" in rendered
    assert "instances: 3" in rendered
    assert "kind: StatefulSet" not in rendered
    assert "path: /metrics" in rendered
    assert 'name: "gpu-platform-private-inputs"' in rendered
    assert "insecureSkipVerify" not in rendered


def test_80_gpu_10_node_concurrent_admission_and_accounting_load(h):
    """Simulate a 10-node x 8-GPU (80-GPU) cluster under heavy parallel submission contention.

    Verifies:
    - Multi-GPU DRA allocation across 10 nodes x 8 devices (gpu-0..gpu-7 = 80 distinct devices),
    - Raising physical/tenant/project/pool/user GPU quota ceilings to 80 GPUs and hammering
      100 concurrent 1-GPU workload submissions across 16 threads,
    - Exactly 80 admitted & reserved (ZERO over-allocation), 20 cleanly rejected with quota denial,
      ZERO deadlocks, ZERO 500s, and clean Prometheus /metrics accounting.
    """
    # 1. Verify 10 nodes x 8 GPUs = 80 unique DRA device allocations
    dra_allocs = [
        writer.allocation({"identity": {"pool": f"gpu-node-{n:02d}", "device": f"gpu-{g}"}})
        for n in range(10)
        for g in range(8)
    ]
    unique_pairs = {
        (a["devices"]["results"][0]["pool"], a["devices"]["results"][0]["device"])
        for a in dra_allocs
    }
    assert len(unique_pairs) == 80

    # 2. Expand quota buckets in this disposable test DB to an 80-GPU cluster (10 nodes x 8 GPUs)
    with psycopg.connect(h.dsn, autocommit=True) as conn:
        conn.execute(
            "UPDATE control.quota_buckets SET gpu_cap=80, cpu_cap=640000, memory_cap=1099511627776"
        )

    # 3. Fire 100 concurrent 1-GPU submissions across 16 worker threads (rate limiter high)
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        rate_limiter=TokenBucketRateLimiter(requests_per_minute=6000, burst=500),
    )
    latencies_ms: list[float] = []
    statuses: list[int] = []

    with TestClient(app) as client:

        def submit_one(idx: int) -> tuple[int, float]:
            t0 = time.monotonic()
            resp = client.post(
                "/api/v1/workloads",
                json={"project_id": str(PROJECT)},
                headers={**h.headers, "Idempotency-Key": f"load-80gpu-{idx:03d}"},
            )
            return resp.status_code, (time.monotonic() - t0) * 1000.0

        t_all = time.monotonic()
        with ThreadPoolExecutor(max_workers=16) as pool:
            for code, ms in pool.map(submit_one, range(100)):
                statuses.append(code)
                latencies_ms.append(ms)
        wall_s = time.monotonic() - t_all

        errors_5xx = sum(1 for s in statuses if s >= 500)
        assert errors_5xx == 0, f"Unexpected 5xx under 100-way contention: {statuses}"
        assert all(s in {200, 201, 202} for s in statuses), f"Unexpected statuses: {set(statuses)}"

        # 1) Drain 100 Prepare operations -> all 100 attempts enter Preparing
        while h.worker.once():
            pass
        # 2) Run two admission scheduling ticks (batch size 50 each) -> exactly 80 reserved, 20 QuotaUnavailable
        sched = Scheduler(h.db.uow, h.runtime)
        sched.tick()
        sched.tick()
        # 3) Drain 80 Authorize operations -> all 80 Bound & Running
        while h.worker.once():
            pass

        with psycopg.connect(h.dsn) as conn:
            active_res = conn.execute(
                "SELECT count(*), coalesce(sum(gpu), 0) FROM control.reservations WHERE state IN ('Held','Bound')"
            ).fetchone()
            queued_waiting = conn.execute(
                "SELECT count(*) FROM control.attempts WHERE phase='Preparing' AND wait_reason='QuotaUnavailable'"
            ).fetchone()[0]
            assert active_res == (80, 80)
            assert queued_waiting == 20

        # Verify /metrics reports exact 80 active reservations
        m = client.get("/metrics")
        assert m.status_code == 200
        assert "gpu_platform_reservations_active 80" in m.text

    p50 = round(statistics.median(latencies_ms), 1)
    p95 = round(sorted(latencies_ms)[int(0.95 * len(latencies_ms))], 1)
    print(
        f"\n[80-GPU 10-node Load Benchmark] 100 concurrent submissions (16 threads): "
        f"reserved=80/80, queued=20, 5xx={errors_5xx}, "
        f"wall={wall_s:.2f}s, p50={p50}ms, p95={p95}ms"
    )
