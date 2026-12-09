"""End-to-end tests for v2.0.0 Enterprise AI Platform capabilities:
1) Hierarchical Multi-Tenancy (Org -> Team -> Project) & OIDC Group-to-Role auto-mapping,
2) Advance GPU Calendar Reservations with exact sweep-line overlap capacity enforcement,
3) Shared Model & Dataset Artifact Registry with SHA-256 verification, deduplication & node cache sync,
4) Real-time GPU telemetry, Pod log streaming (JSON + SSE), cost spike anomaly & zombie GPU circuit breaker,
5) PostgreSQL `platform_ext` cross-restart durability (schema_version == 68 preserved) & `gpuctl` CLI parity."""

from __future__ import annotations

import http.server
import json
import threading

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT, TENANT
from gpu_platform.adapters.postgres.database import verify_schema
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from typer.testing import CliRunner


def test_org_team_hierarchy_and_oidc_group_role_resolution(h):
    op_hdr = {"Authorization": f"Bearer {h.operator}"}
    init_platform_extensions(h.dsn)
    assert verify_schema(h.dsn) == 68

    app1 = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app1) as c1:
        # 1) Create Org & Team with OIDC groups
        org = c1.post(
            "/api/v1/orgs",
            json={
                "name": "AI-Research-Org",
                "gpu_quota": 32,
                "monthly_budget_microcredits": 50_000_000,
            },
            headers=op_hdr,
        )
        assert org.status_code == 201
        org_id = org.json()["id"]

        team = c1.post(
            f"/api/v1/orgs/{org_id}/teams",
            json={
                "name": "LLM-Pretraining",
                "gpu_quota": 16,
                "project_ids": [str(PROJECT)],
                "oidc_groups": ["okta:llm-researchers"],
            },
            headers=op_hdr,
        )
        assert team.status_code == 201
        team_id = team.json()["id"]

        # 2) Map OIDC groups to hierarchical roles
        assert (
            c1.post(
                "/api/v1/orgs/oidc-mappings",
                json={
                    "oidc_group": "okta:llm-leads",
                    "role": "team_lead",
                    "org_id": org_id,
                    "team_id": team_id,
                },
                headers=op_hdr,
            ).status_code
            == 201
        )
        assert (
            c1.post(
                "/api/v1/orgs/oidc-mappings",
                json={"oidc_group": "okta:platform-admins", "role": "org_admin", "org_id": org_id},
                headers=op_hdr,
            ).status_code
            == 201
        )

    # Simulate restart -> verify PostgreSQL persistence & OIDC resolution on fresh replica!
    app2 = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app2) as c2:
        r_lead = c2.post(
            "/api/v1/orgs/oidc-resolve",
            json={"groups": ["okta:llm-researchers", "okta:llm-leads"]},
            headers=op_hdr,
        ).json()
        assert r_lead["effective_role"] == "team_lead"
        assert r_lead["is_admin"] is False
        assert team_id in r_lead["team_ids"]
        assert str(PROJECT) in r_lead["project_ids"]

        r_admin = c2.post(
            "/api/v1/orgs/oidc-resolve",
            json={"groups": ["okta:platform-admins", "okta:llm-researchers"]},
            headers=op_hdr,
        ).json()
        assert r_admin["effective_role"] == "org_admin"
        assert r_admin["is_admin"] is True


