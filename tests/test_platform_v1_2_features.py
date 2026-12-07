"""End-to-end tests for v1.2.0 milestones:
1) One-click GPU Workspaces (JupyterLab / VS Code) + idle GPU auto-snapshot & reclaim,
2) Dynamic GPU SKU / off-peak / spot Rate Card + Monthly Chargeback CSV/JSON reports,
3) Autonomous Autopilot control loop unifying all 4 subsystems,
4) Helm v1.2.0 chart lint & template render."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.autopilot import AutopilotController
from gpu_platform.application.billing_reports import quote_gpu_cost
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.application.workspaces import WorkspaceManager, render_workspace_pod_manifest
from gpu_platform.transport.api import create_app
from gpu_platform.transport.openai_gateway import ModelBackend, ScaleToZeroTracker

REPO = Path(__file__).resolve().parents[1]


def _find_helm() -> str | None:
    helm = shutil.which("helm")
    if helm:
        return helm
    local = REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
    return str(local) if local.exists() else None


def test_gpu_workspaces_launch_heartbeat_idle_auto_reclaim_and_stop(h):
    snapshots: list[str] = []
    reclaimed_ids: list[str] = []
    mgr = WorkspaceManager(
        snapshot_hook=lambda ws: snapshots.append(ws.id) or f"s3://ws-snaps/{ws.id}",
        reclaim_hook=lambda ws: reclaimed_ids.append(ws.id) or True,
    )
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        workspace_manager=mgr,
    )
    with TestClient(app) as client:
        # 1) Launch a 1-GPU JupyterLab workspace and a 2-GPU VS Code workspace
        r_jup = client.post(
            "/api/v1/workspaces",
            json={
                "project_id": str(PROJECT),
                "ide": "jupyterlab",
                "gpus": 1,
                "idle_timeout_minutes": 15,
            },
            headers=h.headers,
        )
        assert r_jup.status_code == 201
        ws_jup = r_jup.json()
        assert ws_jup["state"] == "Running"
        assert ws_jup["proxy_url"].startswith("/workspaces/")

        # Hardened Zero-SSH Pod manifest check
        rec = mgr.get(ws_jup["id"])
        assert rec is not None
        manifest = render_workspace_pod_manifest(rec, namespace="gp-team-a")
        assert manifest["spec"]["runtimeClassName"] == "nvidia"
        assert manifest["spec"]["automountServiceAccountToken"] is False
        assert manifest["spec"]["securityContext"]["runAsNonRoot"] is True

        r_vsc = client.post(
            "/api/v1/workspaces",
            json={"project_id": str(PROJECT), "ide": "vscode", "gpus": 2},
            headers=h.headers,
        )
        assert r_vsc.status_code == 201
        ws_vsc = r_vsc.json()

        # 2) Mark JupyterLab GPU idle (1.5% < 5%), keep VS Code busy (80%)
        assert (
            client.post(
                f"/api/v1/workspaces/{ws_jup['id']}/heartbeat",
                json={"gpu_util_pct": 1.5},
                headers=h.headers,
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/api/v1/workspaces/{ws_vsc['id']}/heartbeat",
                json={"gpu_util_pct": 80.0},
                headers=h.headers,
            ).status_code
            == 200
        )

        # 3) Advance 20 minutes -> ONLY JupyterLab (15m idle limit, 1.5% util) is auto-reclaimed!
        reclaimed = mgr.reconcile_idle(now=time.monotonic() + 20 * 60.0)
        assert len(reclaimed) == 1
        assert reclaimed[0]["workspace_id"] == ws_jup["id"]
        assert reclaimed[0]["gpus_freed"] == 1
        assert reclaimed[0]["snapshot_uri"] == f"s3://ws-snaps/{ws_jup['id']}"
        assert mgr.get(ws_jup["id"]).state == "Reclaimed"  # type: ignore[union-attr]
        assert mgr.get(ws_vsc["id"]).state == "Running"  # type: ignore[union-attr]

        # 4) User manually stops VS Code workspace -> snapshot + GPU release
        r_stop = client.post(f"/api/v1/workspaces/{ws_vsc['id']}/stop", headers=h.headers)
        assert r_stop.status_code == 200
        assert r_stop.json()["state"] == "Stopped"
        assert mgr.stats()["active_workspaces"] == 0
        assert len(snapshots) == 2
        assert set(reclaimed_ids) == {ws_jup["id"], ws_vsc["id"]}


def test_dynamic_gpu_rate_card_and_monthly_chargeback_csv_json_reports(h):
    # 1) Weekday peak H100 quote: 18,000 uC/GPU-hr * 2 GPUs * 1 hr = 36,000 uC
    weekday_peak = datetime(2026, 12, 8, 14, 0, tzinfo=UTC)  # Tuesday 14:00 UTC
    q_peak = quote_gpu_cost(
        gpu_sku="NVIDIA-H100-80GB", gpu_count=2, duration_seconds=3600, at_time=weekday_peak
    )
    assert q_peak["off_peak_applied"] is False
    assert q_peak["estimated_microcredits"] == 36_000

    # 2) Overnight off-peak (30% off) + Spot (40% off) -> 18,000 * 0.70 * 0.60 = 7,560 uC/GPU-hr
    weekend_night = datetime(2026, 12, 12, 23, 0, tzinfo=UTC)  # Saturday 23:00 UTC
    q_spot = quote_gpu_cost(
        gpu_sku="NVIDIA-H100-80GB",
        gpu_count=1,
        duration_seconds=3600,
        at_time=weekend_night,
        spot=True,
    )
    assert q_spot["off_peak_applied"] is True
    assert q_spot["spot_applied"] is True
    assert q_spot["effective_microcredits_per_gpu_hour"] == 7_560
    assert q_spot["estimated_microcredits"] == 7_560

    # 3) Rate card API
    r_rc = h.client.get("/api/v1/billing/rate-card", headers=h.headers)
    assert r_rc.status_code == 200
    assert r_rc.json()["skus_microcredits_per_gpu_hour"]["NVIDIA-GB10"] == 4_200

    # 4) Monthly Chargeback JSON & CSV reports
    cur_month = datetime.now(UTC).strftime("%Y-%m")
    op_hdr = {"Authorization": f"Bearer {h.operator}"}
    r_rep = h.client.get(f"/api/v1/billing/report?month={cur_month}&fmt=json", headers=op_hdr)
    assert r_rep.status_code == 200
    rep = r_rep.json()
    assert rep["month"] == cur_month
    assert rep["totals"]["projects"] >= 2

    # Member sees only authorized projects
    r_mem = h.client.get(f"/api/v1/billing/report?month={cur_month}&fmt=json", headers=h.headers)
    assert r_mem.status_code == 200
    assert r_mem.json()["totals"]["projects"] <= rep["totals"]["projects"]

    # CSV download parses cleanly as RFC 4180
    r_csv = h.client.get(f"/api/v1/billing/report?month={cur_month}&fmt=csv", headers=op_hdr)
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers["content-type"]
    assert f"gpu-platform-chargeback-{cur_month}.csv" in r_csv.headers["content-disposition"]
    parsed_rows = list(csv.DictReader(io.StringIO(r_csv.text)))
    assert len(parsed_rows) == rep["totals"]["projects"]
    assert parsed_rows[0]["month"] == cur_month


def test_autonomous_autopilot_loop_orchestrates_all_four_subsystems(h):
    # Prepare 1) idle OpenAI model, 2) idle Workspace, 3) checkpointed workload + faulty DCGM node
    tracker = ScaleToZeroTracker(
        {
            "llama-8b": ModelBackend(
                model_id="llama-8b", upstream_url="http://127.0.0.1:9", replicas=1
            )
        },
        idle_timeout_seconds=10.0,
    )
    tracker.touch_and_ensure_awake("llama-8b", now=100.0)

    ws_mgr = WorkspaceManager()
    ws = ws_mgr.launch(
        tenant_id=str(PROJECT),  # any tenant string for manager tracking
        project_id=str(PROJECT),
        owner_id=str(uuid4()),
        ide="jupyterlab",
        gpus=1,
        idle_timeout_minutes=1,
        now=100.0,
    )
    ws_mgr.record_activity(ws.id, gpu_util_pct=0.5, now=100.0)

    # Submit + admit + checkpoint a real workload so DCGM XID self-healing evacuates it
    r_sub = h.client.post(
        "/api/v1/workloads",
        json={"project_id": str(PROJECT)},
        headers={**h.headers, "Idempotency-Key": f"auto-{uuid4().hex[:8]}"},
    )
    wid = r_sub.json()["workload_id"]
    while h.worker.once():
        pass
    Scheduler(h.db.uow, h.runtime).tick()
    while h.worker.once():
        pass
    with psycopg.connect(h.dsn, autocommit=True) as conn:
        att = conn.execute(
            "SELECT id FROM control.attempts WHERE workload_id=%s", (wid,)
        ).fetchone()[0]
        body = json.dumps({"step": 2, "uri": "pvc://autopilot-ckpt"})
        bhash = hashlib.sha256(body.encode()).hexdigest()
        conn.execute(
            "INSERT INTO control.checkpoints(id, workload_id, state, body, body_hash, completed_at) "
            "VALUES (%s, %s, 'Complete', %s::jsonb, %s, clock_timestamp())",
            (att, wid, body, bhash),
        )

    cordoned: list[str] = []
    faulty_dcgm = 'DCGM_FI_DEV_XID_ERRORS{gpu="0",UUID="GPU-99",Hostname="gpu-node-07"} 79\n'

    from gpu_platform.transport.observability import MetricsRegistry

    reg = MetricsRegistry()
    ap = AutopilotController(
        h.db.uow,
        runtime=h.runtime,
        openai_tracker=tracker,
        workspace_manager=ws_mgr,
        dcgm_scraper=lambda: faulty_dcgm,
        cordon_fn=lambda node, _reason: cordoned.append(node) or True,
        metrics_registry=reg,
    )

    # Single autonomous tick at t=300s triggers Scale-to-Zero + Workspace reclaim + DCGM self-heal!
    summary = ap.tick(now=300.0)
    assert summary["errors"] == []
    assert summary["scaled_to_zero_models"] == ["llama-8b"]
    assert len(summary["reclaimed_workspaces"]) == 1
    assert summary["reclaimed_workspaces"][0]["workspace_id"] == ws.id
    assert cordoned == ["gpu-node-07"]
    assert len(summary["gpu_health_actions"]) == 1
    assert summary["gpu_health_actions"][0]["resume_manifest"][0]["workload_id"] == wid

    rendered_metrics = reg.render()
    assert "gpu_platform_autopilot_ticks_total 1" in rendered_metrics
    assert "gpu_platform_workspaces_reclaimed_total 1" in rendered_metrics

    # Operator API RBAC check for /api/v1/autopilot/status and /tick
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        autopilot_controller=ap,
    )
    with TestClient(app) as client:
        assert client.get("/api/v1/autopilot/status", headers=h.headers).status_code == 403
        op_hdr = {"Authorization": f"Bearer {h.operator}"}
        r_st = client.get("/api/v1/autopilot/status", headers=op_hdr)
        assert r_st.status_code == 200
        assert r_st.json()["ticks_total"] == 1
        r_tk = client.post("/api/v1/autopilot/tick", headers=op_hdr)
        assert r_tk.status_code == 200
        assert ap.status()["ticks_total"] == 2


def test_v1_2_helm_chart_lints_and_renders_autopilot_and_rate_card(tmp_path):
    helm = _find_helm()
    if helm is None:
        pytest.skip("helm binary unavailable")
    lint = subprocess.run(
        [helm, "lint", str(REPO / "deploy/gpu-platform")], capture_output=True, text=True
    )
    assert lint.returncode == 0, lint.stdout + lint.stderr

    vals = tmp_path / "v12.json"
    vals.write_text(
        json.dumps(
            {
                "controlPlane": {
                    "api": {
                        "billing": {"rateCardJson": '{"NVIDIA-H100-80GB": 20000}'},
                        "autopilot": {
                            "enabled": True,
                            "intervalSeconds": 30,
                            "dcgmUrl": "http://dcgm-exporter.gpu-operator:9400/metrics",
                        },
                    }
                }
            }
        )
    )
    rendered = subprocess.check_output(
        [helm, "template", "gp-v12", str(REPO / "deploy/gpu-platform"), "-f", str(vals)],
        text=True,
    )
    assert "name: GPU_PLATFORM_RATE_CARD_JSON" in rendered
    assert "name: GPU_PLATFORM_AUTOPILOT_ENABLED" in rendered
    assert 'value: "true"' in rendered
    assert "name: GPU_PLATFORM_AUTOPILOT_INTERVAL_S" in rendered
    assert 'value: "30"' in rendered
    assert "name: GPU_PLATFORM_DCGM_URL" in rendered
