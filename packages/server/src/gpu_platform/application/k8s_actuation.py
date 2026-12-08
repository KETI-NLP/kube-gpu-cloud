"""Real Kubernetes Actuation Bridge & Live NVIDIA DCGM Exporter Prometheus Scraper."""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.finops_and_drift import detect_cusum_mad_drift
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_ACTUATION_JOURNAL = "v3_0_actuation_journal"
_DCGM_LINE_RE = re.compile(r"^([A-Za-z0-9_:]+)\{([^}]*)\}\s+([0-9eE.+\-]+)")
_LABEL_RE = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)="([^"]*)"')


def parse_dcgm_prometheus_text(metrics_text: str) -> dict[str, dict[str, Any]]:
    """Parse real NVIDIA dcgm-exporter Prometheus text into per-node GPU telemetry snapshots."""
    nodes: dict[str, dict[str, dict[str, float]]] = {}
    for raw_line in metrics_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        m = _DCGM_LINE_RE.match(line)
        if not m:
            continue
        metric, raw_labels, raw_val = m.group(1), m.group(2), m.group(3)
        try:
            val = float(raw_val)
        except ValueError:
            continue
        labels = dict(_LABEL_RE.findall(raw_labels))
        node = labels.get("Hostname") or labels.get("node") or "unknown-node"
        gpu_idx = labels.get("gpu") or labels.get("UUID") or "0"
        gpu_bucket = nodes.setdefault(node, {}).setdefault(
            gpu_idx,
            {
                "temp_c": 0.0,
                "gpu_util_pct": 0.0,
                "fb_used_mib": 0.0,
                "fb_free_mib": 0.0,
                "power_watts": 0.0,
                "xid_errors": 0.0,
                "ecc_dbe_errors": 0.0,
            },
        )
        if metric == "DCGM_FI_DEV_GPU_TEMP":
            gpu_bucket["temp_c"] = val
        elif metric == "DCGM_FI_DEV_GPU_UTIL":
            gpu_bucket["gpu_util_pct"] = val
        elif metric == "DCGM_FI_DEV_FB_USED":
            gpu_bucket["fb_used_mib"] = val
        elif metric == "DCGM_FI_DEV_FB_FREE":
            gpu_bucket["fb_free_mib"] = val
        elif metric == "DCGM_FI_DEV_POWER_USAGE":
            gpu_bucket["power_watts"] = val
        elif metric == "DCGM_FI_DEV_XID_ERRORS":
            gpu_bucket["xid_errors"] = val
        elif metric in {"DCGM_FI_DEV_ECC_DBE_VOL_TOTAL", "DCGM_FI_DEV_ECC_DBE_AGG_TOTAL"}:
            gpu_bucket["ecc_dbe_errors"] = max(gpu_bucket["ecc_dbe_errors"], val)

    summary: dict[str, dict[str, Any]] = {}
    for node, gpu_map in sorted(nodes.items()):
        gpus = list(gpu_map.values())
        max_temp = max((g["temp_c"] for g in gpus), default=0.0)
        avg_util = round(sum(g["gpu_util_pct"] for g in gpus) / max(1, len(gpus)), 1)
        xid_total = int(sum(1 for g in gpus if g["xid_errors"] > 0))
        ecc_total = int(sum(g["ecc_dbe_errors"] for g in gpus))
        quarantine_reasons: list[str] = []
        if xid_total > 0:
            quarantine_reasons.append(f"DCGM XID error detected on {xid_total} GPU(s)")
        if ecc_total > 0:
            quarantine_reasons.append(f"Uncorrected ECC DBE errors={ecc_total}")
        if max_temp >= 88.0:
            quarantine_reasons.append(f"Thermal emergency max_temp_c={max_temp:.1f} (>= 88C)")

        taint_patch = (
            {
                "apiVersion": "v1",
                "kind": "Node",
                "metadata": {"name": node},
                "spec": {
                    "unschedulable": True,
                    "taints": [
                        {
                            "key": "gpu-platform.io/quarantine",
                            "value": "dcgm-health-fault",
                            "effect": "NoSchedule",
                        }
                    ],
                },
            }
            if quarantine_reasons
            else None
        )
        summary[node] = {
            "node": node,
            "gpu_count": len(gpus),
            "avg_gpu_util_pct": avg_util,
            "max_temp_c": max_temp,
            "xid_fault_gpus": xid_total,
            "ecc_dbe_total": ecc_total,
            "quarantine_required": bool(quarantine_reasons),
            "quarantine_reasons": quarantine_reasons,
            "k8s_taint_patch": taint_patch,
            "gpus": gpu_map,
        }
    return summary