def test_gpu_calendar_reservations_sweep_line_conflict_and_cancel(h):
    app = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app) as client:
        # 1) Book 6 of 8 H100 GPUs from 10:00 to 14:00
        r1 = client.post(
            "/api/v1/reservations/calendar",
            json={
                "title": "Llama3-70B-SFT",
                "gpu_sku": "NVIDIA-H100-80GB",
                "gpu_count": 6,
                "start_at": "2026-12-10T10:00:00Z",
                "end_at": "2026-12-10T14:00:00Z",
                "cluster_gpu_capacity": 8,
            },
            headers=h.headers,
        )
        assert r1.status_code == 201
        res1_id = r1.json()["reservation"]["id"]
        assert r1.json()["forecast"]["available_gpus"] == 2

        # 2) Overlapping request for 4 GPUs (12:00-16:00) exceeds remaining 2 -> 409 ReservationConflict!
        r_conflict = client.post(
            "/api/v1/reservations/calendar",
            json={
                "title": "Overbooked-Run",
                "gpu_sku": "NVIDIA-H100-80GB",
                "gpu_count": 4,
                "start_at": "2026-12-10T12:00:00Z",
                "end_at": "2026-12-10T16:00:00Z",
                "cluster_gpu_capacity": 8,
            },
            headers=h.headers,
        )
        assert r_conflict.status_code == 409
        assert r_conflict.json()["error"]["code"] == "ReservationConflict"
        assert res1_id in r_conflict.json()["error"]["details"]["overlapping_reservation_ids"]

        # 3) Back-to-back non-overlapping request at 14:00-18:00 for 8 GPUs succeeds cleanly!
        r_b2b = client.post(
            "/api/v1/reservations/calendar",
            json={
                "title": "BackToBack-Eval",
                "gpu_sku": "NVIDIA-H100-80GB",
                "gpu_count": 8,
                "start_at": "2026-12-10T14:00:00Z",
                "end_at": "2026-12-10T18:00:00Z",
                "cluster_gpu_capacity": 8,
            },
            headers=h.headers,
        )
        assert r_b2b.status_code == 201
        assert "gpu_platform_calendar_reservations_active 2" in client.get("/metrics").text

        # 4) Cancel first reservation -> availability immediately restores to 8 GPUs
        assert (
            client.post(
                f"/api/v1/reservations/calendar/{res1_id}/cancel", headers=h.headers
            ).status_code
            == 200
        )
        avail = client.get(
            "/api/v1/reservations/calendar/availability",
            params={
                "gpu_sku": "NVIDIA-H100-80GB",
                "start_at": "2026-12-10T10:00:00Z",
                "end_at": "2026-12-10T14:00:00Z",
                "cluster_gpu_capacity": 8,
            },
            headers=h.headers,
        ).json()
        assert avail["available_gpus"] == 8


def test_shared_artifact_registry_dedup_and_node_cache_sync(h):
    app = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    sha_llama = "a" * 64
    with TestClient(app) as client:
        # 1) Invalid SHA-256 rejected with 422
        assert (
            client.post(
                "/api/v1/artifacts",
                json={
                    "kind": "model",
                    "name": "bad-sha",
                    "version": "v1",
                    "source_uri": "hf://org/model",
                    "sha256": "not-a-sha",
                },
                headers=h.headers,
            ).status_code
            == 422
        )

        # 2) Register verified model artifact
        r1 = client.post(
            "/api/v1/artifacts",
            json={
                "kind": "model",
                "name": "llama-3-8b",
                "version": "1.0.0",
                "source_uri": "hf://meta-llama/Llama-3-8B",
                "sha256": sha_llama,
                "size_gib": 15.2,
                "tags": ["llm", "verified"],
            },
            headers=h.headers,
        )
        assert r1.status_code == 201
        art1 = r1.json()
        assert art1["deduplicated_from"] is None

        # 3) Duplicate (kind, name, version) rejected with 409
        assert (
            client.post(
                "/api/v1/artifacts",
                json={
                    "kind": "model",
                    "name": "llama-3-8b",
                    "version": "1.0.0",
                    "source_uri": "hf://meta-llama/Llama-3-8B",
                    "sha256": sha_llama,
                },
                headers=h.headers,
            ).status_code
            == 409
        )

        # 4) Alias with identical SHA-256 automatically deduplicates onto the same shared PVC path!
        r2 = client.post(
            "/api/v1/artifacts",
            json={
                "kind": "model",
                "name": "llama-3-8b-prod-alias",
                "version": "2026-12",
                "source_uri": "hf://meta-llama/Llama-3-8B",
                "sha256": sha_llama,
                "size_gib": 15.2,
            },
            headers=h.headers,
        )
        assert r2.status_code == 201
        assert r2.json()["deduplicated_from"] == art1["id"]
        assert r2.json()["shared_pvc_path"] == art1["shared_pvc_path"]

        # 5) One-click sync-nodes populates ModelCacheManager -> Gang placement gets cache affinity!
        sync = client.post(
            f"/api/v1/artifacts/{art1['id']}/sync-nodes",
            json={"nodes": ["gpu-node-1", "gpu-node-2"]},
            headers=h.headers,
        )
        assert sync.status_code == 200
        assert sync.json()["artifact"]["synced_nodes"] == ["gpu-node-1", "gpu-node-2"]
        cache_status = client.get("/api/v1/cache/status", headers=h.headers).json()
        assert cache_status["warm_model_count"] == 1
        assert "gpu_platform_registered_artifacts_total 2" in client.get("/metrics").text


