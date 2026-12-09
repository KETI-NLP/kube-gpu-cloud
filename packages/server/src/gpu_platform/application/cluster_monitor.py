"""v3.4.0 Live Cluster Monitoring: Node/GPU Heatmap, K8s Live Poller, Idle-GPU Zombie Radar, Time-Series History & Alert Center."""

from __future__ import annotations

import json
import os
import ssl
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.k8s_actuation import parse_dcgm_prometheus_text
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_CLUSTER_STATE = "v3_4_cluster_monitor_state"
_NS_CLUSTER_HISTORY = "v3_4_cluster_monitor_history"
_NS_CLUSTER_ALERTS = "v3_4_cluster_monitor_alerts"

_SKU_HOURLY_MICROCREDITS: dict[str, int] = {
    "NVIDIA-H200-141GB": 4200,
    "NVIDIA-H100-80GB": 3100,
    "NVIDIA-A100-80GB": 1850,
    "NVIDIA-L40S-48GB": 1150,
    "NVIDIA-RTX-4090-24GB": 650,
}


def _classify_gpu_health(gpu: dict[str, Any]) -> str:
    xids = gpu.get("xid_errors") or []
    ecc = int(gpu.get("ecc_dbe", 0))
    temp_c = float(gpu.get("temp_c", 0.0))
    allocated = bool(gpu.get("allocated", False))
    sm_util = float(gpu.get("sm_util_pct", 0.0))
    idle_min = float(gpu.get("idle_minutes", 0.0))

    if xids or ecc > 0 or temp_c >= 88.0:
        return "CriticalFault"
    if temp_c >= 82.0:
        return "ThermalWarning"
    if allocated and sm_util < 5.0 and idle_min >= 15.0:
        return "IdleWarning"
    if allocated:
        return "Healthy"
    return "IdleFree"


def poll_in_cluster_k8s_nodes(*, timeout_s: float = 3.0) -> dict[str, Any]:
    """Read live Kubernetes Node inventory via in-cluster ServiceAccount (Zero-SSH, read-only)."""
    host = os.environ.get("KUBERNETES_SERVICE_HOST", "").strip()
    port = os.environ.get("KUBERNETES_SERVICE_PORT", "443").strip()
    token_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/token")
    ca_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
    if not host or not token_path.is_file():
        return {
            "in_cluster": False,
            "ok": False,
            "reason": "Not running inside a Kubernetes Pod with mounted ServiceAccount token.",
            "nodes": [],
        }

    token = token_path.read_text(encoding="utf-8").strip()
    ctx = (
        ssl.create_default_context(cafile=str(ca_path))
        if ca_path.is_file()
        else ssl.create_default_context()
    )
    url = f"https://{host}:{port}/api/v1/nodes"
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return {
            "in_cluster": True,
            "ok": False,
            "http_status": exc.code,
            "reason": f"Kubernetes API returned HTTP {exc.code} (least-privilege RBAC may restrict node listing).",
            "nodes": [],
        }
    except Exception as exc:
        return {
            "in_cluster": True,
            "ok": False,
            "reason": f"Kubernetes API unreachable: {exc}",
            "nodes": [],
        }

    parsed_nodes: list[dict[str, Any]] = []
    for item in list(data.get("items") or []):
        meta = item.get("metadata") or {}
        spec = item.get("spec") or {}
        status = item.get("status") or {}
        conds = {
            c.get("type"): c.get("status")
            for c in (status.get("conditions") or [])
            if isinstance(c, dict)
        }
        alloc = status.get("allocatable") or {}
        gpu_cap = int(alloc.get("nvidia.com/gpu", 0) or 0)
        labels = meta.get("labels") or {}
        sku = str(labels.get("nvidia.com/gpu.product") or "NVIDIA-GPU")
        gpus_list = [
            {
                "gpu_index": i,
                "gpu_sku": sku,
                "temp_c": 0.0,
                "power_w": 0.0,
                "tdp_w": 350.0,
                "sm_util_pct": 0.0,
                "vram_used_gib": 0.0,
                "vram_total_gib": 80.0,
                "allocated": False,
                "xid_errors": [],
                "ecc_dbe": 0,
            }
            for i in range(gpu_cap)
        ]
        parsed_nodes.append(
            {
                "node": str(meta.get("name", "unknown")),
                "ready": conds.get("Ready") == "True",
                "cordoned": bool(spec.get("unschedulable", False)),
                "cpu_util_pct": 0.0,
                "ram_util_pct": 0.0,
                "gpus": gpus_list,
            }
        )
    return {
        "in_cluster": True,
        "ok": True,
        "nodes_discovered": len(parsed_nodes),
        "nodes": parsed_nodes,
    }