class K8sActuationController:
    """Durable controller generating and optionally executing real K8s Node Taint & Workspace Pod actuation actions."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        actuation_executor: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._executor = actuation_executor

    def ingest_dcgm_and_actuate(
        self,
        *,
        tenant_id: str,
        metrics_text: str,
        temp_history_by_node: dict[str, list[float]] | None = None,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        parsed = parse_dcgm_prometheus_text(metrics_text)
        actions: list[dict[str, Any]] = []
        drift_reports: dict[str, Any] = {}

        for node, snap in parsed.items():
            hist = (temp_history_by_node or {}).get(node)
            if hist and len(hist) >= 6:
                dr = detect_cusum_mad_drift(metric_name=f"{node}:gpu_temp_c", values=hist)
                drift_reports[node] = dr
                if dr["drift_detected"] and not snap["quarantine_required"]:
                    snap["quarantine_required"] = True
                    snap["quarantine_reasons"].append(
                        f"CUSUM thermal drift detected (peak={dr['cusum_peak']}, action={dr['preemptive_action']})"
                    )
                    snap["k8s_taint_patch"] = {
                        "apiVersion": "v1",
                        "kind": "Node",
                        "metadata": {"name": node},
                        "spec": {
                            "unschedulable": True,
                            "taints": [
                                {
                                    "key": "gpu-platform.io/quarantine",
                                    "value": "cusum-thermal-drift",
                                    "effect": "NoSchedule",
                                }
                            ],
                        },
                    }
            if snap["quarantine_required"] and snap["k8s_taint_patch"] is not None:
                action: dict[str, Any] = {
                    "action_type": "k8s_node_taint_cordon",
                    "node": node,
                    "reasons": snap["quarantine_reasons"],
                    "patch": snap["k8s_taint_patch"],
                    "executed": False,
                }
                if not dry_run and self._executor is not None:
                    action["execution_result"] = self._executor(action)
                    action["executed"] = True
                actions.append(action)

        journal_id = f"act_{uuid4().hex[:14]}"
        record = {
            "id": journal_id,
            "tenant_id": tenant_id,
            "dry_run": dry_run,
            "nodes_scanned": len(parsed),
            "quarantined_nodes": [a["node"] for a in actions],
            "actions": actions,
            "drift_reports": drift_reports,
            "nodes": parsed,
            "recorded_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_ACTUATION_JOURNAL, journal_id, record, tenant_id=tenant_id)
        return record

    def list_journal(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_ACTUATION_JOURNAL, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("recorded_at", "")), reverse=True)
        return rows[:50]


def register_k8s_actuation_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    controller: K8sActuationController | None = None,
    state_store: PlatformStateStore | None = None,
) -> K8sActuationController:
    ctrl = controller if controller is not None else K8sActuationController(state_store=state_store)
    app.state.k8s_actuation_controller = ctrl

    @app.post("/api/v1/actuation/dcgm-ingest", include_in_schema=False)
    async def dcgm_ingest_route(request: Request, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            res = ctrl.ingest_dcgm_and_actuate(
                tenant_id=tid,
                metrics_text=str(body["metrics_text"]),
                temp_history_by_node=body.get("temp_history_by_node"),
                dry_run=bool(body.get("dry_run", True)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res, status_code=201)

    @app.get("/api/v1/actuation/journal", include_in_schema=False)
    def list_actuation_journal_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": ctrl.list_journal(tid)})

    return ctrl