def test_telemetry_logs_sse_cost_anomaly_and_zombie_gpu_webhook(h):
    received: list[dict[str, object]] = []

    class HookReceiver(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            received.append(
                {"topic": self.headers.get("X-GPU-Platform-Event"), "body": json.loads(raw)}
            )
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

        def log_message(self, format, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), HookReceiver)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    try:
        op_hdr = {"Authorization": f"Bearer {h.operator}"}
        app = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
        with TestClient(app) as client:
            # Subscribe webhook to cost & zombie anomaly events
            assert (
                client.post(
                    "/api/v1/ops/webhooks",
                    json={
                        "url": f"http://127.0.0.1:{port}/alerts",
                        "topics": ["cost.anomaly", "gpu.zombie_detected"],
                    },
                    headers=op_hdr,
                ).status_code
                == 201
            )

            # Ingest normal + zombie/cost-spike telemetry + log lines
            assert (
                client.post(
                    "/api/v1/telemetry/ingest",
                    json={
                        "workload_id": "wl-train-01",
                        "project_id": str(PROJECT),
                        "gpu_util_pct": 0.4,
                        "vram_used_mib": 12000,
                        "temp_c": 41.0,
                        "power_watts": 65.0,
                        "loss": 1.423,
                        "step": 500,
                        "hourly_burn_microcredits": 200_000,
                        "idle_minutes": 45.0,
                        "log_line": "step=500 loss=1.423 waiting on dataloader",
                    },
                    headers=h.headers,
                ).status_code
                == 201
            )

            summary = client.get(
                "/api/v1/telemetry/workloads/wl-train-01", headers=h.headers
            ).json()
            assert summary["sample_count"] == 1
            assert summary["latest"]["loss"] == 1.423

            # Logs JSON & SSE streaming both work
            logs_json = client.get(
                "/api/v1/telemetry/workloads/wl-train-01/logs", headers=h.headers
            ).json()
            assert len(logs_json["lines"]) == 1
            logs_sse = client.get(
                "/api/v1/telemetry/workloads/wl-train-01/logs?stream=true", headers=h.headers
            )
            assert logs_sse.status_code == 200 and "event: log" in logs_sse.text

            # Evaluate anomalies -> detects BOTH CostSpikeAnomaly AND ZombieGpuCircuitBreaker + fires webhooks!
            report = client.post(
                "/api/v1/telemetry/evaluate-anomalies",
                json={"baseline_hourly_microcredits": 50_000, "zombie_idle_minutes": 30.0},
                headers=h.headers,
            ).json()
            kinds = {a["kind"] for a in report["anomalies"]}
            assert kinds == {"CostSpikeAnomaly", "ZombieGpuCircuitBreaker"}
            assert {r["topic"] for r in received} == {"cost.anomaly", "gpu.zombie_detected"}
            assert "gpu_platform_anomalies_detected_total 2" in client.get("/metrics").text
    finally:
        srv.shutdown()
        srv.server_close()


def test_v2_0_headless_cli_parity_and_ui_panel(h):
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        ui_enabled=True,
    )
    _, key = app.state.api_key_store.create(
        tenant_id=str(TENANT),
        owner_id="00000000-0000-0000-0000-000000000001",
        name="v2-cli-key",
        scopes=["calendar:book", "artifacts:read", "artifacts:write", "telemetry:read"],
    )

    with TestClient(app) as client:
        ver = client.get("/version").json()
        assert ver["version"].startswith(("2.", "3.", "4."))
        assert "gpu_calendar_reservations" in ver["features"]
        ui_html = client.get("/ui").text
        assert (
            "bookCalBtn" in ui_html
            and "refreshArtifactsBtn" in ui_html
            and "scanAnomaliesBtn" in ui_html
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
        r_cal = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                key,
                "calendar",
                "book",
                "--title",
                "CLI-Reserved-Job",
                "--gpus",
                "2",
                "--start-at",
                "2026-12-11T08:00:00Z",
                "--end-at",
                "2026-12-11T10:00:00Z",
            ],
        )
        assert r_cal.exit_code == 0, r_cal.stdout + r_cal.stderr
        assert json.loads(r_cal.stdout)["reservation"]["title"] == "CLI-Reserved-Job"

        r_art = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                key,
                "artifacts",
                "register",
                "--name",
                "imagenet-v2",
                "--version",
                "1.0",
                "--kind",
                "dataset",
                "--source-uri",
                "s3://datasets/imagenet-v2",
                "--sha256",
                "b" * 64,
                "--size-gib",
                "120.5",
            ],
        )
        assert r_art.exit_code == 0, r_art.stdout + r_art.stderr
        assert json.loads(r_art.stdout)["kind"] == "dataset"

        r_anom = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", key, "telemetry", "anomalies"]
        )
        assert r_anom.exit_code == 0 and json.loads(r_anom.stdout)["anomaly_count"] == 0
    finally:
        server.should_exit = True
        thread.join(timeout=5)