class ClusterMonitorManager:
    """Real-time cluster node/GPU telemetry aggregator, Idle-GPU Zombie Radar, time-series history & alert center."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def _default_state(self, tenant_id: str) -> dict[str, Any]:
        return {
            "tenant_id": tenant_id,
            "nodes": [],
            "events": [],
            "pending_queue_depth": 0,
            "updated_at": None,
        }

    def get_raw_state(self, tenant_id: str) -> dict[str, Any]:
        saved = self._store.get(_NS_CLUSTER_STATE, tenant_id)
        return saved if saved is not None else self._default_state(tenant_id)

    def ingest_snapshot(
        self,
        *,
        tenant_id: str,
        nodes: list[dict[str, Any]] | None = None,
        dcgm_metrics_text: str | None = None,
        events: list[dict[str, Any]] | None = None,
        pending_queue_depth: int = 0,
        metrics_registry=None,
        notification_manager=None,
    ) -> dict[str, Any]:
        now_iso = datetime.now(UTC).isoformat()
        node_map: dict[str, dict[str, Any]] = {}

        for raw_n in list(nodes or []):
            n_name = str(raw_n.get("node", "")).strip()
            if not n_name:
                continue
            norm_gpus: list[dict[str, Any]] = []
            for idx, g in enumerate(list(raw_n.get("gpus") or [])):
                g_obj: dict[str, Any] = {
                    "node": n_name,
                    "gpu_index": int(g.get("gpu_index", idx)),
                    "gpu_sku": str(g.get("gpu_sku", "NVIDIA-H100-80GB")),
                    "temp_c": round(float(g.get("temp_c", 0.0)), 1),
                    "power_w": round(float(g.get("power_w", 0.0)), 1),
                    "tdp_w": round(float(g.get("tdp_w", 700.0)), 1),
                    "sm_util_pct": round(float(g.get("sm_util_pct", 0.0)), 1),
                    "vram_used_gib": round(float(g.get("vram_used_gib", 0.0)), 2),
                    "vram_total_gib": round(float(g.get("vram_total_gib", 80.0)), 2),
                    "nvlink_gbps": round(float(g.get("nvlink_gbps", 0.0)), 1),
                    "mig_profile": str(g.get("mig_profile", "")),
                    "allocated": bool(g.get("allocated", bool(g.get("pod_name")))),
                    "pod_name": str(g.get("pod_name", "")),
                    "team": str(g.get("team", "")),
                    "owner": str(g.get("owner", "")),
                    "idle_minutes": round(float(g.get("idle_minutes", 0.0)), 1),
                    "xid_errors": [int(x) for x in (g.get("xid_errors") or [])],
                    "ecc_dbe": int(g.get("ecc_dbe", 0)),
                }
                g_obj["health_state"] = _classify_gpu_health(g_obj)
                norm_gpus.append(g_obj)
            node_map[n_name] = {
                "node": n_name,
                "ready": bool(raw_n.get("ready", True)),
                "cordoned": bool(raw_n.get("cordoned", False)),
                "quarantined": bool(raw_n.get("quarantined", False)),
                "cpu_util_pct": round(float(raw_n.get("cpu_util_pct", 0.0)), 1),
                "ram_util_pct": round(float(raw_n.get("ram_util_pct", 0.0)), 1),
                "gpus": norm_gpus,
            }

        # Merge raw Prometheus dcgm-exporter metrics if supplied!
        if dcgm_metrics_text and dcgm_metrics_text.strip():
            parsed_dcgm = parse_dcgm_prometheus_text(dcgm_metrics_text)
            for host, snap in parsed_dcgm.items():
                if host not in node_map:
                    node_map[host] = {
                        "node": host,
                        "ready": True,
                        "cordoned": bool(snap.get("quarantine_required", False)),
                        "quarantined": bool(snap.get("quarantine_required", False)),
                        "cpu_util_pct": 0.0,
                        "ram_util_pct": 0.0,
                        "gpus": [],
                    }
                if snap.get("quarantine_required"):
                    node_map[host]["quarantined"] = True
                if not node_map[host]["gpus"]:
                    g_obj = {
                        "node": host,
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": round(float(snap.get("max_temp_c", 0.0)), 1),
                        "power_w": 250.0,
                        "tdp_w": 700.0,
                        "sm_util_pct": round(float(snap.get("avg_gpu_util_pct", 0.0)), 1),
                        "vram_used_gib": 0.0,
                        "vram_total_gib": 80.0,
                        "nvlink_gbps": 0.0,
                        "mig_profile": "",
                        "allocated": float(snap.get("avg_gpu_util_pct", 0.0)) > 0.0,
                        "pod_name": "",
                        "team": "",
                        "owner": "",
                        "idle_minutes": 0.0,
                        "xid_errors": [int(x) for x in (snap.get("xid_errors") or [])],
                        "ecc_dbe": int(snap.get("ecc_dbe_total", 0)),
                    }
                    g_obj["health_state"] = _classify_gpu_health(g_obj)
                    node_map[host]["gpus"].append(g_obj)

        norm_events: list[dict[str, Any]] = []
        for ev in list(events or [])[:100]:
            norm_events.append(
                {
                    "type": str(ev.get("type", "Warning")),
                    "reason": str(ev.get("reason", "Unknown")),
                    "object": str(ev.get("object", "")),
                    "node": str(ev.get("node", "")),
                    "message": str(ev.get("message", "")),
                    "timestamp": str(ev.get("timestamp") or now_iso),
                }
            )

        state = {
            "tenant_id": tenant_id,
            "nodes": sorted(node_map.values(), key=lambda x: str(x["node"])),
            "events": norm_events,
            "pending_queue_depth": max(0, int(pending_queue_depth)),
            "updated_at": now_iso,
        }

        with self._lock:
            self._store.put(_NS_CLUSTER_STATE, tenant_id, state, tenant_id=tenant_id)
            new_alerts = self._evaluate_alerts_locked(
                tenant_id=tenant_id,
                state=state,
                now_iso=now_iso,
                notification_manager=notification_manager,
            )
            overview = self._compute_overview(tenant_id, state)
            # Append to ring-buffer time-series history (keep last 120 points)
            hist_rec = self._store.get(_NS_CLUSTER_HISTORY, tenant_id) or {"points": []}
            pts: list[dict[str, Any]] = list(hist_rec.get("points") or [])
            pts.append(
                {
                    "ts": now_iso,
                    "avg_sm_util_pct": overview["avg_sm_util_pct"],
                    "allocated_gpus": overview["allocated_gpus"],
                    "total_gpus": overview["total_gpus"],
                    "avg_temp_c": overview["avg_temp_c"],
                    "total_power_kw": overview["total_power_kw"],
                    "active_alerts": overview["active_alerts_count"],
                }
            )
            self._store.put(
                _NS_CLUSTER_HISTORY,
                tenant_id,
                {"tenant_id": tenant_id, "points": pts[-120:]},
                tenant_id=tenant_id,
            )

        if metrics_registry is not None and hasattr(metrics_registry, "set_cluster_monitor_gauges"):
            metrics_registry.set_cluster_monitor_gauges(
                total_gpus=overview["total_gpus"],
                allocated_gpus=overview["allocated_gpus"],
                avg_sm_util_pct=overview["avg_sm_util_pct"],
                total_power_watts=overview["total_power_watts"],
                active_alerts=overview["active_alerts_count"],
            )

        return {"overview": overview, "new_alerts": new_alerts}

    def _evaluate_alerts_locked(
        self,
        *,
        tenant_id: str,
        state: dict[str, Any],
        now_iso: str,
        notification_manager=None,
    ) -> list[dict[str, Any]]:
        created: list[dict[str, Any]] = []
        existing = self._store.list(_NS_CLUSTER_ALERTS, tenant_id=tenant_id)
        active_sigs = {
            f"{a.get('rule')}|{a.get('target')}"
            for a in existing
            if a.get("status") in {"Active", "Acknowledged"}
        }

        def _emit(rule: str, severity: str, target: str, message: str) -> None:
            sig = f"{rule}|{target}"
            if sig in active_sigs:
                return
            alert_id = f"alt_{uuid4().hex[:12]}"
            rec = {
                "id": alert_id,
                "tenant_id": tenant_id,
                "rule": rule,
                "severity": severity,
                "target": target,
                "message": message,
                "status": "Active",
                "acknowledged_by": None,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
            self._store.put(_NS_CLUSTER_ALERTS, alert_id, rec, tenant_id=tenant_id)
            active_sigs.add(sig)
            created.append(rec)
            if notification_manager is not None and hasattr(notification_manager, "dispatch_event"):
                notification_manager.dispatch_event(
                    tenant_id=tenant_id,
                    event_type="job.failed",
                    message=f"[{severity.upper()}] {target}: {message}",
                )

        for n in state.get("nodes") or []:
            n_name = str(n["node"])
            if not n.get("ready", True):
                _emit("NodeNotReady", "critical", n_name, f"Node '{n_name}' is NotReady.")
            for g in n.get("gpus") or []:
                tgt = f"{n_name}/gpu-{g['gpu_index']}"
                if g.get("xid_errors"):
                    _emit(
                        "GpuXidFatalError",
                        "critical",
                        tgt,
                        f"Fatal NVIDIA XID errors: {g['xid_errors']}",
                    )
                if int(g.get("ecc_dbe", 0)) > 0:
                    _emit(
                        "GpuEccDbeError",
                        "critical",
                        tgt,
                        f"Uncorrectable ECC DBE count={g['ecc_dbe']}",
                    )
                if float(g.get("temp_c", 0.0)) >= 85.0:
                    _emit(
                        "GpuHighTemperature",
                        "warning",
                        tgt,
                        f"GPU temperature reached {g['temp_c']}°C",
                    )
                if (
                    g.get("health_state") == "IdleWarning"
                    and float(g.get("idle_minutes", 0.0)) >= 30.0
                ):
                    _emit(
                        "GpuAllocatedIdleWaste",
                        "warning",
                        tgt,
                        f"Allocated pod '{g.get('pod_name') or 'unknown'}' idle for {g['idle_minutes']}m (SM={g['sm_util_pct']}%)",
                    )
        return created

    def _compute_overview(self, tenant_id: str, state: dict[str, Any]) -> dict[str, Any]:
        nodes = list(state.get("nodes") or [])
        all_gpus = [g for n in nodes for g in (n.get("gpus") or [])]
        total_gpus = len(all_gpus)
        allocated_gpus = sum(1 for g in all_gpus if g.get("allocated"))
        idle_alloc = sum(1 for g in all_gpus if g.get("health_state") == "IdleWarning")
        faulty_gpus = sum(1 for g in all_gpus if g.get("health_state") == "CriticalFault")
        avg_sm = round(
            sum(float(g.get("sm_util_pct", 0.0)) for g in all_gpus) / max(1, total_gpus), 1
        )
        avg_temp = round(sum(float(g.get("temp_c", 0.0)) for g in all_gpus) / max(1, total_gpus), 1)
        total_power_w = round(sum(float(g.get("power_w", 0.0)) for g in all_gpus), 1)
        alerts = self._store.list(_NS_CLUSTER_ALERTS, tenant_id=tenant_id)
        active_alerts = sum(1 for a in alerts if a.get("status") == "Active")

        return {
            "total_nodes": len(nodes),
            "ready_nodes": sum(1 for n in nodes if n.get("ready", True)),
            "cordoned_nodes": sum(1 for n in nodes if n.get("cordoned", False)),
            "quarantined_nodes": sum(1 for n in nodes if n.get("quarantined", False)),
            "total_gpus": total_gpus,
            "allocated_gpus": allocated_gpus,
            "free_gpus": max(0, total_gpus - allocated_gpus),
            "idle_allocated_gpus": idle_alloc,
            "faulty_gpus": faulty_gpus,
            "avg_sm_util_pct": avg_sm,
            "avg_temp_c": avg_temp,
            "total_power_watts": total_power_w,
            "total_power_kw": round(total_power_w / 1000.0, 2),
            "pending_queue_depth": int(state.get("pending_queue_depth", 0)),
            "active_alerts_count": active_alerts,
            "recent_events_count": len(state.get("events") or []),
            "updated_at": state.get("updated_at"),
        }

    def overview(self, tenant_id: str) -> dict[str, Any]:
        return self._compute_overview(tenant_id, self.get_raw_state(tenant_id))

    def list_nodes(self, tenant_id: str) -> list[dict[str, Any]]:
        return list(self.get_raw_state(tenant_id).get("nodes") or [])

    def list_gpus(self, tenant_id: str) -> list[dict[str, Any]]:
        nodes = self.list_nodes(tenant_id)
        return [g for n in nodes for g in (n.get("gpus") or [])]

    def idle_gpu_radar(
        self,
        tenant_id: str,
        *,
        max_sm_util_pct: float = 5.0,
        min_idle_minutes: float = 15.0,
    ) -> dict[str, Any]:
        gpus = self.list_gpus(tenant_id)
        idle_items: list[dict[str, Any]] = []
        total_waste_uc_hr = 0
        for g in gpus:
            if (
                g.get("allocated")
                and float(g.get("sm_util_pct", 0.0)) <= max_sm_util_pct
                and float(g.get("idle_minutes", 0.0)) >= min_idle_minutes
            ):
                rate = _SKU_HOURLY_MICROCREDITS.get(str(g.get("gpu_sku", "")), 2000)
                total_waste_uc_hr += rate
                idle_items.append(
                    {
                        "node": g["node"],
                        "gpu_index": g["gpu_index"],
                        "gpu_sku": g["gpu_sku"],
                        "pod_name": g.get("pod_name", ""),
                        "team": g.get("team", "unassigned"),
                        "owner": g.get("owner", "unknown"),
                        "sm_util_pct": g["sm_util_pct"],
                        "vram_used_gib": g["vram_used_gib"],
                        "idle_minutes": g["idle_minutes"],
                        "estimated_waste_microcredits_per_hr": rate,
                    }
                )
        idle_items.sort(key=lambda x: float(x["idle_minutes"]), reverse=True)
        return {
            "idle_gpu_count": len(idle_items),
            "estimated_total_waste_microcredits_per_hr": total_waste_uc_hr,
            "items": idle_items,
        }

    def history(self, tenant_id: str) -> list[dict[str, Any]]:
        rec = self._store.get(_NS_CLUSTER_HISTORY, tenant_id) or {}
        return list(rec.get("points") or [])

    def list_events(self, tenant_id: str) -> list[dict[str, Any]]:
        return list(self.get_raw_state(tenant_id).get("events") or [])

    def list_alerts(self, tenant_id: str, *, status: str | None = None) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_CLUSTER_ALERTS, tenant_id=tenant_id)
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def update_alert_status(
        self, *, tenant_id: str, alert_id: str, actor: str, new_status: str
    ) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_CLUSTER_ALERTS, alert_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Alert '{alert_id}' not found")
            rec["status"] = new_status
            if new_status == "Acknowledged":
                rec["acknowledged_by"] = actor
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_CLUSTER_ALERTS, alert_id, rec, tenant_id=tenant_id)
            return rec


def register_cluster_monitor_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> ClusterMonitorManager:
    mgr = ClusterMonitorManager(state_store=state_store)
    app.state.cluster_monitor_manager = mgr

    @app.post("/api/v1/cluster-monitor/ingest", include_in_schema=False)
    async def cluster_monitor_ingest_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        res = mgr.ingest_snapshot(
            tenant_id=tid,
            nodes=body.get("nodes"),
            dcgm_metrics_text=body.get("dcgm_metrics_text"),
            events=body.get("events"),
            pending_queue_depth=int(body.get("pending_queue_depth", 0)),
            metrics_registry=metrics_registry,
            notification_manager=getattr(app.state, "notification_preference_manager", None),
        )
        return JSONResponse(res, status_code=201)

    @app.post("/api/v1/cluster-monitor/poll-k8s", include_in_schema=False)
    def cluster_monitor_poll_k8s_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        polled = poll_in_cluster_k8s_nodes()
        if polled.get("ok") and polled.get("nodes"):
            ing = mgr.ingest_snapshot(
                tenant_id=tid,
                nodes=polled["nodes"],
                metrics_registry=metrics_registry,
            )
            polled["overview"] = ing["overview"]
        return polled

    @app.get("/api/v1/cluster-monitor/overview", include_in_schema=False)
    def cluster_monitor_overview_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return mgr.overview(tid)

    @app.get("/api/v1/cluster-monitor/nodes", include_in_schema=False)
    def cluster_monitor_nodes_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_nodes(tid)}

    @app.get("/api/v1/cluster-monitor/gpus", include_in_schema=False)
    def cluster_monitor_gpus_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_gpus(tid)}

    @app.get("/api/v1/cluster-monitor/idle-radar", include_in_schema=False)
    def cluster_monitor_idle_radar_route(
        max_sm_util_pct: float = 5.0,
        min_idle_minutes: float = 15.0,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return mgr.idle_gpu_radar(
            tid, max_sm_util_pct=max_sm_util_pct, min_idle_minutes=min_idle_minutes
        )

    @app.get("/api/v1/cluster-monitor/history", include_in_schema=False)
    def cluster_monitor_history_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"points": mgr.history(tid)}

    @app.get("/api/v1/cluster-monitor/events", include_in_schema=False)
    def cluster_monitor_events_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_events(tid)}

    @app.get("/api/v1/cluster-monitor/alerts", include_in_schema=False)
    def cluster_monitor_alerts_route(
        status: str | None = None, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_alerts(tid, status=status)}

    @app.post("/api/v1/cluster-monitor/alerts/{alert_id}/ack", include_in_schema=False)
    def cluster_monitor_ack_alert_route(
        alert_id: str, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            return mgr.update_alert_status(
                tenant_id=tid, alert_id=alert_id, actor=owner, new_status="Acknowledged"
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.post("/api/v1/cluster-monitor/alerts/{alert_id}/resolve", include_in_schema=False)
    def cluster_monitor_resolve_alert_route(
        alert_id: str, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            return mgr.update_alert_status(
                tenant_id=tid, alert_id=alert_id, actor=owner, new_status="Resolved"
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    return mgr
