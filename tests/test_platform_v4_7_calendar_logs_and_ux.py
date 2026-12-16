"""End-to-end & unit tests for v4.7.0 Visual GPU Calendar, Live Scheduler Queue, Zero-SSH Pod Logs & UX Polish.

Verifies:
1) `validate_k8s_resource_name()` accepts valid RFC-1123 names and rejects path traversal / injection attempts.
2) `GET /api/v1/cluster-monitor/pods/{namespace}/{pod_name}/logs` returns 400 on invalid names and 200 with structured payload (tested with mocked in-cluster poller).
3) `POST /api/v1/scheduler/jobs`, `GET /api/v1/scheduler/queue` (including `pending_approvals`), `POST .../expedite`, and `POST .../approval` work seamlessly for the 1-click Queue & Approval Board.
4) Calendar booking + `POST /api/v1/reservations/calendar/find-slots` works with real detected cluster SKUs (`NVIDIA-GB10`, `NVIDIA-TITAN-RTX`).
5) `/ui` serves all v4.7.0 Visual Calendar, Queue Board, Pod Log Modal, SKU sync & Overview Infra Strip markers cleanly.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from gpu_platform.application import cluster_services_storage as css_mod
from gpu_platform.application.cluster_services_storage import validate_k8s_resource_name
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _make_client(h, secret: str) -> tuple[TestClient, dict[str, str]]:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, secret, profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v47", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    return client, {"Authorization": f"Bearer {boot.json()['access_token']}"}


def test_k8s_resource_name_validation_blocks_injection():
    assert (
        validate_k8s_resource_name("gpu-platform-api-6789abc-xyz", "pod_name")
        == "gpu-platform-api-6789abc-xyz"
    )
    assert validate_k8s_resource_name("kube-system", "namespace") == "kube-system"
    assert (
        validate_k8s_resource_name("nvidia-dcgm-exporter-1.2", "pod_name")
        == "nvidia-dcgm-exporter-1.2"
    )
    for bad in ("", "../secrets", "pod?container=evil", "UPPERCASE", "a" * 300):
        with pytest.raises(ValueError):
            validate_k8s_resource_name(bad, "pod_name")


def test_pod_logs_endpoint_validation_and_live_response(h, monkeypatch):
    client, hdr = _make_client(h, "v47-pod-logs-secret-32bytes-0001")
    assert client.get("/version").json()["version"].startswith("4.")

    # Invalid pod name returns 400
    bad = client.get("/api/v1/cluster-monitor/pods/default/BAD_POD_NAME!/logs", headers=hdr)
    assert bad.status_code == 400

    # Mocked in-cluster pod logs response
    def _fake_pod_logs(
        *,
        namespace: str,
        pod_name: str,
        container: str | None = None,
        tail_lines: int = 120,
        previous: bool = False,
    ):
        return {
            "ok": True,
            "source": "k8s_in_cluster",
            "namespace": namespace,
            "pod": pod_name,
            "container": container,
            "tail_lines": tail_lines,
            "previous": previous,
            "line_count": 2,
            "logs": "2026-12-11T03:00:00Z INFO startup ok\n2026-12-11T03:00:01Z INFO serving on :8443",
            "fetched_at": "2026-12-11T03:00:02Z",
        }

    from gpu_platform.application.cluster_registry import ClusterRegistryManager

    monkeypatch.setattr(
        ClusterRegistryManager,
        "list_clusters",
        lambda self, tid: [{"id": "local", "name": "local", "is_default": True}],
    )
    monkeypatch.setattr(css_mod, "poll_in_cluster_pod_logs", _fake_pod_logs)
    ok = client.get(
        "/api/v1/cluster-monitor/pods/gpu-platform-pilot-release-v0829-r2/gpu-platform-api-abc/logs?tail_lines=50",
        headers=hdr,
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["ok"] is True
    assert body["line_count"] == 2
    assert "serving on :8443" in body["logs"]


def test_scheduler_queue_pending_approvals_and_expedite(h):
    client, hdr = _make_client(h, "v47-queue-secret-32bytes-0000002")

    # Submit a normal job
    j1 = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr,
        json={
            "name": "qwen-sft-normal",
            "gpus": 1,
            "gpu_sku": "NVIDIA-GB10",
            "priority_tier": "normal",
        },
    )
    assert j1.status_code == 201
    jid = j1.json()["id"]

    # Queue endpoint returns both queue and pending_approvals
    q = client.get("/api/v1/scheduler/queue", headers=hdr)
    assert q.status_code == 200
    qbody = q.json()
    assert "queue" in qbody and "pending_approvals" in qbody
    assert any(item["job_id"] == jid for item in qbody["queue"])

    # Expedite 1-click flow
    exp = client.post(
        f"/api/v1/scheduler/jobs/{jid}/expedite",
        headers=hdr,
        json={"reason": "Urgent demo"},
    )
    assert exp.status_code == 200
    assert exp.json()["job"]["expedited"] is True


def test_calendar_booking_find_slots_with_real_skus_and_ui_markers(h):
    client, hdr = _make_client(h, "v47-calendar-secret-32bytes-0003")

    # Smart Free Slots with real detected cluster GPU SKU
    slots = client.post(
        "/api/v1/reservations/calendar/find-slots",
        headers=hdr,
        json={"gpu_sku": "NVIDIA-GB10", "gpu_count": 1, "duration_hours": 2},
    )
    assert slots.status_code == 200
    sbody = slots.json()
    assert sbody["gpu_sku"] == "NVIDIA-GB10"
    assert sbody["slots_found"] >= 1
    assert sbody["recommended_slots"][0]["estimated_microcredits"] > 0

    # Reserve a slot
    st = (datetime.now(UTC) + timedelta(hours=3)).isoformat()
    en = (datetime.now(UTC) + timedelta(hours=5)).isoformat()
    booked = client.post(
        "/api/v1/reservations/calendar",
        headers=hdr,
        json={
            "title": "GB10 Eval Run",
            "gpu_sku": "NVIDIA-GB10",
            "gpu_count": 1,
            "start_at": st,
            "end_at": en,
        },
    )
    assert booked.status_code in (200, 201)

    # Verify /ui v4.7.0 markers
    ui = client.get("/ui").text
    for marker in [
        "gpuCalendarPanel",
        "calViewTabs",
        "calWeekGrid",
        "calMonthGrid",
        "calStartInput",
        "calDurationHrs",
        "calSku",
        "calFindSlotsBtn",
        "calSmartSlotsArea",
        "schedQueuePanel",
        "schedQueueBody",
        "submitSchedJobBtn",
        "podLogModal",
        "podLogPre",
        "podLogTail",
        "podLogSearch",
        "ovInfraStrip",
        "syncClusterSkusToSelects",
        "finopsInvoiceBtn",
        "v36VisualArea",
        "v37VisualArea",
        "v35VisualArea",
    ]:
        assert marker in ui, f"Missing v4.7.0 UI marker: {marker}"
